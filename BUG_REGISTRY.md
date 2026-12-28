# ShopSphere — Simple Bug Registry (Developer Only)

> **For developers and FixFlow AI testing only.**
> Do not show the contents of this file on the customer website.

ShopSphere has **exactly 5 intentional bugs**. Every other feature works normally.

## How to Undo a FixFlow AI Bug-Fix (Easy Rule)

Whenever FixFlow AI fixes a bug, the **best and safest** way to bring the bug back later is to keep FixFlow AI's changes on a separate Git branch and switch back:

```cmd
:: Save the buggy state once before testing FixFlow AI (if you use Git)
git checkout main

:: Or undo just one file that FixFlow AI edited
git checkout main -- path\to\file.py
```

Below, **every single bug** also explains:
1. What is broken (in simple English)
2. How to recreate it
3. What to check in the logs (`logs/shopsphere.log` and `logs/errors.log`)
4. How to undo the fix and put the bug back manually if you are not using Git

---

## BUG-001 — Login Fails Every Second Time for One Account

- **Severity:** High
- **File:** `app/services/auth_service.py`
- **Functions:** `authenticate_user()`, `_verify_legacy_account_credentials()`

### What is wrong?
When **Alex Mercer** (`demo.alex@shopsphere.local`) logs in with the **right password**, the 1st login works, the 2nd login fails, the 3rd works, the 4th fails — it breaks on every even attempt. All other accounts work every single time.

### How to recreate the bug
1. Make sure the server just started (or restart `python run.py` to reset the counter).
2. Go to `/auth/login`.
3. Sign in with `demo.alex@shopsphere.local` and `AlexDemo#2026`.
   - **Result (Attempt 1):** Works! You land on `/dashboard`.
4. Click **Sign Out**.
5. Sign in again with the **exact same email and password**.
   - **Result (Attempt 2):** Fails with *"Invalid email address or password."*

### What should happen instead?
Logging in with the right email and password should work every single time.

### What to look for in the logs
- `event: "auth_legacy_check_mismatch"` (`WARNING`) — shows `"auth_branch": "legacy_hash_recheck"`, `"attempt_number": 2`, `"result": "rejected"`.
- `event: "login_failed"` (`WARNING`) — passwords are never written to logs.

### How to undo the bug after FixFlow AI fixes it
- **With Git:** `git checkout main -- app/services/auth_service.py`
- **Without Git:** In `app/services/auth_service.py`, inside `_verify_legacy_account_credentials()`, restore this check before `return user.check_password(plain_password)`:
  ```python
  if attempt_number % 2 == 0:
      # log auth_legacy_check_mismatch warning
      return False
  ```
- Restart `python run.py` and try signing in as Alex twice to confirm the bug is back.

---

## BUG-002 — Wrong Cart Total When Buying 3 or More of One Item

- **Severity:** Critical
- **File:** `app/services/cart_service.py`
- **Functions:** `_compute_line_total()`, `get_cart_summary()`

### What is wrong?
Buying **1** or **2** of any product gives the right price. The moment you set the quantity of a product to **3 or more**, ShopSphere charges you for **one extra unit** (`quantity + 1`). Because tax (8% GST) and the final total use that wrong subtotal, all totals look too high.

### How to recreate the bug
1. Sign in as **Priya** (`priya.nair@shopsphere.local` / `PriyaDemo#2026`).
2. Add **1** `Vela Cedarwood Candle` (`₹1,699.00`) to your bag and open `/cart`.
   - Qty `1`: Subtotal = `₹1,699.00` (right)
3. Click **`+`** to change quantity to **2**.
   - Qty `2`: Subtotal = `₹3,398.00` (right)
4. Click **`+`** again to change quantity to **3**.
   - Qty `3`: Subtotal jumps to **`₹6,796.00`** (wrong — it charged for 4 candles!)

### What should happen instead?
For 3 candles at `₹1,699.00`:
- Subtotal should be **`₹5,097.00`**
- GST (8%) should be **`₹407.76`**
- Shipping should be **`₹0.00`** (free above `₹3,000`)
- Final total should be **`₹5,504.76`**

### What to look for in the logs
- `event: "cart_totals_calculated"` (`WARNING`) — shows `"quantity": 3`, `"unit_price": 1699.0`, `"computed_line_total": 6796.0`, `"pricing_branch": "bulk_tier_adjusted"`.

### How to undo the bug after FixFlow AI fixes it
- **With Git:** `git checkout main -- app/services/cart_service.py`
- **Without Git:** In `app/services/cart_service.py`, restore `_compute_line_total()` to:
  ```python
  if quantity >= 3:
      return _money(unit_price * (quantity + 1)), "bulk_tier_adjusted"
  return _money(unit_price * quantity), "standard_unit_multiply"
  ```
- Refresh `/cart` with quantity `3` to confirm the subtotal shows `₹6,796.00` again.

---

## BUG-003 — Successful Big UPI Payments Show as "Pending"

- **Severity:** High
- **File:** `app/services/payment_service.py`
- **Functions:** `_map_gateway_status_to_display()`, `process_simulated_payment()`

### What is wrong?
When a customer pays **₹5,000 or more using UPI**, the fake payment system actually **succeeds** and saves `actual_status = 'COMPLETED'` in PostgreSQL. But the website shows the order as **Payment Pending** and the payment as **Pending**.
*(Small UPI payments under ₹5,000, all Card payments, and COD work fine.)*

### How to recreate the bug
1. Sign in as **Priya** (`priya.nair@shopsphere.local` / `PriyaDemo#2026`).
2. Add `Solis Acoustics Speaker` (`₹7,899.00`) to your bag.
3. Go to `/checkout`, select **UPI Instant Pay (Simulated)**, type `priya.demo@upi`, fill address details, and click **Confirm & Place Order**.
4. Look at the receipt page and `/dashboard/orders`:
   - It shows **Order: Payment Pending** and **Payment: Pending**.
5. Check the `payments` table in PostgreSQL (pgAdmin or `psql`):
   - `actual_status` is **`COMPLETED`**, while `displayed_status` is **`PENDING`**.

### What should happen instead?
Since the payment succeeded, the order should say **Confirmed** and the payment should say **Paid** (`COMPLETED`).

### What to look for in the logs
- `event: "payment_simulated"` (`WARNING`) — shows `"gateway_status": "COMPLETED"`, `"mapped_display_status": "PENDING"`, `"resulting_order_status": "PAYMENT_PENDING"`, `"mapper_rule": "upi_high_value_hold"`, `"status_mismatch": true`.

### How to undo the bug after FixFlow AI fixes it
- **With Git:** `git checkout main -- app/services/payment_service.py`
- **Without Git:** In `app/services/payment_service.py`, restore this block at the top of `_map_gateway_status_to_display()`:
  ```python
  if method == "UPI" and amount >= _UPI_HIGH_VALUE_THRESHOLD and actual_status == "COMPLETED":
      return "PENDING", "PAYMENT_PENDING", "upi_high_value_hold"
  ```
- Place a new UPI order over `₹5,000` to confirm it shows **Pending** again.

---

## BUG-004 — Dashboard Shows Old Order Info After Card or UPI Checkout

- **Severity:** Medium
- **Files:** `app/services/order_service.py` (`create_order_from_cart()`) and `app/services/dashboard_service.py` (`get_dashboard_summary()`, `invalidate_dashboard_cache()`)

### What is wrong?
When you open `/dashboard`, ShopSphere saves your summary (order count, spending, recent orders) in memory for **5 minutes** to load faster. If you then place a new order using **Card** or **UPI**, the app forgets to clear that saved summary — so `/dashboard` keeps showing your old numbers.
*(If you pay with **COD**, it clears the cache properly and updates immediately.)*

### How to recreate the bug
1. Sign in as **Priya** (`priya.nair@shopsphere.local` / `PriyaDemo#2026`).
2. Visit **`/dashboard`** **first** and write down your **Total Orders** number (this warms the cache).
3. Add any product to your bag and check out using **Card** (`4111 1111 1111 4242`) or **UPI** (`priya.demo@upi`).
4. Click **Go to Dashboard** (`/dashboard`).
   - **Result:** Your new order is **missing** and **Total Orders** did not go up!
5. Now open **`/dashboard/orders`** (or **`/dashboard?refresh=1`**) — your new order *is* saved in PostgreSQL.

### What should happen instead?
Placing any order (Card, UPI, or COD) should clear the dashboard cache right away so `/dashboard` always shows the newest orders and totals.

### What to look for in the logs
- `event: "order_created"` (`WARNING`) — shows `"dashboard_cache_invalidated": false`.
- `event: "dashboard_data_retrieved"` (`INFO`) — shows `"cache_hit": true` with the old `order_count`.

### How to undo the bug after FixFlow AI fixes it
- **With Git:** `git checkout main -- app/services/order_service.py app/services/dashboard_service.py`
- **Without Git:** In `app/services/order_service.py`, inside `create_order_from_cart()`, make cache clearing happen **only** for COD again:
  ```python
  cache_invalidated = False
  if payment_outcome.method == "COD":
      invalidate_dashboard_cache(user_id)
      cache_invalidated = True
  ```
- Visit `/dashboard`, place a **Card** order, and return to `/dashboard` to confirm the old count stays visible.

---

## BUG-005 — "Home & Living" Filter Shows Accessories Instead

- **Severity:** Medium
- **File:** `app/services/catalog_service.py`
- **Functions:** `_CATEGORY_QUERY_ALIASES`, `_resolve_category_slug()`, `search_and_filter_products()`

### What is wrong?
There is a wrong shortcut rule left in the code that secretly changes the category filter `"home-living"` to `"accessories"`. Clicking **Home & Living** shows leather wallets, bags, sunglasses, and laptop sleeves — and hides all actual Home & Living items (pour-over set, candle, linen throw).
*(All other categories work correctly.)*

### How to recreate the bug
1. Open the website and click **Home & Living** in the top menu (or go to `/products?category=home-living`).
2. Look at the page title — it says **Home & Living**.
3. Look at the products shown — they are actually **Accessories** (`Calder Slim Leather Wallet`, `Vesper Canvas Weekender`, `Lumen Acetate Sunglasses`, `Nord Laptop Sleeve 14"`).
4. Notice you can also see this at the JSON API: `/api/products?category=home-living`.

### What should happen instead?
Clicking **Home & Living** should show only the 3 Home & Living products:
- `Terra Ceramic Pour-Over Set`
- `Vela Cedarwood Candle`
- `Sora Linen Throw Blanket`

### What to look for in the logs
- `event: "product_filter_applied"` (`WARNING`) — shows `"requested_category": "home-living"`, `"resolved_category": "accessories"`, `"alias_applied": true`, `"returned_categories": ["accessories"]`.

### How to undo the bug after FixFlow AI fixes it
- **With Git:** `git checkout main -- app/services/catalog_service.py`
- **Without Git:** In `app/services/catalog_service.py`, restore the wrong mapping inside `_CATEGORY_QUERY_ALIASES`:
  ```python
  _CATEGORY_QUERY_ALIASES: dict[str, str] = {
      "home-living": "accessories",
  }
  ```
- Open `/products?category=home-living` to confirm Accessories products appear again.

---

## Quick Reset Summary (All 5 Bugs at Once)

If you want to undo **all** FixFlow AI fixes at once and return to the original 5-bug version:

```cmd
:: With Git
git checkout main -- app/services/

:: Verify all 5 bugs are back (all 21 tests should PASS)
pytest -v
```

*(Note: After restoring files, restart `python run.py` so Python loads the updated code and clears in-memory counters and caches.)*
