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

    class Meta:
        model = Cow
        # Зөвхөн Cow модель дээр чинь бодитоор байгаа талбарууд
        fields = {
            'herd': ['exact'],      # Сүрэг (Dropdown)
            'gender': ['exact'],    # Хүйс (Dropdown)
        }

    # Нас тооцох логик
    def filter_by_age(self, queryset, name, value):
        # if value is not None:
        #     today = date.today()
        #     target_year = today.year - int(value)
        #     return queryset.filter(birth_date__year=target_year)
        # return queryset
        if value is not None:
            today = date.today()
            date_limit = today - relativedelta(months=35)
            print(f"DEBUG: Limit Date = {date_limit}")
            if value == 0: # Тугал Эм,Эр 0-0.8 сар
                date_limit = today - relativedelta(months=8)
                return queryset.filter(birth_date__lte=date_limit)
            elif value == 1: # Бяруу Эм,Эр 0.8-18 сар
                date_limit = today - relativedelta(months=18)
                return queryset.filter(birth_date__lte=date_limit)
            elif value == 2: # Шүдлэн Эм,Эр 18-24 сар
                date_limit = today - relativedelta(months=24)
                return queryset.filter(birth_date__lte=date_limit)
            elif value == 3: # Үнээ,Бух 36 сараас дээш
                date_limit = today - relativedelta(months=36)
                raise Exception(f"Мэдээлэл шалгах: Value={filtered_qs.query}, Date={date.today()}")
                return queryset.filter(birth_date__lte=date_limit, gender="эм")
            else:
                raise Exception(f"Мэдээлэл шалгах: Value={filtered_qs.query}, Date={date.today()}")
                return queryset.filter(birth_date__lte=date_limit, gender="M")
            raise Exception(f"Мэдээлэл шалгах: Value={filtered_qs.query}, Date={date.today()}")

            # if value == None:
            #     today = date.today()
            #     target_year = today.year - int(value)
            #     return queryset.filter(birth_date__year=target_year)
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