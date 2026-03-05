from django.urls import path
from . import views

urlpatterns = [
    # Жишээ нь dashboard руу орох зам
    path('dashboard/', views.dashboard, name='dashboard'),
    path('export_movements/', views.export_movements_excel, name='export_movements_excel'),
    # Бусад замуудаа энд нэмнэ
]