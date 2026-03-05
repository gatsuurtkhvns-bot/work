from django.contrib import admin
from django.utils.html import format_html
from import_export import resources, fields
from import_export.widgets import ForeignKeyWidget
from import_export.admin import ImportExportModelAdmin
from .models import Users, Herd, SireGroup, Breed, Color, Cow, Insemination, HealthRecord, WeightLog, IDHistory, LivestockExit
from django.core.exceptions import ValidationError
from django.contrib import messages
from django.utils.safestring import mark_safe

@admin.register(Users)
class UsersAdmin(admin.ModelAdmin):
    list_display = ('username', 'first_name', 'last_name', 'role', 'phone') 
    list_filter = ('role', 'gender')

# 1. Олдохгүй бол алдаа заадаггүй шинэ Вижет үүсгэх
class SafeForeignKeyWidget(ForeignKeyWidget):
    def clean(self, value, row=None, *args, **kwargs):
        # Хэрэв утга нь хоосон эсвэл 'nan' байвал шууд None буцаана
        if not value or str(value).lower() in ["nan", "none", "", "чиплээгүй"]:
            return None
        
        try:
            # Баазаас хайж үзнэ
            return super().clean(value, row, *args, **kwargs)
        except self.model.DoesNotExist:
            # Олдохгүй бол алдаа заахгүй, зүгээр л None буцаана
            return None

class CowResource(resources.ModelResource):
    birk = fields.Field(column_name='бирк', attribute='birk')
    chip = fields.Field(column_name='чип', attribute='chip')
    birth_date = fields.Field(column_name='төрсөн огноо', attribute='birth_date')
    mother = fields.Field(
        attribute='mother', 
        column_name='эхийн чип',
        widget=ForeignKeyWidget(Cow, 'chip')
        ) # 'chip' талбараар нь Database-ээс хайна

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Алдаануудыг цуглуулах жагсаалт
        self.validation_errors = []
        self.request = kwargs.get('request')

    class Meta:
        model = Cow
        import_id_fields = ('birk',)
        # ЭНД ЧУХАЛ: Бүх талбарыг англиар (моделийн нэрээр) жагсаана
        fields = ('birk', 'chip', 'gender', 'birth_date', 'state', 'breed', 'color', 'herd', 'mother')
        skip_unchanged = True
        report_skipped = True
        raise_errors = False

    def before_import_row(self, row, **kwargs):
        # Хоосон утга цэвэрлэх
        for key in list(row.keys()):
            val = str(row[key]).strip().lower()
            if val in ["", "nan", "none", "чиплээгүй"]:
                row[key] = None

        # 1. Үүлдэр (Excel-ийн 'үүлдэр' баганаас аваад баазын 'breed' талбарт хийнэ)
        breed_name = row.get('үүлдэр')
        if breed_name:
            breed_obj, _ = Breed.objects.get_or_create(name=str(breed_name).strip().title())
            row['breed'] = breed_obj.id

        # 2. Зүс (Excel-ийн 'зүс' баганаас аваад баазын 'color' талбарт хийнэ)
        color_name = row.get('зүс')
        if color_name:
            color_obj, _ = Color.objects.get_or_create(name=str(color_name).strip().title())
            row['color'] = color_obj.id

        # 3. Суурь/Сүрэг (Excel-ийн 'суурь' баганаас аваад баазын 'herd' талбарт хийнэ)
        herd_name = row.get('суурь')
        if herd_name:
            herd_obj, _ = Herd.objects.get_or_create(name=str(herd_name).strip().title())
            row['herd'] = herd_obj.id

        # 4. Хүйс
        gender_raw = str(row.get('хүйс', '')).lower()
        row['gender'] = "Эр" if any(x in gender_raw for x in ['эр', 'er', 'm']) else "Эм"
        
        if not row.get('төлөв'):
            row['state'] = 'хэвийн'
        else:
            row['state'] = row.get('төлөв')

        # 3. Эхийн чипийг боловсруулах
        m_chip = row.get('эхийн чип')
        if m_chip:
            # Баазаас чипээр нь эх малыг хайх
            mother_obj = Cow.objects.filter(chip=str(m_chip).strip()).first()
            print(f"Хайж буй чип: {m_chip}")
            print(f"Олдсон объект: {mother_obj}")
            print(f"Төрөл: {type(mother_obj)}")
            print(f"Олдсон id: {mother_obj.id}")
            if mother_obj:
                # Хэрэв олдвол, 'mother' талбарт тэр малын ID-г онооно
                #row['mother'] = mother_obj.id
                # row['mother'] = mother_obj
                row['mother_id'] = mother_obj.id
            else:
                # Олдохгүй бол хоосон орхино (алдаа заахгүй)
                row['mother'] = None

        birk_val = row.get('бирк')
        new_chip = row.get('чип')
        
        # Өгөгдлийн сангаас мал хайх
        cow = Cow.objects.filter(birk=birk_val).first()
        if cow:
            # 1. Хэрэв өмнө нь чиптэй байсан бол солигдсон эсэхийг шалгах
            if cow.chip and new_chip and str(cow.chip) != str(new_chip):
                self.validation_errors.append(f" {birk_val} Биркэнд өөр чиптэй мал бүртгэлтэй байна: ({cow.chip} -> {new_chip})")
            # 2. Хэрэв өмнө нь чипгүй байсан бол Excel-с none утгаар авна
            elif not cow.chip and new_chip:
                self.validation_errors.append(f" {birk_val} чип алгаа: ({cow.chip} -> {new_chip})")
                pass

    def after_import(self, dataset, result, **kwargs):
        # Импорт дууссаны дараа (эсвэл оролдох явцад) алдаа байвал бүгдийг нь гаргана
        if self.validation_errors:
            errors_to_show = ["Импорт зогслоо! Дараах малуудын чип зөрүүтэй байна:"] + self.validation_errors
            raise ValidationError(errors_to_show)

    def save_instance(self, instance, is_create, row, **kwargs):
        # 5. Эхийн чип (Энэ нь 'mother' гэсэн талбарт оноогдоно)
        mother_chip = row.get('эхийн чип')
        if mother_chip:
            mother_obj = Cow.objects.filter(chip=str(mother_chip).strip()).first()
            if mother_obj:
                instance.mother = mother_obj
        super().save_instance(instance, is_create, row, **kwargs)   

# # Админ хэсэгт Resource-оо холбох
# class CowAdmin(ImportExportModelAdmin):
#     resource_class = CowResource

#     # Алдаа гарвал Traceback харуулахгүй, зөвхөн алдааны мэдээллийг харуулна
#     import_export_change_list_template = 'admin/import_export/change_list_import_export.html'

#     def get_instance(self, instance_loader, row):
#         # Хэрэв id байхгүй бол шинээр үүсгэх гэж оролдох тохиргоо
#         return False
    
# 2. Эхлээд Inline ангийг зарлана (ЧУХАЛ!)
class IDHistoryInline(admin.TabularInline):
    model = IDHistory
    extra = 0
    readonly_fields = ('change_date', 'changed_by')
    can_delete = False

# 3. Нэгтгэсэн CowAdmin
@admin.register(Cow)
class CowAdmin(ImportExportModelAdmin): # Энгийн admin цонхноос excel import export хийлгэнэ
    resource_class = CowResource
    list_filter = ('breed', 'state', 'gender', 'herd')
    search_fields = ('birk', 'chip', 'id_history__old_birk') # Хуучин биркээр хайх
    inlines = [IDHistoryInline]

     # Жагсаалтад харагдах талбарууд
    list_display = ('display_picture', 'chip', 'birk', 'breed', 'state', 'gender', 'get_health_status', 'last_update')
    
    # Баруун талын шүүлтүүр
    list_filter = ('breed', 'state', 'gender', 'herd', 'color')
    
    # Хайлт хийх (Чип болон Ээмэгний дугаараар)
    search_fields = ('chip', 'birk')
    
    # Эх үнээг сонгоход хялбар болгох хайлт
    autocomplete_fields = ['mother']
    
    # Зургийг жижиг дүрсээр харуулах функц
    def display_picture(self, obj):
        if obj.picture:
            return format_html('<img src="{}" style="width: 50px; height: 50px; border-radius: 5px;" />', obj.picture.url)
        return "Зураггүй"
    display_picture.short_description = 'Зураг'

    # Эрүүл мэндийн байдлыг өнгөөр ялгах
    def get_health_status(self, obj):
        if obj.is_currently_sick:
            return format_html('<span style="color: red; font-weight: bold;">⚠️ Өвчтэй</span>')
        return format_html('<span style="color: green;">Эрүүл</span>')
    get_health_status.short_description = 'Эрүүл мэнд'

    # Үндсэн жагсаалтад харагдах талбарууд
    list_display = ('birk', 'chip', 'breed', 'state', 'gender')
    
    # Үхрийн мэдээлэл рүү ороход доор нь түүхийг харуулна
    inlines = [IDHistoryInline]
    
    # Хайлт хийхдээ одоогийн болон хуучин биркээр хайх боломжтой болгох
    search_fields = ('birk', 'chip', 'id_history__old_birk')

@admin.register(Insemination)
class InseminationAdmin(admin.ModelAdmin):
    autocomplete_fields = ['cow']
    list_display = ('cow', 'insemination_type', 'date', 'semen_code', 'sire_group')
    list_filter = ('insemination_type', 'date')
    search_fields = ('cow__chip', 'semen_code')

@admin.register(HealthRecord)
class HealthRecordAdmin(admin.ModelAdmin):
    list_display = ('cattle', 'diagnosis', 'status', 'discovered_date', 'recovered_date')
    list_filter = ('status', 'discovered_date')
    search_fields = ('cattle__chip', 'diagnosis')

class WeightLogResource(resources.ModelResource):
    # cow = fields.Field(
    #     column_name='EID',  # Excel файл дээрх чип баганын нэр
    #     attribute='cow',
    #     widget=ForeignKeyWidget(Cow, 'chip') # Cow моделийн 'chip' талбараар хайна
    # )
    cow = fields.Field(column_name='EID', attribute='cattle', widget=ForeignKeyWidget(Cow, 'chip'))
    weight = fields.Field(column_name='Weight', attribute='weight')
    date = fields.Field(column_name='Date', attribute='date_measured')

    class Meta:
        model = WeightLog
        fields = ('cow', 'weight','date')
        # import_id_fields-ийг хоосон орхивол Django мөр болгоныг шинэ өгөгдөл (new record) гэж үзээд шууд нэмнэ. id нэхэхгүй.
        import_id_fields = ()
        skip_unchanged = True
        report_skipped = True

@admin.register(WeightLog)
class WeightLogAdmin(ImportExportModelAdmin):
    resource_class = WeightLogResource
    # list_display = [field.name for field in WeightLog._meta.fields]
    list_display = ('cattle', 'weight', 'date_measured')
    print(list_display)
    search_fields = ('cow__birk', 'cow__chip')

class WeightRecordAdmin(admin.ModelAdmin):
    list_display = ('cattle', 'weight', 'date_measured', 'get_growth_analysis')
    list_filter = ('date_measured',)
    
    def get_growth_analysis(self, obj):
        # Cow модел дээрх шинжилгээний логикийг энд харуулах
        return obj.cattle.get_analysis()
    get_growth_analysis.short_description = 'Шинжилгээ'

# Бусад энгийн моделуудыг бүртгэх
admin.site.register(Herd)
admin.site.register(SireGroup)
admin.site.register(Breed)
admin.site.register(Color)


@admin.register(LivestockExit)
class LivestockExitAdmin(admin.ModelAdmin):
    list_display = ('document_no', 'cow', 'exit_type', 'date', 'approved_by_vet')
    list_filter = ('exit_type', 'date')
    search_fields = ('document_no', 'cow__birk')
    
    # Зөвхөн харах эрхтэй болгох (Акт нэгэнт үйлдсэн бол засахгүй)
    def has_change_permission(self, request, obj=None):
        return False