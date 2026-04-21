from django import forms
from .models import HealthRecord, VaccinationRecord, ParasiteRecord, Parasite


_INPUT = (
    'w-full p-2.5 bg-white border border-gray-200 rounded-xl '
    'focus:ring-2 focus:ring-blue-500 outline-none transition-all text-sm shadow-sm'
)
_TEXTAREA = (
    'w-full p-2.5 bg-white border border-gray-200 rounded-xl '
    'focus:ring-2 focus:ring-blue-500 outline-none transition-all text-sm shadow-sm resize-none'
)


class VetMedicalForm(forms.ModelForm):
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
    diagnosis = forms.IntegerField(
        required=False,
        label="Онош / Шалтгаан",
        widget=forms.Select(attrs={'class': _INPUT}),
    )

    class Meta:
        model  = HealthRecord
        fields = ['symptoms', 'treatment', 'vet_notes', 'discovered_date']
        widgets = {
            'symptoms':        forms.Textarea(attrs={'class': _TEXTAREA, 'rows': 2, 'placeholder': 'Шинж тэмдэг...'}),
            'treatment':       forms.Textarea(attrs={'class': _TEXTAREA, 'rows': 2, 'placeholder': 'Хийгдсэн эмчилгээ...'}),
            'vet_notes':       forms.Textarea(attrs={'class': _TEXTAREA, 'rows': 2, 'placeholder': 'Нэмэлт тэмдэглэл...'}),
            'discovered_date': forms.DateInput(attrs={'class': _INPUT, 'type': 'date'}),
        }
        labels = {
            'symptoms':        'Шинж тэмдэг',
            'treatment':       'Эмчилгээ',
            'vet_notes':       'Эмчийн тэмдэглэл',
            'discovered_date': 'Огноо',
        }


class VaccinationForm(forms.ModelForm):
    class Meta:
        model  = VaccinationRecord
        fields = ['vaccine', 'vaccinated_date', 'dose', 'vet_notes']
        widgets = {
            'vaccine':         forms.Select(attrs={'class': _INPUT}),
            'vaccinated_date': forms.DateInput(attrs={'class': _INPUT, 'type': 'date'}),
            'dose':            forms.TextInput(attrs={'class': _INPUT, 'placeholder': 'Жишээ: 2мл'}),
            'vet_notes':       forms.Textarea(attrs={'class': _TEXTAREA, 'rows': 2, 'placeholder': 'Нэмэлт тэмдэглэл...'}),
        }
        labels = {
            'vaccine':         'Вакцин',
            'vaccinated_date': 'Хийсэн огноо',
            'dose':            'Тун',
            'vet_notes':       'Эмчийн тэмдэглэл',
        }


class ParasiteForm(forms.ModelForm):
    # ── ЗАСВАР: ModelChoiceField ашиглан Parasite жагсаалтыг dropdown-д харуулна ──
    drug_name = forms.ModelChoiceField(
        queryset=Parasite.objects.all(),
        label="Туулганы нэр",
        empty_label="— Туулга сонгох —",
        widget=forms.Select(attrs={'class': _INPUT}),
    )

    class Meta:
        model  = ParasiteRecord
        fields = ['drug_name', 'dose', 'treated_date', 'next_due_date', 'vet_notes']
        widgets = {
            'dose':          forms.TextInput(attrs={'class': _INPUT, 'placeholder': 'Жишээ: 1мл/кг'}),
            'treated_date':  forms.DateInput(attrs={'class': _INPUT, 'type': 'date'}),
            'next_due_date': forms.DateInput(attrs={'class': _INPUT, 'type': 'date'}),
            'vet_notes':     forms.Textarea(attrs={'class': _TEXTAREA, 'rows': 2, 'placeholder': 'Нэмэлт тэмдэглэл...'}),
        }
        labels = {
            'dose':          'Тун',
            'treated_date':  'Хийсэн огноо',
            'next_due_date': 'Давтан хийх огноо',
            'vet_notes':     'Тэмдэглэл',
        }
