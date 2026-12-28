"""Seed ShopSphere PostgreSQL database with categories, 14 products, demo users, and sample orders.

Idempotent: safe to re-run without duplicating rows.
"""

from __future__ import annotations

import os
import sys
from decimal import Decimal
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app import create_app  # noqa: E402
from app.extensions import db  # noqa: E402
from app.models import Category, Order, OrderItem, Payment, Product, User  # noqa: E402

CATEGORIES = [
    {
        "name": "Audio & Tech",
        "slug": "audio-tech",
        "description": "Precision acoustic gear and architectural desk essentials.",
        "display_order": 1,
    },
    {
        "name": "Timepieces",
        "slug": "timepieces",
        "description": "Minimalist mechanical and heritage everyday watches.",
        "display_order": 2,
    },
    {
        "name": "Accessories",
        "slug": "accessories",
        "description": "Full-grain leather carry goods, eyewear, and travel staples.",
        "display_order": 3,
    },
    {
        "name": "Home & Living",
        "slug": "home-living",
        "description": "Calm ceramics, warm lighting, and natural woven textiles.",
        "display_order": 4,
    },
]

PRODUCTS = [
    # Audio & Tech
    {
        "sku": "SS-AUD-101",
        "name": "Aura Wireless Headphones",
        "slug": "aura-wireless-headphones",
        "brand": "Aura Acoustics",
        "category_slug": "audio-tech",
        "price": Decimal("12499.00"),
        "stock_qty": 24,
        "image_filename": "aura-studio-headphones.svg",
        "featured": True,
        "rating": Decimal("4.8"),
        "review_count": 64,
        "short_description": "Matte charcoal over-ear headphones with adaptive ANC and champagne-gold hinges.",
        "description": (
            "Engineered for serene focus and studio-grade clarity, the Aura Wireless Headphones "
            "pair custom 40mm beryllium drivers with plush memory-foam cushions and 38 hours of "
            "battery life. Brushed champagne-gold yokes balance a soft-touch charcoal chassis."
        ),
        "material": "Anodized aluminum, lambskin-feel cushions",
        "dimensions": "195 × 170 × 82 mm · 285 g",
        "warranty": "2-year acoustic hardware warranty",
    },
    {
        "sku": "SS-AUD-102",
        "name": "Solis Acoustics Speaker",
        "slug": "solis-acoustics-speaker",
        "brand": "Solis Studio",
        "category_slug": "audio-tech",
        "price": Decimal("7899.00"),
        "stock_qty": 19,
        "image_filename": "solis-bluetooth-speaker.svg",
        "featured": True,
        "rating": Decimal("4.7"),
        "review_count": 41,
        "short_description": "360-degree wireless room speaker dressed in woven heather-grey acoustic fabric.",
        "description": (
            "Compact enough for a bookshelf yet rich enough for an open living space, the Solis "
            "Acoustics Speaker delivers balanced omnidirectional sound with a weighted brass "
            "volume dial and USB-C fast charging."
        ),
        "material": "Acoustic wool-blend textile, brushed brass",
        "dimensions": "140 × 140 × 185 mm · 1.1 kg",
        "warranty": "1-year limited warranty",
    },
    {
        "sku": "SS-AUD-103",
        "name": "Verve Studio Earbuds",
        "slug": "verve-studio-earbuds",
        "brand": "Aura Acoustics",
        "category_slug": "audio-tech",
        "price": Decimal("5499.00"),
        "stock_qty": 32,
        "image_filename": "verve-earbuds-pro.jpg",
        "featured": False,
        "rating": Decimal("4.6"),
        "review_count": 53,
        "short_description": "Ivory true-wireless earbuds with quiet transparency mode and pebble charging case.",
        "description": (
            "Crafted for effortless daily commutes, Verve Studio Earbuds deliver crisp vocal "
            "isolation, dual-beamforming microphones, and 28 hours of combined playback inside "
            "a pocketable matte ivory case accented with warm gold trim."
        ),
        "material": "Matte polycarbonate, silicone tips",
        "dimensions": "Case: 62 × 46 × 24 mm · 48 g",
        "warranty": "1-year limited warranty",
    },
    {
        "sku": "SS-AUD-104",
        "name": "Meridian Smart Desk Lamp",
        "slug": "meridian-smart-desk-lamp",
        "brand": "Kanso Objects",
        "category_slug": "audio-tech",
        "price": Decimal("4299.00"),
        "stock_qty": 16,
        "image_filename": "meridian-desk-lamp.svg",
        "featured": False,
        "rating": Decimal("4.7"),
        "review_count": 29,
        "short_description": "Counterbalanced charcoal aluminum task lamp with warm stepless dimming.",
        "description": (
            "Meridian pairs crisp architectural geometry with a high-CRI warm LED bar designed "
            "to reduce eye fatigue during late-night work. Brushed champagne-gold friction "
            "joints hold every angle smoothly."
        ),
        "material": "CNC anodized aluminum, solid brass pivots",
        "dimensions": "420 × 150 × 460 mm",
        "warranty": "2-year LED module warranty",
    },
    # Timepieces
    {
        "sku": "SS-TMP-201",
        "name": "Monarch Automatic Watch",
        "slug": "monarch-automatic-watch",
        "brand": "Alder Horology",
        "category_slug": "timepieces",
        "price": Decimal("18999.00"),
        "stock_qty": 12,
        "image_filename": "monarch-chronograph.jpg",
        "featured": True,
        "rating": Decimal("4.9"),
        "review_count": 38,
        "short_description": "Self-winding chronograph with sapphire crystal and espresso leather strap.",
        "description": (
            "Assembled around a reliable Japanese automatic movement with a 42-hour power reserve, "
            "the Monarch balances a brushed 40mm steel case, soft champagne indices, and a "
            "hand-stitched espresso calfskin strap."
        ),
        "material": "316L stainless steel, sapphire crystal, calfskin",
        "dimensions": "40 mm case · 11.4 mm thick · 20 mm lug",
        "warranty": "2-year movement warranty",
    },
    {
        "sku": "SS-TMP-202",
        "name": "Atelier Slim Dress Watch",
        "slug": "atelier-slim-dress-watch",
        "brand": "Alder Horology",
        "category_slug": "timepieces",
        "price": Decimal("11999.00"),
        "stock_qty": 15,
        "image_filename": "atelier-dress-watch.jpg",
        "featured": True,
        "rating": Decimal("4.8"),
        "review_count": 27,
        "short_description": "Ultra-thin brushed champagne-gold bezel over a porcelain-white dial.",
        "description": (
            "Designed to slide quietly beneath a tailored cuff, the Atelier Slim Dress Watch "
            "strips away visual clutter to leave sweeping hands, warm gold framing, and a "
            "supple charcoal leather strap."
        ),
        "material": "PVD champagne-gold steel, mineral sapphire",
        "dimensions": "38 mm case · 6.8 mm thick · 18 mm lug",
        "warranty": "2-year limited warranty",
    },
    {
        "sku": "SS-TMP-203",
        "name": "Kestrel Heritage Watch",
        "slug": "kestrel-heritage-watch",
        "brand": "Alder Horology",
        "category_slug": "timepieces",
        "price": Decimal("8999.00"),
        "stock_qty": 22,
        "image_filename": "kestrel-field-watch.jpg",
        "featured": False,
        "rating": Decimal("4.6"),
        "review_count": 34,
        "short_description": "Brushed steel field watch with cream dial and saddle-tan leather strap.",
        "description": (
            "Inspired by mid-century expedition instruments, Kestrel offers 100m water resistance, "
            "luminous baton markers, and a warm cream dial built to age gracefully alongside its "
            "vegetable-tanned strap."
        ),
        "material": "Matte 316L steel, saddle leather",
        "dimensions": "39 mm case · 9.5 mm thick · 20 mm lug",
        "warranty": "1-year limited warranty",
    },
    # Accessories
    {
        "sku": "SS-ACC-301",
        "name": "Calder Slim Leather Wallet",
        "slug": "calder-slim-leather-wallet",
        "brand": "Vesper Goods",
        "category_slug": "accessories",
        "price": Decimal("2499.00"),
        "stock_qty": 45,
        "image_filename": "calder-leather-wallet.jpg",
        "featured": True,
        "rating": Decimal("4.7"),
        "review_count": 82,
        "short_description": "Full-grain charcoal bifold wallet with RFID lining and tonal stitching.",
        "description": (
            "Cut from a single hide of vegetable-tanned charcoal leather, Calder carries up to "
            "eight cards and flat currency without pocket bulk. Burnished edges and fine tonal "
            "thread keep the profile razor-clean."
        ),
        "material": "Full-grain vegetable-tanned leather",
        "dimensions": "105 × 82 × 9 mm",
        "warranty": "1-year craft warranty",
    },
    {
        "sku": "SS-ACC-302",
        "name": "Vesper Canvas Weekender",
        "slug": "vesper-canvas-weekender",
        "brand": "Vesper Goods",
        "category_slug": "accessories",
        "price": Decimal("6999.00"),
        "stock_qty": 14,
        "image_filename": "vesper-weekender-bag.jpg",
        "featured": True,
        "rating": Decimal("4.8"),
        "review_count": 47,
        "short_description": "Stone-grey waxed canvas duffel bag with espresso leather handles.",
        "description": (
            "Sized for effortless cabin travel, the Vesper Weekender combines water-repellent "
            "waxed canvas, padded laptop storage, brass YKK zippers, and reinforced leather "
            "carry handles."
        ),
        "material": "Waxed cotton canvas, full-grain leather trim",
        "dimensions": "510 × 270 × 240 mm · 33 L",
        "warranty": "2-year carry warranty",
    },
    {
        "sku": "SS-ACC-303",
        "name": "Lumen Acetate Sunglasses",
        "slug": "lumen-acetate-sunglasses",
        "brand": "Lumen Optical",
        "category_slug": "accessories",
        "price": Decimal("3899.00"),
        "stock_qty": 28,
        "image_filename": "lumen-polarized-sunglasses.jpg",
        "featured": False,
        "rating": Decimal("4.5"),
        "review_count": 31,
        "short_description": "Charcoal Italian acetate frames with polarized smoke lenses and gold hinges.",
        "description": (
            "Hand-finished cellulose acetate meets crisp UV400 polarized lenses in a universally "
            "balanced silhouette. Five-barrel champagne-gold hinges ensure lasting tension and "
            "a tailored fit."
        ),
        "material": "Bio-acetate, polarized CR-39 lenses",
        "dimensions": "50-21-145 mm",
        "warranty": "1-year optical frame warranty",
    },
    {
        "sku": "SS-ACC-304",
        "name": "Nord Laptop Sleeve 14\"",
        "slug": "nord-laptop-sleeve-14",
        "brand": "Vesper Goods",
        "category_slug": "accessories",
        "price": Decimal("2899.00"),
        "stock_qty": 36,
        "image_filename": "nord-leather-sleeve.jpg",
        "featured": False,
        "rating": Decimal("4.7"),
        "review_count": 26,
        "short_description": "Pebble-grain warm taupe folio sleeve with microfiber interior.",
        "description": (
            "Protect a 14-inch notebook without adding bulk. The Nord sleeve pairs supple taupe "
            "pebble leather with a cushioned wool-felt liner and a concealed champagne-gold "
            "magnetic clasp."
        ),
        "material": "Pebble-grain leather, microfiber felt",
        "dimensions": "345 × 245 × 15 mm",
        "warranty": "1-year craft warranty",
    },
    # Home & Living (affected by BUG-005 category filter alias)
    {
        "sku": "SS-HOM-401",
        "name": "Terra Ceramic Pour-Over Set",
        "slug": "terra-ceramic-pour-over-set",
        "brand": "Terra Kiln",
        "category_slug": "home-living",
        "price": Decimal("3299.00"),
        "stock_qty": 20,
        "image_filename": "terra-ceramic-pour-over.jpg",
        "featured": True,
        "rating": Decimal("4.9"),
        "review_count": 58,
        "short_description": "Hand-glazed matte ivory dripper and ribbed server carafe for slow mornings.",
        "description": (
            "Slip-cast in small batches, the Terra Pour-Over Set retains brew temperature gently "
            "while its internal spiral ribs promote even extraction. Dishwasher safe and sized "
            "for two generous cups."
        ),
        "material": "High-fired matte stoneware ceramic",
        "dimensions": "600 ml carafe · 115 × 210 mm",
        "warranty": "1-year craft replacement",
    },
    {
        "sku": "SS-HOM-402",
        "name": "Vela Cedarwood Candle",
        "slug": "vela-cedarwood-candle",
        "brand": "Vela Botanical",
        "category_slug": "home-living",
        "price": Decimal("1699.00"),
        "stock_qty": 50,
        "image_filename": "vela-amber-candle.jpg",
        "featured": False,
        "rating": Decimal("4.6"),
        "review_count": 72,
        "short_description": "Smoked amber glass candle with cedar, bergamot, and dry vetiver notes.",
        "description": (
            "Hand-poured with a clean soy-coconut wax blend and braided cotton wick, Vela fills "
            "living spaces with understated warmth for up to 55 hours. Includes a solid brushed "
            "brass snuffer lid."
        ),
        "material": "Soy-coconut wax, smoked glass, brass lid",
        "dimensions": "240 g · 84 × 95 mm",
        "warranty": "Transit damage guarantee",
    },
    {
        "sku": "SS-HOM-403",
        "name": "Sora Linen Throw Blanket",
        "slug": "sora-linen-throw-blanket",
        "brand": "Terra Kiln",
        "category_slug": "home-living",
        "price": Decimal("3699.00"),
        "stock_qty": 18,
        "image_filename": "linen-weave-throw.jpg",
        "featured": True,
        "rating": Decimal("4.8"),
        "review_count": 39,
        "short_description": "Stonewashed oatmeal European flax linen throw with delicate fringe.",
        "description": (
            "Breathable in summer and comforting over cool evenings, the Sora Throw drapes "
            "effortlessly over sofas and armchairs. Pre-washed for a relaxed hand-feel that "
            "softens with every launder."
        ),
        "material": "100% European flax linen (220 GSM)",
        "dimensions": "130 × 180 cm",
        "warranty": "1-year textile quality warranty",
    },
]

DEMO_USERS = [
    {
        "name": "Alex Mercer",
        "email": "demo.alex@shopsphere.local",
        "password": "AlexDemo#2026",
        "phone": "+91 98765 11001",
        "address": "42 Residency Road, Suite 3B",
        "city": "Bengaluru",
        "postal_code": "560025",
    },
    {
        "name": "Priya Nair",
        "email": "priya.nair@shopsphere.local",
        "password": "PriyaDemo#2026",
        "phone": "+91 98450 22002",
        "address": "18 Indiranagar 100 Feet Road",
        "city": "Bengaluru",
        "postal_code": "560038",
    },
    {
        "name": "Rohan Kulkarni",
        "email": "rohan.k@shopsphere.local",
        "password": "RohanDemo#2026",
        "phone": "+91 98201 33003",
        "address": "7 Carter Road, Bandra West",
        "city": "Mumbai",
        "postal_code": "400050",
    },
]


def seed_categories() -> dict[str, Category]:
    cat_map: dict[str, Category] = {}
    for data in CATEGORIES:
        cat = Category.query.filter_by(slug=data["slug"]).first()
        if cat is None:
            cat = Category(**data)
            db.session.add(cat)
        else:
            cat.name = data["name"]
            cat.description = data["description"]
            cat.display_order = data["display_order"]
        cat_map[data["slug"]] = cat
    db.session.flush()
    return cat_map


def seed_products(cat_map: dict[str, Category]) -> dict[str, Product]:
    product_map: dict[str, Product] = {}
    for data in PRODUCTS:
        product = Product.query.filter_by(sku=data["sku"]).first()
        fields = {k: v for k, v in data.items() if k != "category_slug"}
        fields["category_id"] = cat_map[data["category_slug"]].id
        if product is None:
            product = Product(**fields)
            db.session.add(product)
        else:
            for k, v in fields.items():
                setattr(product, k, v)
        product_map[data["sku"]] = product
    db.session.flush()
    return product_map


def seed_users() -> dict[str, User]:
    user_map: dict[str, User] = {}
    for data in DEMO_USERS:
        user = User.query.filter_by(email=data["email"]).first()
        if user is None:
            user = User(
                name=data["name"],
                email=data["email"],
                phone=data["phone"],
                address=data["address"],
                city=data["city"],
                postal_code=data["postal_code"],
            )
            user.set_password(data["password"])
            db.session.add(user)
        user_map[data["email"]] = user
    db.session.flush()
    return user_map


def seed_sample_orders(user_map: dict[str, User], product_map: dict[str, Product]) -> None:
    """Create initial historical orders so dashboards look populated."""
    priya = user_map["priya.nair@shopsphere.local"]
    if not Order.query.filter_by(order_number="SS-20261215-HIST01").first():
        p1 = product_map["SS-ACC-301"]
        subtotal = p1.price
        tax = (subtotal * Decimal("0.08")).quantize(Decimal("0.01"))
        shipping = Decimal("149.00")
        total = subtotal + tax + shipping

        order = Order(
            order_number="SS-20261215-HIST01",
            user_id=priya.id,
            status="CONFIRMED",
            subtotal=subtotal,
            tax_amount=tax,
            shipping_amount=shipping,
            total_amount=total,
            shipping_name=priya.name,
            shipping_phone=priya.phone,
            shipping_address=priya.address,
            shipping_city=priya.city,
            shipping_postal_code=priya.postal_code,
        )
        db.session.add(order)
        db.session.flush()
        db.session.add(
            OrderItem(
                order_id=order.id,
                product_id=p1.id,
                product_name=p1.name,
                product_sku=p1.sku,
                image_filename=p1.image_filename,
                quantity=1,
                unit_price=p1.price,
                line_total=subtotal,
            )
        )
        db.session.add(
            Payment(
                order_id=order.id,
                user_id=priya.id,
                transaction_ref="SIM-CARD-HIST00001",
                method="CARD",
                amount=total,
                actual_status="COMPLETED",
                displayed_status="COMPLETED",
                card_last4="4242",
                gateway_message="Simulated card authorization approved.",
            )
        )

    alex = user_map["demo.alex@shopsphere.local"]
    if not Order.query.filter_by(order_number="SS-20261218-HIST02").first():
        p2 = product_map["SS-HOM-401"]
        subtotal = p2.price
        tax = (subtotal * Decimal("0.08")).quantize(Decimal("0.01"))
        shipping = Decimal("0.00")
        total = subtotal + tax + shipping

        order2 = Order(
            order_number="SS-20261218-HIST02",
            user_id=alex.id,
            status="CONFIRMED",
            subtotal=subtotal,
            tax_amount=tax,
            shipping_amount=shipping,
            total_amount=total,
            shipping_name=alex.name,
            shipping_phone=alex.phone,
            shipping_address=alex.address,
            shipping_city=alex.city,
            shipping_postal_code=alex.postal_code,
        )
        db.session.add(order2)
        db.session.flush()
        db.session.add(
            OrderItem(
                order_id=order2.id,
                product_id=p2.id,
                product_name=p2.name,
                product_sku=p2.sku,
                image_filename=p2.image_filename,
                quantity=1,
                unit_price=p2.price,
                line_total=subtotal,
            )
        )
        db.session.add(
            Payment(
                order_id=order2.id,
                user_id=alex.id,
                transaction_ref="SIM-COD-HIST00002",
                method="COD",
                amount=total,
                actual_status="PENDING_COD",
                displayed_status="PENDING_COD",
                gateway_message="Cash on delivery scheduled for doorstep collection.",
            )
        )


def main() -> None:
    env_name = os.environ.get("FLASK_ENV", "development")
    app = create_app(env_name)
    with app.app_context():
        db.create_all()
        cat_map = seed_categories()
        product_map = seed_products(cat_map)
        user_map = seed_users()
        seed_sample_orders(user_map, product_map)
        db.session.commit()
        print(
            f"Seeded {len(cat_map)} categories, {len(product_map)} products, "
            f"and {len(user_map)} demo users successfully."
        )


if __name__ == "__main__":
    main()
