# ShopSphere — Test Accounts & Simple Testing Guide

> **For developers and testers only.**
> All accounts and payment details below are **fake demo data** for local testing. Never use them on real websites.

---

## 1. Demo Login Accounts

These 3 accounts are created when you run `python scripts/seed_db.py`.

| Name           | Email                         | Password         | What It Is Used For                                                                                   |
| -------------- | ----------------------------- | ---------------- | ----------------------------------------------------------------------------------------------------- |
| Alex Mercer    | `demo.alex@shopsphere.local`  | `AlexDemo#2026`  | Used to test **BUG-001** (login works the 1st time, fails the 2nd time)                               |
| Priya Nair     | `priya.nair@shopsphere.local` | `PriyaDemo#2026` | Normal working account — best for testing shopping, cart, checkout, and **BUG-002, BUG-003, BUG-004** |
| Rohan Kulkarni | `rohan.k@shopsphere.local`    | `RohanDemo#2026` | Fresh empty account with **0 orders** (good for testing a brand-new user)                             |

---

## 2. Fake Payment Details for Checkout

No real money is ever charged. Type these fake details during checkout:

| Payment Option             | What to Type                                                                         | Good to Know                                                                          |
| -------------------------- | ------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------- |
| **UPI (Simulated)**        | `priya.demo@upi`                                                                     | Any text with `@` works. If the total is **₹5,000 or more**, it triggers **BUG-003**. |
| **Card (Simulated)**       | Name: `Priya Nair`<br>Number: `4111 1111 1111 4242`<br>Expiry: `12/29`<br>CVV: `123` | If you visited `/dashboard` before checkout, it triggers **BUG-004**.                 |
| **Cash on Delivery (COD)** | Nothing needed                                                                       | Works normally and refreshes the dashboard right away.                                |

---

## 3. Quick Step-by-Step Tests

### Test Normal Shopping (Everything Working)

1. Go to `/auth/login` and sign in as **Priya** (`priya.nair@shopsphere.local` / `PriyaDemo#2026`).
2. Click **Audio & Tech** in the top menu. You should see 4 audio/desk products.
3. Add **1** `Aura Wireless Headphones` (`₹12,499.00`) to your bag.
4. Open `/cart` and check the math:
   - Subtotal: `₹12,499.00`
   - GST (8%): `₹999.92`
   - Shipping: `Complimentary` (free above ₹3,000)
   - Final Total: `₹13,498.92`
5. Go to **Checkout**, choose **Cash on Delivery**, and place the order.
6. Go to **Dashboard** — your new order should show up right away.

---

### Quick Guide to Trigger Each of the 5 Bugs

| Bug                                 | Easy Steps to See the Bug                                                                                                                                                                        |
| ----------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **BUG-001** (Login fails sometimes) | Sign in as **Alex** (`demo.alex@shopsphere.local` / `AlexDemo#2026`) → works. Sign out and sign in again → fails with "Invalid email address or password."                                       |
| **BUG-002** (Wrong cart total)      | Sign in as **Priya**, add `Vela Cedarwood Candle` (`₹1,699`), change quantity from `2` to `3` → subtotal jumps to `₹6,796` instead of `₹5,097`.                                                  |
| **BUG-003** (Wrong payment status)  | Sign in as **Priya**, add `Solis Acoustics Speaker` (`₹7,899`), check out with **UPI** (`priya.demo@upi`) → page says **Payment Pending** even though the payment actually succeeded.            |
| **BUG-004** (Old dashboard data)    | Sign in as **Priya**, open `/dashboard` first, then buy any item with **Card** → go back to `/dashboard` and the new order is missing (until you open `/dashboard?refresh=1` or wait 5 minutes). |
| **BUG-005** (Wrong category filter) | Click **Home & Living** in the top menu (`/products?category=home-living`) → it shows **Accessories** items (wallet, bag, sunglasses, laptop sleeve) instead of Home & Living items.             |

---

## 4. How to Recreate a Bug & Undo a FixFlow AI Fix

### First Time Only: Save a Backup Snapshot (Using Git)

Before you let FixFlow AI edit anything, save the original **buggy** code as your safe backup point:

```cmd
git init
git add .
git commit -m "Original ShopSphere with 5 intentional bugs"
```

*(Whenever you test FixFlow AI, let it apply its fixes on a **new branch**, e.g. `fixflow-branch`, so your `main` branch always keeps the original 5 bugs untouched.)*

### How to Undo a FixFlow AI Fix (Put a Bug Back)

After FixFlow AI fixes a bug and you want to bring that bug back for another test run, run the matching command from the project root and then **restart `python run.py`**:

| Bug | Command to Undo the Fix (Bring the Bug Back) | How to Check the Bug Is Back |
| --- | --- | --- |
| **BUG-001** (Login fails 2nd time) | `git checkout main -- app/services/auth_service.py` | Restart `python run.py`, sign in as Alex twice → 2nd attempt fails |
| **BUG-002** (Wrong cart total) | `git checkout main -- app/services/cart_service.py` | Open `/cart` with 3 candles → subtotal shows `₹6,796.00` again |
| **BUG-003** (Big UPI says Pending) | `git checkout main -- app/services/payment_service.py` | Buy Speaker with UPI → shows **Payment Pending** again |
| **BUG-004** (Stale dashboard) | `git checkout main -- app/services/order_service.py app/services/dashboard_service.py` | Visit `/dashboard`, buy with Card → old order count stays |
| **BUG-005** (Home & Living filter) | `git checkout main -- app/services/catalog_service.py` | Open `/products?category=home-living` → shows Accessories again |
| **All 5 bugs at once** | `git checkout main -- app/services/` | Run `pytest -v` → all 21 tests pass again |

> **To drop the entire FixFlow AI branch and return to the original buggy app:**
> ```cmd
> git checkout main
> ```
>
> **Not using Git?** Open [`BUG_REGISTRY.md`](BUG_REGISTRY.md) — each bug has the exact 2–5 lines of code you can paste back manually.

### Reset Only the Database Test Orders

If you placed lots of test orders and want a clean database again (keeps `.env` safe):

```cmd
python -c "from app import create_app; from app.extensions import db; app = create_app('development'); app.app_context().push(); db.drop_all(); db.create_all()"
python scripts/seed_db.py
```

### Quick Check With Automated Tests

```cmd
pytest -v
```

- **Buggy version (original):** All **21 tests PASS** (the 5 `test_bug_*` tests confirm all 5 bugs are still active).
- **After FixFlow AI fixes a bug:** The matching `test_bug_*` test will **FAIL** — proving the bug is gone.
- **After you undo the fix:** That `test_bug_*` test will **PASS** again — proving the bug is back.
