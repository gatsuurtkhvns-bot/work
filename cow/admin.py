from django.contrib import admin

def is_vet(user):
    return hasattr(user, 'role') and user.role == 'ME'

def is_admin_or_zuich(user):
    return hasattr(user, 'role') and user.role in ('AD', 'MZ')
from django.utils.html import format_html
from import_export import resources, fields
from import_export.widgets import ForeignKeyWidget
from import_export.admin import ImportExportModelAdmin
from .models import Users, Herd, SireGroup, Breed, Color, Cow, Insemination, HealthRecord, WeightLog, IDHistory, LivestockExit, Diagnosis, Vaccine, Parasite, OtherAnimal, HerdPregnancyColor, BreedingWorker, PregnancyCheck
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

@admin.register(Users)
class UsersAdmin(admin.ModelAdmin):
    list_display = ('username', 'first_name', 'last_name', 'role', 'phone', 'email')
    list_filter = ('role', 'gender')
    search_fields = ('username', 'email')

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
    birk       = fields.Field(column_name='бирк',        attribute='birk')
    chip       = fields.Field(column_name='чип',         attribute='chip')
    birth_date = fields.Field(column_name='төрсөн огноо', attribute='birth_date')
    gender     = fields.Field(column_name='хүйс',        attribute='gender')
    state      = fields.Field(column_name='төлөв',       attribute='state')
    breed      = fields.Field(column_name='үүлдэр',      attribute='breed',
                              widget=SafeForeignKeyWidget(Breed, 'name'))
    color      = fields.Field(column_name='зүс',         attribute='color',
                              widget=SafeForeignKeyWidget(Color, 'name'))
    herd       = fields.Field(column_name='суурь',       attribute='herd',
                              widget=SafeForeignKeyWidget(Herd, 'name'))
    mother     = fields.Field(column_name='эхийн чип',   attribute='mother',
                              widget=SafeForeignKeyWidget(Cow, 'chip'))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.validation_errors = []
        self.birk_changes = []   # (chip, old_birk, new_birk)
        self.request = kwargs.get('request')

    class Meta:
        model = Cow
        import_id_fields = ('chip',)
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

        # 5. Эхийн чипийг боловсруулах
        m_chip = row.get('эхийн чип')
        if m_chip:
            # Баазаас чипээр нь эх малыг хайх
            mother_obj = Cow.objects.filter(chip=str(m_chip).strip()).first()
            if mother_obj:
                # Хэрэв олдвол, 'mother' талбарт тэр малын ID-г онооно
                row['mother_id'] = mother_obj.id
            else:
                # Олдохгүй бол хоосон орхино (алдаа заахгүй)
                row['mother'] = None

        birk_val = row.get('бирк')
        new_chip = row.get('чип')

        # Чипээр мал хайна (import_id_fields = chip тул чипээр таних)
        if new_chip:
            cow = Cow.objects.filter(chip=str(new_chip).strip()).first()
            if cow:
                # Чипийг солихыг хоригло
                if cow.chip and str(cow.chip) != str(new_chip):
                    self.validation_errors.append(
                        f"Чип {new_chip}: системд өөр чиптэй мал бүртгэлтэй ({cow.chip} → {new_chip})"
                    )
                # Бирк өөрчлөгдсөн бол анхааруулга + IDHistory-д бүртгэхээр тэмдэглэ
                if birk_val and cow.birk and str(cow.birk) != str(birk_val):
                    self.birk_changes.append((str(new_chip), str(cow.birk), str(birk_val)))

    def after_import(self, dataset, result, **kwargs):
        if self.validation_errors:
            errors_to_show = ["Импорт зогслоо! Дараах малуудын чип зөрүүтэй байна:"] + self.validation_errors
            raise ValidationError(errors_to_show)

    def save_instance(self, instance, is_create, row, **kwargs):
        # Эхийн чип
        mother_chip = row.get('эхийн чип')
        if mother_chip:
            mother_obj = Cow.objects.filter(chip=str(mother_chip).strip()).first()
            if mother_obj:
                instance.mother = mother_obj

        # Бирк өөрчлөгдсөн эсэхийг шалгаж IDHistory бүртгэнэ
        if not is_create and instance.pk:
            old_birk = Cow.objects.filter(pk=instance.pk).values_list('birk', flat=True).first()
            new_birk = instance.birk
            if old_birk and new_birk and str(old_birk) != str(new_birk):
                super().save_instance(instance, is_create, row, **kwargs)
                IDHistory.objects.create(
                    cow=instance,
                    old_birk=old_birk,
                    old_chip=None,
                    reason='Excel импортоор бирк шинэчлэгдлээ',
                    changed_by=None,
                )
                self.birk_changes.append((instance.chip, old_birk, new_birk))
                return

        super().save_instance(instance, is_create, row, **kwargs)   
    
# 2. Эхлээд Inline ангийг зарлана (ЧУХАЛ!)
class IDHistoryInline(admin.TabularInline):
    model = IDHistory
    extra = 0
    readonly_fields = ('change_date', 'changed_by')
    can_delete = False

# Нэгтгэсэн CowAdmin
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

@admin.register(BreedingWorker)
class BreedingWorkerAdmin(admin.ModelAdmin):
    list_display = ('name', 'phone', 'note')
    search_fields = ('name',)

@admin.register(Insemination)
class InseminationAdmin(admin.ModelAdmin):
    autocomplete_fields = ['cow']
    list_display = ('cow', 'insemination_type', 'date', 'performed_by', 'semen_code', 'sire_group')
    list_filter = ('insemination_type', 'date', 'performed_by')
    search_fields = ('cow__chip', 'semen_code')

@admin.register(PregnancyCheck)
class PregnancyCheckAdmin(admin.ModelAdmin):
    list_display = ('insemination', 'check_date', 'checked_by', 'result', 'pregnancy_months')
    list_filter = ('result', 'checked_by', 'check_date')
    search_fields = ('insemination__cow__chip',)
    autocomplete_fields = ['insemination']

@admin.register(HealthRecord)
class HealthRecordAdmin(admin.ModelAdmin):
    list_display = ('cattle', 'diagnosis', 'status', 'discovered_date', 'recovered_date')
    list_filter = ('status', 'discovered_date')
    search_fields = ('cattle__chip', 'diagnosis__name')

    def has_module_perms(self, request, app_label=None):
        return request.user.is_superuser or request.user.role in ('AD', 'ME')
    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser or request.user.role in ('AD', 'ME')
    def has_add_permission(self, request):
        return request.user.is_superuser or request.user.role in ('AD', 'ME')
    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser or request.user.role in ('AD', 'ME')
    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser or request.user.role in ('AD', 'ME')

class WeightLogResource(resources.ModelResource):
    cow    = fields.Field(column_name='чип',  attribute='cattle', widget=SafeForeignKeyWidget(Cow, 'chip'))
    weight = fields.Field(column_name='жин',  attribute='weight')
    date   = fields.Field(column_name='огноо', attribute='date_measured')

    class Meta:
        model = WeightLog
        fields = ('cow', 'weight', 'date')
        import_id_fields = ()
        skip_unchanged = True
        report_skipped = True

@admin.register(WeightLog)
class WeightLogAdmin(ImportExportModelAdmin):
    resource_class = WeightLogResource
    search_fields = ('cow__birk', 'cow__chip')

class WeightRecordAdmin(admin.ModelAdmin):
    list_display = ('cattle', 'weight', 'date_measured', 'get_growth_analysis')
    list_filter = ('date_measured',)
    
    def get_growth_analysis(self, obj):
        # Cow модел дээрх шинжилгээний логикийг энд харуулах
        return obj.cattle.get_analysis()
    get_growth_analysis.short_description = 'Шинжилгээ'

@admin.register(Herd)
class HerdAdmin(admin.ModelAdmin):
    list_display = ('name', 'location', 'active_cattle_count')
    search_fields = ('name',)

    _ACTIVE = ['хэвийн', 'хэвийн биш']

    def active_cattle_count(self, obj):
        return obj.cattle.filter(state__in=self._ACTIVE).count()
    active_cattle_count.short_description = 'Идэвхтэй мал'

    def _safe_delete(self, request, obj):
        from django.contrib import messages as m
        active = obj.cattle.filter(state__in=self._ACTIVE).count()
        if active > 0:
            self.message_user(request, f'"{obj.name}" суурьт {active} идэвхтэй мал байна — алгасав.', level=m.WARNING)
        else:
            obj.cattle.all().update(herd=None)
            obj.delete()

    def delete_model(self, request, obj):
        self._safe_delete(request, obj)

    def delete_queryset(self, request, queryset):
        for obj in queryset:
            self._safe_delete(request, obj)


admin.site.register(SireGroup)
admin.site.register(Breed)
admin.site.register(Color)


@admin.register(LivestockExit)
class LivestockExitAdmin(admin.ModelAdmin):
    list_display = ('document_no', 'cow', 'exit_type', 'date', 'approved_by_vet')
    list_filter = ('exit_type', 'date')
    search_fields = ('document_no', 'cow__chip')
    
    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser or request.user.role in ('AD', 'ME')
    def has_add_permission(self, request):
        return request.user.is_superuser or request.user.role in ('AD', 'ME')
    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser or request.user.role in ('AD', 'ME')
    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser or request.user.role in ('AD', 'ME')
    
def _vet_full_access(cls):
    """Малын эмч болон Админ бүрэн эрхтэй"""
    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser or request.user.role in ('AD', 'ME')
    def has_add_permission(self, request):
        return request.user.is_superuser or request.user.role in ('AD', 'ME')
    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser or request.user.role in ('AD', 'ME')
    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser or request.user.role in ('AD', 'ME')
    cls.has_view_permission   = has_view_permission
    cls.has_add_permission    = has_add_permission
    cls.has_change_permission = has_change_permission
    cls.has_delete_permission = has_delete_permission
    return cls

@_vet_full_access
@admin.register(Diagnosis)
class DiagnosisAdmin(admin.ModelAdmin):
    list_display = ('name', 'created_at')
    search_fields = ('name',)

@_vet_full_access
@admin.register(Vaccine)
class VaccineAdmin(admin.ModelAdmin):
    list_display = ('name', 'manufacturer')
    search_fields = ('name',)

@_vet_full_access
@admin.register(Parasite)
class ParasiteAdmin(admin.ModelAdmin):
    list_display = ('name', 'manufacturer')
    search_fields = ('name',)

@_vet_full_access
@admin.register(OtherAnimal)
class OtherAnimalAdmin(admin.ModelAdmin):
    list_display = ('species', 'tag_no', 'herd', 'breed', 'color', 'gender', 'birth_year', 'state')
    list_filter = ('species', 'gender', 'state', 'herd', 'breed')
    search_fields = ('tag_no',)


class HerdPregnancyColorInline(admin.TabularInline):
    model = HerdPregnancyColor
    extra = 1

@admin.register(HerdPregnancyColor)
class HerdPregnancyColorAdmin(admin.ModelAdmin):
    list_display = ('herd', 'month_from', 'month_to', 'color', 'label')
    list_filter = ('herd',)
