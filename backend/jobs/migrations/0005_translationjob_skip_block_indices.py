from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('jobs', '0004_translationjob_promo_code'),
    ]

    operations = [
        migrations.AddField(
            model_name='translationjob',
            name='skip_block_indices',
            field=models.JSONField(blank=True, default=list),
        ),
    ]
