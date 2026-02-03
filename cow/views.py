import openpyxl
import pandas as pd
from django.db import transaction
from django.contrib import messages
from .models import Cow, Breed, Color, Herd, LivestockExit, Insemination
from django.shortcuts import redirect, render
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Count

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
                    print(f"Уншиж буй мөр: {row_idx}")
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
                        print(f"DB chip: {cow.chip}, Excel chip: {chip_val}")
                messages.success(request, "Бүх дата амжилттай шинэчлэгдлээ.")
        except ValueError as e:
            messages.error(request, str(e))
        except Exception as e:
            messages.error(request, f"Алдаа гарлаа: {str(e)}")
    return render(request, 'import.html')

#  #iish newtrehiin tuld login huudsar damjina gsn utgatai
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
     # 1. Тухайн бухыг олж авах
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