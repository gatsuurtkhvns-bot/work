import openpyxl
import os
import json
from django.db import transaction
from django.db.models import Count, OuterRef, Subquery, Max, Avg, Sum, Q
from django.db.models.functions import TruncMonth
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from .models import Cow, Breed, LivestockExit, LivestockExitImage, Insemination, CalvingRecord, WeightLog, HerdMovement, HealthRecord, HealthRecordImage, Diagnosis, Vaccine, VaccinationRecord, ParasiteRecord, Parasite, IDHistory, AuditLog, SlaughterSalePlan, OtherAnimal, HerdPregnancyColor, Herd, SireGroup, PregnancyCheck
from django.shortcuts import redirect, render, get_object_or_404
from django.http import HttpResponse, JsonResponse
from .filters import CowFilter
from django.forms import modelformset_factory
from datetime import datetime, date, timedelta
from django.utils import timezone
from django.utils.dateparse import parse_date
from dateutil.relativedelta import relativedelta
from .forms import VetMedicalForm, VaccinationForm, ParasiteForm, ProfileEditForm
from django.core.paginator import Paginator
from collections import defaultdict

def write_log(user, action, cow=None, details=''):
    AuditLog.objects.create(
        user=user,
        action=action,
        cow=cow,
        cow_repr=str(cow.birk or cow.chip or cow.pk) if cow else '',
        details=details,
    )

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
    ).exclude(cattle__state='гарсан').values('cattle').distinct().count()

    context = {
        'herds':       my_herds,
        'cattle':      my_cattle,
        'sick_count':  sick_count,
        'total_count': total_count,
    }
    return render(request, 'dashboard.html', context)

@role_required('AD', 'MZ')
def cow_id_change_ajax(request, cow_id):
    """AJAX: чип/бирк өөрчлөх болон түүх татах"""
    cow = get_object_or_404(Cow, pk=cow_id)
    if request.method == 'POST':
        old_birk = cow.birk
        old_chip = cow.chip
        new_birk = request.POST.get('birk', '').strip()
        new_chip = request.POST.get('chip', '').strip()
        changes = []
        if old_birk != new_birk:
            changes.append(f"Бирк ({old_birk} → {new_birk})")
        if old_chip != new_chip:
            changes.append(f"Чип ({old_chip} → {new_chip})")
        if changes:
            IDHistory.objects.create(
                cow=cow, old_birk=old_birk or '', old_chip=old_chip or '',
                reason=', '.join(changes), changed_by=request.user,
            )
            cow.birk = new_birk
            cow.chip = new_chip
            cow.save()
            for change in changes:
                action = 'chip_change' if 'Чип' in change else 'birk_change'
                write_log(request.user, action, cow, change)
        return JsonResponse({'ok': True, 'birk': cow.birk or '', 'chip': cow.chip or '', 'changed': bool(changes)})

    history = list(
        cow.id_history.select_related('changed_by').order_by('-change_date')[:20].values(
            'change_date', 'old_birk', 'old_chip', 'reason',
            'changed_by__first_name', 'changed_by__last_name', 'changed_by__username'
        )
    )
    for h in history:
        h['change_date'] = h['change_date'].strftime('%Y.%m.%d %H:%M')
        fn = h.pop('changed_by__first_name') or ''
        ln = h.pop('changed_by__last_name') or ''
        un = h.pop('changed_by__username') or ''
        h['changed_by'] = (f"{fn} {ln}".strip()) or un
    return JsonResponse({
        'birk': cow.birk or '', 'chip': cow.chip or '',
        'info': f"{cow.breed} | {cow.gender} | {cow.age_display} | {cow.herd}",
        'history': history,
    })


def duplicate_check_view(request):
    # ── Хайлт ─────────────────────────────────────────────────────
    q = request.GET.get('q', '').strip()

    search_results = []
    if q:
        search_results = (
            Cow.objects
            .filter(Q(birk__icontains=q) | Q(chip__icontains=q))
            .select_related('herd', 'breed')
            .order_by('state', 'birk')[:100]
        )

    # ── Давхардсан чип ────────────────────────────────────────────
    dup_chip_values = (
        Cow.objects.exclude(chip__isnull=True).exclude(chip='')
        .values('chip').annotate(cnt=Count('id')).filter(cnt__gt=1)
        .values_list('chip', flat=True)
    )
    dup_chips = (
        Cow.objects.filter(chip__in=dup_chip_values)
        .select_related('herd', 'breed')
        .order_by('chip', 'id')
    )
    chip_groups = defaultdict(list)
    for cow in dup_chips:
        chip_groups[cow.chip].append(cow)

    # ── Давхардсан бирк ───────────────────────────────────────────
    dup_birk_values = (
        Cow.objects.exclude(birk__isnull=True).exclude(birk='')
        .values('birk').annotate(cnt=Count('id')).filter(cnt__gt=1)
        .values_list('birk', flat=True)
    )
    dup_birks = (
        Cow.objects.filter(birk__in=dup_birk_values)
        .select_related('herd', 'breed')
        .order_by('birk', 'id')
    )
    birk_groups = defaultdict(list)
    for cow in dup_birks:
        birk_groups[cow.birk].append(cow)

    return render(request, 'duplicate_check.html', {
        'q': q,
        'search_results': search_results,
        'chip_groups': dict(chip_groups),
        'birk_groups': dict(birk_groups),
        'chip_dup_count': len(chip_groups),
        'birk_dup_count': len(birk_groups),
    })


@role_required('AD')
def audit_log_view(request):
    logs = AuditLog.objects.select_related('user', 'cow').all()[:200]
    return render(request, 'audit_log.html', {'logs': logs})


# ── Эр малын удирдлага ────────────────────────────────────────────

@role_required('AD', 'MZ')
def male_management_view(request):
    bulls = Cow.objects.filter(gender='Эр', state='хэвийн').select_related('herd', 'breed', 'sire_group').order_by('herd', 'birth_date')

    herd_id = request.GET.get('herd')
    purpose = request.GET.get('purpose')
    if herd_id:
        bulls = bulls.filter(herd_id=herd_id)
    if purpose:
        bulls = bulls.filter(male_purpose=purpose)

    if request.method == 'POST':
        action   = request.POST.get('action')
        ids      = request.POST.getlist('selected')
        if not ids:
            messages.error(request, 'Нэг ч мал сонгоогүй байна.')
            return redirect(request.get_full_path())

        qs = Cow.objects.filter(pk__in=ids, gender='Эр')

        if action == 'bull':
            sg_id = request.POST.get('sire_group_id')
            sg = SireGroup.objects.filter(pk=sg_id).first() if sg_id else None
            with transaction.atomic():
                for cow in qs:
                    cow.male_purpose = 'bull'
                    cow.save(update_fields=['male_purpose'])
                    if sg:
                        sg.bulls.add(cow)
            messages.success(request, f'{qs.count()} малыг үржүүлгийн бух болгон бүртгэлээ.')

        elif action == 'castrated':
            qs.update(male_purpose='castrated')
            messages.success(request, f'{qs.count()} малыг засагдсан гэж тэмдэглэлээ.')

        elif action == 'slaughter':
            qs.update(male_purpose='slaughter')
            messages.success(request, f'{qs.count()} малыг нядалгааны зориулалтаар тэмдэглэлээ.')

        elif action == 'undecided':
            qs.update(male_purpose='undecided')
            messages.success(request, f'{qs.count()} малын тэмдэглэлийг арилгалаа.')

        return redirect(request.get_full_path())

    herds       = Herd.objects.all()
    sire_groups = SireGroup.objects.all()
    purposes    = Cow.MALE_PURPOSE_CHOICES
    return render(request, 'male_management.html', {
        'bulls': bulls,
        'herds': herds,
        'sire_groups': sire_groups,
        'purposes': purposes,
        'selected_herd': herd_id,
        'selected_purpose': purpose,
    })


# ── Нядалгаа / Борлуулалт ─────────────────────────────────────────

@role_required('AD', 'MZ')
def slaughter_plan_view(request):
    base_qs = Cow.objects.filter(
        state__in=['хэвийн', 'хэвийн биш']
    ).select_related('herd', 'breed', 'color')

    show_all = 'all' in request.GET
    filter_params = request.GET if not show_all else {}
    search_keys = ['age', 'herd', 'gender', 'breed', 'no_birk', 'is_pregnant', 'can_slaughter', 'barren_cows']
    has_filter = any(key in request.GET for key in search_keys)
    final_params = filter_params.copy()
    if not show_all and not has_filter:
        final_params['age'] = '0'

    cow_filter = CowFilter(final_params, queryset=base_qs)
    cows = cow_filter.qs

    if request.method == 'POST':
        selected_ids = request.POST.getlist('selected')
        action_type = request.POST.get('action_type', 'SLAUGHTER')
        scheduled_date_str = request.POST.get('scheduled_date', '')
        price = request.POST.get('price') or None
        notes = request.POST.get('notes', '')

        if not selected_ids:
            messages.error(request, 'Мал сонгоогүй байна.')
        elif not scheduled_date_str:
            messages.error(request, 'Товлосон огноо оруулна уу.')
        else:
            action_label = dict(SlaughterSalePlan.ACTION_CHOICES).get(action_type, action_type)
            selected_cows = Cow.objects.filter(pk__in=selected_ids)
            plans = [
                SlaughterSalePlan(
                    cow=cow,
                    action_type=action_type,
                    scheduled_date=scheduled_date_str,
                    price=price,
                    notes=notes,
                    created_by=request.user,
                )
                for cow in selected_cows
            ]
            SlaughterSalePlan.objects.bulk_create(plans)
            for cow in selected_cows:
                write_log(request.user, 'slaughter_plan', cow,
                          f"{action_label} — {scheduled_date_str}")
            messages.success(request, f"{len(plans)} малыг амжилттай товлолоо.")
            return redirect(f"{request.path}?{request.GET.urlencode()}")

    return render(request, 'slaughter_plan.html', {
        'filter': cow_filter,
        'cows': cows,
        'total_count': cows.count(),
    })


@role_required('AD', 'MZ')
def slaughter_history_view(request):
    status_filter = request.GET.get('status', 'planned')
    plans = SlaughterSalePlan.objects.select_related('cow', 'cow__herd', 'created_by').filter(status=status_filter)
    return render(request, 'slaughter_history.html', {
        'plans': plans,
        'status_filter': status_filter,
        'today': date.today().isoformat(),
    })


@role_required('AD', 'MZ')
def mark_slaughter_done(request, pk):
    if request.method == 'POST':
        plan = get_object_or_404(SlaughterSalePlan, pk=pk)
        actual_date_str = request.POST.get('actual_date') or date.today().isoformat()
        plan.actual_date = actual_date_str
        plan.status = 'done'
        plan.save()
        cow = plan.cow
        cow.state = 'гарсан'
        cow.save()
        write_log(request.user, 'slaughter_done', plan.cow,
                  f"{plan.get_action_type_display()} — {actual_date_str}")
        messages.success(request, f"{plan.cow.chip or plan.cow.birk} малын бүртгэл хийгдсэн болгогдлоо.")
    return redirect(request.META.get('HTTP_REFERER', '/slaughter-history/'))


@role_required('AD', 'MZ')
def cancel_slaughter_plan(request, pk):
    if request.method == 'POST':
        plan = get_object_or_404(SlaughterSalePlan, pk=pk)
        plan.status = 'cancelled'
        plan.save()
        messages.success(request, "Товлолт цуцлагдлаа.")
    return redirect(request.META.get('HTTP_REFERER', '/slaughter-history/'))


@role_required('AD', 'MZ')
def export_slaughter_excel(request):
    plans = SlaughterSalePlan.objects.select_related('cow', 'cow__herd', 'created_by').all()
    status_filter = request.GET.get('status', '')
    if status_filter:
        plans = plans.filter(status=status_filter)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Нядалгаа-Борлуулалт"

    ws.append(['Чип', 'Бирк', 'Сүрэг', 'Хүйс', 'Нас (сар)', 'Үйлдэл', 'Товлосон огноо',
               'Хийгдсэн огноо', 'Төлөв', 'Үнэ (₮)', 'Тэмдэглэл', 'Товлосон хэрэглэгч'])

    for plan in plans:
        c = plan.cow
        ws.append([
            c.chip or '',
            c.birk or '',
            str(c.herd) if c.herd else '',
            c.gender,
            c.age_in_months,
            plan.get_action_type_display(),
            plan.scheduled_date.strftime('%Y-%m-%d') if plan.scheduled_date else '',
            plan.actual_date.strftime('%Y-%m-%d') if plan.actual_date else '',
            plan.get_status_display(),
            int(plan.price) if plan.price else '',
            plan.notes,
            plan.created_by.get_full_name() or plan.created_by.username if plan.created_by else '',
        ])

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename="slaughter_sale.xlsx"'
    wb.save(response)
    return response

@role_required('AD', 'MZ')
def generate_certificate_excel(request):
    if request.method != 'POST':
        return redirect('slaughter_plan')

    selected_ids = request.POST.getlist('selected')
    destination  = request.POST.get('destination', '').strip()

    if not selected_ids:
        messages.error(request, 'Мал сонгоогүй байна.')
        return redirect('slaughter_plan')

    from django.conf import settings
    from copy import copy as _copy
    from openpyxl.drawing.image import Image as XLImage
    from openpyxl.worksheet.pagebreak import Break

    cows = list(Cow.objects.filter(pk__in=selected_ids).select_related(
        'breed', 'color', 'herd',
        'mother', 'mother__breed', 'mother__mother', 'mother__mother__breed',
        'sire', 'sire__breed', 'sire__mother', 'sire__mother__breed',
        'sire__sire', 'sire__sire__breed',
    ))

    template_path = os.path.join(settings.BASE_DIR, 'static', 'certificate_template.xlsx')
    logo_path     = os.path.join(settings.BASE_DIR, 'static', 'logo.png')
    has_logo      = os.path.exists(logo_path)

    tmpl_wb = openpyxl.load_workbook(template_path)
    tmpl_ws = tmpl_wb.active

    CERT_H = 23   # 22 rows content + 1 blank separator row

    # Build output workbook with a single sheet
    out_wb = openpyxl.Workbook()
    out_ws = out_wb.active
    out_ws.title = "Гэрчилгээ"

    # Copy column widths from template
    for col_ltr, col_dim in tmpl_ws.column_dimensions.items():
        out_ws.column_dimensions[col_ltr].width = col_dim.width

    counters = {'Эм': 0, 'Эр': 0, 'тугал': 0}

    for idx, cow in enumerate(cows):
        off = idx * CERT_H   # row offset for this certificate

        months  = cow.age_in_months or 0
        is_calf = months < 12
        if is_calf:
            counters['тугал'] += 1; cert_no = f"Т{counters['тугал']:03d}"
        elif cow.gender == 'Эм':
            counters['Эм'] += 1;    cert_no = f"Ү{counters['Эм']:04d}"
        else:
            counters['Эр'] += 1;    cert_no = f"Б{counters['Эр']:04d}"

        gender_lbl = 'Тугал' if is_calf else ('Эм' if cow.gender == 'Эм' else 'Эр')
        m          = cow.mother
        birth_str  = (f"{cow.birth_date.strftime('%Y.%m.%d')} / {cow.age_display}"
                      if cow.birth_date else '')

        # ── Copy all template cells to output sheet at offset ─────────
        for tmpl_row in tmpl_ws.iter_rows():
            for tc in tmpl_row:
                oc = out_ws.cell(row=tc.row + off, column=tc.column, value=tc.value)
                if tc.has_style:
                    oc.font        = _copy(tc.font)
                    oc.border      = _copy(tc.border)
                    oc.fill        = _copy(tc.fill)
                    oc.alignment   = _copy(tc.alignment)
                    oc.number_format = tc.number_format

        # Copy row heights
        for rn, rd in tmpl_ws.row_dimensions.items():
            out_ws.row_dimensions[rn + off].height = rd.height

        # Copy merged cell ranges (offset rows)
        for mr in tmpl_ws.merged_cells.ranges:
            out_ws.merge_cells(
                start_row=mr.min_row + off, start_column=mr.min_col,
                end_row=mr.max_row   + off, end_column=mr.max_col,
            )

        # ── Fill in cow data ──────────────────────────────────────────
        def w(row, col, val):
            out_ws.cell(row=row + off, column=col, value=val)

        # Helper to get column index by letter
        from openpyxl.utils import column_index_from_string as ci
        def wc(addr, val):
            from openpyxl.utils.cell import coordinate_from_string
            col_ltr, row_n = coordinate_from_string(addr)
            w(row_n, ci(col_ltr), val)

        wc('C3',  f'                        ГЭРЧИЛГЭЭ №   {cert_no}')
        wc('C7',  birth_str)
        wc('C8',  cow.birk or '')
        wc('C9',  '')
        wc('C10', cow.chip or '')
        wc('C11', gender_lbl)
        wc('C12', str(cow.color) if cow.color else '')
        wc('C13', str(cow.breed) if cow.breed else '')
        wc('C14', '')
        wc('C15', cow.state)
        wc('C16', cow.get_breeding_method_display())
        wc('C17', '')
        # C18 = "Өөрөөрөө" — template-ийн утгыг хэвээр үлдээнэ
        wc('C21', cow.state)
        # C19:C20 (Төрсөн газар) — хэвээр үлдээнэ

        s = cow.sire  # эцэг бух

        wc('G6',  m.birk if m else '')
        wc('G7',  m.age_display if m and m.birth_date else '')
        wc('G8',  str(m.breed) if m and m.breed else '')
        wc('G9',  str(m.mother.breed) if m and m.mother and m.mother.breed else '')
        wc('G11', s.birk if s else '')
        wc('G12', s.age_display if s and s.birth_date else '')
        wc('G13', str(s.breed) if s and s.breed else '')
        wc('G14', str(s.mother.breed) if s and s.mother and s.mother.breed else '')
        wc('G15', str(s.sire.breed) if s and s.sire and s.sire.breed else '')
        wc('G16', destination)
        wc('G17', '')
        wc('G18', '')

        # ── Logo image ────────────────────────────────────────────────
        if has_logo:
            img        = XLImage(logo_path)
            img.width  = 138
            img.height = 58
            img.anchor = f'A{1 + off}'
            out_ws.add_image(img)

        # ── Page break after each cert (except last) ──────────────────
        if idx < len(cows) - 1:
            out_ws.row_breaks.append(Break(id=22 + off))

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = (
        f'attachment; filename="gerchelgee_{date.today().isoformat()}.xlsx"')
    out_wb.save(response)
    return response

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
            for change in changes:
                action = 'chip_change' if 'Чип' in change else 'birk_change'
                write_log(request.user, action, cow, change)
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
    CowFormSet = modelformset_factory(Cow, fields=('herd', 'gender', 'color'), extra=0)

    if request.method == 'POST':
        formset = CowFormSet(request.POST, queryset=cow_filter.qs)
        if formset.is_valid():
            instances = formset.save(commit=False)
            # for instance in instances:
            #     old_instance = Cow.objects.get(pk=instance.pk)
            #     if old_instance.herd != instance.herd:
            #         HerdMovement.objects.create(
            #             cow=instance,
            #             from_herd=old_instance.herd,
            #             to_herd=instance.herd,
            #         )
            #         write_log(request.user, 'herd_move', instance,
            #                   f"{old_instance.herd} → {instance.herd}")
            #     if old_instance.color != instance.color:
            #         write_log(request.user, 'color_change', instance,
            #                   f"{old_instance.color} → {instance.color}")
            #     instance.save()
            if instances:
                # N+1 query засвар: бүх pk-г нэг query-д авах
                pks = [inst.pk for inst in instances]
                old_instances = {c.pk: c for c in Cow.objects.filter(pk__in=pks).only('pk', 'herd')}

                movements = []
                for instance in instances:
                    old = old_instances.get(instance.pk)
                    if old and old.herd != instance.herd:
                        movements.append(HerdMovement(
                            cow=instance,
                            from_herd=old.herd,
                            to_herd=instance.herd
                        ))

                # Bulk save — нэг transaction дотор
                with transaction.atomic():
                    for instance in instances:
                        instance.save()
                    if movements:
                        HerdMovement.objects.bulk_create(movements)

            formset.save_m2m()
            messages.success(request, f"{len(instances)} малын мэдээлэл хадгалагдлаа.")
            return redirect(request.get_full_path())
        else:
            messages.error(request, "Хадгалахад алдаа гарлаа. Талбаруудыг шалгана уу.")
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

    movements = HerdMovement.objects.select_related('cow', 'from_herd', 'to_herd').all()
    if cow_ids:
        movements = movements.filter(cow_id__in=cow_ids)

    # ЭНД ЗАСАХ: created_at -> date_changed
    if start_date:
        movements = movements.filter(date_changed__date__gte=start_date)
    if end_date:
        movements = movements.filter(date_changed__date__lte=end_date)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Шилжилт хөдөлгөөн"

    columns = ['Бирк', 'Чип', 'Хуучин сүрэг', 'Шинэ сүрэг', 'Огноо', 'Одоогийн төлөв']
    ws.append(columns)

    for m in movements:
        move_date = m.date_changed.strftime("%Y-%m-%d %H:%M") if m.date_changed else ""
        state = m.cow.state if m.cow else ""
        ws.append([
            m.cow.birk if m.cow else "",
            m.cow.chip if m.cow else "",
            str(m.from_herd) if m.from_herd else "",
            str(m.to_herd) if m.to_herd else "",
            move_date,
            state,
        ])

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename=movements_{datetime.now().strftime("%Y%m%d")}.xlsx'
    wb.save(response)
    return response

ACTIVE_STATES = ['хэвийн', 'хэвийн биш']

@role_required('AD')
def herd_manage_view(request):

    if request.method == 'POST':
        herd_id = request.POST.get('herd_id')
        herd = get_object_or_404(Herd, pk=herd_id)
        active_count = herd.cattle.filter(state__in=ACTIVE_STATES).count()
        if active_count > 0:
            messages.error(request, f'"{herd.name}" суурьт {active_count} идэвхтэй мал байна. Эхлэн шилжүүлнэ үү.')
        else:
            # Хорогдсон малын суурийн холбоосыг арилгаад устгана
            herd.cattle.all().update(herd=None)
            herd.delete()
            messages.success(request, f'"{herd.name}" суурийг амжилттай устгалаа.')
        return redirect('herd_manage')

    herds = Herd.objects.annotate(
        cattle_count=Count('cattle', filter=Q(cattle__state__in=ACTIVE_STATES))
    ).order_by('name')
    return render(request, 'herd_manage.html', {'herds': herds})


@role_required('AD', 'MZ')
def mortality_dashboard(request):
    start_date = request.GET.get('start_date')
    end_date   = request.GET.get('end_date')

    today = date.today()

    # ── 1. Сүргийн бүтэц (нэг query-д бүгдийг авна) ───────────────
    active_cows = Cow.objects.filter(state__in=['хэвийн', 'хэвийн биш'])
    cow_rows = list(active_cows.select_related('herd', 'breed').values('herd__name', 'birth_date', 'gender', 'breed__name'))

    cutoff_tugal   = today - relativedelta(months=8)
    cutoff_byaruu  = today - relativedelta(months=18)
    cutoff_shudlen = today - relativedelta(months=24)

    age_by_herd    = defaultdict(lambda: [0, 0, 0, 0])  # [тугал, бяруу, шүдлэн, насанд хүрсэн]
    gender_by_herd = defaultdict(lambda: [0, 0])         # [эр, эм]
    breed_tally    = defaultdict(int)

    for row in cow_rows:
        herd = row['herd__name'] or 'Тодорхойгүй'
        bd   = row['birth_date']
        if bd is None:
            age_by_herd[herd][3] += 1
        elif bd >= cutoff_tugal:
            age_by_herd[herd][0] += 1
        elif bd >= cutoff_byaruu:
            age_by_herd[herd][1] += 1
        elif bd >= cutoff_shudlen:
            age_by_herd[herd][2] += 1
        else:
            age_by_herd[herd][3] += 1

        if row['gender'] == 'Эр':
            gender_by_herd[herd][0] += 1
        else:
            gender_by_herd[herd][1] += 1

        breed_tally[row['breed__name'] or 'Тодорхойгүй'] += 1

    struct_herds = sorted(set(list(age_by_herd.keys()) + list(gender_by_herd.keys())))

    age_datasets_json = json.dumps([
        {'label': 'Тугал (0-8 сар)',       'data': [age_by_herd[h][0] for h in struct_herds], 'backgroundColor': '#34d399'},
        {'label': 'Бяруу (8-18 сар)',      'data': [age_by_herd[h][1] for h in struct_herds], 'backgroundColor': '#60a5fa'},
        {'label': 'Шүдлэн (18-24 сар)',    'data': [age_by_herd[h][2] for h in struct_herds], 'backgroundColor': '#f59e0b'},
        {'label': 'Насанд хүрсэн (24+ сар)', 'data': [age_by_herd[h][3] for h in struct_herds], 'backgroundColor': '#f87171'},
    ])
    gender_datasets_json = json.dumps([
        {'label': 'Эр', 'data': [gender_by_herd[h][0] for h in struct_herds], 'backgroundColor': '#6366f1'},
        {'label': 'Эм', 'data': [gender_by_herd[h][1] for h in struct_herds], 'backgroundColor': '#ec4899'},
    ])
    breed_sorted      = sorted(breed_tally.items(), key=lambda x: -x[1])
    breed_dist_labels = [b[0] for b in breed_sorted]
    breed_dist_data   = [b[1] for b in breed_sorted]
    total_active      = len(cow_rows)

    # ── 2. Үржлийн үзүүлэлт ─────────────────────────────────────
    insem_qs = Insemination.objects.values('result').annotate(count=Count('id'))
    insem_result_map = {row['result']: row['count'] for row in insem_qs}
    insem_positive = insem_result_map.get('\u042d\u044d\u0440\u044d\u0433', 0)   # 'Эерэг'
    insem_negative = insem_result_map.get('\u0421\u04e9\u0440\u04e9\u0433', 0)   # 'Сөрөг'
    insem_pending  = insem_result_map.get('\u0425\u04af\u043b\u044d\u044d\u0433\u0434\u044d\u0436 \u0431\u0443\u0439', 0)  # 'Хүлээгдэж буй'
    insem_total    = insem_positive + insem_negative + insem_pending

    total_calvings = CalvingRecord.objects.filter(status='success').count()
    calving_rate   = round(total_calvings / insem_positive * 100, 1) if insem_positive > 0 else 0

    # Сүүлийн 12 сарын тугалын тоо
    one_year_ago = today - relativedelta(months=12)
    calves_by_month = (
        CalvingRecord.objects
        .filter(calving_date__gte=one_year_ago, status='success')
        .annotate(month=TruncMonth('calving_date'))
        .values('month')
        .annotate(count=Count('id'))
        .order_by('month')
    )
    calves_dict = {row['month'].strftime('%Y-%m'): row['count'] for row in calves_by_month}
    monthly_labels, monthly_data = [], []
    for i in range(12):
        m = today - relativedelta(months=11 - i)
        monthly_labels.append(m.strftime('%Y/%m'))
        monthly_data.append(calves_dict.get(m.strftime('%Y-%m'), 0))

    # ── 3. Эрүүл мэндийн үзүүлэлт ───────────────────────────────
    active_total = total_active  # already computed above

    sick_active = (
        HealthRecord.objects
        .filter(status__in=['sick', 'treating', 'quarantine'],
                cattle__state__in=['хэвийн', 'хэвийн биш'])
        .values('cattle').distinct().count()
    )
    healthy_active = active_total - sick_active
    illness_rate   = round(sick_active / active_total * 100, 1) if active_total > 0 else 0

    # Оношоор задалсан (top-10)
    diag_stats  = list(
        HealthRecord.objects.exclude(diagnosis__isnull=True)
        .values('diagnosis__name').annotate(count=Count('id')).order_by('-count')[:10]
    )
    diag_labels = [d['diagnosis__name'] or 'Тодорхойгүй' for d in diag_stats]
    diag_data   = [d['count'] for d in diag_stats]

    # Вакцинжуулалтын хамрах хувь (вакцин тус бүрээр өвөрмөц малын тоо)
    vacc_coverage = list(
        VaccinationRecord.objects
        .values('vaccine__name')
        .annotate(cattle_count=Count('cattle', distinct=True))
        .order_by('-cattle_count')
    )
    vacc_names  = [v['vaccine__name'] for v in vacc_coverage]
    vacc_counts = [v['cattle_count'] for v in vacc_coverage]

    # ── 4. Жин ба өсөлт ──────────────────────────────────────────
    # Махны үйлдвэрт бэлэн — section 5-д хэрэгтэй, гэхдээ section 4-д sl_dict дамжуулах тул эрт тооцно
    _lw_sq_sl = WeightLog.objects.filter(cattle=OuterRef('pk')).order_by('-date_measured').values('weight')[:1]
    slaughter_ready_qs = Cow.objects.filter(
        state__in=['хэвийн', 'хэвийн биш']
    ).annotate(last_weight=Subquery(_lw_sq_sl)).filter(last_weight__gte=350)
    slaughter_total    = slaughter_ready_qs.count()
    slaughter_by_herd  = list(
        slaughter_ready_qs.values('herd__name').annotate(count=Count('id')).order_by('-count')
    )
    slaughter_herd_labels = [i['herd__name'] or 'Тодорхойгүй' for i in slaughter_by_herd]
    slaughter_herd_data   = [i['count'] for i in slaughter_by_herd]

    lw_sq = WeightLog.objects.filter(cattle=OuterRef('pk')).order_by('-date_measured').values('weight')[:1]

    # Дундаж жин сүргээр
    avg_by_herd = list(
        Cow.objects.filter(state__in=['хэвийн', 'хэвийн биш'])
        .annotate(lw=Subquery(lw_sq))
        .filter(lw__isnull=False)
        .values('herd__name')
        .annotate(avg_w=Avg('lw'))
        .order_by('herd__name')
    )
    avg_herd_labels = [i['herd__name'] or 'Тодорхойгүй' for i in avg_by_herd]
    avg_herd_data   = [round(float(i['avg_w']), 1) for i in avg_by_herd]

    # Жингийн чиг хандлага сараар (сүүлийн 12 сар)
    wt_trend = list(
        WeightLog.objects
        .filter(date_measured__gte=today - relativedelta(months=12))
        .annotate(month=TruncMonth('date_measured'))
        .values('month').annotate(avg_w=Avg('weight')).order_by('month')
    )
    wt_dict = {r['month'].strftime('%Y-%m'): round(float(r['avg_w']), 1) for r in wt_trend}
    wt_labels, wt_data = [], []
    for i in range(12):
        m = today - relativedelta(months=11 - i)
        wt_labels.append(m.strftime('%Y/%m'))
        val = wt_dict.get(m.strftime('%Y-%m'))
        wt_data.append(val)  # None → null in JSON → gap in chart

    # 350кг+ малын хувь сүргээр
    total_by_herd = dict(
        Cow.objects.filter(state__in=['хэвийн', 'хэвийн биш'])
        .values_list('herd__name').annotate(c=Count('id'))
    )
    sl_dict = {(i['herd__name'] or 'Тодорхойгүй'): i['count'] for i in slaughter_by_herd}
    ready_pct_labels, ready_pct_data = [], []
    for hname, tot in sorted(total_by_herd.items(), key=lambda x: -x[1]):
        label = hname or 'Тодорхойгүй'
        ready_pct_labels.append(label)
        ready_pct_data.append(round(sl_dict.get(label, 0) / tot * 100, 1) if tot > 0 else 0)

    # ── 5. Тугалын хорогдол ──────────────────────────────────────
    dead_calves = Cow.objects.filter(birth_date__gte=today - relativedelta(months=8), exit_record__exit_type='DEATH')
    if start_date and end_date:
        dead_calves = dead_calves.filter(exit_record__date__range=[start_date, end_date])

    reason_stats  = list(dead_calves.values('exit_record__reason').annotate(count=Count('id')))
    reason_labels = [i['exit_record__reason'] or "Тодорхойгүй" for i in reason_stats]
    reason_data   = [i['count'] for i in reason_stats]

    herd_stats  = list(dead_calves.values('herd__name').annotate(count=Count('id')))
    herd_labels = [i['herd__name'] for i in herd_stats]
    herd_data   = [i['count'] for i in herd_stats]

    breed_stats  = list(dead_calves.values('breed').annotate(count=Count('id')))
    breed_labels = [i['breed'] for i in breed_stats]
    breed_data   = [i['count'] for i in breed_stats]

    # ── Сувай малын хувь (36+ сарын эм, 2 жилд тугаллаагүй) ─────
    two_years_ago   = today - timedelta(days=730)
    three_years_ago = today - timedelta(days=1095)

    adult_females = Cow.objects.filter(
        gender='Эм',
        state__in=['хэвийн', 'хэвийн биш'],
        birth_date__lte=three_years_ago,
    )
    total_adult_female = adult_females.count()

    barren_qs = adult_females.annotate(
        last_calf=Max('calves_from_mother__birth_date')
    ).filter(Q(last_calf__lt=two_years_ago) | Q(last_calf__isnull=True))
    barren_count  = barren_qs.count()
    healthy_count = total_adult_female - barren_count
    barren_pct    = round(barren_count / total_adult_female * 100, 1) if total_adult_female > 0 else 0

    # Сүргээр сувай хувь
    barren_by_herd = list(
        barren_qs.values('herd__name').annotate(count=Count('id')).order_by('-count')
    )
    barren_herd_labels = [i['herd__name'] or 'Тодорхойгүй' for i in barren_by_herd]
    barren_herd_data   = [i['count'] for i in barren_by_herd]

    # ── 5. Хорогдлын чиг хандлага ────────────────────────────────
    # 12 сарын key жагсаалт нэг удаа
    month_keys   = [(today - relativedelta(months=11-i)).strftime('%Y-%m') for i in range(12)]
    month_labels = [(today - relativedelta(months=11-i)).strftime('%Y/%m') for i in range(12)]

    # Нийт хорогдол сараар
    exit_monthly = list(
        LivestockExit.objects
        .filter(date__gte=today - relativedelta(months=12))
        .annotate(month=TruncMonth('date'))
        .values('month').annotate(count=Count('id')).order_by('month')
    )
    exit_monthly_dict = {r['month'].strftime('%Y-%m'): r['count'] for r in exit_monthly}
    mort_monthly_data = [exit_monthly_dict.get(mk, 0) for mk in month_keys]

    # Хорогдлын төрлөөр сараар (stacked)
    exit_type_rows = list(
        LivestockExit.objects
        .filter(date__gte=today - relativedelta(months=12))
        .annotate(month=TruncMonth('date'))
        .values('month', 'exit_type').annotate(count=Count('id'))
    )
    _type_buckets = defaultdict(lambda: dict.fromkeys(month_keys, 0))
    for r in exit_type_rows:
        mk = r['month'].strftime('%Y-%m')
        if mk in month_keys:
            _type_buckets[r['exit_type']][mk] = r['count']

    EXIT_META = [
        ('DEATH',     'Үхэл',        '#f87171'),
        ('SLAUGHTER', 'Нядалгаа',    '#fb923c'),
        ('SALE',      'Борлуулалт',  '#4ade80'),
        ('LOST',      'Гээгдсэн',    '#94a3b8'),
    ]
    exit_stacked_json = json.dumps([
        {'label': label, 'data': [_type_buckets[et].get(mk, 0) for mk in month_keys], 'backgroundColor': color}
        for et, label, color in EXIT_META
    ])

    # Нийт хорогдол тоолох
    exit_type_totals = {et: sum(_type_buckets[et].values()) for et, *_ in EXIT_META}

    # ── 6. Нядалгаа / Борлуулалт ─────────────────────────────────
    plan_status_qs = dict(SlaughterSalePlan.objects.values_list('status').annotate(c=Count('id')))
    plan_planned   = plan_status_qs.get('planned', 0)
    plan_done      = plan_status_qs.get('done', 0)
    plan_cancelled = plan_status_qs.get('cancelled', 0)

    # Хийгдсэн нядалгаа / борлуулалтын төрлөөр
    done_type_qs = dict(
        SlaughterSalePlan.objects.filter(status='done')
        .values_list('action_type').annotate(c=Count('id'))
    )
    done_slaughter = done_type_qs.get('SLAUGHTER', 0)
    done_live_sale = done_type_qs.get('LIVE_SALE', 0)

    # Сарын орлого (actual_date-аар)
    revenue_rows = list(
        SlaughterSalePlan.objects
        .filter(status='done', actual_date__gte=today - relativedelta(months=12), price__isnull=False)
        .annotate(month=TruncMonth('actual_date'))
        .values('month').annotate(total=Sum('price')).order_by('month')
    )
    revenue_dict  = {r['month'].strftime('%Y-%m'): int(r['total']) for r in revenue_rows}
    revenue_data  = [revenue_dict.get(mk, 0) for mk in month_keys]
    total_revenue = sum(revenue_dict.values())

    context = {
        # Сүргийн бүтэц
        'total_active':          total_active,
        'struct_herds_json':     json.dumps(struct_herds),
        'age_datasets_json':     age_datasets_json,
        'gender_datasets_json':  gender_datasets_json,
        'breed_dist_labels':     breed_dist_labels,
        'breed_dist_data':       breed_dist_data,
        # Хорогдлын чиг хандлага
        'month_labels':        month_labels,
        'mort_monthly_data':   mort_monthly_data,
        'exit_stacked_json':   exit_stacked_json,
        'exit_type_totals':    exit_type_totals,
        # Нядалгаа / Борлуулалт
        'plan_planned':    plan_planned,
        'plan_done':       plan_done,
        'plan_cancelled':  plan_cancelled,
        'done_slaughter':  done_slaughter,
        'done_live_sale':  done_live_sale,
        'revenue_data':    revenue_data,
        'total_revenue':   total_revenue,
        # Эрүүл мэндийн үзүүлэлт
        'sick_active':      sick_active,
        'healthy_active':   healthy_active,
        'illness_rate':     illness_rate,
        'diag_labels':      diag_labels,
        'diag_data':        diag_data,
        'vacc_names':       vacc_names,
        'vacc_counts':      vacc_counts,
        # Жин ба өсөлт
        'avg_herd_labels':    avg_herd_labels,
        'avg_herd_data':      avg_herd_data,
        'wt_labels':          wt_labels,
        'wt_data':            wt_data,
        'ready_pct_labels':   ready_pct_labels,
        'ready_pct_data':     ready_pct_data,
        # Үржлийн үзүүлэлт
        'insem_positive':  insem_positive,
        'insem_negative':  insem_negative,
        'insem_pending':   insem_pending,
        'insem_total':     insem_total,
        'total_calvings':  total_calvings,
        'calving_rate':    calving_rate,
        'monthly_labels':  monthly_labels,
        'monthly_data':    monthly_data,
        # Тугалын хорогдол
        'reason_labels': reason_labels, 'reason_data': reason_data,
        'herd_labels': herd_labels,     'herd_data': herd_data,
        'breed_labels': breed_labels,   'breed_data': breed_data,
        # Махны
        'slaughter_total':        slaughter_total,
        'slaughter_herd_labels':  slaughter_herd_labels,
        'slaughter_herd_data':    slaughter_herd_data,
        # Сувай
        'barren_count':       barren_count,
        'healthy_count':      healthy_count,
        'total_adult_female': total_adult_female,
        'barren_pct':         barren_pct,
        'barren_herd_labels': barren_herd_labels,
        'barren_herd_data':   barren_herd_data,
    }
    return render(request, 'analytics/calf_mortality.html', context)

def _handle_vet_post(request, selected_ids, form_type, animal_field, get_animal, redirect_name, on_death=None):
    """
    Shared POST handler for add_vet_visit / other_animal_vet_view.
    Returns HttpResponse on success or dict of bound forms on validation error.
    animal_field: 'cattle' or 'other_animal'
    on_death(animal, disc_date, diagnosis_obj): optional cow-specific callback (LivestockExit creation)
    """
    if not selected_ids:
        messages.error(request, 'Нэг ч мал сонгоогүй байна!')
        return {}

    if form_type == 'vaccine':
        vacc_form = VaccinationForm(request.POST)
        if vacc_form.is_valid():
            with transaction.atomic():
                for aid in selected_ids:
                    VaccinationRecord.objects.create(
                        **{animal_field: get_animal(aid)},
                        vaccine         = vacc_form.cleaned_data['vaccine'],
                        vaccinated_date = vacc_form.cleaned_data['vaccinated_date'],
                        dose            = vacc_form.cleaned_data.get('dose', ''),
                        vet_notes       = vacc_form.cleaned_data.get('vet_notes', ''),
                        recorded_by     = request.user,
                    )
            messages.success(request, f'{len(selected_ids)} малд вакцин амжилттай бүртгэгдлээ.')
            return redirect(redirect_name)
        messages.error(request, 'Вакцины мэдээлэл алдаатай байна.')
        return {'vacc_form': vacc_form}

    if form_type == 'parasite':
        parasite_form = ParasiteForm(request.POST)
        if parasite_form.is_valid():
            with transaction.atomic():
                for aid in selected_ids:
                    ParasiteRecord.objects.create(
                        **{animal_field: get_animal(aid)},
                        drug_name     = parasite_form.cleaned_data['drug_name'],
                        dose          = parasite_form.cleaned_data.get('dose', ''),
                        treated_date  = parasite_form.cleaned_data['treated_date'],
                        next_due_date = parasite_form.cleaned_data['next_due_date'],
                        vet_notes     = parasite_form.cleaned_data.get('vet_notes', ''),
                        recorded_by   = request.user,
                    )
            messages.success(request, f'{len(selected_ids)} малд туулга амжилттай бүртгэгдлээ.')
            return redirect(redirect_name)
        messages.error(request, f'Туулганы мэдээлэл алдаатай байна: {parasite_form.errors}')
        return {'parasite_form': parasite_form}

    # illness / treating / death
    vet_form = VetMedicalForm(request.POST)
    if vet_form.is_valid():
        action       = vet_form.cleaned_data['action_type']
        diagnosis_id = vet_form.cleaned_data.get('diagnosis')
        disc_date    = vet_form.cleaned_data.get('discovered_date') or date.today()
        if not diagnosis_id:
            messages.error(request, 'Онош сонгоогүй байна!')
            return {'vet_form': vet_form}
        try:
            diagnosis_obj = Diagnosis.objects.get(id=diagnosis_id)
            with transaction.atomic():
                for aid in selected_ids:
                    animal = get_animal(aid)
                    if action == 'DEATH':
                        animal.state = 'гарсан'
                        animal.save()
                        HealthRecord.objects.filter(
                            **{animal_field: animal},
                            status__in=['sick', 'treating', 'quarantine'],
                        ).update(status='recovered', recovered_date=disc_date)
                        if on_death:
                            on_death(animal, disc_date, diagnosis_obj)
                    else:
                        status_map = {'SICK': 'sick', 'TREATING': 'treating'}
                        HealthRecord.objects.create(
                            **{animal_field: animal},
                            diagnosis       = diagnosis_obj,
                            symptoms        = vet_form.cleaned_data.get('symptoms', ''),
                            treatment       = vet_form.cleaned_data.get('treatment', ''),
                            vet_notes       = vet_form.cleaned_data.get('vet_notes', ''),
                            discovered_date = disc_date,
                            follow_up_date  = vet_form.cleaned_data.get('follow_up_date'),
                            status          = status_map.get(action, 'sick'),
                        )
            messages.success(request, f'{len(selected_ids)} малын бүртгэл хадгалагдлаа.')
            return redirect(redirect_name)
        except Exception as e:
            messages.error(request, f'Алдаа гарлаа: {str(e)}')
            return {'vet_form': vet_form}
    messages.error(request, 'Формын мэдээлэл алдаатай байна.')
    return {'vet_form': vet_form}


@role_required('AD', 'ME')
@transaction.atomic
def add_vet_visit(request):
    base_queryset = Cow.objects.filter(state__in=['хэвийн', 'хэвийн биш']).select_related('herd', 'breed')
    cow_filter = CowFilter(request.GET, queryset=base_queryset)
    qs = cow_filter.qs

    # Вакцин хийлгээгүй малыг шүүх
    not_vaccinated = request.GET.get('not_vaccinated', '').strip()
    if not_vaccinated:
        vaccinated_ids = VaccinationRecord.objects.filter(
            vaccine_id=not_vaccinated, cattle__isnull=False
        ).values_list('cattle_id', flat=True)
        qs = qs.exclude(pk__in=vaccinated_ids)

    # Туулга хийлгээгүй малыг шүүх
    not_treated = request.GET.get('not_treated', '').strip()
    if not_treated:
        treated_ids = ParasiteRecord.objects.filter(
            drug_name_id=not_treated, cattle__isnull=False
        ).values_list('cattle_id', flat=True)
        qs = qs.exclude(pk__in=treated_ids)

    # Өвчтэй (хэвийн биш) малыг шүүх
    only_sick = request.GET.get('only_sick', '').strip()
    if only_sick:
        qs = qs.filter(state='хэвийн биш')

    paginator = Paginator(qs, 50)
    page_obj  = paginator.get_page(request.GET.get('page'))

    diagnosis_list = list(Diagnosis.objects.values('id', 'name'))
    vaccine_list   = list(Vaccine.objects.values('id', 'name'))
    all_vaccines   = Vaccine.objects.all()
    all_parasites  = Parasite.objects.all()
    vet_form  = VetMedicalForm()
    vacc_form = VaccinationForm()
    parasite_form = ParasiteForm()

    # ── POST ──────────────────────────────────────────────────────
    if request.method == "POST":
        form_type    = request.POST.get('form_type', 'illness')
        selected_ids = request.POST.getlist('selected_ids')

        def _cow_death(cow, disc_date, diagnosis_obj):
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

        result = _handle_vet_post(
            request, selected_ids, form_type,
            animal_field='cattle',
            get_animal=lambda aid: Cow.objects.get(id=aid),
            redirect_name='add_vet_visit',
            on_death=_cow_death,
        )
        if hasattr(result, 'status_code'):
            return result
        vet_form      = result.get('vet_form', vet_form)
        vacc_form     = result.get('vacc_form', vacc_form)
        parasite_form = result.get('parasite_form', parasite_form)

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
        cattle__state='гарсан'
    ).select_related('cattle', 'cattle__herd', 'diagnosis').order_by('-discovered_date')

    # Оношоор нэгтгэсэн тоо (зөвхөн амьд малын бүртгэл)
    diagnosis_summary = (
        HealthRecord.objects
        .filter(discovered_date__range=[start_date, end_date])
        .exclude(cattle__state='гарсан')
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
        .exclude(cattle__state='гарсан')
        .select_related('cattle', 'cattle__herd', 'drug_name')
        .order_by('next_due_date')
    )
    followup_reminders = (
        HealthRecord.objects
        .filter(follow_up_date__range=[today, notify_window])
        .exclude(cattle__state='гарсан')
        .exclude(status='recovered')
        .select_related('cattle', 'cattle__herd', 'diagnosis')
        .order_by('follow_up_date')
    )
    overdue_followups = (
        HealthRecord.objects
        .filter(follow_up_date__lt=today)
        .exclude(cattle__state='гарсан')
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
        'all_vaccines':   all_vaccines,
        'all_parasites':  all_parasites,
        'not_vaccinated': not_vaccinated,
        'not_treated':    not_treated,
        'only_sick':      only_sick,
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


@role_required('AD', 'ME')
@transaction.atomic
def other_animal_vet_view(request):
    herds = Herd.objects.all()

    species_filter = request.GET.get('species', '')
    herd_filter    = request.GET.get('herd', '')

    qs = OtherAnimal.objects.filter(state__in=['хэвийн', 'хэвийн биш']).select_related('herd')
    if species_filter:
        qs = qs.filter(species=species_filter)
    if herd_filter:
        qs = qs.filter(herd_id=herd_filter)

    paginator = Paginator(qs, 50)
    page_obj  = paginator.get_page(request.GET.get('page'))

    diagnosis_list = list(Diagnosis.objects.values('id', 'name'))
    vaccine_list   = list(Vaccine.objects.values('id', 'name'))
    vet_form       = VetMedicalForm()
    vacc_form      = VaccinationForm()
    parasite_form  = ParasiteForm()

    if request.method == 'POST':
        form_type    = request.POST.get('form_type', 'illness')
        selected_ids = request.POST.getlist('selected_ids')

        result = _handle_vet_post(
            request, selected_ids, form_type,
            animal_field='other_animal',
            get_animal=lambda aid: OtherAnimal.objects.get(id=aid),
            redirect_name='other_animal_vet',
        )
        if hasattr(result, 'status_code'):
            return result
        vet_form      = result.get('vet_form', vet_form)
        vacc_form     = result.get('vacc_form', vacc_form)
        parasite_form = result.get('parasite_form', parasite_form)

    today = timezone.now().date()
    start_date_str = request.GET.get('start_date')
    end_date_str   = request.GET.get('end_date')
    start_date = parse_date(start_date_str) if start_date_str else today - timedelta(days=30)
    end_date   = parse_date(end_date_str)   if end_date_str   else today

    illness_records = HealthRecord.objects.filter(
        other_animal__isnull=False,
        discovered_date__range=[start_date, end_date],
    ).exclude(other_animal__state='гарсан').select_related('other_animal', 'other_animal__herd', 'diagnosis').order_by('-discovered_date')

    vaccinated_records = VaccinationRecord.objects.filter(
        other_animal__isnull=False,
        vaccinated_date__range=[start_date, end_date],
    ).select_related('other_animal', 'other_animal__herd', 'vaccine').order_by('-vaccinated_date')

    parasite_records = ParasiteRecord.objects.filter(
        other_animal__isnull=False,
        treated_date__range=[start_date, end_date],
    ).select_related('other_animal', 'other_animal__herd').order_by('-treated_date')

    context = {
        'animals':         page_obj,
        'herds':           herds,
        'species_filter':  species_filter,
        'herd_filter':     herd_filter,
        'form':            vet_form,
        'vacc_form':       vacc_form,
        'parasite_form':   parasite_form,
        'diagnosis_json':  json.dumps(diagnosis_list),
        'vaccine_json':    json.dumps(vaccine_list),
        'diagnoses':       diagnosis_list,
        'start_date':      start_date.strftime('%Y-%m-%d'),
        'end_date':        end_date.strftime('%Y-%m-%d'),
        'illness_records': illness_records,
        'vaccinated_records': vaccinated_records,
        'parasite_records':   parasite_records,
        'SPECIES_CHOICES': OtherAnimal.SPECIES_CHOICES,
    }
    return render(request, 'other_animal_vet.html', context)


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
    """Хорогдлын актыг шинэ таб дээр нээж browser-р хэвлэх"""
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
        'auto_print':  True,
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
def cow_health_history(request, cow_id):
    cow = get_object_or_404(Cow, pk=cow_id)

    illness = list(
        HealthRecord.objects.filter(cattle=cow)
        .select_related('diagnosis')
        .order_by('-discovered_date')
        .values('id', 'discovered_date', 'status',
                'diagnosis__name', 'symptoms', 'treatment', 'vet_notes', 'follow_up_date')
    )
    vaccinations = list(
        VaccinationRecord.objects.filter(cattle=cow)
        .select_related('vaccine')
        .order_by('-vaccinated_date')
        .values('id', 'vaccinated_date', 'vaccine__name', 'dose', 'vet_notes')
    )
    parasites = list(
        ParasiteRecord.objects.filter(cattle=cow)
        .select_related('drug_name')
        .order_by('-treated_date')
        .values('id', 'treated_date', 'next_due_date', 'drug_name__name', 'dose', 'vet_notes')
    )

    def fmt(d):
        return str(d) if d else None

    for r in illness:
        r['discovered_date']  = fmt(r['discovered_date'])
        r['follow_up_date']   = fmt(r['follow_up_date'])
    for r in vaccinations:
        r['vaccinated_date'] = fmt(r['vaccinated_date'])
    for r in parasites:
        r['treated_date']   = fmt(r['treated_date'])
        r['next_due_date']  = fmt(r['next_due_date'])

    return JsonResponse({
        'cow': {
            'birk':   cow.birk or '',
            'chip':   cow.chip or '',
            'herd':   cow.herd.name if cow.herd else '—',
            'gender': cow.gender,
            'age':    cow.age_display,
            'breed':  str(cow.breed) if cow.breed else '—',
            'state':  cow.state,
        },
        'illness':      illness,
        'vaccinations': vaccinations,
        'parasites':    parasites,
    })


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
def profile_edit_view(request):
    if request.method == 'POST':
        form = ProfileEditForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            return JsonResponse({'ok': True})
        return JsonResponse({'ok': False, 'errors': form.errors})
    form = ProfileEditForm(instance=request.user)
    return render(request, 'profile_edit.html', {'form': form})


@role_required('AD', 'ME', 'MZ')
def calving_calendar_view(request):
    today = date.today()

    # Load all color rules grouped by herd_id for O(1) lookup
    color_rules = {}
    for rule in HerdPregnancyColor.objects.select_related('herd').order_by('herd', 'month_from'):
        color_rules.setdefault(rule.herd_id, []).append(rule)

    def get_herd_color(herd_id, months_pregnant):
        for rule in color_rules.get(herd_id, []):
            if rule.month_from <= months_pregnant < rule.month_to:
                return rule.color, rule.label
        return None, None

    # Хамгийн сүүлийн эерэг хээл шалгалтыг ins_id-аар бэлтгэнэ
    latest_checks = {}
    for pc in (PregnancyCheck.objects
               .filter(result='Эерэг', pregnancy_months__isnull=False)
               .order_by('insemination_id', '-check_date')):
        if pc.insemination_id not in latest_checks:
            latest_checks[pc.insemination_id] = pc

    # Хээлтэй, төлөөгүй үнээнүүдийн хээлтүүлгийн бүртгэл
    inseminations = (
        Insemination.objects
        .filter(result='Эерэг', calving__isnull=True)
        .select_related('cow', 'cow__herd', 'cow__breed')
        .order_by('date')
    )

    entries = []
    for ins in inseminations:
        pc = latest_checks.get(ins.pk)

        if pc:
            # Хээл шалгалтын бодит мэдээлэл ашиглана
            days_since_check = (today - pc.check_date).days
            months_pregnant  = pc.pregnancy_months + days_since_check / 30
            remaining_days   = 285 - int(pc.pregnancy_months * 30) - days_since_check
            expected_date    = pc.check_date + timedelta(days=285 - int(pc.pregnancy_months * 30))
            check_info       = f"{pc.check_date} ({pc.pregnancy_months} сар)"
        else:
            # Хээлтүүлсэн огноогоор тооцох
            days_pregnant  = (today - ins.date).days
            if days_pregnant < 0:
                continue
            months_pregnant = days_pregnant / 30
            expected_date   = ins.date + timedelta(days=285)
            remaining_days  = (expected_date - today).days
            check_info      = None

        if months_pregnant < 0:
            continue

        herd_id = ins.cow.herd_id if ins.cow.herd_id else None
        herd_color, herd_color_label = get_herd_color(herd_id, months_pregnant)

        entries.append({
            'cow':               ins.cow,
            'insemination':      ins,
            'ins_date':          ins.date,
            'expected_date':     expected_date,
            'days_pregnant':     int(months_pregnant * 30),
            'months_pregnant':   round(months_pregnant, 1),
            'days_remaining':    remaining_days,
            'progress':          min(round(months_pregnant / 9.5 * 100), 100),
            'overdue':           remaining_days < 0,
            'days_overdue':      max(0, -remaining_days),
            'near':              0 <= remaining_days <= 21,
            'herd_color':        herd_color,
            'herd_color_label':  herd_color_label,
            'check_info':        check_info,
        })

    # Сараар бүлэглэх (төллөх огноогоор)
    by_month = defaultdict(list)
    for e in entries:
        key = e['expected_date'].strftime('%Y-%m')
        by_month[key].append(e)

    months_sorted = sorted(by_month.items())

    overdue_entries = [e for e in entries if e['overdue']]
    near_entries    = [e for e in entries if e['near'] and not e['overdue']]
    normal_entries  = [e for e in entries if not e['overdue'] and not e['near']]
    overdue_count   = len(overdue_entries)
    near_count      = len(near_entries)
    total           = len(entries)

    # Suuri filter options for color rule management
    all_herds = Herd.objects.order_by('name')
    herd_color_rules = HerdPregnancyColor.objects.select_related('herd').order_by('herd__name', 'month_from')

    # Handle color rule save (AJAX POST)
    if request.method == 'POST' and request.headers.get('x-requested-with') == 'XMLHttpRequest':
        action = request.POST.get('action')
        if action == 'save_color_rule':
            herd_id    = request.POST.get('herd_id')
            month_from = request.POST.get('month_from')
            month_to   = request.POST.get('month_to')
            color      = request.POST.get('color')
            label      = request.POST.get('label', '')
            rule_id    = request.POST.get('rule_id')
            try:
                if rule_id:
                    rule = HerdPregnancyColor.objects.get(pk=rule_id)
                    rule.herd_id    = herd_id
                    rule.month_from = month_from
                    rule.month_to   = month_to
                    rule.color      = color
                    rule.label      = label
                    rule.save()
                else:
                    rule = HerdPregnancyColor.objects.create(
                        herd_id=herd_id, month_from=month_from,
                        month_to=month_to, color=color, label=label
                    )
                return JsonResponse({'ok': True, 'id': rule.pk})
            except Exception as ex:
                return JsonResponse({'ok': False, 'error': str(ex)})
        elif action == 'delete_color_rule':
            rule_id = request.POST.get('rule_id')
            HerdPregnancyColor.objects.filter(pk=rule_id).delete()
            return JsonResponse({'ok': True})

    context = {
        'entries':           entries,
        'overdue_entries':   overdue_entries,
        'near_entries':      near_entries,
        'normal_entries':    normal_entries,
        'months_sorted':     months_sorted,
        'today':             today,
        'total':             total,
        'overdue_count':     overdue_count,
        'near_count':        near_count,
        'all_herds':         all_herds,
        'herd_color_rules':  herd_color_rules,
    }
    return render(request, 'calving_calendar.html', context)


@login_required
def weight_chart_view(request):
    cow_filter = CowFilter(request.GET, queryset=Cow.objects.filter(
        state__in=['хэвийн', 'хэвийн биш']
    ).select_related('herd', 'breed'))
    paginator = Paginator(cow_filter.qs, 50)
    page_obj  = paginator.get_page(request.GET.get('page'))
    return render(request, 'weight_chart.html', {
        'filter': cow_filter,
        'cows':   page_obj,
    })


@login_required
def weight_chart_data(request):
    """AJAX: сонгосон малуудын жингийн цувааг JSON-оор буцаана"""
    ids = request.GET.getlist('ids')
    if not ids:
        return JsonResponse({'series': []})

    COLORS = [
        '#3B82F6','#EF4444','#10B981','#F59E0B','#8B5CF6',
        '#EC4899','#06B6D4','#84CC16','#F97316','#6366F1',
    ]

    cows = Cow.objects.filter(pk__in=ids).select_related('herd')
    series = []
    for i, cow in enumerate(cows):
        logs = (
            WeightLog.objects
            .filter(cattle=cow)
            .order_by('date_measured')
            .values_list('date_measured', 'weight')
        )
        label = cow.birk or cow.chip or f'#{cow.pk}'
        series.append({
            'id':     cow.pk,
            'label':  label,
            'herd':   cow.herd.name if cow.herd else '—',
            'color':  COLORS[i % len(COLORS)],
            'data':   [
                {'x': str(d), 'y': float(w)}
                for d, w in logs
            ],
        })
    return JsonResponse({'series': series})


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
              .exclude(cattle__state='гарсан')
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