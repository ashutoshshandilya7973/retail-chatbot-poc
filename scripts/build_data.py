"""Single source of truth for the sample data.
Generates db/init/02_seed.sql and knowledge/knowledge_base.md so that the
website (served from the DB), the database and the knowledge document agree.
Run:  python scripts/build_data.py
"""
from pathlib import Path
from datetime import date, timedelta

ROOT = Path(__file__).resolve().parents[1]
STORE = "Lakeview Store"

CATEGORIES = [
    ("Electronics", "Audio, wearables and charging accessories"),
    ("Home & Kitchen", "Everyday kitchenware, bedding and lighting"),
    ("Fashion", "Clothing, footwear and accessories"),
    ("Sports & Fitness", "Equipment for workouts and recreational sport"),
]

# sku, name, category, price (INR), stock, reorder_level, description
PRODUCTS = [
    ("EL-1001", "Wireless Earbuds Pro", "Electronics", 2499, 45, 15, "True wireless earbuds with active noise cancellation, 30-hour total battery life with case, IPX4 sweat resistance and Bluetooth 5.3."),
    ("EL-1002", "Bluetooth Speaker Mini", "Electronics", 1799, 8, 10, "Pocket-sized 10W speaker, 12-hour playback, IPX6 splash resistance and a built-in microphone for calls."),
    ("EL-1003", "Smartwatch Active 4", "Electronics", 5999, 22, 8, "1.69-inch AMOLED display, heart-rate and sleep tracking, 14-day battery life and 5 ATM water resistance."),
    ("EL-1004", "Power Bank 20000mAh", "Electronics", 1599, 60, 20, "20,000 mAh capacity with 22.5W fast charging, two USB-A ports and one USB-C port."),
    ("EL-1005", "USB-C Fast Charger 65W", "Electronics", 1299, 0, 12, "65W GaN wall charger that powers laptops, tablets and phones through one USB-C port."),
    ("HK-2001", "Stainless Steel Water Bottle 1L", "Home & Kitchen", 499, 120, 30, "Double-wall vacuum insulated bottle that keeps drinks cold for 24 hours or hot for 12 hours."),
    ("HK-2002", "Non-stick Frying Pan 28cm", "Home & Kitchen", 899, 35, 10, "Induction-compatible 28 cm pan with a PFOA-free non-stick coating and a heat-resistant handle."),
    ("HK-2003", "Electric Kettle 1.5L", "Home & Kitchen", 1199, 6, 10, "1.5 litre stainless steel kettle with 1500W heating, auto shut-off and boil-dry protection."),
    ("HK-2004", "Cotton Bedsheet Set (Double)", "Home & Kitchen", 1499, 40, 12, "180 thread-count cotton set: one double bedsheet and two pillow covers. Machine washable."),
    ("HK-2005", "LED Desk Lamp", "Home & Kitchen", 799, 14, 8, "Dimmable LED lamp with three colour temperatures, a flexible neck and a USB charging port."),
    ("FS-3001", "Men's Cotton Polo T-Shirt", "Fashion", 699, 80, 25, "Regular-fit polo in 100% combed cotton. Available in sizes S to XXL."),
    ("FS-3002", "Women's Denim Jacket", "Fashion", 2199, 9, 8, "Classic mid-wash denim jacket with a relaxed fit and button front. Sizes XS to XL."),
    ("FS-3003", "Running Shoes Flex", "Fashion", 2999, 28, 10, "Lightweight breathable running shoes with a cushioned EVA midsole and anti-slip outsole."),
    ("FS-3004", "Canvas Backpack 25L", "Fashion", 1299, 18, 8, "25 litre canvas backpack with a padded laptop sleeve (up to 15.6 inch) and water-resistant lining."),
    ("FS-3005", "Leather Wallet", "Fashion", 799, 3, 6, "Genuine leather bi-fold wallet with 6 card slots, a coin pocket and RFID protection."),
    ("SF-4001", "Yoga Mat 6mm", "Sports & Fitness", 899, 55, 15, "6 mm thick anti-slip TPE yoga mat with a carry strap. Size 183 x 61 cm."),
    ("SF-4002", "Adjustable Dumbbell Set 10kg", "Sports & Fitness", 2799, 12, 5, "Pair of adjustable dumbbells totalling 10 kg with chrome-plated handles and screw-lock plates."),
    ("SF-4003", "Resistance Bands Set", "Sports & Fitness", 599, 70, 20, "Set of five latex resistance bands (light to extra heavy) with a carry pouch."),
    ("SF-4004", "Badminton Racket Pair", "Sports & Fitness", 1499, 7, 8, "Two graphite-aluminium rackets with a full cover and three shuttlecocks."),
    ("SF-4005", "Skipping Rope Pro", "Sports & Fitness", 349, 0, 15, "Ball-bearing speed rope with adjustable length and foam grips."),
]

CUSTOMERS = [
    ("Aritra Sen", "aritra.sen@example.com", "9000000001", "Kolkata"),
    ("Meera Iyer", "meera.iyer@example.com", "9000000002", "Bengaluru"),
    ("Rohan Gupta", "rohan.gupta@example.com", "9000000003", "Delhi"),
    ("Sneha Das", "sneha.das@example.com", "9000000004", "Kolkata"),
    ("Kabir Khan", "kabir.khan@example.com", "9000000005", "Mumbai"),
]

# order_number, customer idx, order date, status, payment method, payment status, delivery method, items
ORDERS = [
    ("ORD-1001", 0, date(2026, 11, 20), "Delivered", "UPI", "Paid", "Standard", [("EL-1001", 1), ("HK-2001", 2)]),
    ("ORD-1002", 1, date(2026, 11, 24), "Delivered", "Credit/Debit Card", "Paid", "Express", [("FS-3003", 1)]),
    ("ORD-1003", 2, date(2026, 11, 27), "Shipped", "Cash on Delivery", "Pending", "Standard", [("SF-4001", 1), ("SF-4003", 2)]),
    ("ORD-1004", 3, date(2026, 11, 29), "Processing", "Net Banking", "Paid", "Standard", [("HK-2003", 1)]),
    ("ORD-1005", 4, date(2026, 11, 30), "Cancelled", "UPI", "Refunded", "Express", [("EL-1003", 1)]),
    ("ORD-1006", 0, date(2026, 12, 1), "Pending", "Wallet", "Paid", "Store Pickup", [("FS-3005", 1), ("FS-3001", 2)]),
    ("ORD-1007", 1, date(2026, 11, 18), "Returned", "Credit/Debit Card", "Refunded", "Standard", [("HK-2005", 1)]),
    ("ORD-1008", 2, date(2026, 12, 1), "Processing", "UPI", "Paid", "Express", [("SF-4002", 1), ("EL-1004", 1)]),
]
DELIVERY_DAYS = {"Standard": 5, "Express": 2, "Store Pickup": 0}
FREE_SHIPPING_ABOVE = 999
STANDARD_FEE, EXPRESS_FEE = 49, 149


def q(v):
    return "NULL" if v is None else "'" + str(v).replace("'", "''") + "'"


def build_sql():
    price = {p[0]: p[3] for p in PRODUCTS}
    out = ["-- GENERATED by scripts/build_data.py - do not edit by hand", "BEGIN;"]
    for name, desc in CATEGORIES:
        out.append(f"INSERT INTO categories (name, description) VALUES ({q(name)}, {q(desc)});")
    for sku, name, cat, pr, stock, reorder, desc in PRODUCTS:
        out.append(
            "INSERT INTO products (sku, name, category_id, description, price) VALUES "
            f"({q(sku)}, {q(name)}, (SELECT category_id FROM categories WHERE name={q(cat)}), {q(desc)}, {pr});")
        out.append(
            "INSERT INTO inventory (product_id, stock_qty, reorder_level, warehouse) VALUES "
            f"((SELECT product_id FROM products WHERE sku={q(sku)}), {stock}, {reorder}, 'Kolkata Warehouse');")
    for name, email, phone, city in CUSTOMERS:
        out.append(f"INSERT INTO customers (full_name, email, phone, city) VALUES ({q(name)}, {q(email)}, {q(phone)}, {q(city)});")
    for num, ci, d, status, pay, pstat, deliv, items in ORDERS:
        subtotal = sum(price[s] * n for s, n in items)
        fee = 0 if deliv == "Store Pickup" else EXPRESS_FEE if deliv == "Express" else (0 if subtotal >= FREE_SHIPPING_ABOVE else STANDARD_FEE)
        exp = d + timedelta(days=DELIVERY_DAYS[deliv])
        out.append(
            "INSERT INTO orders (order_number, customer_id, order_date, status, payment_method, payment_status, "
            "delivery_method, shipping_fee, total_amount, expected_delivery) VALUES "
            f"({q(num)}, {ci + 1}, {q(d)}, {q(status)}, {q(pay)}, {q(pstat)}, {q(deliv)}, {fee}, {subtotal + fee}, {q(exp)});")
        for sku, n in items:
            out.append(
                "INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES "
                f"((SELECT order_id FROM orders WHERE order_number={q(num)}), "
                f"(SELECT product_id FROM products WHERE sku={q(sku)}), {n}, {price[sku]});")
    out.append("COMMIT;")
    return "\n".join(out) + "\n"


def inr(n):
    return f"Rs. {n:,}"


def build_kb():
    cat_lines = []
    for name, desc in CATEGORIES:
        items = [p for p in PRODUCTS if p[2] == name]
        cat_lines.append(f"- **{name}**: {desc}. {len(items)} products: " + ", ".join(p[1] for p in items) + ".")
    prod_blocks = []
    for sku, name, cat, pr, stock, reorder, desc in PRODUCTS:
        warranty = "12 months manufacturer warranty." if cat == "Electronics" else "6 months warranty against manufacturing defects." if cat in ("Home & Kitchen", "Sports & Fitness") else "No warranty; covered by the 30 day return policy."
        window = "10 days" if cat == "Electronics" else "30 days"
        prod_blocks.append(
            f"### {name} ({sku})\n"
            f"Category: {cat}. Price: {inr(pr)} (inclusive of GST). SKU: {sku}.\n"
            f"{desc} {warranty} Return window: {window}. "
            "Live stock levels are not part of this document; the assistant reads them from the inventory database.\n")
    return f"""# {STORE} Knowledge Base

This document is the reference for the {STORE} website assistant. All prices are in Indian Rupees (Rs.) and include GST. {STORE} ships across India from its Kolkata warehouse.

## About {STORE}

{STORE} is a sample online retailer selling electronics, home and kitchen goods, fashion and sports equipment. Every product listed on the website has a unique SKU. The website shows live price and stock availability for each product: In Stock, Low Stock (fewer than 10 units) or Out of Stock (0 units).

## Product Categories

{chr(10).join(cat_lines)}

## Product Information

{chr(10).join(prod_blocks)}
## Frequently Asked Questions

### Do I need an account to place an order?
No. You can check out as a guest with your name, email, phone number and delivery address. An account lets you track orders and save addresses.

### How do I know if a product is in stock?
Each product card shows its availability. In Stock means 10 or more units, Low Stock means 1 to 9 units and Out of Stock means 0 units. Out of stock items cannot be ordered.

### Are the prices inclusive of tax?
Yes. All prices include GST. Delivery charges, if any, are added at checkout.

### Can I change my delivery address after ordering?
Yes, as long as the order status is Pending or Processing. Contact customer support with your order number. Once an order is Shipped the address cannot be changed.

### Can I track my order?
Yes. Share your order number (for example ORD-1001) with the chat assistant or customer support to get the current status and expected delivery date. A tracking link is emailed once the order ships.

### Do you offer discounts or coupon codes?
Seasonal offers are announced on the home page. One coupon can be applied per order and coupons cannot be combined with other offers.

### Is there a warranty?
Electronics carry a 12 month manufacturer warranty. Home and Kitchen and Sports and Fitness products carry a 6 month warranty against manufacturing defects. Fashion items have no warranty but are covered by the return policy.

## Ordering

Add products to the cart, enter your delivery address, choose a delivery method and a payment method, then confirm the order. You receive an order number in the format ORD-XXXX by email and SMS. Order statuses are: Pending (received and queued), Processing (being packed), Shipped (handed to the courier), Delivered, Cancelled and Returned. A single order can contain up to 10 units of the same product. Orders are processed Monday to Saturday.

## Payment

We accept the following payment options:
- UPI (any UPI app)
- Credit and debit cards (Visa, Mastercard, RuPay)
- Net banking from major Indian banks
- Digital wallets
- Cash on Delivery (COD) for orders up to Rs. 10,000, with no extra COD charge
- No-cost EMI for 3 or 6 months on orders above Rs. 5,000 using eligible credit cards

Payments are processed over an encrypted connection and card details are never stored by {STORE}. If a payment fails but money is debited, the amount is automatically reversed within 5 to 7 business days.

## Delivery

Delivery options:
- **Standard Delivery**: 3 to 5 business days. Rs. {STANDARD_FEE}, free on orders of Rs. {FREE_SHIPPING_ABOVE} and above.
- **Express Delivery**: 1 to 2 business days. Flat Rs. {EXPRESS_FEE} per order.
- **Store Pickup**: Free. Collect from the Kolkata warehouse counter (Salt Lake Sector V) within 4 hours of order confirmation, Monday to Saturday, 10 AM to 6 PM.

Delivery is available across India at all serviceable pin codes. Enter your pin code on the product page to check serviceability. Orders placed before 2 PM IST are dispatched the same day; later orders are dispatched the next business day. Sundays and public holidays are not counted as business days.

## Cancellation Policy

- You can cancel an order for free while its status is Pending or Processing, from My Orders or by contacting support.
- Once an order is Shipped it cannot be cancelled. Refuse the delivery or return the item after receiving it.
- Cancelled orders that were paid online are refunded in full to the original payment method within 5 to 7 business days.
- Cash on Delivery orders that are cancelled before shipping need no refund because nothing was paid.
- {STORE} may cancel an order if an item is out of stock or a payment cannot be verified. You are notified and refunded in full.

## Return Policy

- **Return window**: 30 days from delivery for Fashion, Home and Kitchen and Sports and Fitness products. 10 days from delivery for Electronics.
- Items must be unused, in original packaging, with all tags and accessories.
- Non-returnable items: gift cards, innerwear, and products damaged by misuse.
- Electronics that are defective on arrival are replaced free of charge within the 10 day window.
- To start a return, open My Orders, choose the item and select a reason, or contact support with your order number. A free pickup is arranged within 2 business days.
- Exchanges for a different size or colour are available for Fashion items subject to stock.

## Refund Policy

- Refunds are issued after the returned item passes quality inspection, which takes 2 to 3 business days after pickup.
- Refunds go to the original payment method: UPI and wallets in 2 to 3 business days, cards and net banking in 5 to 7 business days.
- Cash on Delivery orders are refunded by bank transfer (you provide account details) or as {STORE} store credit, which is instant.
- Original shipping fees are non-refundable unless the return is due to a defective or wrong item.
- Partial refunds may apply if an item is returned with missing accessories or signs of use.

## Customer Support

- Email: support@lakeview.example (reply within 24 hours)
- Phone: 1800-000-0123 (toll free), Monday to Saturday, 9 AM to 8 PM IST
- Live chat on the website: the assistant answers product, stock, price, order status and policy questions. Complex issues are passed to the support team.
- Address: {STORE}, Sector V, Salt Lake, Kolkata, West Bengal 700091.
- Please keep your order number ready when contacting support.
"""


if __name__ == "__main__":
    (ROOT / "db/init/02_seed.sql").write_text(build_sql(), encoding="utf-8")
    (ROOT / "knowledge/knowledge_base.md").write_text(build_kb(), encoding="utf-8")
    print("Generated db/init/02_seed.sql and knowledge/knowledge_base.md")
