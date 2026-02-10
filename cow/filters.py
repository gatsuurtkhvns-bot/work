import django_filters
from .models import Cow
from django.db.models import Q
from datetime import date
from dateutil.relativedelta import relativedelta

class CowFilter(django_filters.FilterSet):
    # 1. Насаар шүүх (Хэрэглэгч тоо бичихэд birthday-ээр нь тооцож шүүнэ)
    # age = django_filters.NumberFilter(
    #     method='filter_by_age', 
    #     label="Нас",
    #     widget=django_filters.widgets.forms.NumberInput(attrs={'placeholder': 'Нас...'})
    # )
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
        label="Хээлтүүлэгт орсон",
        widget=django_filters.widgets.forms.Select(choices=[
            ('', 'Бүгд'),
            (True, 'Тийм'),
            (False, 'Үгүй'),
        ])
    )

    no_birk = django_filters.BooleanFilter(
        method='filter_no_birk',
        label="Биркгүй мал",
        widget=django_filters.widgets.forms.CheckboxInput(attrs={'style': 'width: auto;'})
    )

    # 'chip' гэж нэрлэж өгснөөр HTML дээр {{ filter.form.chip }} гэж дуудаж болно
    chip = django_filters.CharFilter(
        field_name='chip', 
        lookup_expr='icontains', 
        label="Чипний дугаар",
        widget=django_filters.widgets.forms.TextInput(attrs={'placeholder': 'Чип хайх...'})
    )
    
    # Биркийг бас ингэж нэмбэл зөв харагдана
    birk = django_filters.CharFilter(
        field_name='birk', 
        lookup_expr='icontains', 
        label="Биркний дугаар",
        widget=django_filters.widgets.forms.TextInput(attrs={'placeholder': 'Бирк хайх...'})
    )

    class Meta:
        model = Cow
        # Зөвхөн Cow модель дээр чинь бодитоор байгаа талбарууд
        fields = {
            'herd': ['exact'],      # Сүрэг (Dropdown)
            'gender': ['exact'],    # Хүйс (Dropdown)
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