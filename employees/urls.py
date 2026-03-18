from django.urls import path
from . import views

urlpatterns = [
    path('', views.employee_list, name='employee_list'),
    path('<int:pk>/', views.employee_detail, name='employee_detail'),
    path('create/', views.employee_create, name='employee_create'),
    path('<int:pk>/edit/', views.employee_edit, name='employee_edit'),
    path('<int:pk>/salary/', views.salary_structure_create_or_edit, name='salary_structure_edit'),
    path('salary-structures/', views.salary_structure_list, name='salary_structure_list'),
]
