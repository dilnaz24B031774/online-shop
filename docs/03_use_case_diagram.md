# Use-case diagram

```mermaid
flowchart LR
    G([Guest])
    C([Customer])
    M([Manager])
    A([Administrator])

    subgraph SYS[SaudaGo Online Shop]
        U1((Browse catalogue))
        U2((Search and filter))
        U3((Switch language))
        U4((Register / Log in))
        U5((Manage cart))
        U6((Place order and pay))
        U7((Cancel order and get refund))
        U8((Write review))
        U9((Track courier on map))
        U10((Apply promo code))
        U11((Send complaint / use support chat))
        U12((Manage products, orders, refunds))
        U13((Answer complaints))
        U14((Manage users and roles))
    end

    G --- U1
    G --- U2
    G --- U3
    G --- U4
    C -. extends Guest .-> G
    C --- U5
    C --- U6
    C --- U7
    C --- U8
    C --- U9
    C --- U10
    C --- U11
    M -. extends Customer .-> C
    M --- U12
    M --- U13
    A -. extends Manager .-> M
    A --- U14
```

**Actors:** Guest, Customer, Manager, Administrator (4). **Use cases:** 14.

![Use-case diagram](use_case_diagram.png)
