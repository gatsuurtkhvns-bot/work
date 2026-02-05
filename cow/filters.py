import django_filters
from .models import Cow
from django.db.models import Q
from datetime import date

class CowFilter(django_filters.FilterSet):
    # 1. Насаар шүүх (Хэрэглэгч тоо бичихэд birthday-ээр нь тооцож шүүнэ)
    age = django_filters.NumberFilter(
        method='filter_by_age', 
        label="Нас (жил)",
        widget=django_filters.widgets.forms.NumberInput(attrs={'placeholder': 'Нас...'})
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
            'herd': ['exact'],
        }

    # Нас тооцох логик
    def filter_by_age(self, queryset, name, value):
        if value is not None:
            today = date.today()
            target_year = today.year - int(value)
            return queryset.filter(birthday__year=target_year)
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