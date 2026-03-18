from django.db import migrations, models
import django.db.models.deletion


def copy_departments(apps, schema_editor):
    Employee = apps.get_model('employees', 'Employee')
    Department = apps.get_model('employees', 'Department')

    for employee in Employee.objects.exclude(department='').iterator():
        department, _ = Department.objects.get_or_create(name=employee.department.strip())
        employee.department_fk_id = department.id
        employee.save(update_fields=['department_fk'])


class Migration(migrations.Migration):

    dependencies = [
        ('employees', '0004_designation_alter_employee_designation'),
    ]

    operations = [
        migrations.CreateModel(
            name='Department',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=100, unique=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'ordering': ['name'],
            },
        ),
        migrations.AddField(
            model_name='employee',
            name='department_fk',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='employees', to='employees.department'),
        ),
        migrations.RunPython(copy_departments, migrations.RunPython.noop),
        migrations.RemoveField(
            model_name='employee',
            name='department',
        ),
        migrations.RenameField(
            model_name='employee',
            old_name='department_fk',
            new_name='department',
        ),
        migrations.AlterField(
            model_name='employee',
            name='department',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='employees', to='employees.department'),
        ),
    ]
