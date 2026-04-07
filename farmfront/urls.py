"""
URL configuration for farmfront project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

import debug_toolbar
from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth_views
from django.conf import settings
from django.conf.urls.static import static
from cow import views as cowview
from django.urls import path

#playground/hello
urlpatterns = [
    path('admin/', admin.site.urls),
    path('playground/', include('playground.urls')),
    path('__debug__/', include(debug_toolbar.urls)),
    path('login/', auth_views.LoginView.as_view(template_name='login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('dashboard/', cowview.dashboard, name='dashboard'),
    path('import-cattle/', cowview.import_cattle_excel, name='import_cattle_excel'),
    path('changechip/', cowview.changechip_view, name='changechip'),
    path('bulk_edit_cows/', cowview.bulk_edit_cows, name='bulk_edit_cows'),
    path('mortality_dashboard/', cowview.mortality_dashboard, name='mortality_dashboard'),
    path('add_vet/', cowview.add_vet_visit, name='add_vet_visit'),
    # path('upload-health-image/', cowview.upload_quick_image, name='upload_quick_image'), # Зураг оруулах
    path('update_record_status/', cowview.update_record_status, name='update_record_status'),
    # path('delete-image/<int:img_id>/', cowview.delete_health_image, name='delete_health_image'),
    # path('update-image-caption/<int:img_id>/', cowview.update_image_caption, name='update_image_caption'),
    path('print_mortality_act/<int:exit_id>/', cowview.print_mortality_act, name='print_mortality_act'),
    path('exit_act_pdf/<int:exit_id>/', cowview.exit_act_pdf, name='exit_act_pdf'),
    # path('upload_exit_image/', cowview.upload_exit_image, name='upload_exit_image'),
    # path('delete_exit_image/<int:img_id>/', cowview.delete_exit_image, name='delete_exit_image'),
    path('universal-image-handler/<str:action>/', cowview.universal_image_handler, name='universal_image_handler'),
    path('', include('cow.urls')),
    path('', cowview.dashboard_view, name='dashboard'), # Нүүр хуудас
] 

# Хөгжүүлэлтийн үед медиа файлуудыг унших тохиргоо
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# Хөгжүүлэлтийн явцад медиа файлуудыг харуулах тохиргоо
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)