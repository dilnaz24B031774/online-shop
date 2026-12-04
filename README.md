**Lecture day and time:** Friday, 9:00–12:00 · **Group:** 9 — Online Shop · **Team number:** 9 · **Project name:** SaudaGo — Online Shop

# SaudaGo — Online Shop

Team project for the course *Basics of Information Systems*. A multilingual (English, Russian, Kazakh) online shop for Kazakhstan.

**Stack:** Django 5 + Django REST Framework · PostgreSQL 16 · Angular 19 · JWT login

## Team (IDs only)

| Student ID | GitHub username | My contribution |
| ---------- | --------------- | --------------- |
| 24B031942 | Inzhu060 | Systems analysis & requirements, team lead: README, `docs/` (aim, objectives, competitors, SWOT, use-case and ER documentation), group report |
| 24B031774 | dilnaz24B031774 | Data & database: PostgreSQL schema, models, ER diagram, seed data, repository structure (`src/`, `seed/`) |
| 24B031877 | Yersaiyn01 | Security & architecture: JWT authentication, roles, login protection, Google sign-in, password recovery |
| 24B031953 | OishyAyaulym | Testing, analytics & integration: backend and end-to-end tests, connection of frontend and API |
| 24B031927 | di1yara | Application development: Angular website (pages and user interface) |

## What the system does

**For customers**
- Catalogue with 15 categories, search, filters (brand, price, rating, in stock) and sorting
- Product page with photo gallery, reviews with photos, similar products
- Sizes for clothes and shoes, cart, favourites, "notify me when back in stock"
- Checkout: card (saved cards as tokens), QR payment from a phone, bank transfer, cash, instalments
- Promo codes, order cancel / refund, reorder, notifications
- Delivery by city, courier tracking on a map
- Profile and settings: language, currency, dark theme
- Sign in with Google, password recovery by e-mail or Telegram, login protection
- Support chat, complaints book, shopping assistant

**For staff** (`/staff/` and `/admin/`)
- Products, sizes, photos, orders, payments, refunds, promo codes
- Reports, purchase export, database backups, complaints, roles (manager / admin)

**Database:** 31 tables of the shop with constraints (CHECK, UNIQUE, foreign keys) and indexes. Checkout runs in one transaction with row locks, so two people cannot buy the last item.

```text
Angular (port 4200)  ──HTTP + JSON──▶  Django REST API (port 8000)  ──▶  PostgreSQL
```

## Status of the 4 demo components

| Component | Status | Where to see it |
| --------- | ------ | --------------- |
| 5+ functions | ✅ Works | registration and login (JWT), catalogue, cart, checkout and payment, orders, cancel + refund, reviews, promo codes, courier tracking, complaints |
| Multi-language | ✅ Works | EN / RU / ҚАЗ switch in the site header (interface and product names; DB columns `name_en`, `name_ru`, `name_kk`) |
| Search | ✅ Works | search box in the header: products and categories, with filters and sorting |
| Admin panel | ✅ Works | `http://127.0.0.1:8000/admin/` (Django admin) and `http://127.0.0.1:8000/staff/` (staff panel), role-based access |

## Repository structure

```text
docs/    aim, objectives, competitors, SWOT, use-case diagram, ER diagram (erd.png), SQL schema
src/     the code: config/, shop/ (Django), frontend/ (Angular), e2e/ (Playwright), manage.py, requirements.txt
seed/    demo data and how to load it
AI_USAGE.md   which AI tools we used, for what, and what we checked or changed
.env.example  example settings (no real passwords)
```

## How to run

**Needs:** Python 3.11+, Node.js 20+, PostgreSQL 16 with an empty database (name from `.env`).

```bash
git clone https://github.com/dilnaz24B031774/online-shop.git
cd online-shop

# 1. settings: copy the example next to manage.py and write your own local DB password
cp .env.example src/.env

# 2. backend (terminal 1)
cd src
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
python3 manage.py migrate
python3 manage.py seed_shop       # first time: demo users, products and orders
python3 manage.py runserver

# 3. frontend (terminal 2)
cd src/frontend
npm install
npm start
```

- Quick try without PostgreSQL (Git Bash / Linux / macOS): put `USE_SQLITE=1` in front of every `manage.py` command, for example `USE_SQLITE=1 python3 manage.py migrate`, then `USE_SQLITE=1 python3 manage.py seed_shop` and `USE_SQLITE=1 python3 manage.py runserver`.
- Website: http://localhost:4200
- Staff panel: http://127.0.0.1:8000/staff/ · Admin: http://127.0.0.1:8000/admin/
- Demo accounts (local demo data only, not real passwords; demo password `Shop2026!`): `aigerim`, `dana`, `timur` (customers), `manager`, `admin`. If a password does not work: `python3 manage.py reset_demo_passwords` (only with `DEBUG=1`).
- Optional settings in `.env`: Gmail SMTP, Telegram bot token, Google client ID. Without them the shop works, only those features are off.

## Tests

```bash
cd src
python3 manage.py test shop            # backend (about 400 tests)
cd frontend && npm test                # frontend unit tests (about 68 tests)
cd ../e2e && npx playwright test       # end-to-end (23 tests)
cd ../performance_tests && pytest      # performance (16 tests)
```

## Documents

- [Aim and objectives](docs/01_aim_and_objectives.md)
- [Competitors and SWOT](docs/02_competitors_swot.md)
- [Use-case diagram](docs/03_use_case_diagram.md)
- [ER diagram](docs/04_er_diagram.md) · full picture: [docs/erd.png](docs/erd.png) · SQL: [docs/online_shop.sql](docs/online_shop.sql)
- [AI usage](AI_USAGE.md)
