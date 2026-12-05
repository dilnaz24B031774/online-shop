"""Shows the PostgreSQL plan and real time (EXPLAIN ANALYZE) of the most used shop queries.

    python3 manage.py db_explain            # short: plan type, indexes used, time
    python3 manage.py db_explain --full     # the whole plan

The queries are built with the same Django code as the API, so the plan is the one the website gets.
"""
import re

from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.db.models import Count, Q

from shop.api import _products
from shop.models import Order, OrderItem, Product


def explain(queryset):
    sql, params = queryset.query.sql_with_params()
    with connection.cursor() as cur:
        cur.execute("EXPLAIN (ANALYZE, BUFFERS) " + sql, params)
        return [row[0] for row in cur.fetchall()]


class Command(BaseCommand):
    help = "EXPLAIN ANALYZE of the catalogue, search and order-history queries."

    def add_arguments(self, parser):
        parser.add_argument("--full", action="store_true", help="print the whole plan")

    def handle(self, *args, **options):
        if connection.vendor != "postgresql":
            raise CommandError("EXPLAIN ANALYZE here is for PostgreSQL.")

        category = (Product.objects.values("category").annotate(n=Count("id")).order_by("-n").first() or {}).get("category")
        user_id = Order.objects.values("user").annotate(n=Count("id")).order_by("-n").values_list("user", flat=True).first()
        product_id = OrderItem.objects.values_list("product", flat=True).first()

        queries = [
            ("Catalogue: one category, cheapest first", _products().filter(category_id=category).order_by("price")),
            ("Catalogue: one category, newest first", _products().filter(category_id=category).order_by("-id")),
            ("Search (?q=phone), same filter as the API", _products().filter(
                Q(name_en__icontains="phone") | Q(name_ru__icontains="phone") | Q(name_kk__icontains="phone")
                | Q(sku__icontains="phone") | Q(brand__icontains="phone"))),
            ("My orders: one customer, newest first", Order.objects.filter(user_id=user_id).order_by("-created_at")),
            ("Sold count of one product (popular sort)", OrderItem.objects.filter(product_id=product_id)
             .exclude(order__status="cancelled")),
        ]
        self.stdout.write(f"Rows: products={Product.objects.count()}, orders={Order.objects.count()}, "
                          f"order_items={OrderItem.objects.count()}\n")
        for title, qs in queries:
            plan = explain(qs)
            self.stdout.write(self.style.MIGRATE_HEADING(title))
            if options["full"]:
                self.stdout.write("\n".join(plan))
            else:
                scans = sorted({m.group(0) for line in plan
                                for m in re.finditer(r"(Index Only Scan|Index Scan|Bitmap Index Scan|Seq Scan)"
                                                     r"(?: using \w+)? on \w+", line)})
                time = next((line for line in plan if line.startswith("Execution Time")), "")
                self.stdout.write("  " + "\n  ".join(scans))
                self.stdout.write(f"  {time}")
            self.stdout.write("")