from django.urls import path
from . import views

urlpatterns = [
    # Жишээ нь dashboard руу орох зам
    path('dashboard/', views.dashboard, name='dashboard'),
    # path('import-cattle/', views.import_cattle_excel, name='import_cattle_excel')
    # Бусад замуудаа энд нэмнэ
]