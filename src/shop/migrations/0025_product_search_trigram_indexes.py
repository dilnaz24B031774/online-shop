"""Fast product search.

The API searches with icontains ("phone" anywhere in the name), which PostgreSQL turns into
UPPER(name) LIKE '%PHONE%'. A normal B-tree index cannot help with a leading %, so every search read
the whole products table. GIN trigram indexes (pg_trgm) on the same UPPER(...) expressions let
PostgreSQL find the rows through the index. Measured with `manage.py db_explain` on 100 000 products:
see docs/05_indexes.md.

Only for PostgreSQL. If the extension cannot be created (no rights), the migration skips the indexes
and search still works, just without them.
"""
from django.db import migrations

COLUMNS = ["name_en", "name_ru", "name_kk", "brand", "sku"]


def create(apps, schema_editor):
    conn = schema_editor.connection
    if conn.vendor != "postgresql":
        return
    with conn.cursor() as cur:
        try:
            cur.execute("SAVEPOINT trgm")
            cur.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
            cur.execute("RELEASE SAVEPOINT trgm")
        except Exception:
            cur.execute("ROLLBACK TO SAVEPOINT trgm")
            print("\n  pg_trgm is not available: search indexes skipped (search still works).")
            return
        for col in COLUMNS:
            cur.execute(f"CREATE INDEX IF NOT EXISTS product_{col}_trgm_idx "
                        f"ON products USING gin (UPPER({col}) gin_trgm_ops)")


def drop(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    with schema_editor.connection.cursor() as cur:
        for col in COLUMNS:
            cur.execute(f"DROP INDEX IF EXISTS product_{col}_trgm_idx")


class Migration(migrations.Migration):
    dependencies = [("shop", "0024_remove_auto_moto_add_sizes")]
    operations = [migrations.RunPython(create, drop)]