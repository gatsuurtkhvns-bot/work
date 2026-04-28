from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('cow', '0038_add_auditlog'),
    ]

    operations = [
        migrations.CreateModel(
            name='SlaughterSalePlan',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('action_type', models.CharField(
                    choices=[('SLAUGHTER', 'Төхөөрөх'), ('LIVE_SALE', 'Амьдаар борлуулах')],
                    max_length=20, verbose_name='Үйлдлийн төрөл')),
                ('scheduled_date', models.DateField(verbose_name='Товлосон огноо')),
                ('actual_date', models.DateField(blank=True, null=True, verbose_name='Хийгдсэн огноо')),
                ('status', models.CharField(
                    choices=[('planned', 'Товлосон'), ('done', 'Хийгдсэн'), ('cancelled', 'Цуцалсан')],
                    default='planned', max_length=20, verbose_name='Төлөв')),
                ('price', models.DecimalField(blank=True, decimal_places=0, max_digits=12, null=True, verbose_name='Үнэ (₮)')),
                ('notes', models.TextField(blank=True, verbose_name='Тэмдэглэл')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('cow', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='slaughter_plans', to='cow.cow', verbose_name='Мал')),
                ('created_by', models.ForeignKey(
                    null=True, on_delete=django.db.models.deletion.SET_NULL,
                    related_name='slaughter_plans', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'Нядалгаа/Борлуулалтын төлөвлөгөө',
                'verbose_name_plural': 'Нядалгаа/Борлуулалтын төлөвлөгөөнүүд',
                'ordering': ['-scheduled_date', '-created_at'],
            },
        ),
    ]
