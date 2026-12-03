"""Similar products under a product: same category and close price first."""
from decimal import Decimal

from django.test import TestCase
from rest_framework.test import APIClient

from .models import Category, Product


class SimilarProductsTests(TestCase):
    def setUp(self):
        self.laptops = Category.objects.create(name_en="Laptops", name_ru="Ноутбуки", name_kk="Ноутбуктер")
        self.shoes = Category.objects.create(name_en="Shoes", name_ru="Обувь", name_kk="Аяқ киім")
        make = lambda sku, cat, price, **kw: Product.objects.create(
            sku=sku, category=cat, name_en=sku, name_ru=sku, name_kk=sku, price=Decimal(price),
            stock_quantity=kw.pop("stock", 5), image_url=kw.pop("image", "https://img.example/x.jpg"), **kw)
        self.main = make("L-MAIN", self.laptops, "1000", brand="Dell")
        self.close = make("L-CLOSE", self.laptops, "1050")
        self.far = make("L-FAR", self.laptops, "300")
        self.brand = make("L-BRAND", self.laptops, "600", brand="Dell")
        self.empty = make("L-EMPTY", self.laptops, "1000", stock=0)
        self.no_photo = make("L-NOPHOTO", self.laptops, "1000", image="")
        self.hidden = make("L-HIDDEN", self.laptops, "1000", is_active=False)
        self.shoe = make("S-1", self.shoes, "980")
        self.api = APIClient()

    def skus(self, product, limit=8):
        response = self.api.get(f"/api/products/{product.pk}/similar/", {"limit": limit})
        self.assertEqual(response.status_code, 200)
        return [p["sku"] for p in response.json()]

    def test_same_category_ranked_and_filled_by_price(self):
        self.assertEqual(self.skus(self.main),
                         ["L-BRAND", "L-CLOSE", "L-FAR", "L-NOPHOTO", "L-EMPTY", "S-1"])

    def test_never_the_product_itself_or_hidden_products(self):
        skus = self.skus(self.main)
        self.assertNotIn("L-MAIN", skus)
        self.assertNotIn("L-HIDDEN", skus)

    def test_limit_and_bad_values(self):
        self.assertEqual(len(self.skus(self.main, 2)), 2)
        self.assertEqual(len(self.skus(self.main, "abc")), 6)
        self.assertEqual(self.api.get(f"/api/products/{self.hidden.pk}/similar/").status_code, 404)
