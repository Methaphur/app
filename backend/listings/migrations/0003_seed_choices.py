"""The choices people get when listing something. Admins can change them afterwards."""

from django.db import migrations

CATEGORIES = [
    'Bags/Luggage', 'Bicycles', 'Books', 'Electronics', 'Furniture', 'Gym Equipment', 'Musical Instruments',
    'Pillows/Mattresses', 'Sports Equipment', 'Stationery', 'Other',
]

CONDITIONS = ['Like New', 'Very Good', 'Good', 'Acceptable']

LOCATIONS = [
    'Krishna Hostel (DoH 1)', 'Bhagirathi Hostel (DoH 2)', 'Brahmaputra Hostel (DoH 3)', 'Ganga Hostel (DoH 4)',
    'Mahanadi Hostel (SoH 1)', 'Rushikulya Hostel (SoH 2)', 'Daya Hostel (SoH 3)', 'Kaveri Hostel (SoH 4)',
    'Yamuna Hostel (SoH 5)', 'Elsewhere',
]


def seed(apps, schema_editor):
    for model, field, names in (
        ('ListingType', 'name', CATEGORIES),
        ('Condition', 'condition', CONDITIONS),
        ('Location', 'location', LOCATIONS),
    ):
        for name in names:
            apps.get_model('listings', model).objects.get_or_create(**{field: name})


class Migration(migrations.Migration):

    dependencies = [
        ('listings', '0002_posts'),
    ]

    operations = [
        migrations.RunPython(seed, migrations.RunPython.noop),
    ]
