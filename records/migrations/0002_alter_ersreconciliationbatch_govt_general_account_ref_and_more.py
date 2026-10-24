
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('records', '0001_initial'),
    ]

    operations = [
        migrations.AlterField(
            model_name='ersreconciliationbatch',
            name='govt_general_account_ref',
            field=models.CharField(blank=True, max_length=80),
        ),
        migrations.AlterField(
            model_name='ministry',
            name='code',
            field=models.CharField(max_length=20, unique=True),
        ),
        migrations.AlterField(
            model_name='paymentobligation',
            name='notes',
            field=models.TextField(blank=True),
        ),
        migrations.AlterField(
            model_name='paymentobligation',
            name='prn',
            field=models.CharField(db_index=True, max_length=40, unique=True),
        ),
        migrations.AlterField(
            model_name='paymenttransaction',
            name='obligation',
            field=models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='payment', to='records.paymentobligation'),
        ),
        migrations.AlterField(
            model_name='paymenttransaction',
            name='payer_payment_token',
            field=models.CharField(blank=True, max_length=80),
        ),
        migrations.AlterField(
            model_name='postofficebranch',
            name='branch_code',
            field=models.CharField(max_length=25, unique=True),
        ),
        migrations.AlterField(
            model_name='serviceitem',
            name='ers_item_code',
            field=models.CharField(max_length=40),
        ),
        migrations.AlterField(
            model_name='serviceitem',
            name='fee_amount',
            field=models.DecimalField(decimal_places=2, max_digits=10),
        ),
        migrations.AlterField(
            model_name='serviceitem',
            name='processing_time_days',
            field=models.PositiveIntegerField(default=5),
        ),
        migrations.AlterField(
            model_name='serviceitem',
            name='requirements_summary',
            field=models.TextField(),
        ),
        migrations.AlterField(
            model_name='serviceitem',
            name='service_code',
            field=models.CharField(max_length=40, unique=True),
        ),
    ]
