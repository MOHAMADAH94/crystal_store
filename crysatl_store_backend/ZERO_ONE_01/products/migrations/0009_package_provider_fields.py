from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('products', '0008_product_allow_decimal_qty'),
    ]

    operations = [
        migrations.AddField(
            model_name='package',
            name='provider',
            field=models.CharField(
                blank=True,
                choices=[
                    ('', 'بدون مزود'),
                    ('fourreply', '4reply (ببجي / فري فاير)'),
                    ('sw_games', 'SW-Games'),
                ],
                default='fourreply',
                help_text='للباقات التي تُشحن عبر 4reply اختر 4reply',
                max_length=20,
                verbose_name='مزود الشحن',
            ),
        ),
        migrations.AddField(
            model_name='package',
            name='provider_product_id',
            field=models.CharField(
                blank=True,
                default='',
                help_text='مثال 4reply: uc:uc-60 أو freefire:28',
                max_length=100,
                verbose_name='معرف منتج المزود',
            ),
        ),
        migrations.AlterField(
            model_name='package',
            name='denomination_id',
            field=models.IntegerField(
                blank=True,
                null=True,
                verbose_name='معرف SW-Games',
            ),
        ),
    ]
