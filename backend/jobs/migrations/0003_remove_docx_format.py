from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('jobs', '0002_rename_payment_field'),
    ]

    operations = [
        migrations.RunSQL(
            "UPDATE jobs_translationjob SET output_format = 'pdf' WHERE output_format = 'docx'",
            reverse_sql=migrations.RunSQL.noop,
        ),
        migrations.AlterField(
            model_name='translationjob',
            name='output_format',
            field=models.CharField(
                choices=[('pdf', 'PDF')],
                default='pdf',
                max_length=10,
            ),
        ),
    ]
