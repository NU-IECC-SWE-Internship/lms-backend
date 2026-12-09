# LMS Backend

Django backend for the IECC Learning Management System.

## Commerce flow

```text
Wishlist  →  (optional) Cart  →  Order (+ OrderCoupon)  →  Payment  →  Enrollment
                ↑                      ↑
             Course                 Coupon
```

```mermaid
flowchart LR
  Course --> Wishlist
  Course --> Cart
  Wishlist -.->|"optional"| Cart
  Cart --> Order
  Coupon --> OrderCoupon
  OrderCoupon --> Order
  Order --> Payment
  Payment -->|"on success"| Enrollment
```

1. Student saves a **Course** to a **Wishlist** (optional) or adds it straight to the **Cart**.
2. Checkout turns the cart into an **Order** (with **OrderItem** price snapshots).
3. An optional **Coupon** is recorded via **OrderCoupon**.
4. A **Payment** is created for the order.
5. On payment success, the student gets an **Enrollment** for each purchased course.
