# ShopSphere

ShopSphere is a complete, responsive Flask & PostgreSQL e-commerce web application built as a controlled local testing environment for **FixFlow AI**. It ships with local frontend dependencies (no CDN links), structured JSON logging, automated pytest coverage, and five deliberately introduced, reproducible software bugs.

> **Developer note:** See [`BUG_REGISTRY.md`](BUG_REGISTRY.md) and [`TEST_ACCOUNTS.md`](TEST_ACCOUNTS.md) for intentional defects and demo credentials. Those documents are not exposed anywhere in the storefront UI.

---

## Technology Stack

- **Backend:** Python 3, Flask, Flask-SQLAlchemy, Flask-Login, Flask-WTF, Flask-Migrate, PostgreSQL, Psycopg 3
- **Frontend:** HTML5, CSS3, Bootstrap 5.3.3 (stored locally in `app/static/vendor/bootstrap/`), Vanilla JavaScript, Jinja2 templates
- **Testing:** pytest, pytest-flask
- **Observability:** Structured JSON rotating logs inside `logs/` with request ID correlation and automatic sensitive-field redaction

---

## Project Structure

```text
ShopSphere/
├── app/
│   ├── __init__.py          # Flask app factory, filters, context processors
│   ├── extensions.py        # SQLAlchemy, LoginManager, CSRF, Migrate
│   ├── logging_config.py    # Structured JSON logging + request IDs + redaction
│   ├── forms/               # WTForms validation (auth, profile, checkout)
│   ├── models/              # User, Category, Product, CartItem, Order, OrderItem, Payment
│   ├── routes/              # Blueprints: main, auth, cart, checkout, dashboard, errors
│   ├── services/            # Isolated business logic services
│   ├── templates/           # Responsive Jinja2 templates
│   └── static/
│       ├── css/styles.css
│       ├── js/              # main.js, cart.js, checkout.js
│       ├── images/          # Local hero banner & 14 studio product photos
│       └── vendor/bootstrap/# Local Bootstrap 5.3.3 CSS & JS bundle (offline ready)
├── logs/                    # Rotating JSON logs (shopsphere.log, errors.log)
├── migrations/schema.sql    # Reference PostgreSQL DDL
├── scripts/
│   ├── init_db.py           # Initialize tables
│   └── seed_db.py           # Seed categories, 14 products, 3 demo users, sample orders
├── tests/                   # Automated pytest suites (normal + intentional bugs)
├── config.py
├── run.py
├── requirements.txt
├── .env.example
├── README.md
├── BUG_REGISTRY.md
└── TEST_ACCOUNTS.md
```

---

## Local Setup & Execution (Windows PowerShell)

### 1. Create and Activate a Virtual Environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install Python Dependencies

```powershell
pip install -r requirements.txt
```

### 3. Configure PostgreSQL

Ensure PostgreSQL is running locally, then create the development and test databases:

```powershell
& "C:\Program Files\PostgreSQL\17\bin\psql.exe" -U postgres -c "CREATE DATABASE shopsphere_dev;"
& "C:\Program Files\PostgreSQL\17\bin\psql.exe" -U postgres -c "CREATE DATABASE shopsphere_test;"
```

Copy `.env.example` to `.env` and update your local database credentials and `SECRET_KEY`:

```powershell
Copy-Item .env.example .env
```

Example `.env` values:

```env
SECRET_KEY=replace-with-your-own-random-secret
DATABASE_URL=postgresql+psycopg://postgres:<your_password>@localhost:5432/shopsphere_dev
TEST_DATABASE_URL=postgresql+psycopg://postgres:<your_password>@localhost:5432/shopsphere_test
```

### 4. Initialize the Database

```powershell
python scripts/init_db.py
```

*(Alternatively, execute `migrations/schema.sql` directly with `psql`.)*

### 5. Seed Sample Products and Test Users

```powershell
python scripts/seed_db.py
```

### 6. Start the Flask Application

```powershell
python run.py
```

Open `http://127.0.0.1:5000` in your browser. All Bootstrap assets, scripts, and product images load locally with no internet connection required.

### 7. Run Automated Tests

```powershell
pytest -v
```

> The test suite verifies both normal e-commerce workflows and the exact reproduction of `BUG-001` through `BUG-005` against `TEST_DATABASE_URL`.

---

## Structured Logs

All application events are written as single-line JSON entries with UTC timestamps, severity, `request_id`, module, function, line number, event name, and redacted context:

- `logs/shopsphere.log` — All `INFO+` events (auth, searches/filters, cart calculations, checkout, payment simulation, orders, dashboard retrieval)
- `logs/errors.log` — All `WARNING+` and `ERROR` events, including diagnostic signals for anomalies and stack traces
