from django.db import migrations, models
import django.db.models.deletion


def copy_designations(apps, schema_editor):
    Employee = apps.get_model('employees', 'Employee')
    Designation = apps.get_model('employees', 'Designation')

    for employee in Employee.objects.exclude(designation='').iterator():
        designation, _ = Designation.objects.get_or_create(name=employee.designation.strip())
        employee.designation_fk_id = designation.id
        employee.save(update_fields=['designation_fk'])


class Migration(migrations.Migration):

    dependencies = [
        ('employees', '0003_alter_userprofile_role'),
    ]

    operations = [
        migrations.CreateModel(
            name='Designation',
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
            name='designation_fk',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='employees', to='employees.designation'),
        ),
        migrations.RunPython(copy_designations, migrations.RunPython.noop),
        migrations.RemoveField(
            model_name='employee',
            name='designation',
        ),
        migrations.RenameField(
            model_name='employee',
            old_name='designation_fk',
            new_name='designation',
        ),
        migrations.AlterField(
            model_name='employee',
            name='designation',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='employees', to='employees.designation'),
        ),
    ]
