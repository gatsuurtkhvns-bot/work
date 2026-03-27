import openpyxl
import os
import json
from django.db import transaction
from django.db.models import Count, OuterRef, Subquery, Max
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from .models import Cow, Breed, LivestockExit, Insemination, WeightLog, HerdMovement, HealthRecord, HealthRecordImage, Diagnosis, Vaccine
from django.shortcuts import redirect, render, get_object_or_404
from django.http import HttpResponse, JsonResponse
from .filters import CowFilter
from django.forms import modelformset_factory
from datetime import datetime, date, timedelta
from django.utils import timezone
from django.utils.dateparse import parse_date
from dateutil.relativedelta import relativedelta
from .forms import VetMedicalForm
from django.core.paginator import Paginator
from collections import defaultdict

# Зөвхөн Админ, Тоо бүртгэгч, Мал зүйч нарт эрх өгөх функц
def can_import_excel(user):
    return user.role in ['AD', 'TB', 'MZ']

# @user_passes_test(can_import_excel)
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

#iish newtrehiin tuld login huudsar damjina gsn utgatai
def dashboard(request):
    # 1. Нэвтэрсэн малчны хариуцаж буй сүргүүдийг авах
    # 'herds' нь Herd модел дээрх Users-тэй холбогдсон related_name
    my_herds = request.user.herds.all()
    
    # 2. Тухайн сүргүүдэд харьяалагдах бүх үхэрнүүдийг авах
    my_cattle = Cow.objects.filter(herd__in=my_herds).select_related('breed', 'color')
    
    # 3. Өвчтэй байгаа малын тоог гаргах
    sick_count = sum(1 for cow in my_cattle if cow.is_currently_sick)
    
    context = {
        'herds': my_herds,
        'cattle': my_cattle,
        'sick_count': sick_count,
        'total_count': my_cattle.count(),
    }
    return render(request, 'dashboard.html', context)

def dashboard_view(request):
    return render(request, 'dashboard.html')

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
            cow.birk = new_birk
            cow.chip = new_chip
            cow.save()
            # Өөрчлөлтийг нэгтгэж харуулах
            messages.success(request, f"Амжилттай өөрчлөгдлөө: {', '.join(changes)}")
            # ЧУХАЛ: Хайлтын утгыг ШИНЭ утгаар сольж redirect хийнэ
            # Ингэснээр хуудас дахин ачаалагдахад шинэ дугаараараа хайлт хийж мал олдсон байх болно
            final_query = new_chip if search_type == 'chip' else new_birk
            return redirect(f"{request.path}?q={final_query}&search_type={search_type}")
        else:
            messages.info(request, "Өөрчлөлт хийгдсэнгүй.")
            return redirect(f"{request.path}?q={query}&search_type={search_type}")            
    return render(request, 'changechip.html', {'cow': cow, 'query': query})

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

def mortality_dashboard(request):
    # Шүүлтүүр авах
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    
    today = date.today()
    # Үндсэн шүүлтүүр (Зөвхөн үхсэн тугалнууд)
    dead_calves = Cow.objects.filter(birth_date__gte=today - relativedelta(months=8), state='үхсэн')

    if start_date and end_date:
        dead_calves = dead_calves.filter(exit_record__exit_date__range=[start_date, end_date])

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

@login_required
@transaction.atomic
def add_vet_visit(request):
    # if request.method == "POST":
    #     form_type = request.POST.get('form_type')
    #     if form_type == 'new_visit':
    #         data = request.POST.copy()
    #         # Хайлтаар олдсон малын ID-г POST дата руу нэмнэ
    #         if cow:
    #             herder = cow.herd_id
    #             data['cattle'] = cow.id
            
    #         form = VetMedicalForm(request.POST)
    #         files = request.FILES.getlist('images')
            
    #         if form.is_valid():
    #             with transaction.atomic():
    #                 record = form.save() # Энд хадгалахад дээрх сигнал ажиллаж Cow-г өөрчилнө
    #                 action_type = form.cleaned_data.get('action_type')
                    
    #                 if action_type == 'DEATH': 
    #                     cow = record.cattle
    #                     cow.state = 'үхсэн'
    #                     cow.save()

    #                     # LivestockExit хүснэгтэд шинэ акт үүсгэх
    #                     LivestockExit.objects.create(
    #                         cow=cow,
    #                         exit_type='DEATH', # Модел дээрх EXIT_TYPES-ийн утга
    #                         date=date.today(),
    #                         reason=record.diagnosis, # Оношийг шалтгаан болгож авах
    #                         approved_by_vet=request.user, # Одоогийн нэвтэрсэн эмч
    #                         witness_malchin=herder,
    #                         document_no=f"ACT-{record.id}-{cow.chip if cow.chip else cow.birk}", # Дахин давтагдахгүй дугаар
    #                     )

    #                     # Нэмэлтээр: Үхсэн малын бусад нээлттэй өвчний түүхийг хааж болно
    #                     HealthRecord.objects.filter(
    #                         cattle=cow, 
    #                         status__in=['sick', 'treating', 'quarantine']
    #                     ).update(status='recovered', recovered_date=date.today())

    #                 images = request.FILES.getlist('images')
    #                 for i, img in enumerate(files):
    #                     # HTML-ээс 'caption_0', 'caption_1' гэх мэтээр ирнэ
    #                     caption_text = request.POST.get(f'caption_{i}', '')
                        
    #                     HealthRecordImage.objects.create(
    #                         record=record, 
    #                         image=img, 
    #                         caption=caption_text
    #                     )

    #             messages.success(request, "Малын эмчийн тэмдэглэл хадгалагдлаа.")
    #             return redirect('add_vet_visit')
    #         else:
    #             # Хэрэв мал олдсон бол формын 'cattle' талбарт default-оор онооно
    #             initial_values = {'cattle': cow} if cow else {}
    #             form = VetMedicalForm(initial=initial_values)
    #         pass

    #     elif form_type == 'mark_recovered': # Эдгэрэлт тэмдэглэх логик
    #         record_id = request.POST.get('record_id')
    #         # Тухайн нэг өвчнийг эдгэрсэн гэж тэмдэглэх логик
    #         if record_id:
    #             with transaction.atomic():
    #                 try:
    #                     record = HealthRecord.objects.get(id=record_id)
    #                     cow = record.cattle
                        
    #                     # 1. Тухайн рекордыг хаах
    #                     record.status = 'recovered'
    #                     record.recovered_date = date.today()
    #                     record.save()
                        
    #                     # 2. ШАЛГАЛТ: Өөр хаагдаагүй өвчин үлдсэн үү?
    #                     has_active = HealthRecord.objects.filter(
    #                         cattle=cow,
    #                         status__in=['sick', 'treating', 'quarantine']
    #                     ).exists()
                        
    #                     if not has_active:
    #                         # Бүх өвчин эдгэрсэн бол малыг 'хэвийн' болгоно
    #                         cow.state = 'хэвийн'
    #                         cow.save()
    #                         messages.success(request, f"{cow.chip} - Бүх өвчин эдгэрч, мал 'Хэвийн' төлөвт шилжлээ.")
    #                     else:
    #                         messages.info(request, f"{cow.chip} - Нэг өвчин хаагдлаа. Өөр идэвхтэй өвчин үлдсэн тул хяналтад хэвээр байна.")
                            
    #                 except HealthRecord.DoesNotExist:
    #                     messages.error(request, "Алдаа: Рекорд олдсонгүй.")
    #         pass

    # 1. Шүүлтүүрийн хэсэг: Одоо 'хэвийн' болон 'хэвийн биш' бүх малыг харуулна
    base_queryset = Cow.objects.filter(state__in=['хэвийн', 'хэвийн биш']).select_related('herd', 'breed')
    cow_filter = CowFilter(request.GET, queryset=base_queryset)

    # 50-иар хуудаслах
    paginator = Paginator(cow_filter.qs, 50)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    diagnosis_list = list(Diagnosis.objects.values('id', 'name'))
    vaccine_list = list(Vaccine.objects.values('id', 'name'))

    # ЧУХАЛ: json.dumps() ашиглах
    diagnosis_json = json.dumps(diagnosis_list)
    vaccine_json = json.dumps(vaccine_list)

    form = VetMedicalForm()
    if request.method == "POST":
        form = VetMedicalForm(request.POST)

        if form.is_valid():
            # 1. Түр зуур санах ойд объект үүсгэх (Бааз руу хадгалахгүй)
            record = form.save(commit=False)
            action = form.cleaned_data['action_type']
            selected_id = form.cleaned_data['diagnosis']
            # JavaScript-ээс Hidden input-ээр ирж буй ID-нуудыг авах
            selected_ids = request.POST.getlist('selected_ids')

            if not selected_ids:
                messages.error(request, "Нэг ч мал сонгоогүй байна!")
            else:
                try:
                    diagnosis_obj = None
                    vaccine_obj = None
                    
                    if action == 'VACCINE':
                        vaccine_obj = Vaccine.objects.get(id=selected_id)
                    else:
                        diagnosis_obj = Diagnosis.objects.get(id=selected_id)
                    with transaction.atomic():
                        # Формын цэвэрлэсэн өгөгдлийг авах
                        data = form.cleaned_data
                        
                        for cow_id in selected_ids:
                            cow = Cow.objects.get(id=cow_id)
                            # Шинэ HealthRecord үүсгэх
                            new_record = HealthRecord.objects.create(
                                cattle=cow,
                                diagnosis=diagnosis_obj,
                                vaccine=vaccine_obj,
                                symptoms=record.symptoms,
                                treatment=record.treatment,
                                vet_notes=record.vet_notes,
                                discovered_date=record.discovered_date or date.today(),
                                status='sick' if action != 'DEATH' else 'died'
                            )

                            # Малын төлөв шинэчлэх
                            if action == 'DEATH':
                                # Хорогдлын акт
                                LivestockExit.objects.update_or_create(
                                    cow=cow,
                                    defaults={
                                        'exit_type': 'DEATH',
                                        'date': record.discovered_date or date.today(),
                                        'reason': diagnosis_obj.name,
                                        'approved_by_vet': request.user,
                                        'document_no': f"ACT-{record.id}-{cow.id}"
                                    }
                                    # exit_type='DEATH',
                                    # date=record.discovered_date,
                                    # reason=data.get('diagnosis'),
                                    # approved_by_vet=request.user,
                                    # document_no=f"ACT-{record.id}-{cow.id}"
                                )
                            elif data.get('action_type') == 'SICK':
                                cow.state = 'хэвийн биш'
                                cow.save()
                    messages.success(request, f"Нийт {len(selected_ids)} малын бүртгэл хадгалагдлаа.")
                    return redirect('add_vet_visit')
                except Exception as e:
                    print(f"Хадгалахад алдаа гарлаа: {e}") # Эндээс яг ямар талбар алдаа зааж байгааг харна
                    messages.error(request, f"Алдаа гарлаа: {str(e)}")
        else:
            # Алдааг консол дээр харах (Debug хийхэд тустай)
            print(form.errors) 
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
    ).prefetch_related('health_images', 'cattle').order_by('cattle__birk', '-discovered_date')

    # Өгөгдлийг Мал -> Онош -> Актууд гэж зохион байгуулах
    # grouped_data = defaultdict(lambda: defaultdict(list))
    # for rec in records:
    #     grouped_data[rec.cattle][rec.diagnosis].append(rec)

    context = {
        'form': form,
        'cows': page_obj,
        'filter': cow_filter,
        'today_records': records,
        'start_date': start_date.strftime('%Y-%m-%d'), # Форманд буцааж харуулахын тулд
        'end_date': end_date.strftime('%Y-%m-%d'),
        # JSON болгож дамжуулж байна
        'diagnosis_json': json.dumps(diagnosis_list),
        'vaccine_json': json.dumps(vaccine_list),
        # 'grouped_records': dict(grouped_data),
    }
    return render(request, 'vet_visit.html', context)


@login_required
def upload_quick_image(request):
    if request.method == 'POST' and request.FILES.get('image'):
        record_id = request.POST.get('record_id')
        caption = request.POST.get('caption', 'Тайлбаргүй') # <--- Тайлбарыг авах
        image_file = request.FILES.get('image')
        
        try:
            record = HealthRecord.objects.get(id=record_id)
            new_img = HealthRecordImage.objects.create(
                record=record,
                image=image_file,
                caption=caption # <--- Хадгалах
            )
            # ... JsonResponse буцаах
            return JsonResponse({
                'success': True, 
                'image_url': new_img.image.url,
                'record_id': record_id,
                'image_id': new_img.id,
                'caption': new_img.caption,
            })
        except HealthRecord.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Рекорд олдсонгүй'})
            
    return JsonResponse({'success': False, 'error': 'Буруу хүсэлт'})

def update_image_caption(request, img_id):
    if request.method == 'POST':
        image = get_object_or_404(HealthRecordImage, id=img_id)
        new_caption = request.POST.get('caption', '')
        image.caption = new_caption
        image.save()
        return JsonResponse({'success': True, 'caption': new_caption})
    return JsonResponse({'success': False})

def delete_health_image(request, img_id):
    if request.method == 'POST':
        image = get_object_or_404(HealthRecordImage, id=img_id)
        # Файлыг хавтаснаас нь устгах
        if image.image and os.path.isfile(image.image.path):
            os.remove(image.image.path)
            
        image.delete() # Өгөгдлийн сангаас устгах
        return JsonResponse({'success': True})
    return JsonResponse({'success': False, 'error': 'Буруу хүсэлт'})

@login_required
def update_record_status(request):
    if request.method == 'POST':
        record_id = request.POST.get('record_id')
        new_status = request.POST.get('status') # 'sick', 'recovered', 'died'
        
        try:
            with transaction.atomic():
                record = HealthRecord.objects.get(id=record_id)
                cow = record.cattle
                
                # 1. Рекордын төлөв шинэчлэх
                record.status = new_status
                if new_status == 'recovered':
                    record.recovered_date = date.today()
                record.save()
                
                # 2. Малын үндсэн төлөвийг (state) шинэчлэх
                if new_status == 'died':
                    cow.state = 'үхсэн'
                    # Хорогдлын акт байхгүй бол нэмж үүсгэж болно (LivestockExit)
                elif new_status == 'recovered':
                    cow.state = 'хэвийн'
                elif new_status == 'sick':
                    cow.state = 'хэвийн биш'
                
                cow.save()
                return JsonResponse({'success': True})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    return JsonResponse({'success': False, 'error': 'Invalid request'})

def vet_visit_summary(request):
    # Биркээр нь бүлэглэж, хамгийн сүүлийн эмчилгээний огноог авах
    summary_records = HealthRecord.objects.values(
        'cattle__birk', 
        'cattle__id'
    ).annotate(
        visit_count=Count('id'),
        last_visit=Max('discovered_date')
    ).order_by('-last_visit')

    return render(request, 'vet_visit_summary.html', {'summary_records': summary_records})