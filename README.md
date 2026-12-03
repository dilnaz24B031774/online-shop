# SaudaGo — Online Shop

Team project for the course **Basics of Information Systems**.
An online shop for Kazakhstan in three languages (English, Russian, Kazakh).

**Stack:** Django 5 + Django REST Framework · PostgreSQL 16 · Angular 19 · JWT login

## Team

| Name | Role |
|---|---|
| Nurbergenova Inzhu | Systems Analysis & Requirements |
| Zhanabergenova Dilnaz | Data & Database |
| Nokhat Dilyara | Application & Development |
| Maralbekuly Yersaiyn | Architecture & Security |
| Oishy Ayaulym | Testing, Analytics & Integration |

## What is in the project

**For customers**
- Catalogue with 15 categories, search, filters (brand, price, rating, in stock) and sorting
- Product page with photo gallery, reviews with photos, similar products
- Sizes for clothes and shoes; women's items are listed first, then men's
- Cart, favourites, "notify me when it is back in stock", recently viewed
- Checkout: card (saved cards as tokens), QR payment from a phone, bank transfer, cash, installments
- Promo codes, bonus points, order cancel / refund, reorder
- Delivery by city, courier tracking on a map, notifications
- Profile and settings: language, currency, dark theme
- Sign in with Google, password recovery by email or Telegram, login protection
- Support chat, complaints book, shopping assistant

**For staff** (`/staff/` and `/admin/`)
- Products, sizes, photos, orders, payments, refunds, promo codes
- Reports, purchase export, database backups, complaints, roles (manager / admin)

**Database**
- 30+ tables with constraints (CHECK, UNIQUE, foreign keys) and indexes
- Checkout runs in one transaction with row locks, so two people cannot buy the last item
- ERD: [`docs/erd.png`](docs/erd.png) · SQL schema: [`docs/online_shop.sql`](docs/online_shop.sql)

## Folders

```
config/     Django settings and urls
shop/       models, API, services, admin, management commands, tests
frontend/   Angular website
e2e/        Playwright end-to-end tests
docs/       ERD and SQL schema
```

## How to run

You need Python 3.11+, Node.js 20+ and PostgreSQL.

```bash
cp .env.example .env       # write your database name, user and password
```

**Backend**

```bash
python3 -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
python3 manage.py migrate
python3 manage.py seed_shop        # first time: demo users, products and orders
python3 manage.py load_catalog     # existing database: adds new products, photos and sizes
python3 manage.py runserver
```

**Frontend**

```bash
cd frontend
npm install
npm start
```

Website: http://localhost:4200 · Staff panel: http://127.0.0.1:8000/staff/ · Admin: http://127.0.0.1:8000/admin/

**Demo accounts** (password `Shop2026!`): `aigerim`, `dana`, `timur` (customers), `manager`, `admin`.
If a password does not work: `python3 manage.py reset_demo_passwords` (only with `DEBUG=1`).

Optional settings in `.env`: Gmail SMTP (`EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` — a Google app password),
Telegram bot token, Google client ID. Without them the shop works, only those features are off.

## Tests

```bash
python3 manage.py test shop     # backend
cd e2e && npx playwright test   # end-to-end
```

## Database docs

```bash
python3 manage.py db_docs       # redraws docs/erd.png from the models (needs mermaid-cli: npm i -g @mermaid-js/mermaid-cli)
```
