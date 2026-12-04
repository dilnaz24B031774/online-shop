# ER diagram

The full diagram of all 31 shop tables is generated from the Django models: **[erd.png](erd.png)**. The SQL schema is in **[online_shop.sql](online_shop.sql)**.

Below is a simplified view of the core tables (real table and column names; PK = primary key, FK = foreign key).

```mermaid
erDiagram
    CATEGORIES ||--o{ PRODUCTS : contains
    PRODUCTS ||--o{ PRODUCT_IMAGES : has
    PRODUCTS ||--o{ PRODUCT_SIZES : has
    CITIES ||--o{ USERS : "lives in"
    USERS ||--o{ ADDRESSES : has
    USERS ||--o{ CART_ITEMS : puts
    PRODUCTS ||--o{ CART_ITEMS : "is in"
    USERS ||--o{ ORDERS : places
    ORDERS ||--|{ ORDER_ITEMS : contains
    PRODUCTS ||--o{ ORDER_ITEMS : "is in"
    ORDERS ||--|| PAYMENTS : "is paid by"
    ORDERS ||--o| DELIVERY_TRACKING : "is delivered by"
    ORDER_ITEMS ||--o{ REFUNDS : "is refunded in"
    USERS ||--o{ REVIEWS : writes
    PRODUCTS ||--o{ REVIEWS : has
    PROMO_CODES ||--o{ ORDERS : "discounts"

    CATEGORIES {
        bigint id PK
        varchar name_en
        varchar name_ru
        varchar name_kk
    }
    PRODUCTS {
        bigint id PK
        bigint category_id FK
        varchar sku
        numeric price
        int stock_quantity
        varchar brand
    }
    USERS {
        bigint id PK
        bigint city_id FK
        varchar username
        varchar email
        varchar role
    }
    ORDERS {
        bigint id PK
        bigint user_id FK
        bigint promo_code_id FK
        varchar status
        numeric total_amount
    }
    ORDER_ITEMS {
        bigint id PK
        bigint order_id FK
        bigint product_id FK
        int quantity
        numeric unit_price
    }
    PAYMENTS {
        bigint id PK
        bigint order_id FK
        varchar method
        numeric amount
        varchar status
    }
    REFUNDS {
        bigint id PK
        bigint order_id FK
        bigint order_item_id FK
        numeric amount
    }
    REVIEWS {
        bigint id PK
        bigint user_id FK
        bigint product_id FK
        smallint rating
    }
    CART_ITEMS {
        bigint id PK
        bigint user_id FK
        bigint product_id FK
        int quantity
    }
    ADDRESSES {
        bigint id PK
        bigint user_id FK
        varchar city
        varchar street
    }
    CITIES {
        bigint id PK
        varchar name_en
        smallint delivery_days_min
    }
    PRODUCT_IMAGES {
        bigint id PK
        bigint product_id FK
        varchar url
    }
    PRODUCT_SIZES {
        bigint id PK
        bigint product_id FK
        varchar label
    }
    DELIVERY_TRACKING {
        bigint id PK
        bigint order_id FK
        varchar courier_name
        int eta_minutes
    }
    PROMO_CODES {
        bigint id PK
        varchar code
        smallint discount_percent
    }
```
