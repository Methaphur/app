import django.core.validators
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('app', '0003_course_owner_and_program'),
        ('listings', '0001_initial'),
    ]

    operations = [
        migrations.RenameField(model_name='listing', old_name='seller', new_name='op'),
        migrations.AddField(
            model_name='listing',
            name='hidden',
            field=models.BooleanField(default=False, help_text='Hides it from everyone but its owner.'),
        ),
        migrations.AlterModelOptions(
            name='condition',
            options={'ordering': ['pk']},
        ),
        migrations.AlterModelOptions(
            name='listingtype',
            options={'ordering': ['pk']},
        ),
        migrations.AlterModelOptions(
            name='location',
            options={'ordering': ['pk']},
        ),
        migrations.AlterField(
            model_name='condition',
            name='condition',
            field=models.CharField(max_length=100, unique=True),
        ),
        migrations.AlterField(
            model_name='listing',
            name='category',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='listings.listingtype', verbose_name='Category'),
        ),
        migrations.AlterField(
            model_name='listing',
            name='condition',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='listings.condition', verbose_name='Item Condition'),
        ),
        migrations.AlterField(
            model_name='listing',
            name='description',
            field=models.TextField(max_length=2000, verbose_name='Description'),
        ),
        migrations.AlterField(
            model_name='listing',
            name='location',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='listings.location', verbose_name='Location'),
        ),
        migrations.AlterField(
            model_name='listing',
            name='price',
            field=models.IntegerField(validators=[django.core.validators.MinValueValidator(0)], verbose_name='Price (in Rupees)'),
        ),
        migrations.AlterField(
            model_name='listingtype',
            name='name',
            field=models.CharField(max_length=100, unique=True),
        ),
        migrations.AlterField(
            model_name='location',
            name='location',
            field=models.CharField(max_length=100, unique=True),
        ),
    ]
