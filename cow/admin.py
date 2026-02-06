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

# 1. Excel импорт хийх нөөц (Resource) тохиргоо
class CowResource(resources.ModelResource):
    # ForeignKey талбаруудыг нэг бүрчлэн зарлаж, хоосон утга авч болохоор тохируулна
    # breed = fields.Field(
    #     column_name='breed',
    #     attribute='breed',
    #     widget=ForeignKeyWidget(Breed, 'name')
    # )
    # color = fields.Field(
    #     column_name='color',
    #     attribute='color',
    #     widget=ForeignKeyWidget(Color, 'name')
    # )
    herd = fields.Field(
        column_name='herd',
        attribute='herd',
        widget=ForeignKeyWidget(Herd, 'name')
    )
    # Mother-ийг өөрөөс нь хайх тул Excel-д хоосон бол Null болгох тохиргоо
    mother = fields.Field(
        column_name='mother_id',
        attribute='mother',
        widget=ForeignKeyWidget(Cow, 'pk') # Эсвэл 'birk'
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Алдаануудыг цуглуулах жагсаалт
        self.validation_errors = []
        self.request = kwargs.get('request')

    class Meta:
        model = Cow
        exclude = ('id', 'breed_id', 'color_id', 'mother_id', 'herd_id', 'sire_group_id') # 'id' талбарыг импортоос хасах. Ингэснээр Django өөрөө auto-increment хийнэ.
        import_id_fields = ('birk',)  # Биркийг таних үндсэн талбар болгоно
        # Багануудын дарааллыг Excel-тэйгээ яг тааруулж бичнэ
        fields = ('birk', 'chip', 'breed', 'gender', 'birth_date', 'state', 'herd', 'color') 
        skip_unchanged = True
        report_skipped = True
        
    def before_import_row(self, row, **kwargs):
        # Excel-ийн хоосон нүднүүдийг (nan) Python-ий None болгох
        for key in list(row.keys()):
            if row[key] == "" or str(row[key]).lower() == "nan":
                row[key] = None
            
        birk_val = row.get('birk')
        chip_val = row.get('chip')
        chip_val_str = str(chip_val).lower() if chip_val else ""

        breed_name = row.get('breed') # эсвэл row[5]
        if breed_name:
            breed_name = str(breed_name).strip().lower().capitalize()
            breed_obj, created = Breed.objects.get_or_create(name=breed_name)
            row['breed'] = breed_obj.id 

        # 1. Excel-ийн "color" баганаас утгыг авах db-д байхгүй бол нэмэх
        color_name = row.get('color') # эсвэл row[5]
        if color_name:
            color_name = str(color_name).strip().lower().capitalize()
            # 2. Зүс байхгүй бол шинээр үүсгэх
            color_obj, created = Color.objects.get_or_create(name=color_name)
            # 3. Excel-ийн текстийг ID-гаар нь сольж Cow модельд өгөхөд бэлдэнэ
            row['color'] = color_obj.id 

        if "чиплээгүй" or "" in chip_val_str :
            chip_val = None

        # Өгөгдлийн сангаас мал хайх
        cow = Cow.objects.filter(birk=birk_val).first()

        if cow:
            # 1. Хэрэв өмнө нь чиптэй байсан бол солигдсон эсэхийг шалгах
            if cow.chip and chip_val and str(cow.chip) != str(chip_val):
                # Алдааг шууд шидэхгүй, жагсаалтад нэмнэ
                self.validation_errors.append(
                    f" {birk_val} Бирктэй малын чип солигдсон байна: ({cow.chip} -> {chip_val})"
                )
            # 2. Хэрэв өмнө нь чипгүй байсан бол Excel-ээс чип оноох
            elif not cow.chip and chip_val:
                # 'row' доторх утга автоматаар хадгалагдах тул энд гараар save хийх шаардлагагүй
                pass

    def after_import(self, dataset, result, **kwargs):
        # Импорт дууссаны дараа (эсвэл оролдох явцад) алдаа байвал бүгдийг нь гаргана
        if self.validation_errors:
            # HTML-ийн <br> таг ашиглан шинэ мөр авна
            errors_to_show = [
                "Импорт зогслоо! Дараах малуудын чип зөрүүтэй байна:",
            ] + self.validation_errors
           
            # Django Admin үүнийг харахдаа мөр бүрийг <li> таг дотор хийж харуулна
            raise ValidationError(errors_to_show)
                       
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
    list_display = ('birk', 'chip', 'breed',  'gender', 'state', 'last_update')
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