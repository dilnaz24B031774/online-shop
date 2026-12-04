# Seed (demo data)

The shop starts with demo data so it is not empty.

| What | How to load | What it adds |
| ---- | ----------- | ------------ |
| Full demo data | `cd src && python3 manage.py seed_shop` | demo users, categories, products, orders |
| Extra catalogue | `cd src && python3 manage.py load_catalog` | new products, photos and sizes for an existing database |
| Catalogue file | `cd src && python3 manage.py loaddata ../seed/catalog.json` | categories, products, photos, sizes, cities |

`catalog.json` contains only catalogue data (no users and no passwords).
Demo accounts and their password are described in the main `README.md`.
