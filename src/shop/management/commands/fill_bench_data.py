"""Fills a SEPARATE benchmark database with many rows, to measure indexes with EXPLAIN ANALYZE.

Safety: works only when the database name ends with "_bench", so it never touches the real shop data.

    createdb saudago_bench
    POSTGRES_DB=saudago_bench python3 manage.py migrate
    POSTGRES_DB=saudago_bench python3 manage.py seed_shop
    POSTGRES_DB=saudago_bench python3 manage.py fill_bench_data
    POSTGRES_DB=saudago_bench python3 manage.py db_explain
"""
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction


class Command(BaseCommand):
    help = "Adds many users, products, orders and reviews to a *_bench database (for EXPLAIN ANALYZE)."

    def add_arguments(self, parser):
        parser.add_argument("--products", type=int, default=100_000)
        parser.add_argument("--users", type=int, default=5_000)
        parser.add_argument("--orders", type=int, default=200_000)
        parser.add_argument("--reviews", type=int, default=100_000)

    def handle(self, *args, **o):
        name = connection.settings_dict["NAME"]
        if connection.vendor != "postgresql" or not str(name).endswith("_bench"):
            raise CommandError(f'Database "{name}" is not a benchmark database. '
                               "Use a separate PostgreSQL database whose name ends with _bench.")

        with transaction.atomic(), connection.cursor() as cur:
            cur.execute("SELECT count(*) FROM categories WHERE is_active")
            if cur.fetchone()[0] == 0:
                raise CommandError("No categories: run seed_shop first.")

            # users (password "!" = cannot log in)
            cur.execute("""
                INSERT INTO users (password, is_superuser, username, first_name, last_name, is_staff, is_active,
                                   date_joined, email, phone, role, preferred_language, preferred_currency)
                SELECT '!', false, 'bench_user_' || g, 'Bench', 'User', false, true,
                       now() - (g %% 700) * interval '1 day', 'bench' || g || '@example.com', '', 'customer', 'en', 'KZT'
                FROM generate_series(1, %s) g""", [o["users"]])

            # products spread over all active categories (every 10th one is inactive)
            cur.execute("""
                WITH cats AS (SELECT array_agg(id ORDER BY id) AS ids FROM categories WHERE is_active)
                INSERT INTO products (name_en, name_ru, name_kk, sku, description_en, description_ru, description_kk,
                                      price, stock_quantity, is_active, created_at, updated_at, category_id,
                                      brand, image_url, gender)
                SELECT 'Bench product ' || g, 'Тестовый товар ' || g, 'Сынақ тауар ' || g, 'BENCH-' || g, '', '', '',
                       (1 + (g * 37) %% 2000)::numeric, g %% 50, (g %% 10 <> 0),
                       now() - (g %% 900) * interval '1 hour', now(),
                       cats.ids[1 + g %% array_length(cats.ids, 1)],
                       'Brand ' || (g %% 300), '', ''
                FROM generate_series(1, %s) g, cats""", [o["products"]])

            # orders of the bench users
            cur.execute("""
                WITH u AS (SELECT array_agg(id ORDER BY id) AS ids FROM users WHERE username LIKE 'bench_user_%%')
                INSERT INTO orders (status, shipping_address, total_amount, created_at, updated_at, user_id,
                                    discount_amount, is_demo)
                SELECT (ARRAY['pending','paid','shipped','delivered','cancelled'])[1 + g %% 5], 'Almaty, Abay 1',
                       (10 + g %% 500)::numeric, now() - (g %% 365) * interval '1 day', now(),
                       u.ids[1 + g %% array_length(u.ids, 1)], 0, true
                FROM generate_series(1, %s) g, u""", [o["orders"]])

            # one line per bench order
            cur.execute("""
                WITH p AS (SELECT array_agg(id ORDER BY id) AS ids FROM products WHERE sku LIKE 'BENCH-%%')
                INSERT INTO order_items (quantity, unit_price, order_id, product_id, refunded_quantity, size)
                SELECT 1 + o.id %% 3, 10, o.id, p.ids[1 + o.id %% array_length(p.ids, 1)], 0, ''
                FROM orders o, p WHERE o.shipping_address = 'Almaty, Abay 1' AND o.is_demo""", [])

            # reviews: different (user, product) pairs
            cur.execute("""
                WITH u AS (SELECT array_agg(id ORDER BY id) AS ids FROM users WHERE username LIKE 'bench_user_%%'),
                     p AS (SELECT array_agg(id ORDER BY id) AS ids FROM products WHERE sku LIKE 'BENCH-%%')
                INSERT INTO reviews (rating, comment, created_at, product_id, user_id)
                SELECT 1 + g %% 5, '', now(), p.ids[1 + g %% array_length(p.ids, 1)],
                       u.ids[1 + (g / array_length(p.ids, 1)) %% array_length(u.ids, 1)]
                FROM generate_series(1, %s) g, u, p
                ON CONFLICT DO NOTHING""", [o["reviews"]])

            cur.execute("ANALYZE")
        self.stdout.write(self.style.SUCCESS(
            f"Benchmark data added to {name}: {o['users']} users, {o['products']} products, "
            f"{o['orders']} orders, up to {o['reviews']} reviews."))