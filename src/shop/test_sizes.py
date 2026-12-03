from django.test import TestCase
from rest_framework.test import APIClient

from shop.models import Address, CartItem, Category, Order, Product, ProductSize, User


class SizeTests(TestCase):
    def setUp(self):
        shoes = Category.objects.create(name_en="Shoes", name_ru="Обувь", name_kk="Аяқ киім")
        books = Category.objects.create(name_en="Books", name_ru="Книги", name_kk="Кітаптар")
        self.shoe = Product.objects.create(category=shoes, sku="SH-T1", name_en="Boot", price=50,
                                           stock_quantity=3, gender="women")
        for i, label in enumerate(["37", "38"]):
            ProductSize.objects.create(product=self.shoe, label=label, position=i)
        self.book = Product.objects.create(category=books, sku="BK-T1", name_en="Book", price=10, stock_quantity=5)
        self.user = User.objects.create_user("aigerim", "a@ex.com", "Shop2026!")
        self.c = APIClient()
        self.c.force_authenticate(self.user)

    def post(self, **data):
        return self.c.post("/api/cart/", data, format="json")

    def test_size_is_required_for_shoes(self):
        r = self.post(product_id=self.shoe.id, quantity=1)
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["code"], "size_required")
        self.assertEqual(self.post(product_id=self.shoe.id, quantity=1, size="40").status_code, 400)

    def test_two_sizes_are_two_lines_and_share_stock(self):
        self.assertEqual(self.post(product_id=self.shoe.id, quantity=2, size="37").status_code, 200)
        r = self.post(product_id=self.shoe.id, quantity=1, size="38")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(sorted(i["size"] for i in r.json()["items"]), ["37", "38"])
        self.assertEqual(self.post(product_id=self.shoe.id, quantity=2, size="38").status_code, 400)

    def test_product_without_sizes_ignores_size(self):
        r = self.post(product_id=self.book.id, quantity=1, size="M")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["items"][0]["size"], "")

    def test_order_keeps_the_size(self):
        self.post(product_id=self.shoe.id, quantity=1, size="38")
        address = Address.objects.create(user=self.user, city="Almaty", street="Abay 1")
        r = self.c.post("/api/checkout/", {"address_id": address.id, "method": "cash_on_delivery"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.json()["items"][0]["size"], "38")
        self.assertFalse(CartItem.objects.filter(user=self.user).exists())
        self.shoe.refresh_from_db()
        self.assertEqual(self.shoe.stock_quantity, 2)
        self.assertEqual(Order.objects.get().items.get().size, "38")

    def test_product_api_lists_sizes_and_gender(self):
        data = APIClient().get(f"/api/products/{self.shoe.id}/").json()
        self.assertEqual(data["sizes"], ["37", "38"])
        self.assertEqual(data["gender"], "women")
