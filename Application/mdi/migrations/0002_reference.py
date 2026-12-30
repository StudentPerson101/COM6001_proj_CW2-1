from django.db import migrations

from mdi.reference_data import model, seed


def install(apps, schema_editor):
    for table, rows in seed().items():
        cls = model(apps, table)
        cls.objects.bulk_create([cls(**row) for row in rows])


class Migration(migrations.Migration):
    dependencies = [("mdi", "0001_initial")]
    operations = [migrations.RunPython(install)]
