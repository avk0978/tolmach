from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('jobs', '0001_initial'),
    ]

    operations = [
        migrations.RenameField(
            model_name='translationjob',
            old_name='stripe_payment_intent_id',
            new_name='payment_ref',
        ),
    ]
