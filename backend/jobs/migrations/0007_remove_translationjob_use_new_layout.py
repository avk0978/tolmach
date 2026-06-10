from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('jobs', '0006_translationjob_use_new_layout'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='translationjob',
            name='use_new_layout',
        ),
    ]
