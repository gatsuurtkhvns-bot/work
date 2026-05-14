from django.db import models, transaction
from django.utils import timezone
from dateutil.relativedelta import relativedelta
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator
from django.contrib.auth.models import AbstractUser
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
import os
from datetime import date, timedelta
from PIL import Image

def _resize_image(path, max_size=1200, quality=85):
    try:
        img = Image.open(path)
        if img.width > max_size or img.height > max_size:
            img.thumbnail((max_size, max_size), Image.LANCZOS)
            img.save(path, 'JPEG', quality=quality)
    except Exception:
        pass

class Users(AbstractUser): # AbstractUser-аас удамшуулна
    user_permissions = models.ManyToManyField(
        'auth.Permission',
        related_name='cow_user_permissions_set', # Энэ нэрийг өөрчилж байна
        blank=True,
        help_text='Specific permissions for this user.',
        verbose_name='хэрэглэгч эрх зөвшөөрөл',
    )
    ROLE_ADMIN= 'AD'
    ROLE_MALCHIN= 'MA'
    ROLE_MALCHIN_TUSLAH= 'MAT'
    ROLE_MAL_ZUICH= 'MZ'
    ROLE_MAL_EMCH= 'ME'
    ROLE_TOO_BURTGEL= 'TB'
    ROLE_IN_CHOICES=[
        (ROLE_ADMIN, 'АДМИН'),
        (ROLE_MALCHIN, 'МАЛЧИН'),
        (ROLE_MALCHIN_TUSLAH, 'ТУСЛАХ МАЛЧИН'),
        (ROLE_MAL_ZUICH, 'МАЛ ЗҮЙЧ'),
        (ROLE_MAL_EMCH, 'МАЛЫН ЭМЧ'),
        (ROLE_TOO_BURTGEL, 'ТОО БҮРТГЭГЧ'),
    ]
    GENDER_CHOICES = [
        ('M', 'Эр'),
        ('F', 'Эм'),
    ]
    gender= models.CharField(max_length=1, choices = GENDER_CHOICES, default='M')
    birth_date = models.DateField(null=True, blank=True, verbose_name="Төрсөн огноо")
    role = models.CharField(max_length=4, choices = ROLE_IN_CHOICES, default=ROLE_MALCHIN)
    phone = models.CharField(max_length=20, blank=True, null=True)
    
    VET_ALLOWED_MODELS = {'vaccine', 'parasite', 'healthrecord', 'diagnosis', 'livestockexit', 'otheranimal'}

    def has_module_perms(self, app_label):
        if self.is_active and self.is_superuser:
            return True
        if self.is_active and self.role == 'ME':
            return app_label == 'cow'
        return super().has_module_perms(app_label)

    def has_perm(self, perm, obj=None):
        if self.is_active and self.is_superuser:
            return True
        if self.is_active and self.role == 'ME':
            parts = perm.split('.')
            if len(parts) == 2:
                action_model = parts[1]  # жишээ: 'view_healthrecord'
                if any(action_model.endswith(m) for m in self.VET_ALLOWED_MODELS):
                    return True
            return False
        return super().has_perm(perm, obj)

    class Meta:
        verbose_name = "Ажилчин"
        verbose_name_plural = "Бүртгэл Ажилчид"

    def __str__(self):
        return f"{self.username} - {self.get_role_display()}"

class AuditLog(models.Model):
    ACTION_CHOICES = [
        ('herd_move',      'Сүрэг шилжүүлсэн'),
        ('color_change',   'Зүс өөрчилсөн'),
        ('chip_change',    'Чип өөрчилсөн'),
        ('birk_change',    'Бирк өөрчилсөн'),
        ('vet_record',     'Эмнэлгийн бүртгэл'),
        ('exit',           'Хорогдол бүртгэсэн'),
        ('slaughter_plan', 'Нядалгаа/борлуулалт товлосон'),
        ('slaughter_done', 'Нядалгаа/борлуулалт хийгдсэн'),
    ]
    user       = models.ForeignKey('Users', on_delete=models.SET_NULL, null=True, related_name='audit_logs')
    action     = models.CharField(max_length=20, choices=ACTION_CHOICES)
    cow        = models.ForeignKey('Cow', on_delete=models.SET_NULL, null=True, blank=True, related_name='audit_logs')
    cow_repr   = models.CharField(max_length=100, blank=True)
    details    = models.TextField(blank=True)
    timestamp  = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']
        verbose_name = "Идэвхийн лог"
        verbose_name_plural = "Идэвхийн логууд"

    def __str__(self):
        return f"{self.timestamp:%Y-%m-%d %H:%M} | {self.user} | {self.get_action_display()} | {self.cow_repr}"

class Herd(models.Model):
    name = models.CharField(max_length=100, verbose_name="Суурийн нэр")
    location = models.CharField(max_length=200, verbose_name="Бэлчээр бүс", blank=True, null=True)
    description = models.TextField(blank=True, null=True, verbose_name="Тайлбар")
    herders = models.ManyToManyField(Users, related_name='herds', verbose_name="Хариуцсан малчид", blank=True)
    
    class Meta:
        verbose_name = "Суурь"
        verbose_name_plural = "Суурь зб"

    def __str__(self):
        return self.name
    
class OtherAnimal(models.Model):
    SPECIES_CHOICES = [
        ('хонь', 'Хонь'),
        ('ямаа', 'Ямаа'),
        ('морь', 'Морь'),
    ]
    STATE_CHOICES = [
        ('хэвийн',     'Хэвийн'),
        ('хэвийн биш', 'Хэвийн биш'),
        ('гарсан',     'Гарсан'),
    ]
    GENDER_CHOICES = [('эр', 'Эр'), ('эм', 'Эм')]

    species    = models.CharField(max_length=10, choices=SPECIES_CHOICES, verbose_name="Малын төрөл")
    tag_no     = models.CharField(max_length=30, verbose_name="Дугаар")
    herd       = models.ForeignKey('Herd', on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name='other_animals', verbose_name="Суурь")
    breed      = models.ForeignKey('Breed', on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name='other_animals', verbose_name="Үүлдэр")
    color      = models.ForeignKey('Color', on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name='other_animals', verbose_name="Зүс")
    gender     = models.CharField(max_length=5, choices=GENDER_CHOICES, default='эм', verbose_name="Хүйс")
    birth_year = models.PositiveIntegerField(null=True, blank=True, verbose_name="Төрсөн жил")
    state      = models.CharField(max_length=20, choices=STATE_CHOICES, default='хэвийн', verbose_name="Төлөв")

    class Meta:
        verbose_name = "Бусад мал"
        verbose_name_plural = "Бусад малын бүртгэл"
        ordering = ['species', 'tag_no']

    def __str__(self):
        return f"{self.get_species_display()} — {self.tag_no}"


class HerdPregnancyColor(models.Model):
    herd       = models.ForeignKey(Herd, on_delete=models.CASCADE, related_name='pregnancy_colors',
                                   verbose_name="Суурь")
    month_from = models.PositiveSmallIntegerField(verbose_name="Сараас (≥)")
    month_to   = models.PositiveSmallIntegerField(verbose_name="Сар хүртэл (<)")
    color      = models.CharField(max_length=7, verbose_name="Өнгө (hex)")   # #RRGGBB
    label      = models.CharField(max_length=50, blank=True, verbose_name="Нэр")

    class Meta:
        ordering = ['herd', 'month_from']
        verbose_name = "Суурийн жирэмсний өнгө"
        verbose_name_plural = "Суурийн жирэмсний өнгө зб"

    def __str__(self):
        return f"{self.herd} | {self.month_from}–{self.month_to} сар | {self.color}"


class SireGroupMembership(models.Model):
    sire_group = models.ForeignKey('SireGroup', on_delete=models.CASCADE, related_name='memberships')
    bull       = models.ForeignKey('Cow', on_delete=models.CASCADE, related_name='memberships')
    joined_at  = models.DateTimeField(auto_now_add=True, verbose_name="Сүрэгт орсон огноо")

    class Meta:
        unique_together = ('sire_group', 'bull')
        ordering = ['-joined_at']
        verbose_name = "Бухын сүргийн гишүүнчлэл"

class SireGroup(models.Model):
    name = models.CharField(max_length=100, verbose_name="Бухын сүргийн нэр")
    bulls = models.ManyToManyField(
        'Cow',
        through='SireGroupMembership',
        limit_choices_to={'gender': 'Эр'},
        related_name='sire_groups'
    )
    description = models.TextField(blank=True)

    class Meta:
        verbose_name = "Бух сүрэг"
        verbose_name_plural = "Бух сүрэг зб"

    def __str__(self):
        return self.name    
    
class Breed(models.Model):
    name = models.CharField(max_length=100, verbose_name="Үүлдрийн нэр")
    origin = models.CharField(max_length=100, verbose_name="Гарал үүсэл")
    description = models.TextField(blank=True)
    class Meta:
        verbose_name = "Үүлдэр"
        verbose_name_plural = "Бүртгэл Үүлдэр"
    def __str__(self):
        return self.name
    
class Color(models.Model):
    name = models.CharField(max_length=100, verbose_name="Зүсний нэр")
    description = models.TextField(blank=True, verbose_name="Тайлбар")
    
    class Meta:
        verbose_name = "Малын зүс"
        verbose_name_plural = "Бүртгэл Малын зүс"

    def __str__(self):
        return self.name
    
class Cow(models.Model):
    GENDER_CHOICES = [
        ('Эр', 'эр'),
        ('Эм', 'эм'),
    ]
    STATE1 = 'хэвийн'
    STATE2 = 'хэвийн биш'
    STATE3 = 'гарсан'
    STATE_IN_CHOICES=[
        (STATE1, 'Хэвийн'),
        (STATE2, 'Хэвийн биш'),
        (STATE3, 'Гарсан'),
    ]

    chip = models.CharField(max_length=20, null=True, blank=True, verbose_name="Чип")
    birth_date = models.DateField(null=True, blank=True, verbose_name="Төрсөн огноо")
    birk = models.CharField(max_length=20, null=True, blank=True, verbose_name="Бирк")
    gender= models.CharField(max_length=2, choices = GENDER_CHOICES, default='Эм', verbose_name="Хүйс")
    state = models.CharField(max_length=10, choices = STATE_IN_CHOICES, default=STATE1, verbose_name="Төлөв")
    picture =  models.ImageField(upload_to='livestock_images/', null=True, blank=True, verbose_name="Зураг")
    last_update = models.DateTimeField(auto_now=True, null=True, verbose_name="Сүүлд өөрчилсөн огноо")
    
    # Өөртэй нь холбох хэсэг (Self-referential ForeignKey)
    mother = models.ForeignKey(
        'self', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='calves_from_mother',
        verbose_name="Эх үнээ"
    )

    # Хэрэв эцэг нь тодорхойгүй, бүлэг бухнаас гарсан бол (Байгалийн сүрэг)
    sire_group = models.ForeignKey(
        'SireGroup',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='calves',
        verbose_name="Эцэг бухын сүрэг"
    )
    sire = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        limit_choices_to={'gender': 'Эр'},
        related_name='offspring',
        verbose_name="Аав бух (тодорхой)"
    )

    # Хэрэв зохиомол хээлтүүлэг бол (Үрийн мэдээлэл хадгалах)
    semen_id = models.CharField(
        max_length=100, 
        null=True, 
        blank=True, 
        verbose_name="Үрийн код (Зохиомол)"
    )

    # Хээлтүүлгийн төрлийг тодорхойлох (Шүүлтүүр хийхэд хэрэгтэй)
    BREEDING_METHODS = [
        ('NAT', 'Байгалийн'),
        ('AI', 'Зохиомол'),
    ]
    breeding_method = models.CharField(
        max_length=3,
        choices=BREEDING_METHODS,
        default='NAT',
        verbose_name="Хээлтүүлгийн арга"
    )

    MALE_PURPOSE_CHOICES = [
        ('undecided', 'Шийдэгдээгүй'),
        ('bull',      'Үржүүлгийн бух'),
        ('castrated', 'Засагдсан'),
        ('slaughter', 'Нядалгааны зориулалт'),
    ]
    male_purpose = models.CharField(
        max_length=10,
        choices=MALE_PURPOSE_CHOICES,
        default='undecided',
        verbose_name="Эр малын зориулалт"
    )

    class Meta:
        verbose_name = "Үхэр"
        verbose_name_plural = "Бүртгэл Үхэр"
        constraints = [
            models.UniqueConstraint(
                fields=['chip', 'birk'], 
                name='unique_chip_birk_combo'
            )
        ]

    @property
    def age_display(self):
        if not self.birth_date:
            return "Тодорхойгүй" 
        
        today = timezone.now().date()
        diff = relativedelta(today, self.birth_date)
        
        if diff.years > 0:
            return f"{diff.years} нас {diff.months} сар"
        else:
            return f"{diff.months} сар"

    @property
    def age_in_months(self):
        if not self.birth_date:
            return 0
        today = timezone.now().date()
        diff = relativedelta(today, self.birth_date)
        return diff.years * 12 + diff.months
    
    @property
    def latest_weight(self):
        """Хамгийн сүүлд хэмжигдсэн жинг буцаана"""
        last_record = self.weights.first()
        return f"{last_record.weight} кг" if last_record else "Хэмжилтгүй"

    @property
    def is_pregnant(self):
        # Хамгийн сүүлийн ЭЕРЭГ гарсан хээлтүүлгийг авна
        last_pos = self.inseminations.filter(result='Эерэг').order_by('-date').first()
        if last_pos:
            # Хэрэв хээлтүүлснээс хойш 285 хоног (9.5 сар) өнгөрөөгүй бол хээлтэй гэж үзнэ
            pregnancy_duration = timedelta(days=285)
            if timezone.now().date() <= last_pos.date + pregnancy_duration:
                return True
        return False

    @property
    def is_mother(self):
        # Энэ үхэр өөр ямар нэг үхрийн эх (mother) болсон эсэхийг шалгах
        return Cow.objects.filter(mother=self).exists()
        
    # Хадгалах үеийн логик (Override Save Method)
    def save(self, *args, **kwargs):
        # Зөвхөн шинээр тугал (бичлэг) үүсэж байгаа үед ажиллана
        if not self.pk and self.mother:
            last_insemination = self.mother.inseminations.order_by('-date').first()
            if last_insemination:
                if last_insemination.insemination_type == 'ai':
                    self.breeding_method = 'AI'
                    self.semen_id = last_insemination.semen_code
                    self.sire_group = None
                else:
                    self.breeding_method = 'NAT'
                    self.sire_group = last_insemination.sire_group
                    self.semen_id = None

        # Эцэг бух тодорхой байвал түүний хамгийн сүүлд бүртгэгдсэн сүргийг оноох
        if self.sire_id:
            latest_membership = SireGroupMembership.objects.filter(
                bull_id=self.sire_id
            ).order_by('-joined_at').first()
            if latest_membership:
                self.sire_group = latest_membership.sire_group

        super().save(*args, **kwargs)
        if self.picture:
            _resize_image(self.picture.path)

    herd = models.ForeignKey('Herd', on_delete=models.PROTECT, related_name='cattle', verbose_name="Харьяалагдах суурь", null=True)
    breed = models.ForeignKey('Breed', on_delete=models.PROTECT, verbose_name="Үүлдэр", null=True)
    color = models.ForeignKey('Color', on_delete=models.PROTECT, verbose_name="Малын зүс", null=True)
    
    @property
    def is_currently_sick(self):
        # Хамгийн сүүлийн эрүүл мэндийн бүртгэл нь 'sick' эсвэл 'treating' байгаа эсэхийг шалгана
        last_record = self.health_history.last()
        if last_record and last_record.status in ['sick', 'treating', 'quarantine']:
            return True
        return False

    def __str__(self):
        return str(self.chip)
    
    def get_analysis(self): 
        logs = self.weights.all()[:2]
        if logs.count() < 2:
            return "Мэдээлэл дутуу"
        current_weight = logs[0].weight
        previous_weight = logs[1].weight
        weight_diff = current_weight - previous_weight
        
        if weight_diff < 0:
            return f"⚠️ АНХААР: Жин {abs(weight_diff)}кг хасагдсан!"
        if current_weight >= Decimal('350.00'):
            return "✅ МАХЛАХ БОЛОМЖТОЙ"
        return "📈 ӨСӨЛТ ХЭВИЙН"
    
class IDHistory(models.Model):
    cow = models.ForeignKey('Cow', on_delete=models.CASCADE, related_name='id_history')
    old_birk = models.CharField(max_length=50, verbose_name="Хуучин Бирк")
    old_chip = models.CharField(max_length=50, null=True, blank=True, verbose_name="Хуучин Чип")
    change_date = models.DateTimeField(auto_now_add=True, verbose_name="Солигдсон огноо")
    reason = models.CharField(max_length=255, verbose_name="Шалтгаан")
    changed_by = models.ForeignKey('Users', on_delete=models.SET_NULL, null=True, verbose_name="Бүртгэсэн ажилтан")

    class Meta:
        verbose_name = "Дугаар солилтын түүх"
        verbose_name_plural = "Дугаар солилтын түүхүүд"

class BreedingWorker(models.Model):
    name  = models.CharField(max_length=100, verbose_name="Нэр")
    phone = models.CharField(max_length=20, blank=True, verbose_name="Утас")
    note  = models.CharField(max_length=255, blank=True, verbose_name="Тэмдэглэл")

    class Meta:
        verbose_name = "Хээлийн ажилтан"
        verbose_name_plural = "Хээлийн ажилтнууд"

    def __str__(self):
        return self.name


class Insemination(models.Model):
    TYPE_CHOICES = [('natural', 'Байгалийн'), ('ai', 'Зохиомол')]
    cow = models.ForeignKey('Cow', on_delete=models.CASCADE, related_name='inseminations', limit_choices_to={'gender': 'эм'}, verbose_name="Үнээ")
    insemination_type = models.CharField(max_length=10, choices=TYPE_CHOICES, verbose_name="Хээлтүүлгийн төрөл")
    date = models.DateField(verbose_name="Хээлтүүлсэн огноо")
    performed_by = models.ForeignKey('BreedingWorker', on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Хээлийн ажилтан")
    sire_group = models.ForeignKey('SireGroup', on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Бухын сүрэг")
    semen_code = models.CharField(max_length=100, blank=True, null=True, verbose_name="Үрийн код / бухын чип")
    source_company = models.CharField(max_length=100, blank=True, null=True, verbose_name="Компани")
    result = models.CharField(
        max_length=20,
        choices=[('Хүлээгдэж буй', 'Хүлээгдэж буй'), ('Эерэг', 'Эерэг'), ('Сөрөг', 'Сөрөг')],
        default='Хүлээгдэж буй',
        verbose_name="Үр дүн"
    )

    class Meta:
        verbose_name = "Хээлтүүлэг"
        verbose_name_plural = "Хээлтүүлэг бүртгэл"

    def clean(self):
        if self.insemination_type == 'ai' and self.sire_group:
            raise ValidationError("Зохиомол хээлтүүлэгт сүрэг сонгохгүй.")
        if self.insemination_type == 'natural' and not self.sire_group:
            raise ValidationError("Байгалийн хээлтүүлэгт сүрэг заавал сонгоно.")

    def __str__(self):
        return f"{self.cow.chip} - {self.get_insemination_type_display()}"


class PregnancyCheck(models.Model):
    insemination = models.ForeignKey(Insemination, on_delete=models.CASCADE, related_name='pregnancy_checks', verbose_name="Хээлтүүлэг")
    checked_by   = models.ForeignKey('BreedingWorker', on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Шалгасан ажилтан")
    check_date   = models.DateField(verbose_name="Шалгасан огноо")
    result       = models.CharField(
        max_length=20,
        choices=[('Хүлээгдэж буй', 'Хүлээгдэж буй'), ('Эерэг', 'Эерэг'), ('Сөрөг', 'Сөрөг')],
        verbose_name="Үр дүн"
    )
    pregnancy_months = models.PositiveSmallIntegerField(null=True, blank=True, verbose_name="Хээлийн сар",
        validators=[MaxValueValidator(12)])
    vet_instruction  = models.TextField(blank=True, verbose_name="Малын эмчид өгөх зааварчилгаа")

    class Meta:
        verbose_name = "Хээл шалгалт"
        verbose_name_plural = "Хээл шалгалтын бүртгэл"
        ordering = ['-check_date']

    def __str__(self):
        return f"{self.insemination.cow.chip} - {self.check_date} - {self.result}"

class Diagnosis(models.Model):
    name = models.CharField(max_length=200, verbose_name="Оношийн нэр")
    description = models.TextField(blank=True, null=True, verbose_name="Тайлбар")
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        verbose_name = "Онош"
        verbose_name_plural = "Өвчлөлийн онош"
    def __str__(self):
        return self.name

class Vaccine(models.Model):
    name = models.CharField(max_length=200, verbose_name="Вакцины нэр")
    manufacturer = models.CharField(max_length=200, blank=True, verbose_name="Үйлдвэрлэгч")
    dosage_info = models.TextField(blank=True, verbose_name="Тунгийн заавар")
    class Meta:
        verbose_name = "Вакцин"
        verbose_name_plural = "Вакцин"
    def __str__(self):
        return self.name
    
class VaccinationRecord(models.Model):
    """
    Вакцины бүртгэл — HealthRecord-оос тусдаа хүснэгт.
    Вакцин нь өвчлөл биш тул status талбар шаардлагагүй.
    """
    cattle        = models.ForeignKey('Cow', on_delete=models.CASCADE, null=True, blank=True,
                                      related_name='vaccinations', verbose_name="Үхэр")
    other_animal  = models.ForeignKey(OtherAnimal, on_delete=models.CASCADE, null=True, blank=True,
                                      related_name='vaccinations', verbose_name="Бусад мал")
    vaccine       = models.ForeignKey(Vaccine, on_delete=models.PROTECT,
                                      verbose_name="Вакцин")
    vaccinated_date = models.DateField(default=timezone.now, verbose_name="Вакцин хийсэн огноо")
    dose          = models.CharField(max_length=100, blank=True, verbose_name="Тун")
    vet_notes     = models.TextField(blank=True, verbose_name="Эмчийн тэмдэглэл")
    recorded_by   = models.ForeignKey('Users', on_delete=models.SET_NULL,
                                      null=True, blank=True, related_name='vaccinations_recorded',
                                      verbose_name="Бүртгэсэн эмч")

    class Meta:
        verbose_name = "Вакцины бүртгэл"
        verbose_name_plural = "Вакцины бүртгэлүүд"
        ordering = ['-vaccinated_date']

    def __str__(self):
        return f"{self.cattle.chip if self.cattle else self.other_animal} — {self.vaccine.name} ({self.vaccinated_date})"
    
class Parasite(models.Model):
    name = models.CharField(max_length=200, verbose_name="Туулганы нэр")
    manufacturer = models.CharField(max_length=200, blank=True, verbose_name="Үйлдвэрлэгч")
    dosage_info = models.TextField(blank=True, verbose_name="Тунгийн заавар")
    class Meta:
        verbose_name = "Туулга"
        verbose_name_plural = "Туулга"
    def __str__(self):
        return self.name
    
class ParasiteRecord(models.Model):
    cattle       = models.ForeignKey('Cow', on_delete=models.CASCADE, null=True, blank=True,
                                     related_name='parasitetreats', verbose_name="Үхэр")
    other_animal = models.ForeignKey(OtherAnimal, on_delete=models.CASCADE, null=True, blank=True,
                                     related_name='parasitetreats', verbose_name="Бусад мал")
    drug_name = models.ForeignKey(Parasite, on_delete=models.PROTECT,
                                      verbose_name="Туулга")
    treated_date = models.DateField(default=timezone.now, verbose_name="Туулга хийсэн огноо")
    next_due_date = models.DateField(default=timezone.now, verbose_name="Вакцин хийсэн огноо")
    dose          = models.CharField(max_length=100, blank=True, verbose_name="Тун")
    vet_notes     = models.TextField(blank=True, verbose_name="Эмчийн тэмдэглэл")
    recorded_by   = models.ForeignKey('Users', on_delete=models.SET_NULL,
                                      null=True, blank=True, related_name='parasitetreats_recorded',
                                      verbose_name="Бүртгэсэн эмч")

    class Meta:
        verbose_name = "Туулга хийсэн бүртгэл"
        verbose_name_plural = "Туулга хийсэн бүртгэлүүд"
        ordering = ['-treated_date']

    def __str__(self):
        return f"{self.cattle.chip if self.cattle else self.other_animal} — {self.drug_name.name} ({self.treated_date})"

class HealthRecord(models.Model):
    """
    Зөвхөн өвчлөл / эмчилгээний бүртгэл.
    - vaccine талбар энд байхгүй (VaccinationRecord-д шилжсэн)
    - 'died' статус байхгүй: малын үхэл LivestockExit-д бүртгэгдэнэ
    """
    STATUS_CHOICES = [
        ('sick',       'Өвчтэй'),
        ('treating',   'Эмчилгээ хийгдэж буй'),
        ('recovered',  'Эдгэрсэн'),
        ('quarantine', 'Тусгаарласан'),
    ]

    cattle       = models.ForeignKey('Cow', on_delete=models.CASCADE, null=True, blank=True,
                                     related_name='health_history', verbose_name="Үхэр")
    other_animal = models.ForeignKey(OtherAnimal, on_delete=models.CASCADE, null=True, blank=True,
                                     related_name='health_records', verbose_name="Бусад мал")
    diagnosis = models.ForeignKey(Diagnosis, on_delete=models.PROTECT, null=True, blank=True, verbose_name="Онош")
    symptoms = models.TextField(verbose_name="Шинж тэмдэг", blank=True)
    treatment = models.TextField(verbose_name="Хийгдэж буй эмчилгээ", blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='treating', verbose_name="Төлөв")
    vet_notes = models.TextField(verbose_name="Эмчийн тэмдэглэл", blank=True)
    discovered_date = models.DateField(default=timezone.now, verbose_name="Илэрсэн огноо")
    recovered_date  = models.DateField(null=True, blank=True, verbose_name="Эдгэрсэн огноо")
    follow_up_date  = models.DateField(null=True, blank=True, verbose_name="Дахин үзлэгийн огноо")

    class Meta:
        verbose_name = "Эрүүл мэндийн бүртгэл"
        verbose_name_plural = "Эрүүл мэндийн бүртгэлүүд"
        ordering = ['-discovered_date']

    def __str__(self):
        animal = str(self.cattle.chip if self.cattle else self.other_animal)
        return f"{animal} - {self.diagnosis} ({self.get_status_display()})"

def get_upload_path(instance, filename):
    r = instance.record
    prefix = f'cow_{r.cattle.id}' if r.cattle else f'other_{r.other_animal.id}'
    return os.path.join('health_records', prefix, f'record_{r.id}', filename)

class HealthRecordImage(models.Model):
    record = models.ForeignKey(HealthRecord, related_name='health_images', on_delete=models.CASCADE)
    image = models.ImageField(upload_to=get_upload_path)
    caption = models.CharField(max_length=255, null=True, blank=True, verbose_name="Зургийн тайлбар")

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.image:
            _resize_image(self.image.path)
    
class WeightLog(models.Model):
    cattle = models.ForeignKey('Cow', on_delete=models.CASCADE, related_name='weights', verbose_name="Чип №")
    weight = models.DecimalField(max_digits=6, decimal_places=2, verbose_name="Жин (кг)")
    date_measured = models.DateField(default=date.today, verbose_name="Хэмжсэн огноо")
    
    # Жин хэмжих үеийн нөхцөл байдал
    note = models.CharField(max_length=255, blank=True, verbose_name="Тэмдэглэл (Тэжээл нэмсэн, вакцин г.м)")

    class Meta:
        verbose_name = "Малын жин бүртгэл"
        verbose_name_plural = "Малын жин бүртгэлүүд"
        ordering = ['-date_measured'] # Хамгийн сүүлийн жинг эхэнд харуулна

    def __str__(self):
        return f"{self.cattle.chip}: {self.weight}kg ({self.date_measured})" 
        
class HerdMovement(models.Model):
    cow = models.ForeignKey(Cow, on_delete=models.CASCADE, verbose_name="Мал")
    from_herd = models.ForeignKey(Herd, on_delete=models.SET_NULL, null=True, related_name="from_herd")
    to_herd = models.ForeignKey(Herd, on_delete=models.SET_NULL, null=True, related_name="to_herd")
    date_changed = models.DateTimeField(auto_now_add=True, verbose_name="Шилжсэн огноо")

    def __str__(self):
        return f"{self.cow.chip} : {self.from_herd} -> {self.to_herd}"

class LivestockExit(models.Model):
    EXIT_TYPES = [
        ('DEATH',     'Хорогдол (Үхсэн)'),
        ('SLAUGHTER', 'Нядалгаа (Махны үйлдвэр)'),
        ('SALE',      'Борлуулалт'),
        ('LOST',      'Гээгдсэн'),
    ]

    cow = models.OneToOneField('Cow', on_delete=models.CASCADE, related_name='exit_record')
    exit_type = models.CharField(max_length=20, choices=EXIT_TYPES, verbose_name="Хорогдлын төрөл")
    date = models.DateField(default=timezone.now, verbose_name="Огноо")
    reason = models.TextField(verbose_name="Шалтгаан/Онош", help_text="Журмын дагуу малын эмчийн оношийг бичнэ")
    
    # Журмын дагуу акт үйлдсэн комисс эсвэл хариуцсан хүмүүс
    approved_by_vet = models.ForeignKey('Users', on_delete=models.SET_NULL, null=True, 
                                        related_name='approved_exits', verbose_name="Малын эмч")
    witness_malchin = models.ForeignKey('Users', on_delete=models.SET_NULL, null=True, 
                                        related_name='witnessed_exits', verbose_name="Хариуцсан малчин")
    
    document_no = models.CharField(max_length=50, unique=True, verbose_name="Актны дугаар")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Малын хорогдлын акт"
        verbose_name_plural = "Малын хорогдлын актууд"

    def save(self, *args, **kwargs):
        self.cow.state = 'гарсан'
        self.cow.save()
        super().save(*args, **kwargs)    

def get_img_upload_path(instance, filename):
    # instance нь HealthRecordImage-ийн объект байна
    cow_id = instance.record.cow.id
    record_id = instance.record.id
    # Зам: exits/cow_12/record_45/image_name.jpg
    return os.path.join('exits', f'cow_{cow_id}', f'record_{record_id}', filename) 

class LivestockExitImage(models.Model):
    record  = models.ForeignKey(LivestockExit, related_name='exit_images', on_delete=models.CASCADE)
    image = models.ImageField(upload_to=get_img_upload_path)
    caption = models.CharField(max_length=255, null=True, blank=True, verbose_name="Зургийн тайлбар")

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.image:
            _resize_image(self.image.path)

# Шинэ Тугаллалтын хүснэгт
class CalvingRecord(models.Model):
    # Аль үржүүлгийн үр дүн бэ гэдгийг холбоно
    breeding_event = models.OneToOneField(Insemination, on_delete=models.SET_NULL, null=True, related_name='calving')
    mother = models.ForeignKey(Cow, on_delete=models.CASCADE, related_name='calvings')
    calving_date = models.DateField()
    status = models.CharField(choices=[('success', 'Амжилттай'), ('miscarriage', 'Хээл хаясан')], max_length=25,)

class SlaughterSalePlan(models.Model):
    ACTION_CHOICES = [
        ('SLAUGHTER', 'Төхөөрөх'),
        ('LIVE_SALE',  'Амьдаар борлуулах'),
    ]
    STATUS_CHOICES = [
        ('planned',   'Товлосон'),
        ('done',      'Хийгдсэн'),
        ('cancelled', 'Цуцалсан'),
    ]

    cow            = models.ForeignKey('Cow', on_delete=models.CASCADE, related_name='slaughter_plans', verbose_name="Мал")
    action_type    = models.CharField(max_length=20, choices=ACTION_CHOICES, verbose_name="Үйлдлийн төрөл")
    scheduled_date = models.DateField(verbose_name="Товлосон огноо")
    actual_date    = models.DateField(null=True, blank=True, verbose_name="Хийгдсэн огноо")
    status         = models.CharField(max_length=20, choices=STATUS_CHOICES, default='planned', verbose_name="Төлөв")
    price          = models.DecimalField(max_digits=12, decimal_places=0, null=True, blank=True, verbose_name="Үнэ (₮)")
    notes          = models.TextField(blank=True, verbose_name="Тэмдэглэл")
    created_by     = models.ForeignKey('Users', on_delete=models.SET_NULL, null=True, related_name='slaughter_plans')
    created_at     = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Нядалгаа/Борлуулалтын төлөвлөгөө"
        verbose_name_plural = "Нядалгаа/Борлуулалтын төлөвлөгөөнүүд"
        ordering = ['-scheduled_date', '-created_at']

    def __str__(self):
        return f"{self.cow.chip} — {self.get_action_type_display()} ({self.scheduled_date})"


@receiver(post_save, sender=HealthRecord)
def handle_cow_status_on_health_record(sender, instance, **kwargs):
    """
    HealthRecord хадгалагдах бүрт малын үндсэн төлөвийг (Cow.state) шинэчилнэ.
    Үхлийг энд бүртгэхгүй — LivestockExit дээр хийгдэнэ.
    """
    cow_obj = instance.cattle
    if cow_obj is None:
        return  # other_animal-ийн бүртгэл — Cow.state өөрчлөхгүй

    if instance.status == 'recovered':
        # Өөр идэвхтэй өвчин байгаа эсэхийг шалгана
        active_illness = HealthRecord.objects.filter(
            cattle=cow_obj, 
            status__in=['sick', 'treating', 'quarantine']
        ).exclude(id=instance.id).exists()
        
        if not active_illness and cow_obj.state != 'гарсан':
            cow_obj.state = 'хэвийн'
            cow_obj.save()

    elif instance.status in ['sick', 'treating', 'quarantine']:
        if cow_obj.state not in ['хэвийн биш', 'гарсан']:
            cow_obj.state = 'хэвийн биш'
            cow_obj.save()


def _delete_file(path):
    if path and os.path.isfile(path):
        os.remove(path)

@receiver(post_delete, sender=Cow)
def cow_delete_picture(sender, instance, **kwargs):
    if instance.picture:
        _delete_file(instance.picture.path)

@receiver(post_delete, sender=HealthRecordImage)
def health_image_delete(sender, instance, **kwargs):
    if instance.image:
        _delete_file(instance.image.path)

@receiver(post_delete, sender=LivestockExitImage)
def exit_image_delete(sender, instance, **kwargs):
    if instance.image:
        _delete_file(instance.image.path)

