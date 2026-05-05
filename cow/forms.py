from django import forms
from .models import HealthRecord, VaccinationRecord, ParasiteRecord, Parasite, Users

_INPUT = (
    'w-full pl-2.5 bg-white border border-gray-300 rounded-xl '
    'focus:ring-2 focus:ring-blue-500 outline-none transition-all text-sm shadow-sm'
)
_TEXTAREA = (
    'w-full p-2.5 bg-white border border-gray-300 rounded-xl '
    'focus:ring-2 focus:ring-blue-500 outline-none transition-all text-sm shadow-sm resize-none'
)

def _inp(**extra):
    return forms.TextInput(attrs={'class': _INPUT, **extra})

def _sel():
    return forms.Select(attrs={'class': _INPUT})

def _date():
    return forms.DateInput(attrs={'class': _INPUT, 'type': 'date'})

def _ta(rows=2, placeholder=''):
    return forms.Textarea(attrs={'class': _TEXTAREA, 'rows': rows, 'placeholder': placeholder})


class ProfileEditForm(forms.ModelForm):
    class Meta:
        model  = Users
        fields = ['first_name', 'last_name', 'phone', 'birth_date', 'gender']
        widgets = {
            'first_name': _inp(placeholder='Нэр'),
            'last_name':  _inp(placeholder='Овог'),
            'phone':      _inp(placeholder='99xxxxxx'),
            'birth_date': _date(),
            'gender':     _sel(),
        }
        labels = {
            'first_name': 'Нэр',
            'last_name':  'Овог',
            'phone':      'Утасны дугаар',
            'birth_date': 'Төрсөн огноо',
            'gender':     'Хүйс',
        }


class VetMedicalForm(forms.ModelForm):
    ACTION_CHOICES = [
        ('SICK',     'Өвчлөл бүртгэх'),
        ('TREATING', 'Эмчилгээ хийсэн'),
        ('DEATH',    'Хорогдол бүртгэх'),
    ]
    action_type = forms.ChoiceField(
        choices=ACTION_CHOICES, label="Үйлдэл", widget=_sel(),
    )
    diagnosis = forms.IntegerField(
        required=False, label="Онош / Шалтгаан", widget=_sel(),
    )

    class Meta:
        model  = HealthRecord
        fields = ['symptoms', 'treatment', 'vet_notes', 'discovered_date', 'follow_up_date']
        widgets = {
            'symptoms':        _ta(placeholder='Шинж тэмдэг...'),
            'treatment':       _ta(placeholder='Хийгдсэн эмчилгээ...'),
            'vet_notes':       _ta(placeholder='Нэмэлт тэмдэглэл...'),
            'discovered_date': _date(),
            'follow_up_date':  _date(),
        }
        labels = {
            'symptoms':        'Шинж тэмдэг',
            'treatment':       'Эмчилгээ',
            'vet_notes':       'Эмчийн тэмдэглэл',
            'discovered_date': 'Огноо',
            'follow_up_date':  'Дахин үзлэгийн огноо',
        }


class VaccinationForm(forms.ModelForm):
    class Meta:
        model  = VaccinationRecord
        fields = ['vaccine', 'vaccinated_date', 'dose', 'vet_notes']
        widgets = {
            'vaccine':         _sel(),
            'vaccinated_date': _date(),
            'dose':            _inp(placeholder='Жишээ: 2мл'),
            'vet_notes':       _ta(placeholder='Нэмэлт тэмдэглэл...'),
        }
        labels = {
            'vaccine':         'Вакцин',
            'vaccinated_date': 'Хийсэн огноо',
            'dose':            'Тун',
            'vet_notes':       'Эмчийн тэмдэглэл',
        }


class ParasiteForm(forms.ModelForm):
    drug_name = forms.ModelChoiceField(
        queryset=Parasite.objects.all(),
        label="Туулганы нэр",
        empty_label="— Туулга сонгох —",
        widget=_sel(),
    )

    class Meta:
        model  = ParasiteRecord
        fields = ['drug_name', 'dose', 'treated_date', 'next_due_date', 'vet_notes']
        widgets = {
            'dose':          _inp(placeholder='Жишээ: 1мл/кг'),
            'treated_date':  _date(),
            'next_due_date': _date(),
            'vet_notes':     _ta(placeholder='Нэмэлт тэмдэглэл...'),
        }
        labels = {
            'drug_name':    'Эмийн нэр',
            'dose':         'Тун',
            'treated_date': 'Хийсэн огноо',
            'next_due_date':'Давтан хийх огноо',
            'vet_notes':    'Тэмдэглэл',
        }
