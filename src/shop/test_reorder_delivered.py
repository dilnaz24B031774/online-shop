"""Order again, the courier's "handed over" button, phone-ready courier links and demo passwords."""
from decimal import Decimal
from io import StringIO

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from . import services
from .models import Address, CartItem, Category, DeliveryTracking, Notification, Order, Payment, Product, User
from .staff import courier_link_warning
from .test_tracking import TrackingFixture


class ReorderTests(TestCase):
    def setUp(self):
        self.buyer = User.objects.create_user("aigerim", "a@ex.com", "Shop2026!")
        self.addr = Address.objects.create(user=self.buyer, city="Almaty", street="Abay 1")
        cat = Category.objects.create(name_en="Electronics", name_ru="Электроника", name_kk="Электроника")
        self.mouse = Product.objects.create(sku="M1", category=cat, name_en="Mouse", name_ru="Мышь", name_kk="Т",
                                            price=Decimal("30"), stock_quantity=20)
        self.book = Product.objects.create(sku="B1", category=cat, name_en="Book", name_ru="Книга", name_kk="К",
                                           price=Decimal("10"), stock_quantity=20)
        for product, quantity in ((self.mouse, 2), (self.book, 3)):
            CartItem.objects.create(user=self.buyer, product=product, quantity=quantity)
        self.order = services.place_order(self.buyer, self.addr, "card")
        self.api = APIClient()
        self.api.force_authenticate(self.buyer)

    def reorder(self, order=None):
        return self.api.post(f"/api/orders/{(order or self.order).pk}/reorder/", {}, format="json")

    def test_products_go_back_to_the_cart(self):
        data = self.reorder().json()
        self.assertEqual(len(data["added"]), 2)
        self.assertEqual({i.product_id: i.quantity for i in CartItem.objects.filter(user=self.buyer)},
                         {self.mouse.pk: 2, self.book.pk: 3})
        self.assertEqual(data["cart"]["count"], 5)
        self.assertFalse(Order.objects.filter(user=self.buyer).exclude(pk=self.order.pk).exists())   # nothing ordered

    def test_stock_and_unavailable_products(self):
        Product.objects.filter(pk=self.mouse.pk).update(stock_quantity=1)
        Product.objects.filter(pk=self.book.pk).update(is_active=False)
        data = self.reorder().json()
        self.assertEqual([p["en"] for p in data["limited"]], ["Mouse"])
        self.assertEqual([p["en"] for p in data["skipped"]], ["Book"])
        self.assertEqual(CartItem.objects.get(user=self.buyer, product=self.mouse).quantity, 1)
        self.assertFalse(CartItem.objects.filter(user=self.buyer, product=self.book).exists())

    def test_adds_to_what_is_already_in_the_cart(self):
        CartItem.objects.create(user=self.buyer, product=self.mouse, quantity=1)
        self.reorder()
        self.assertEqual(CartItem.objects.get(user=self.buyer, product=self.mouse).quantity, 3)

    def test_only_own_orders(self):
        other = User.objects.create_user("dana", "d@ex.com", "Shop2026!")
        self.api.force_authenticate(other)
        self.assertEqual(self.reorder().status_code, 404)
        self.assertEqual(APIClient().post(f"/api/orders/{self.order.pk}/reorder/").status_code, 401)


class CourierDeliveredTests(TrackingFixture):
    def delivered(self, token):
        return self.api.post("/api/courier/delivered/", {"token": token}, format="json")

    def test_courier_marks_the_order_delivered(self):
        token = self.share()
        self.api.force_authenticate(None)
        self.assertEqual(self.location(token).status_code, 200)
        response = self.delivered(token)
        self.assertEqual(response.status_code, 200)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.DELIVERED)
        tracking = DeliveryTracking.objects.get(pk=self.tracking.pk)
        self.assertIsNone(tracking.share_token_hash)                  # link switched off
        self.assertIsNone(tracking.courier_lat)                       # last position forgotten
        self.assertTrue(Notification.objects.filter(user=self.owner, order=self.order).exists())
        self.assertIn(self.delivered(token).status_code, (403, 410))  # cannot be used again
        self.assertIn(self.location(token).status_code, (403, 410))

    def test_cash_on_delivery_shows_the_amount_and_becomes_paid(self):
        Order.objects.filter(pk=self.order.pk).update(total_amount=Decimal("42.50"))
        Payment.objects.create(order=self.order, method=Payment.Method.CASH, amount=Decimal("42.50"),
                               status=Payment.Status.PENDING)
        token = self.share()
        self.api.force_authenticate(None)
        session = self.api.post(self.session_url, {"token": token}, format="json").json()
        self.assertEqual(session["collect_cash"], "42.50")
        self.delivered(token)
        self.assertEqual(Payment.objects.get(order=self.order).status, Payment.Status.PAID)

    def test_wrong_token_changes_nothing(self):
        self.share()
        self.api.force_authenticate(None)
        self.assertEqual(self.delivered("x" * 43).status_code, 403)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.SHIPPED)


class CourierLinkWarningTests(TestCase):
    def test_links_a_phone_cannot_use_are_flagged(self):
        self.assertIn("localhost", courier_link_warning("http://localhost:4200/courier#abc"))
        self.assertIn("http", courier_link_warning("http://192.168.1.5:4200/courier#abc"))
        self.assertEqual(courier_link_warning("https://shop.trycloudflare.com/courier#abc"), "")
        self.assertEqual(courier_link_warning(""), "")


class DemoPasswordTests(TestCase):
    @override_settings(DEBUG=True)
    def test_resets_demo_accounts_to_the_readme_password(self):
        User.objects.create_user("admin", "admin@shop.kz", "Other123!")
        User.objects.create_user("manager", "manager@shop.kz", "Other123!")
        call_command("reset_demo_passwords", stdout=StringIO())
        admin, manager = User.objects.get(username="admin"), User.objects.get(username="manager")
        self.assertTrue(admin.check_password("Shop2026!") and admin.is_superuser and admin.is_staff)
        self.assertTrue(manager.check_password("Shop2026!") and manager.is_staff and not manager.is_superuser)

    @override_settings(DEBUG=False)
    def test_refuses_on_a_real_shop(self):
        User.objects.create_user("admin", "admin@shop.kz", "Other123!")
        with self.assertRaises(CommandError):
            call_command("reset_demo_passwords", stdout=StringIO())
        self.assertTrue(User.objects.get(username="admin").check_password("Other123!"))
