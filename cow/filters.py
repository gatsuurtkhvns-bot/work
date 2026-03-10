import django_filters
from .models import Cow, WeightLog
from django.db.models import F, Q, Max, OuterRef, Subquery
from datetime import date, timedelta
from dateutil.relativedelta import relativedelta
from django.utils import timezone

class CowFilter(django_filters.FilterSet):
    # 1. Насаар шүүх (Хэрэглэгч тоо бичихэд birthday-ээр нь тооцож шүүнэ)
    age = django_filters.NumberFilter(
        method='filter_by_age', 
        label="Нас",
        widget=django_filters.widgets.forms.Select(choices=[
            ('', 'Бүгд'),
            (0, 'Тугал 0-0.8 сар'),
            (1, 'Бяруу 0.8-18 сар'),
            (2, 'Шүдлэн 18-24 сар'),
            (3, 'Үнээ 36 сараас дээш'),
            (4, 'Бух 36 сараас дээш'),
        ])
    )
    
    # 2. Хээлтэй эсэхээр шүүх (Insemination-тай холбогдсон эсэхийг шалгана)
    is_pregnant = django_filters.BooleanFilter(
        method='filter_by_pregnancy', 
        label="Хээлтэй эсэх",
        widget=django_filters.widgets.forms.Select(choices=[
            ('', 'Бүгд'),
            (True, 'Тийм'),
            (False, 'Үгүй'),
        ])
    )

    gender = django_filters.ChoiceFilter(
        choices=Cow.GENDER_CHOICES, 
        method='filter_gender_case_insensitive',
        label='Хүйс'
    )

    no_birk = django_filters.BooleanFilter(
        method='filter_no_birk',
        label="Биркгүй мал",
        widget=django_filters.widgets.forms.CheckboxInput(attrs={'class': 'w-4 h-4 text-blue-600 bg-gray-100 border-gray-300 rounded focus:ring-blue-500 focus:ring-2 cursor-pointer'})
    )

    # 'chip' гэж нэрлэж өгснөөр HTML дээр {{ filter.form.chip }} гэж дуудаж болно
    chip = django_filters.CharFilter(
        field_name='chip', 
        lookup_expr='icontains', 
        label="Чипний дугаар",
        widget=django_filters.widgets.forms.TextInput(attrs={'class': 'rounded-lg border w-full','placeholder': 'Чипээр хайх ...'})
    )
    
    # Биркийг бас ингэж нэмбэл зөв харагдана
    birk = django_filters.CharFilter(
        field_name='birk', 
        lookup_expr='icontains', 
        label="Биркний дугаар",
        widget=django_filters.widgets.forms.TextInput(attrs={'class': 'rounded-lg border w-full', 'placeholder': 'Биркээр хайх ...'})
    )

    # Махлах боломжтой эсэхийг шүүх сонголт
    can_slaughter = django_filters.ChoiceFilter(
        choices=[('yes', '✅ Тийм ')],
        method='filter_can_slaughter',
        label='Махлах боломжтой'
    )

    barren_cows = django_filters.ChoiceFilter(
        choices=[('yes', '⚠️ 36сартай+')],
        method='filter_barren_cows',
        label='Сувай үнээ'
    )

    with_mother_in_herd = django_filters.ChoiceFilter(
        choices=[('yes', '✅ Тийм')],
        method='filter_with_mother',
        label='Тугалын байршил'
    )

    class Meta:
        model = Cow
        # Зөвхөн Cow модель дээр чинь бодитоор байгаа талбарууд
        fields = {
            'herd': ['exact'],      # Сүрэг (Dropdown)
            'breed': ['exact'], 
            # 'gender': ['icontains'],    # Хүйс (Dropdown)
            # 'chip': ['icontains'],
            # 'birk': ['icontains'],
            
        }

    # Биркгүй мал шүүх логик
    def filter_no_birk(self, queryset, name, value):
        if value:
            # birk талбар NULL эсвэл хоосон текст ('') байхыг шүүнэ
            return queryset.filter(Q(birk__isnull=True) | Q(birk=''))
        return queryset

    # Нас тооцох логик
    def filter_by_age(self, queryset, name, value):
        # value хоосон текст эсвэл None бол шүүлтүүр хийхгүй бүгдийг буцаана
        if value == '' or value is None:
            return queryset
            
        today = date.today()
        val = int(value)

        # 1. Тугал (0-8 сар)
        if val == 0:
            return queryset.filter(birth_date__gte=today - relativedelta(months=8))
            
        # 2. Бяруу (9-18 сар)
        elif val == 1:
            return queryset.filter(
                birth_date__gte=today - relativedelta(months=18),
                birth_date__lt=today - relativedelta(months=8)
            )
            
        # 3. Шүдлэн (19-24 сар)
        elif val == 2:
            return queryset.filter(
                birth_date__gte=today - relativedelta(months=24),
                birth_date__lt=today - relativedelta(months=18)
            )

        # 4. Үнээ 36+ сар (Энд хүйсийг шүүхгүй, зөвхөн огноогоор шүүнэ)
        elif val == 3:
            return queryset.filter(birth_date__lte=today - relativedelta(months=36))

        # 5. Бух 36+ сар (Энд хүйсийг шүүхгүй, зөвхөн огноогоор шүүнэ)
        elif val == 4:
            return queryset.filter(birth_date__lte=today - relativedelta(months=36))

        return queryset

    # Хээлтэй эсэхийг Insemination модель руу хандаж шүүх логик
    def filter_by_pregnancy(self, queryset, name, value):
        if value is True:
            # Хээлтүүлгийн бүртгэл байгаа үхэр
            return queryset.filter(inseminations__isnull=False).distinct()
        elif value is False:
            # Хээлтүүлгийн бүртгэл байхгүй үхэр
            return queryset.filter(inseminations__isnull=True)
        return queryset

    def filter_gender_case_insensitive(self, queryset, name, value):
        if value:
            # __iexact нь "Эм", "эм", "ЭМ" бүгдийг нь олно
            return queryset.filter(gender__iexact=value)
        return queryset
    
    def filter_can_slaughter(self, queryset, name, value):
        if value == 'yes':
            # 1. Сүүлийн жинг олох дэд асуулга (Subquery) бэлдэнэ
            latest_weight_subquery = WeightLog.objects.filter(
                cattle=OuterRef('pk')
            ).order_by('-date_measured').values('weight')[:1]

            # 2. Queryset-дээ түр зуур 'last_weight' гэсэн багана нэмээд, 
            # тэр нь 350-аас их байхыг шүүнэ.
            return queryset.annotate(
                last_weight=Subquery(latest_weight_subquery)
            ).filter(last_weight__gte=350)
            
        return queryset

    def filter_barren_cows(self, queryset, name, value):
        if value == 'yes':
            today = timezone.now().date()
            two_years_ago = today - timedelta(days=730)
            three_years_ago = today - timedelta(days=1095) # 36 сар

            # 1. Нас нь 36 сараас дээш (төрсөн огноо нь 3 жилийн өмнөхөөс бага)
            # 2. Хүйс нь эм
            qs = queryset.filter(gender='Эм', birth_date__lte=three_years_ago)

            # 3. Сүүлийн тугалын төрсөн огноог нэмж тооцох
            qs = qs.annotate(
                last_calf_birth=Max('calves_from_mother__birth_date')
            )

            # Шүүлтүүр: Сүүлийн тугал нь 2 жилийн өмнө төрсөн буюу огт тугаллаж байгаагүй
            return qs.filter(
                Q(last_calf_birth__lt=two_years_ago) | Q(last_calf_birth__isnull=True)
            )
        return queryset

    def filter_with_mother(self, queryset, name, value):
        if value == 'yes':
            # Энд байгаа логик: 
            # 1. Тугалын 'mother' талбар хоосон биш байх ёстой
            # 2. Тугалын 'herd_id' нь түүний эхийн 'herd_id'-тэй тэнцүү байх ёстой
            return queryset.filter(
                mother__isnull=False, 
                herd_id=F('mother__herd_id')
            )
        return queryset
    
    def __init__(self, *args, **kwargs):
        # exclude_fields гэсэн түлхүүр үгийг салгаж авна
        exclude_fields = kwargs.pop('exclude_fields', [])
        super(CowFilter, self).__init__(*args, **kwargs)
        
        # Хэрэггүй талбаруудыг устгах
        for field_name in exclude_fields:
            if field_name in self.filters:
                del self.filters[field_name]