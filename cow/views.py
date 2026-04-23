import openpyxl
import os
import json
from django.db import transaction
from django.db.models import Count, OuterRef, Subquery, Max, Value, CharField, Q
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from .models import Cow, Breed, LivestockExit, LivestockExitImage, Insemination, WeightLog, HerdMovement, HealthRecord, HealthRecordImage, Diagnosis, Vaccine, VaccinationRecord, ParasiteRecord, IDHistory
from django.shortcuts import redirect, render, get_object_or_404
from django.http import HttpResponse, JsonResponse
from .filters import CowFilter
from django.forms import modelformset_factory
from datetime import datetime, date, timedelta
from django.utils import timezone
from django.utils.dateparse import parse_date
from dateutil.relativedelta import relativedelta
from .forms import VetMedicalForm, VaccinationForm, ParasiteForm
from django.core.paginator import Paginator
from collections import defaultdict

# ── Эрхийн туслах функцүүд ─────────────────────────────────────
def can_import_excel(user):
    return user.role in ['AD', 'TB', 'MZ']

def role_required(*roles):
    """Зөвхөн заасан эрхтэй хэрэглэгчдэд нэвтрэх зөвшөөрөл"""
    def decorator(view_func):
        @login_required
        def wrapper(request, *args, **kwargs):
            if request.user.role in roles:
                return view_func(request, *args, **kwargs)
            messages.error(request, "Энэ хуудсанд нэвтрэх эрх байхгүй байна.")
            return redirect('dashboard')
        return wrapper
    return decorator

@login_required
@user_passes_test(can_import_excel)
def import_cattle_excel(request):
    if request.method == 'POST' and request.FILES['excel_file']:
        excel_file = request.FILES['excel_file']
        wb = openpyxl.load_workbook(excel_file)
        sheet = wb.active

        try:
            with transaction.atomic():
                for row_idx, row in enumerate(sheet.iter_rows(min_row=2, values_only=True), start=2):
                    birk_val = row[0]
                    chip_val = row[1]
                    chip_val_str = str(chip_val) if chip_val else ""
                    is_not_chipped = "Чиплээгүй" in chip_val_str

                    # Хэрэв "Чиплээгүй" гэсэн утгатай бол chip_val-г None болгоно
                    chip_val = None if is_not_chipped or not chip_val else chip_val
                    cow = None

                    if birk_val:
                        cow = Cow.objects.filter(birk=birk_val).first()
                        if cow:
                            # 1. Шалгуур: Өмнө нь чиптэй байсан эсэхийг шалгах
                            if cow.chip: # Өгөгдлийн санд чип нь аль хэдийн байна
                                if cow.chip != chip_val: # Excel дээрх чип өөр байна
                                    raise ValueError(
                                        f"Мөр {row_idx}: Бирк ({birk_val})-тэй малын чип ({cow.chip}) өөрчлөгдсөн байна! "
                                        f"Шинэ чип: {chip_val}. Систем импортыг зогсоолоо."
                                    )
                            else:
                                # Өмнө нь чипгүй байсан бол одоо чипийг нь шинэчилнэ (Төл чиплэх үед)
                                if not cow.chip and chip_val:
                                    cow.chip = chip_val

                            # Бусад мэдээллийг шинэчлэх
                            cow.breed = Breed.objects.get(name=row[2])
                            cow.gender = row[3]
                            cow.birth_date = row[4]
                            cow.state = row[5]
                            cow.save()
                        else:
                            # Мал олдоогүй бол шинээр үүсгэнэ, энэ үед чип заавал байх ёстойг дээр шалгачихсан байгаа
                            Cow.objects.create(birk=birk_val, chip=chip_val, gender=row[2])
                messages.success(request, "Бүх дата амжилттай шинэчлэгдлээ.")
        except ValueError as e:
            messages.error(request, str(e))
        except Exception as e:
            messages.error(request, f"Алдаа гарлаа: {str(e)}")
    return render(request, 'import.html')

@login_required
def dashboard(request):
    # 1. Нэвтэрсэн малчны хариуцаж буй сүргүүдийг авах
    # 'herds' нь Herd модел дээрх Users-тэй холбогдсон related_name
    my_herds = request.user.herds.all()

    my_cattle = Cow.objects.filter(herd__in=my_herds).select_related('breed', 'color')
    total_count = my_cattle.count()

    sick_count = HealthRecord.objects.filter(
        cattle__herd__in=my_herds,
        status__in=['sick', 'treating', 'quarantine']
    ).exclude(cattle__state='үхсэн').values('cattle').distinct().count()

    context = {
        'herds':       my_herds,
        'cattle':      my_cattle,
        'sick_count':  sick_count,
        'total_count': total_count,
    }
    return render(request, 'dashboard.html', context)

@role_required('AD', 'MZ')
def changechip_view(request):
    query = request.GET.get('q', '').strip()
    search_type = request.GET.get('search_type', 'birk') # Default нь бирк
    cow = None

    if query:
        cow = Cow.objects.filter(chip=query).first() if search_type == 'chip' else Cow.objects.filter(birk=query).first()

    if request.method == 'POST' and cow:
        # Хуучин утгуудыг хадгалж авах
        old_birk = cow.birk
        old_chip = cow.chip

        # Шинэ утгуудыг авах
        new_birk = request.POST.get('birk').strip()
        new_chip = request.POST.get('chip').strip()

        changes = []
        if old_birk != new_birk:
            changes.append(f"Бирк ({old_birk} -> {new_birk})")
        if old_chip != new_chip:
            changes.append(f"Чип ({old_chip} -> {new_chip})")

        if changes:
            IDHistory.objects.create(
                cow        = cow,
                old_birk   = old_birk or '',
                old_chip   = old_chip or '',
                reason     = ', '.join(changes),
                changed_by = request.user,
            )
            cow.birk = new_birk
            cow.chip = new_chip
            cow.save()
            messages.success(request, f"Амжилттай өөрчлөгдлөө: {', '.join(changes)}")
            # ЧУХАЛ: Хайлтын утгыг ШИНЭ утгаар сольж redirect хийнэ
            # Ингэснээр хуудас дахин ачаалагдахад шинэ дугаараараа хайлт хийж мал олдсон байх болно
            final_query = new_chip if search_type == 'chip' else new_birk
            return redirect(f"{request.path}?q={final_query}&search_type={search_type}")
        else:
            messages.info(request, "Өөрчлөлт хийгдсэнгүй.")
            return redirect(f"{request.path}?q={query}&search_type={search_type}")
    return render(request, 'changechip.html', {'cow': cow, 'query': query})

@role_required('AD', 'MZ')
def bulk_edit_cows(request):
    # Эхлээд бүх малаа авна. Хэрэв Cow.objects.all() хоосон бол хүснэгт хоосон байна.
    # data = request.GET.copy()

    # 1. Суурь queryset: Зөвхөн хэвийн үхрүүд
    base_queryset = Cow.objects.filter(
        state__in=['хэвийн', 'хэвийн биш']
    ).select_related('herd', 'breed', 'color')

    # 2. Шүүлтүүрийн датаг бэлдэх
    # 'all' байвал шүүлтүүргүй, үгүй бол URL-аас ирсэн параметрээр шүүнэ
    show_all = 'all' in request.GET
    filter_params = request.GET if not show_all else {}

    # 3. Анх ороход удаан уншуулахгүй байх логик
    # Хэрэв ямар нэг шүүлтүүр сонгоогүй бол 0 настайг харуулна
    # has_filter = any(request.GET.get(key) for key in ['age', 'herd', 'gender', 'no_birk', 'is_pregnant', 'can_slaughter'])
    # request.GET дотор эдгээр түлхүүрүүд байгаа бол (хоосон байсан ч хамаагүй)
    # хэрэглэгч 'Хайх' товчийг дарсан гэсэн үг.
    search_keys = ['age', 'herd', 'gender', 'breed', 'no_birk', 'is_pregnant', 'can_slaughter']
    has_filter = any(key in request.GET for key in search_keys)

    # query_params-ийг хуулж аваад өөрчилнө (Immutable QueryDict учраас)
    final_params = filter_params.copy()
    if not show_all and not has_filter:
        final_params['age'] = '0' # Анх ороход 0 настай үхэрүүд харуулна, удаан уншаад байгаа учраас

    # 4. Шүүлтүүрээ ажиллуулах
    cow_filter = CowFilter(final_params, queryset=base_queryset)

    # 5. Нийт шүүгдсэн датаны тоог авах
    total_count = cow_filter.qs.count()

    # 1. Сүүлийн хээлтүүлгийн огноог Subquery-аар авах (Зөвхөн харах зорилгоор)
    latest_insem_sq = Insemination.objects.filter(
        cow=OuterRef('cattle_id') # WeightLog-оос Cow руу холбогдоно
    ).order_by('-date').values('date')[:1]

    # 2. WeightLog-оор шүүнэ. Гэхдээ Cow-ийн мэдээллээр шүүх тул select_related ашиглана.
    queryset = WeightLog.objects.select_related('cattle').annotate(
        last_insem_date=Subquery(latest_insem_sq)
    )

    # 3. Formset үүсгэх (Одоо WeightLog учраас weight, note хоёулаа олдоно)
    # WeightFormSet = modelformset_factory(WeightLog, fields=('weight', 'note'), extra=0)
    CowFormSet = modelformset_factory(Cow, fields=('herd', 'breed', 'gender', 'color'), extra=0)

    if request.method == 'POST':
        formset = CowFormSet(request.POST, queryset=cow_filter.qs)
        if formset.is_valid():
            # Хадгалахаас өмнө өөрчлөлтийг шалгахын тулд commit=False ашиглана
            instances = formset.save(commit=False)

            for instance in instances:
                # Баазад байгаа хуучин өгөгдлийг авах
                old_instance = Cow.objects.get(pk=instance.pk)

                # Хэрэв сүрэг нь өөрчлөгдсөн байвал түүх хадгална
                if old_instance.herd != instance.herd:
                    HerdMovement.objects.create(
                        cow=instance,
                        from_herd=old_instance.herd,
                        to_herd=instance.herd
                    )

                instance.save() # Үндсэн мэдээллийг хадгалах

            # Хэрэв устгах тохиолдол байвал (deletions)
            formset.save_m2m()

            return redirect(request.get_full_path())
    else:
        formset = CowFormSet(queryset=cow_filter.qs)

    return render(request, 'bulk_edit_cows.html', {
        'filter': cow_filter,
        'formset': formset,
        'total_count': total_count,
    })

    # # 4. Formset-ийг зөвхөн шүүгдсэн (cow_filter.qs) малуудаар үүсгэнэ
    # CowFormSet = modelformset_factory(Cow, fields=('gender', 'herd',), extra=0)
    # # (Жич: 'gender' биш модель дээр чинь байгаа өөр засах талбар байж болно)

    # formset = CowFormSet(queryset=cow_filter.qs)

    # return render(request, 'bulk_edit_cows.html', {
    #     'filter': cow_filter,
    #     'formset': formset,
    #     'total_count': total_count,
    # })

def farm_report(request):
    all_cattle = Cow.objects.all()

    # 1. Жин хасагдаж буй малууд (Эрүүл мэндийн асуудал байж болзошгүй)
    problematic_cattle = []
    # 2. Махлах дөхсөн малууд (350кг-аас дээш)
    ready_for_market = []

    for cow in all_cattle:
        analysis = cow.get_analysis()
        if "АНХААР" in analysis:
            problematic_cattle.append({'cow': cow, 'message': analysis})
        elif "МАХЛАХ" in analysis:
            ready_for_market.append(cow)

    return render(request, 'report.html', {
        'problematic_cattle': problematic_cattle,
        'ready_for_market': ready_for_market
    })

def save_new_calf(request, chip):
    # 1. Тухайн үнээний хамгийн сүүлийн хээлтүүлгийг олох
    last_insemination = Insemination.objects.filter(cow_id=chip).latest('date')
    the_bull = Cow.objects.get(id=chip)

    # 2. Энэ бухын харьяалагддаг хамгийн сүүлийн сүргийг олох
    bull_sire_group = the_bull.sire_groups.last()

    if last_insemination.insemination_type == 'ai':
        # ЗОХИОМОЛ: Сүрэг хайхгүй, шууд үрийн мэдээллийг ашиглана
        new_calf = Cow.objects.create(
            chip="TUGAL-2024-AI",
            breeding_method="AI",
            father_info=last_insemination.semen_code # Үрийн кодыг энд хадгална
        )
    else:
        new_calf = Cow.objects.create(
            chip="TUGAL-2024-NAT",
            breeding_method="Natural",
            sire_group=last_insemination.sire_group
        )

def livestock_report(request):
    # Нийт малын тоо (Амьд байгаа)
    total_alive = Cow.objects.filter(is_active=True).count()

    # Сар бүрийн хорогдлын статистик
    exit_stats = LivestockExit.objects.values('exit_type').annotate(total=Count('id'))

    # Сүүлийн 1 сард хорогдсон мал
    recent_exits = LivestockExit.objects.select_related('cow').order_by('-date')[:10]

    context = {
        'total_alive': total_alive,
        'exit_stats': exit_stats,
        'recent_exits': recent_exits,
    }
    return render(request, 'report.html', context)

def export_movements_excel(request):
    cow_ids = request.GET.getlist('cow_ids')
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')

    movements = HerdMovement.objects.filter(cow_id__in=cow_ids)

    # ЭНД ЗАСАХ: created_at -> date_changed
    if start_date:
        movements = movements.filter(date_changed__date__gte=start_date)
    if end_date:
        movements = movements.filter(date_changed__date__lte=end_date)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Шилжилт хөдөлгөөн"

    columns = ['Бирк', 'Чип', 'Хуучин сүрэг', 'Шинэ сүрэг', 'Огноо']
    ws.append(columns)

    for m in movements:
        # ЭНД БАС ЗАСАХ: created_at -> date_changed
        move_date = m.date_changed.strftime("%Y-%m-%d %H:%M") if m.date_changed else ""
        ws.append([
            m.cow.birk,
            m.cow.chip,
            str(m.from_herd),
            str(m.to_herd),
            move_date
        ])

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename=movements_{datetime.now().strftime("%Y%m%d")}.xlsx'
    wb.save(response)
    return response

@role_required('AD', 'MZ')
def mortality_dashboard(request):
    # Шүүлтүүр авах
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')

    today = date.today()
    # Үндсэн шүүлтүүр (Зөвхөн үхсэн тугалнууд)
    dead_calves = Cow.objects.filter(birth_date__gte=today - relativedelta(months=8), state='үхсэн')

    if start_date and end_date:
        dead_calves = dead_calves.filter(exit_record__date__range=[start_date, end_date])

    # 1. Шалтгаан (Label: Шалтгаан, Data: Тоо)
    reason_stats = list(dead_calves.values('exit_record__reason').annotate(count=Count('id')))
    reason_labels = [i['exit_record__reason'] if i['exit_record__reason'] else "Тодорхойгүй" for i in reason_stats]
    reason_data = [i['count'] for i in reason_stats]

    # 2. Малчнаар (Label: Сүргийн нэр, Data: Тоо)
    herd_stats = list(dead_calves.values('herd__name').annotate(count=Count('id')))
    herd_labels = [i['herd__name'] for i in herd_stats]
    herd_data = [i['count'] for i in herd_stats]

    # 3. Үүлдэрээр
    breed_stats = list(dead_calves.values('breed').annotate(count=Count('id')))
    breed_labels = [i['breed'] for i in breed_stats]
    breed_data = [i['count'] for i in breed_stats]

    context = {
        'reason_labels': reason_labels, 'reason_data': reason_data,
        'herd_labels': herd_labels, 'herd_data': herd_data,
        'breed_labels': breed_labels, 'breed_data': breed_data,
    }
    return render(request, 'analytics/calf_mortality.html', context)

@role_required('AD', 'ME')
@transaction.atomic
def add_vet_visit(request):
    # 1. Шүүлтүүрийн хэсэг: Одоо 'хэвийн' болон 'хэвийн биш' бүх малыг харуулна
    base_queryset = Cow.objects.filter(state__in=['хэвийн', 'хэвийн биш']).select_related('herd', 'breed')
    cow_filter = CowFilter(request.GET, queryset=base_queryset)

    paginator    = Paginator(cow_filter.qs, 50)
    page_obj     = paginator.get_page(request.GET.get('page'))

    diagnosis_list = list(Diagnosis.objects.values('id', 'name'))
    vaccine_list   = list(Vaccine.objects.values('id', 'name'))
    vet_form  = VetMedicalForm()
    vacc_form = VaccinationForm()
    parasite_form = ParasiteForm()

    # ── POST ──────────────────────────────────────────────────────
    if request.method == "POST":
        form_type    = request.POST.get('form_type', 'illness')
        selected_ids = request.POST.getlist('selected_ids')

        if not selected_ids:
            messages.error(request, "Нэг ч мал сонгоогүй байна!")
        elif form_type == 'vaccine':
            # ── Вакцин → VaccinationRecord ────────────────────────
            vacc_form = VaccinationForm(request.POST)
            if vacc_form.is_valid():
                with transaction.atomic():
                    for cow_id in selected_ids:
                        cow = Cow.objects.get(id=cow_id)
                        VaccinationRecord.objects.create(
                            cattle          = cow,
                            vaccine         = vacc_form.cleaned_data['vaccine'],
                            vaccinated_date = vacc_form.cleaned_data['vaccinated_date'],
                            dose            = vacc_form.cleaned_data.get('dose', ''),
                            vet_notes       = vacc_form.cleaned_data.get('vet_notes', ''),
                            recorded_by     = request.user,
                        )
                messages.success(request, f"{len(selected_ids)} малд вакцин амжилттай бүртгэгдлээ.")
                return redirect('add_vet_visit')
            else:
                messages.error(request, "Вакцины мэдээлэл алдаатай байна.")
        elif form_type == 'parasite':
            parasite_form = ParasiteForm(request.POST)
            if parasite_form.is_valid():
                with transaction.atomic():
                    for cow_id in selected_ids:
                        cow = Cow.objects.get(id=cow_id)
                        ParasiteRecord.objects.create(
                            cattle = cow,
                            drug_name = parasite_form.cleaned_data['drug_name'],
                            dose = parasite_form.cleaned_data.get('dose', ''),
                            treated_date = parasite_form.cleaned_data['treated_date'],
                            next_due_date = parasite_form.cleaned_data['next_due_date'],
                            vet_notes       = parasite_form.cleaned_data.get('vet_notes', ''),
                            recorded_by     = request.user,
                        )
                messages.success(request, f"{len(selected_ids)} малд туулга амжилттай бүртгэгдлээ.")
                return redirect('add_vet_visit')
            else:
                messages.error(request, f"Туулганы мэдээлэл алдаатай байна: {parasite_form.errors}")
        else:
            # ── Өвчлөл / Эмчилгээ / Хорогдол → HealthRecord + LivestockExit ──
            vet_form = VetMedicalForm(request.POST)
            if vet_form.is_valid():
                action       = vet_form.cleaned_data['action_type']
                diagnosis_id = vet_form.cleaned_data.get('diagnosis')
                disc_date    = vet_form.cleaned_data.get('discovered_date') or date.today()

                if not diagnosis_id:
                    messages.error(request, "Онош сонгоогүй байна!")
                else:
                    try:
                        diagnosis_obj = Diagnosis.objects.get(id=diagnosis_id)
                        with transaction.atomic():
                            for cow_id in selected_ids:
                                cow = Cow.objects.get(id=cow_id)

                                if action == 'DEATH':
                                    # Хорогдол: HealthRecord үүсгэхгүй, зөвхөн LivestockExit
                                    cow.state = 'үхсэн'
                                    cow.save()
                                    # Нээлттэй өвчний бүртгэлийг хаах
                                    HealthRecord.objects.filter(
                                        cattle=cow,
                                        status__in=['sick', 'treating', 'quarantine']
                                    ).update(status='recovered', recovered_date=disc_date)
                                    # Хорогдлын акт үүсгэх
                                    LivestockExit.objects.update_or_create(
                                        cow=cow,
                                        defaults={
                                            'exit_type':       'DEATH',
                                            'date':            disc_date,
                                            'reason':          diagnosis_obj.name,
                                            'approved_by_vet': request.user,
                                            'document_no':     f"ACT-{disc_date.strftime('%Y%m%d')}-{cow.id}",
                                        }
                                    )
                                else:
                                    # Өвчлөл / эмчилгээ: HealthRecord үүсгэнэ
                                    status_map = {'SICK': 'sick', 'TREATING': 'treating'}
                                    HealthRecord.objects.create(
                                        cattle          = cow,
                                        diagnosis       = diagnosis_obj,
                                        symptoms        = vet_form.cleaned_data.get('symptoms', ''),
                                        treatment       = vet_form.cleaned_data.get('treatment', ''),
                                        vet_notes       = vet_form.cleaned_data.get('vet_notes', ''),
                                        discovered_date = disc_date,
                                        follow_up_date  = vet_form.cleaned_data.get('follow_up_date'),
                                        status          = status_map.get(action, 'sick'),
                                    )
                                    # Малын төлөв → signal автоматаар шинэчилнэ

                        messages.success(request, f"{len(selected_ids)} малын бүртгэл хадгалагдлаа.")
                        return redirect('add_vet_visit')
                    except Exception as e:
                        messages.error(request, f"Алдаа гарлаа: {str(e)}")
            else:
                messages.error(request, "Формын мэдээлэл алдаатай байна.")

    # 1. Хугацааны утгуудыг GET хүсэлтээс авах
    start_date_str = request.GET.get('start_date')
    end_date_str = request.GET.get('end_date')
    today = timezone.now().date()

    # 2. Default утга: Сүүлийн 30 хоног
    if start_date_str:
        start_date = parse_date(start_date_str)
    else:
        start_date = today - timedelta(days=30)

    if end_date_str:
        end_date = parse_date(end_date_str)
    else:
        end_date = today

    # 3. Баазаас шүүх (Хугацааны хүрээнд)
    records = HealthRecord.objects.filter(
        discovered_date__range=[start_date, end_date] # Range ашиглах нь илүү найдвартай
    ).prefetch_related('health_images', 'cattle').order_by('cattle__chip', '-discovered_date')

    # 3. Хорогдлын түүх (Акт гаргах товчтой)
    exit_records = LivestockExit.objects.filter(
        date__range=[start_date, end_date]
    ).select_related('cow')

    # ── Тайлангийн өгөгдөл ──────────────────────────────────────
    # 1. Вакцинтай малын жагсаалт — VaccinationRecord-оос авна
    vaccinated_records = VaccinationRecord.objects.filter(
        vaccinated_date__range=[start_date, end_date]
    ).select_related('cattle', 'cattle__herd', 'vaccine').order_by('-vaccinated_date')

    # Вакцинаар нэгтгэсэн тоо
    vaccine_summary = (
        VaccinationRecord.objects
        .filter(vaccinated_date__range=[start_date, end_date])
        .values('vaccine__name')
        .annotate(total=Count('id'))
        .order_by('-total')
    )

    # 2. Өвчлөл / эмчилгээ — HealthRecord-оос, зөвхөн амьд малын бүртгэл
    # 'died' статус байхгүй болсон тул шүүх шаардлагагүй ч
    # үхсэн малын хуучин бүртгэлийг хасахын тулд cattle__state-р шүүнэ
    illness_records = HealthRecord.objects.filter(
        discovered_date__range=[start_date, end_date]
    ).exclude(
        cattle__state='үхсэн'
    ).select_related('cattle', 'cattle__herd', 'diagnosis').order_by('-discovered_date')

    # Оношоор нэгтгэсэн тоо (зөвхөн амьд малын бүртгэл)
    diagnosis_summary = (
        HealthRecord.objects
        .filter(discovered_date__range=[start_date, end_date])
        .exclude(cattle__state='үхсэн')
        .values('diagnosis__name')
        .annotate(total=Count('id'))
        .order_by('-total')
    )

    # Бүртгэлийн төлөвийн тоо (sick/treating/recovered/quarantine — died байхгүй)
    status_summary = (
        HealthRecord.objects
        .filter(discovered_date__range=[start_date, end_date])
        .values('status')
        .annotate(total=Count('id'))
    )
    status_dict = {s['status']: s['total'] for s in status_summary}

    # 3. Хорогдлын жагсаалт
    exit_records = LivestockExit.objects.filter(
        date__range=[start_date, end_date]
    ).select_related('cow', 'approved_by_vet').order_by('-date')

    # Хорогдлын төрлөөр нэгтгэсэн тоо
    exit_type_summary = (
        LivestockExit.objects
        .filter(date__range=[start_date, end_date])
        .values('exit_type')
        .annotate(total=Count('id'))
    )

    # ── Мэдэгдэл: 7 хоногийн дотор дөхөж буй үзлэг ──────────────
    notify_window = today + timedelta(days=7)
    parasite_reminders = (
        ParasiteRecord.objects
        .filter(next_due_date__range=[today, notify_window])
        .exclude(cattle__state='үхсэн')
        .select_related('cattle', 'cattle__herd', 'drug_name')
        .order_by('next_due_date')
    )
    followup_reminders = (
        HealthRecord.objects
        .filter(follow_up_date__range=[today, notify_window])
        .exclude(cattle__state='үхсэн')
        .exclude(status='recovered')
        .select_related('cattle', 'cattle__herd', 'diagnosis')
        .order_by('follow_up_date')
    )
    overdue_followups = (
        HealthRecord.objects
        .filter(follow_up_date__lt=today)
        .exclude(cattle__state='үхсэн')
        .exclude(status='recovered')
        .select_related('cattle', 'cattle__herd', 'diagnosis')
        .order_by('follow_up_date')
    )

    context = {
        'form':      vet_form,
        'vacc_form': vacc_form,
        'parasite_form':  parasite_form,
        'cows': page_obj,
        'filter': cow_filter,
        'today_records': records,
        'start_date': start_date.strftime('%Y-%m-%d'),
        'end_date':   end_date.strftime('%Y-%m-%d'),
        'diagnosis_json': json.dumps(diagnosis_list),
        'vaccine_json':   json.dumps(vaccine_list),
        'diagnoses':      diagnosis_list,
        # Тайлан
        'vaccinated_records': vaccinated_records,
        'vaccine_summary':    vaccine_summary,
        'illness_records':    illness_records,
        'diagnosis_summary':  diagnosis_summary,
        'status_dict':        status_dict,
        'exit_records':       exit_records,
        'exit_type_summary':  exit_type_summary,
        # Мэдэгдэл
        'parasite_reminders': parasite_reminders,
        'followup_reminders': followup_reminders,
        'overdue_followups':  overdue_followups,
    }
    return render(request, 'vet_visit.html', context)

@login_required
def update_record_status(request):
    if request.method == 'POST':
        record_id  = request.POST.get('record_id')
        new_status = request.POST.get('status')  # 'sick' | 'treating' | 'recovered' | 'quarantine'

        # HealthRecord-д 'died' статус байхгүй болсон — LivestockExit-ээр хариуцна
        allowed = {'sick', 'treating', 'recovered', 'quarantine'}
        if new_status not in allowed:
            return JsonResponse({'success': False, 'error': f"Буруу төлөв: {new_status}"})

        try:
            with transaction.atomic():
                record = HealthRecord.objects.get(id=record_id)
                cow    = record.cattle

                record.status = new_status
                if new_status == 'recovered':
                    record.recovered_date = date.today()
                record.save()  # Signal автоматаар Cow.state шинэчилнэ

                return JsonResponse({'success': True})
        except HealthRecord.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Бүртгэл олдсонгүй'})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    return JsonResponse({'success': False, 'error': 'Invalid request'})

def print_mortality_act(request, exit_id):
    """Хорогдлын актыг HTML-д харуулах (хэвлэх preview)"""
    exit_record = get_object_or_404(LivestockExit.objects.select_related(
        'cow', 'cow__herd', 'cow__breed', 'approved_by_vet', 'witness_malchin'
    ).prefetch_related('exit_images'), id=exit_id)
    last_health = HealthRecord.objects.filter(
        cattle=exit_record.cow
    ).select_related('diagnosis').order_by('-discovered_date').first()

    return render(request, 'docs/mortality_act.html', {
        'exit':        exit_record,
        'last_health': last_health,
        'today':       date.today(),
    })

def exit_act_pdf(request, exit_id):
    """
    Хорогдлын актыг PDF болгон татах.
    xhtml2pdf суулгасан бол server-side PDF үүсгэнэ.
    Суулгаагүй бол хэвлэх хуудсыг нээж auto-print ажиллуулна.
    """
    exit_record = get_object_or_404(LivestockExit.objects.select_related(
        'cow', 'cow__herd', 'cow__breed', 'approved_by_vet', 'witness_malchin'
    ).prefetch_related('exit_images'), id=exit_id)
    last_health = HealthRecord.objects.filter(
        cattle=exit_record.cow
    ).select_related('diagnosis').order_by('-discovered_date').first()

    # xhtml2pdf ашиглан PDF үүсгэнэ
    try:
        from xhtml2pdf import pisa
        from io import BytesIO
        from django.template.loader import render_to_string

        html_string = render_to_string('docs/mortality_act.html', {
            'exit':        exit_record,
            'last_health': last_health,
            'today':       date.today(),
            'pdf_mode':    True,
        }, request=request)

        buffer = BytesIO()
        pisa_status = pisa.CreatePDF(html_string, dest=buffer, encoding='utf-8')

        if not pisa_status.err:
            buffer.seek(0)
            filename = f"act_{exit_record.document_no}_{exit_record.date}.pdf"
            response = HttpResponse(buffer, content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="{filename}"'
            return response
    except ImportError:
        pass  # xhtml2pdf байхгүй — доорх auto-print хуудсыг харуулна

    # xhtml2pdf байхгүй эсвэл алдаа гарсан:
    # auto_print=True дамжуулж хуудас нээгдэхэд шууд print dialog нээнэ
    return render(request, 'docs/mortality_act.html', {
        'exit':        exit_record,
        'last_health': last_health,
        'today':       date.today(),
        'auto_print':  True,   # JS-д print dialog автоматаар нээх дохио
    })

@login_required
def universal_image_handler(request, action):
    """
    action: 'upload', 'delete', 'update_caption'
    """
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Буруу хүсэлт'})
    
    ctype = request.POST.get('ctype')
    record_id = request.POST.get('record_id')
    image_file = request.FILES.get('image')
    caption = request.POST.get('caption', 'Тайлбаргүй')

    # 1. Төрлөөс хамаарч ажиллах Модель болон Эх рекордын тохиргоо
    mapping = {
        'health': (HealthRecord, HealthRecordImage),
        'exit':   (LivestockExit, LivestockExitImage),
        # 'vaccine': (VaccinationRecord, VaccinationImage), # Ирээдүйд нэмэхэд хялбар
    }

    if ctype not in mapping:
        return JsonResponse({'success': False, 'error': 'Буруу төрөл'})
    
    ParentModel, ImageModel = mapping[ctype]

    try:
        # 2. Upload үйлдэл
        if action == 'upload':
            if not image_file:
                return JsonResponse({'success': False, 'error': 'Зураг сонгоогүй байна'})

            # .jfif өргөтгөлийг .jpg болгон солих (браузер .jfif-г зураг гэж таньдаггүй)
            name = image_file.name
            if name.lower().endswith('.jfif'):
                image_file.name = name[:-5] + '.jpg'

            parent_record = get_object_or_404(ParentModel, id=record_id)

            # Динамикаар зураг үүсгэх (HealthRecordImage(record=...) эсвэл LivestockExitImage(record=...))
            new_img = ImageModel.objects.create(
                record=parent_record,
                image=image_file,
                caption=caption
            )
            
            return JsonResponse({
                'success': True,
                'image_url': new_img.image.url,
                'image_id': new_img.id,
                'record_id': record_id,
                'caption': new_img.caption or '',
            })
        
        # 3. Бусад үйлдлүүдийг (delete, update_caption) энд нэгтгэж болно...
        elif action == 'delete':
            img_id = request.POST.get('img_id')
            img = get_object_or_404(ImageModel, id=img_id)
            if img.image and os.path.isfile(img.image.path):
                os.remove(img.image.path)
            img.delete()
            return JsonResponse({'success': True})

        elif action == 'update_caption':
            img_id = request.POST.get('img_id')
            img = get_object_or_404(ImageModel, id=img_id)
            img.caption = request.POST.get('caption', '')
            img.save()
            return JsonResponse({'success': True})

    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

    return JsonResponse({'success': False})


@login_required
def cow_search_ajax(request):
    """AJAX: Бирк/чипээр бүх малыг хайх"""
    q = request.GET.get('q', '').strip()
    if len(q) < 1:
        return JsonResponse({'cows': []})
    cows = (
        Cow.objects
        .filter(state__in=['хэвийн', 'хэвийн биш'])
        .filter(Q(birk__icontains=q) | Q(chip__icontains=q))
        .select_related('herd', 'breed')
        [:50]
    )
    data = [
        {
            'id':     c.id,
            'birk':   c.birk or '',
            'chip':   c.chip or '',
            'herd':   c.herd.name if c.herd else '—',
            'state':  c.state,
            'gender': c.gender,
            'age':    c.age_display,
            'breed':  str(c.breed) if c.breed else '—',
        }
        for c in cows
    ]
    return JsonResponse({'cows': data})

@login_required
def bulk_illness_act(request):
    """Ижил оноштой өвчлөл/хорогдлын бөөний акт"""
    today = date.today()
    start_date = parse_date(request.GET.get('start_date', '')) or today.replace(day=1)
    end_date   = parse_date(request.GET.get('end_date', ''))   or today
    act_type   = request.GET.get('act_type', 'illness')  # illness | exit | both
    diag_ids   = request.GET.getlist('diagnosis_ids')

    illness_groups = []
    exit_records   = []

    if act_type in ('illness', 'both'):
        qs = (HealthRecord.objects
              .filter(discovered_date__range=[start_date, end_date])
              .exclude(cattle__state='үхсэн')
              .select_related('cattle', 'cattle__herd', 'cattle__breed', 'cattle__color', 'diagnosis')
              .prefetch_related('health_images')
              .order_by('diagnosis__name', 'discovered_date'))
        if diag_ids:
            qs = qs.filter(diagnosis_id__in=diag_ids)

        groups = {}
        for rec in qs:
            key = rec.diagnosis.name if rec.diagnosis else 'Тодорхойгүй'
            groups.setdefault(key, []).append(rec)
        illness_groups = [{'diagnosis': k, 'records': v} for k, v in groups.items()]

    if act_type in ('exit', 'both'):
        qs = (LivestockExit.objects
              .filter(date__range=[start_date, end_date])
              .select_related('cow', 'cow__herd', 'cow__breed', 'cow__color',
                              'approved_by_vet', 'witness_malchin')
              .prefetch_related('exit_images')
              .order_by('date'))
        exit_records = list(qs)

    return render(request, 'docs/bulk_illness_act.html', {
        'illness_groups': illness_groups,
        'exit_records':   exit_records,
        'act_type':       act_type,
        'start_date':     start_date,
        'end_date':       end_date,
        'today':          today,
    })