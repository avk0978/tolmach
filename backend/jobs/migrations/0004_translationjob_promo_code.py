from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('billing', '0001_initial'),
        ('jobs', '0003_remove_docx_format'),
    ]

    operations = [
        migrations.AddField(
            model_name='translationjob',
            name='promo_code',
            field=models.ForeignKey(
                blank=True, null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='jobs',
                to='billing.promocode',
            ),
        ),
    ]
