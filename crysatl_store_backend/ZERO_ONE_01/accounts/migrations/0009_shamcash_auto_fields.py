from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0008_alter_balance_add_options_alter_balancelog_options_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='paymentmethod',
            name='code',
            field=models.CharField(
                blank=True,
                choices=[
                    ('', 'يدوي عام'),
                    ('shamcash', 'شام كاش يدوي'),
                    ('shamcash_auto', 'شام كاش تلقائي'),
                ],
                default='',
                help_text='shamcash = يدوي، shamcash_auto = تحقق تلقائي عبر 4reply',
                max_length=32,
                verbose_name='رمز الطريقة',
            ),
        ),
        migrations.AlterField(
            model_name='paymentmethod',
            name='address',
            field=models.CharField(max_length=255, verbose_name='العنوان'),
        ),
        migrations.AlterField(
            model_name='balance_add',
            name='receipt',
            field=models.ImageField(
                blank=True,
                null=True,
                upload_to='photos/receipts_images',
                verbose_name='الإيصال',
            ),
        ),
        migrations.AddField(
            model_name='balance_add',
            name='transaction_id',
            field=models.CharField(
                blank=True,
                max_length=100,
                null=True,
                unique=True,
                verbose_name='رقم عملية شام كاش',
            ),
        ),
        migrations.AddField(
            model_name='balance_add',
            name='auto_verified',
            field=models.BooleanField(default=False, verbose_name='تحقق تلقائي'),
        ),
        migrations.AddField(
            model_name='balance_add',
            name='provider_response',
            field=models.TextField(blank=True, default='', verbose_name='رد المزود'),
        ),
    ]
