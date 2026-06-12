from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('jobs', '0007_remove_translationjob_use_new_layout'),
    ]

    operations = [
        migrations.AddField(
            model_name='translationjob',
            name='job_type',
            field=models.CharField(
                choices=[('pdf', 'PDF'), ('text', 'Text'), ('image', 'Image')],
                default='pdf', max_length=10,
            ),
        ),
        migrations.AddField(
            model_name='translationjob',
            name='source_text',
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name='translationjob',
            name='translated_text',
            field=models.TextField(blank=True),
        ),
        migrations.AlterField(
            model_name='translationjob',
            name='input_file',
            field=models.FileField(blank=True, null=True, upload_to='uploads/'),
        ),
    ]
