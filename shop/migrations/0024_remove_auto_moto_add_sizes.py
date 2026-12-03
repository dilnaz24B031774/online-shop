from django.db import migrations

from shop.sizes import apply_sizes


def forwards(apps, schema_editor):
    Category = apps.get_model("shop", "Category")
    Product = apps.get_model("shop", "Product")
    OrderItem = apps.get_model("shop", "OrderItem")
    ProductSize = apps.get_model("shop", "ProductSize")

    # 1. The "Auto & Moto" category is not sold any more.
    #    Products that are in old orders stay (orders keep their history) but are hidden.
    for category in Category.objects.filter(name_en="Auto & Moto"):
        products = Product.objects.filter(category=category)
        ordered = set(OrderItem.objects.filter(product__in=products).values_list("product_id", flat=True))
        products.exclude(pk__in=ordered).delete()
        if Product.objects.filter(category=category).exists():
            Product.objects.filter(category=category).update(is_active=False)
            category.is_active = False
            category.save(update_fields=["is_active"])
        else:
            category.delete()

    # 2. Sizes and gender for clothes and shoes that are already in the database
    apply_sizes(Product, ProductSize)


class Migration(migrations.Migration):
    dependencies = [("shop", "0023_sizes_gender")]
    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
