import json
import os
from django import forms
from .models import HealthRecord, Cow
from django.conf import settings

class VetMedicalForm(forms.ModelForm):
    # Олон мал сонгох талбар (Хүснэгтээс чеклэсэн ID-нуудыг авна)
    selected_cattle = forms.ModelMultipleChoiceField(
        queryset=Cow.objects.all(),
        widget=forms.MultipleHiddenInput(), # Хэрэглэгчид харагдахгүй, JS-ээр утгаа авна
        required=True
    )
    
    diagnosis = forms.ChoiceField(choices=[], label="Онош / Шалтгаан")
    
    RECORD_TYPE = [
        ('SICK', 'Өвчлөл бүртгэх'),
        ('VACCINE', 'Вакцин'),
        ('DEATH', 'Хорогдол (Үхсэн/Устгасан)'),
    ]
    action_type = forms.ChoiceField(choices=RECORD_TYPE, label="Үйлдэл")

    class Meta:
        model = HealthRecord
        fields = ['action_type', 'diagnosis', 'discovered_date', 'symptoms', 'treatment', 'vet_notes']
        # 'cattle' талбарыг Meta-гаас хасаж, override хийсэн selected_cattle-г ашиглана
        # widgets = {
        #     'discovered_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        # }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Хэрэв selected_cattle гэж форм дээр байсаар байвал:
        if 'selected_cattle' in self.fields:
            self.fields['selected_cattle'].required = False

        # Бүх талбарт Tailwind-н ижил загвар нэмэх
        for field in self.fields:
             self.fields[field].widget.attrs.update({'class': 'form-control rounded-lg border-gray-300 w-full'})

        # JSON файлыг унших
        json_path = os.path.join(settings.BASE_DIR, 'cow', 'diseases.json')
        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                all_choices = []
                for category in data:
                    for item in data[category]:
                        all_choices.append((item['name'], item['name']))
                self.fields['diagnosis'].choices = all_choices
        except FileNotFoundError:
            # Файл олдохгүй бол хоосон жагсаалт эсвэл үндсэн утга онооно
            self.fields['diagnosis'].choices = [('Бусад', 'Бусад')]

