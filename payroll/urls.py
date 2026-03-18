from django.urls import path
from . import views

urlpatterns = [
    path('', views.payroll_run_list, name='payroll_run_list'),
    path('generate/', views.generate_payroll, name='generate_payroll'),
    path('<int:run_pk>/finalize/', views.payroll_finalize, name='payroll_finalize'),
    path('<int:run_pk>/records/', views.payroll_record_list, name='payroll_record_list'),
    path('<int:run_pk>/records/mark-paid-all/', views.mark_paid_bulk, name='mark_paid_bulk'),
    path('records/<int:pk>/', views.payroll_record_detail, name='payroll_record_detail'),
    path('records/<int:pk>/edit/', views.payroll_record_edit, name='payroll_record_edit'),
    path('records/<int:pk>/slip/', views.salary_slip, name='salary_slip'),
]
