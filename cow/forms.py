from django import forms
from .models import HealthRecord, VaccinationRecord, Diagnosis, Vaccine


# ─────────────────────────────────────────────────────────────────────────────
# Нийтлэг CSS class — бүх input-д ижил загвар
# ─────────────────────────────────────────────────────────────────────────────
_INPUT = (
    'w-full p-2.5 bg-white border border-gray-200 rounded-xl '
    'focus:ring-2 focus:ring-blue-500 outline-none transition-all text-sm shadow-sm'
)
_TEXTAREA = (
    'w-full p-2.5 bg-white border border-gray-200 rounded-xl '
    'focus:ring-2 focus:ring-blue-500 outline-none transition-all text-sm shadow-sm resize-none'
)


# ─────────────────────────────────────────────────────────────────────────────
# 1. Өвчлөл / Эмчилгээ / Хорогдол — HealthRecord + LivestockExit
# ─────────────────────────────────────────────────────────────────────────────
class VetMedicalForm(forms.ModelForm):
    """
    Зөвхөн өвчлөл, эмчилгээ, хорогдол бүртгэх форм.
    Вакцин энд байхгүй — VaccinationForm тусдаа.
    """

    ACTION_CHOICES = [
        ('SICK',     'Өвчлөл бүртгэх'),
        ('TREATING', 'Эмчилгээ хийсэн'),
        ('DEATH',    'Хорогдол бүртгэх'),
    ]

    action_type = forms.ChoiceField(
        choices=ACTION_CHOICES,
        label="Үйлдэл",
        widget=forms.Select(attrs={'class': _INPUT}),
    )

    # Diagnosis-ийн ID-г JS-ээр дамжуулна — queryset шаардлагагүй
    diagnosis = forms.IntegerField(
        required=False,
        label="Онош / Шалтгаан",
        widget=forms.Select(attrs={'class': _INPUT}),
    )

    class Meta:
        model  = HealthRecord
        fields = ['symptoms', 'treatment', 'vet_notes', 'discovered_date']
        widgets = {
            'symptoms':       forms.Textarea(attrs={'class': _TEXTAREA, 'rows': 2,
                                                    'placeholder': 'Шинж тэмдэг...'}),
            'treatment':      forms.Textarea(attrs={'class': _TEXTAREA, 'rows': 2,
                                                    'placeholder': 'Хийгдсэн эмчилгээ...'}),
            'vet_notes':      forms.Textarea(attrs={'class': _TEXTAREA, 'rows': 2,
                                                    'placeholder': 'Нэмэлт тэмдэглэл...'}),
            'discovered_date': forms.DateInput(attrs={'class': _INPUT, 'type': 'date'}),
        }
        labels = {
            'symptoms':        'Шинж тэмдэг',
            'treatment':       'Эмчилгээ',
            'vet_notes':       'Эмчийн тэмдэглэл',
            'discovered_date': 'Огноо',
        }

# ─────────────────────────────────────────────────────────────────────────────
# 2. Вакцин — VaccinationRecord
# ─────────────────────────────────────────────────────────────────────────────
class VaccinationForm(forms.ModelForm):
    """
    Вакцин бүртгэх форм.
    Малын жагсаалтаас сонгосон бүх малд нэгэн зэрэг хэрэглэнэ.
    """

    class Meta:
        model  = VaccinationRecord
        fields = ['vaccine', 'vaccinated_date', 'dose', 'vet_notes']
        widgets = {
            'vaccine': forms.Select(attrs={'class': _INPUT}),
            'vaccinated_date': forms.DateInput(attrs={
                'class': _INPUT,
                'type':  'date',
            }),
            'dose': forms.TextInput(attrs={
                'class':       _INPUT,
                'placeholder': 'Жишээ: 2мл',
            }),
            'vet_notes': forms.Textarea(attrs={
                'class':       _TEXTAREA,
                'rows':        2,
                'placeholder': 'Нэмэлт тэмдэглэл...',
            }),
        }
        labels = {
            'vaccine':        'Вакцин',
            'vaccinated_date': 'Хийсэн огноо',
            'dose':           'Тун',
            'vet_notes':      'Эмчийн тэмдэглэл',
        }
