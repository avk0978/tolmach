from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("jobs", "0005_translationjob_skip_block_indices"),
    ]

    operations = [
        migrations.AddField(
            model_name="translationjob",
            name="use_new_layout",
            field=models.BooleanField(default=True),
        ),
    ]
