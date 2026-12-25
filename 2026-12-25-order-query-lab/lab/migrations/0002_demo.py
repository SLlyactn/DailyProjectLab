from django.db import migrations


def seed(apps, schema_editor):
    Carrier = apps.get_model("lab", "Carrier")
    Order = apps.get_model("lab", "Order")
    carriers = [Carrier.objects.create(name=name) for name in ("云帆", "青鸟", "飞桥", "星舟")]
    Order.objects.bulk_create([
        Order(number=f"LAB-{i+1:03}", carrier=carriers[i % len(carriers)])
        for i in range(300)
    ])


class Migration(migrations.Migration):
    dependencies = [("lab", "0001_initial")]
    operations = [migrations.RunPython(seed)]
