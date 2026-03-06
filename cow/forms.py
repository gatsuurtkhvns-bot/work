import json
import os
from django import forms
from .models import HealthRecord, Cow
from django.conf import settings

class VetMedicalForm(forms.ModelForm):
    # Diagnosis-ийг TextField биш ChoiceField болгож өөрчилнө
    diagnosis = forms.ChoiceField(choices=[], label="Онош / Шалтгаан")

    # Хорогдол эсвэл Өвчлөл гэдгийг сонгох нэмэлт талбар
    RECORD_TYPE = [
        ('SICK', 'Өвчлөл бүртгэх'),
        ('DEATH', 'Хорогдол (Үхсэн/Устгасан)'),
    ]
    action_type = forms.ChoiceField(choices=RECORD_TYPE, label="Үйлдэл")

    class Meta:
        model = HealthRecord
        fields = ['cattle', 'action_type', 'diagnosis', 'symptoms', 'treatment', 'vet_notes', 'image']
        widgets = {
            'cattle': forms.HiddenInput(), # Энэ нь HTML дээр <input type="hidden"> үүсгэнэ
            'diagnosis': forms.Select(attrs={'class': 'form-control'}),
            'vet_notes': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Нэмэлт тайлбар...'}),
            'image': forms.FileInput(attrs={
                'class': 'block w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Шууд self.fields['cattle'] гэж хандахын оронд шалгаж үзэх
        if 'cattle' in self.fields:
            # Жишээ нь: self.fields['cattle'].queryset = ... эсвэл бусад тохиргоо
            self.fields['cattle'].widget = forms.HiddenInput() # Харагдуулахгүй болгох хамгийн зөв арга
        
        # Бүх талбарт Tailwind-н ижил загвар нэмэх
        common_classes = "block w-full px-4 py-3 rounded-lg border-gray-300 shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm border"
        for field_name in self.fields:
            print(field_name)
            self.fields[field_name].widget.attrs.update({
                'class': common_classes
            })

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
            print(f"АНХААР: {json_path} файл олдсонгүй!")

        # Зөвхөн амьд байгаа малуудыг жагсаалтанд харуулна
        self.fields['cattle'].queryset = Cow.objects.filter(state__in=['хэвийн', 'хэвийн биш'])