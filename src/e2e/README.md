# End-to-end tests (Playwright)

Playwright opens the website in a browser, signs in as `admin / Shop2026!`, adds a product to the cart,
pays by card, checks the pages and error messages, and at the end cancels the order (stock comes back).

| File | What it checks |
|---|---|
| `tests/auth.spec.ts` | login page, wrong password, show/hide password, sign in and out, redirect from `/cart`, language switch |
| `tests/catalog.spec.ts` | catalogue and prices, product page, search, "Add to cart" without login |
| `tests/cart.spec.ts` | add, `+` / `−`, remove, header counter, cart after reload |
| `tests/checkout.spec.ts` | full order with a test card, card errors, declined card, promo codes, cancel |

## Run

Start the backend (`runserver`) and the frontend (`npm start`) first. Then:

```bash
cd e2e
npm install
npx playwright install chromium   # once
npm test                          # headless
npm run test:headed               # with a browser window
npm run report                    # HTML report
```

Other addresses: `BASE_URL=http://localhost:4200 API_URL=http://localhost:8000/api npm test`.

Notes: tests run one by one (`admin` has one cart); the promo code test needs `python3 manage.py seed_shop --promo-only`.
