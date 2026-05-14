from django.contrib import admin
from django.urls import path, include
from django.views.generic.base import RedirectView
from django.contrib.auth import views as auth_views
from django.conf import settings
from django.conf.urls.static import static
from cow import views as cowview
from django.urls import path

urlpatterns = []

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

urlpatterns += [
    path('admin/', admin.site.urls),
    path('login/', auth_views.LoginView.as_view(template_name='login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('password-change/', auth_views.PasswordChangeView.as_view(template_name='password_change.html', success_url='/password-change/done/'), name='password_change'),
    path('password-change/done/', auth_views.PasswordChangeDoneView.as_view(template_name='password_change_done.html'), name='password_change_done'),
    path('password-reset/', auth_views.PasswordResetView.as_view(template_name='password_reset.html', email_template_name='password_reset_email.html', success_url='/password-reset/done/'), name='password_reset'),
    path('password-reset/done/', auth_views.PasswordResetDoneView.as_view(template_name='password_reset_done.html'), name='password_reset_done'),
    path('password-reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(template_name='password_reset_confirm.html', success_url='/password-reset/complete/'), name='password_reset_confirm'),
    path('password-reset/complete/', auth_views.PasswordResetCompleteView.as_view(template_name='password_reset_complete.html'), name='password_reset_complete'),
    path('dashboard/', cowview.dashboard, name='dashboard'),
    path('import-cattle/', cowview.import_cattle_excel, name='import_cattle_excel'),
    path('changechip/', lambda r: __import__('django.shortcuts', fromlist=['redirect']).redirect('duplicate_check'), name='changechip'),
    path('bulk_edit_cows/', cowview.bulk_edit_cows, name='bulk_edit_cows'),
    path('mortality_dashboard/', cowview.mortality_dashboard, name='mortality_dashboard'),
    path('add_vet/', cowview.add_vet_visit, name='add_vet_visit'),
    path('update_record_status/', cowview.update_record_status, name='update_record_status'),
    path('print_mortality_act/<int:exit_id>/', cowview.print_mortality_act, name='print_mortality_act'),
    path('exit_act_pdf/<int:exit_id>/', cowview.exit_act_pdf, name='exit_act_pdf'),
    path('universal-image-handler/<str:action>/', cowview.universal_image_handler, name='universal_image_handler'),
    path('bulk-illness-act/', cowview.bulk_illness_act, name='bulk_illness_act'),
    path('cow-search/', cowview.cow_search_ajax, name='cow_search_ajax'),
    path('cow/<int:cow_id>/health-history/', cowview.cow_health_history, name='cow_health_history'),
    path('audit-log/', cowview.audit_log_view, name='audit_log'),
    path('duplicate-check/', cowview.duplicate_check_view, name='duplicate_check'),
    path('cow/<int:cow_id>/id-change/', cowview.cow_id_change_ajax, name='cow_id_change'),
    path('herds/', cowview.herd_manage_view, name='herd_manage'),
    path('slaughter-plan/', cowview.slaughter_plan_view, name='slaughter_plan'),
    path('slaughter-history/', cowview.slaughter_history_view, name='slaughter_history'),
    path('slaughter-done/<int:pk>/', cowview.mark_slaughter_done, name='mark_slaughter_done'),
    path('slaughter-cancel/<int:pk>/', cowview.cancel_slaughter_plan, name='cancel_slaughter_plan'),
    path('slaughter-export/', cowview.export_slaughter_excel, name='export_slaughter_excel'),
    path('certificate/', cowview.generate_certificate_excel, name='generate_certificate'),
    path('other-animal-vet/', cowview.other_animal_vet_view, name='other_animal_vet'),
    path('profile/', cowview.profile_edit_view, name='profile_edit'),
    path('calving-calendar/', cowview.calving_calendar_view, name='calving_calendar'),
    path('weight-chart/', cowview.weight_chart_view, name='weight_chart'),
    path('weight-chart/data/', cowview.weight_chart_data, name='weight_chart_data'),
    path('male-management/', cowview.male_management_view, name='male_management'),
    path('', RedirectView.as_view(url='/dashboard/', permanent=False)),
    path('', include('cow.urls')),
]
