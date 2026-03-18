from django.contrib import admin
from .models import Department, Designation, Employee, SalaryStructure


class SalaryStructureInline(admin.StackedInline):
    model = SalaryStructure
    extra = 0
    readonly_fields = ('gross_salary',)


@admin.register(Designation)
class DesignationAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ('employee_code', 'full_name', 'department', 'designation',
                    'employment_status', 'joining_date')
    list_filter = ('employment_status', 'department', 'payment_method')
    search_fields = (
        'employee_code', 'first_name', 'last_name', 'email',
        'department__name', 'designation__name'
    )
    inlines = [SalaryStructureInline]


@admin.register(SalaryStructure)
class SalaryStructureAdmin(admin.ModelAdmin):
    list_display = ('employee', 'basic_salary', 'allowance', 'default_deduction', 'gross_salary')
    readonly_fields = ('gross_salary',)
    search_fields = ('employee__first_name', 'employee__last_name', 'employee__employee_code')
