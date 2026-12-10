"""Catalogue update for databases that already exist (a new database gets the same from seed_shop/load_catalog).

1. Removes the textbook "Database Systems" (BK-DB-SYS). If it is only in demo orders, those lines are removed and
   the order total is corrected; if a real customer ordered it, it is only hidden (order history stays).
2. Book covers now come from files inside the website (/catalog/bk-*.jpg).
3. Stationery gets the new names, brands and descriptions with characteristics.
"""
from decimal import Decimal

from django.db import migrations

BOOK_COVERS = {
    "BK-1984": "/catalog/bk-1984.jpg", "BK-CRIME": "/catalog/bk-crime.jpg", "BK-ALCHM": "/catalog/bk-alchm.jpg",
    "BK-PRINC": "/catalog/bk-princ.jpg", "BK-MOCKB": "/catalog/bk-mockb.jpg",
}
STATIONERY = ["ST-HIGHL", "ST-STICK", "ST-PLANR", "ST-PCASE", "ST-COLOR"]


def remove_db_textbook(Product, OrderItem, Order, Payment):
    product = Product.objects.filter(sku="BK-DB-SYS").first()
    if not product:
        return
    lines = OrderItem.objects.filter(product=product)
    if lines.filter(order__is_demo=False).exists():
        product.is_active = False
        product.save(update_fields=["is_active"])
        return
    for line in lines.select_related("order"):
        order, amount = line.order, line.unit_price * line.quantity
        line.delete()
        if not OrderItem.objects.filter(order=order).exists():
            Payment.objects.filter(order=order).delete()
            order.delete()
            continue
        order.total_amount = max(order.total_amount - amount, Decimal("0"))
        order.save(update_fields=["total_amount"])
        Payment.objects.filter(order=order).update(amount=order.total_amount)
    product.delete()


def forwards(apps, schema_editor):
    Product = apps.get_model("shop", "Product")
    ProductImage = apps.get_model("shop", "ProductImage")
    remove_db_textbook(Product, apps.get_model("shop", "OrderItem"), apps.get_model("shop", "Order"),
                       apps.get_model("shop", "Payment"))

    for sku, path in BOOK_COVERS.items():
        product = Product.objects.filter(sku=sku).first()
        if not product:
            continue
        product.image_url = path
        product.save(update_fields=["image_url"])
        ProductImage.objects.filter(product=product, url__contains="openlibrary.org").delete()
        if not ProductImage.objects.filter(product=product, url=path).exists():
            ProductImage.objects.create(product=product, url=path, position=0)

    from shop.management.commands.catalog_extra import NEW_PRODUCTS
    data = {row[0]: row for row in NEW_PRODUCTS if row[0] in STATIONERY}
    for sku, row in data.items():
        _, _, en, ru, kk, _, _, brand, _, d_en, d_ru, d_kk = row
        Product.objects.filter(sku=sku).update(name_en=en, name_ru=ru, name_kk=kk, brand=brand,
                                               description_en=d_en, description_ru=d_ru, description_kk=d_kk)


class Migration(migrations.Migration):
    dependencies = [("shop", "0025_product_search_trigram_indexes")]
    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
