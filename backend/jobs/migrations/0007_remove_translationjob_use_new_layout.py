from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('jobs', '0006_translationjob_use_new_layout'),
    ]

    operations = [
        migrations.RunSQL(
            sql='ALTER TABLE jobs_translationjob DROP COLUMN IF EXISTS use_new_layout;',
            reverse_sql='',
        ),
    ]
