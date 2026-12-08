import django.db.models.deletion
from django.db import migrations, models

CATEGORIES = [
    'Badminton Racket', 'Bag', 'Book', 'Charger', 'Debit/Credit Card', 'Earphones', 'Keys', 'Money',
    'Notebook', 'Phone', 'Spectacles', 'Umbrella', 'Wallet', 'Water Bottle', 'Other',
]


class Migration(migrations.Migration):

    dependencies = [
        ('app', '0003_course_owner_and_program'),
        ('lnf', '0001_initial'),
    ]

    operations = [
        migrations.AlterModelOptions(name='item', options={'ordering': ['-created']}),
        migrations.RenameField(model_name='item', old_name='image', new_name='photo'),
        migrations.AlterField(
            model_name='item',
            name='photo',
            field=models.ImageField(blank=True, default='', upload_to='lnf/pics'),
            preserve_default=False,
        ),
        migrations.AlterField(
            model_name='item',
            name='op',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='app.profile', verbose_name='Owner'),
        ),
        migrations.AlterField(
            model_name='item',
            name='category',
            field=models.CharField(choices=[(name, name) for name in CATEGORIES], max_length=200),
        ),
        migrations.AlterField(
            model_name='item',
            name='desc',
            field=models.TextField(max_length=2000, verbose_name='Description of the Item'),
        ),
        migrations.AddField(
            model_name='item',
            name='hidden',
            field=models.BooleanField(default=False, help_text='Hides it from everyone but its owner.'),
        ),
    ]
