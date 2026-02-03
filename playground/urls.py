from django.urls import include, path 
from . import views

# URLConf
urlpatterns = [
    path('hello', views.say_hello)
]