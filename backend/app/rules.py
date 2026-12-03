"""Rule-based router + SQL templates.
Used when no LLM is reachable (so the PoC always works) and as a safety net when the LLM's SQL fails.
Every template still passes through sql_guard and the read-only role like LLM-generated SQL."""
import re
from difflib import SequenceMatcher

QUESTION_WORDS = set("""what which who how many much is are the a an of in on for and or to do does you have has there any
all me show list give tell about its it this that those these them stock stocks quantity quantities units unit available
availability product products item items price prices cost currently now right please can i we our your with at by from""".split())
GENERIC_NAME_WORDS = {"pro", "set", "pair", "mini", "double", "men", "women", "s", "t"}
KB_WORDS = re.compile(r"\b(pay|payment|payments|cod|upi|emi|card|cards|deliver|delivery|shipping|ship|return|returns|refund|refunds|"
                      r"cancel|cancellation|policy|policies|support|contact|warranty|faq|exchange|track|tracking|how do i|how can i|"
                      r"about|feature|features|specification|specifications|specs|describe|details|account|coupon|discount|gst|tax)\b")
WRITE_WORDS = re.compile(r"\b(delete|drop|truncate|insert|alter|grant|revoke|update|modify|change|remove|set)\b")
DB_NOUNS = re.compile(r"\b(table|tables|database|db|record|records|row|rows|column|stock|inventory|price|prices|product|products|order|orders|customer|customers)\b")
GREETING = re.compile(r"^\s*(hi|hello|hey|good (morning|afternoon|evening)|thanks|thank you|bye|ok|okay)\b[\s!.?]*$")


def _tok(text):
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if len(t) > 1]


def is_write_attempt(q: str) -> bool:
    ql = q.lower()
    return bool(WRITE_WORDS.search(ql) and DB_NOUNS.search(ql))


def is_greeting(q: str) -> bool:
    return bool(GREETING.match(q.lower()))


def _lit(s):
    return "'" + s.replace("'", "''") + "'"


def match_products(q, product_names):
    qt = {t for t in _tok(q) if t not in QUESTION_WORDS}
    best, best_n = [], 0
    for name in product_names:
        nt = {t for t in _tok(name) if t not in GENERIC_NAME_WORDS}
        n = len(qt & nt)
        if n > best_n:
            best, best_n = [name], n
        elif n == best_n and n > 0:
            best.append(name)
    return best if best_n else []


def match_category(q, categories):
    qt = set(_tok(q))
    best, best_n = None, 0
    for c in categories:
        ct = {t for t in _tok(c) if t != "and"}
        n = sum(
            1 for category_token in ct
            if any(
                query_token == category_token
                or (
                    len(query_token) >= 5
                    and len(category_token) >= 5
                    and SequenceMatcher(None, query_token, category_token).ratio() >= 0.82
                )
                for query_token in qt
            )
        )
        if n and n >= best_n and (n == len(ct) or n > best_n):
            best, best_n = c, n
    return best


def interpret(q, catalog, ctx):
    """Return {'sql':..., 'entities': {...}} for a DB question, else None."""
    ql = re.sub(r"\bto\s+tal\b", "total", q.lower().strip())
    ctx = ctx or {}

    m = re.search(r"\bord-?(\d{3,})\b", ql)
    if m:
        num = f"ORD-{m.group(1)}"
        if re.search(r"\b(item|items|contain|contains|include|includes|bought|ordered)\b", ql):
            sql = f"SELECT product_name, quantity, unit_price, line_total FROM v_order_items WHERE order_number = {_lit(num)}"
        else:
            sql = ("SELECT order_number, status, order_date, expected_delivery, delivery_method, payment_method, payment_status, "
                   f"total_amount, item_count FROM v_orders WHERE order_number = {_lit(num)}")
        return {"sql": sql, "entities": {"order": num}}

    prods = match_products(ql, catalog["products"])
    cat = match_category(ql, catalog["categories"])
    wants_stock = re.search(r"\b(stock|quantity|available|availability|units|left|how many|inventory)\b", ql)
    wants_price = re.search(r"\b(price|cost|how much|costs)\b", ql)

    stock_total = re.search(
        r"\b(?:total|sum|number)\b.*\b(?:stock|units?|quantity)\b"
        r"|\b(?:stock|units?|quantity)\b.*\b(?:total|sum)\b",
        ql,
    )
    if cat and stock_total:
        return {
            "sql": f"SELECT SUM(stock_qty) AS total_stock FROM v_products WHERE category = {_lit(cat)}",
            "entities": {"category": cat},
            "prefer_rule_sql": True,
        }

    product_count = re.search(
        r"\b(?:how many|number of|count of|count|total number of)\b.*\b(?:products?|items?)\b",
        ql,
    )
    if cat and product_count:
        sql = f"SELECT COUNT(*) AS product_count FROM v_products WHERE category = {_lit(cat)}"
        if re.search(r"\b(?:available|in stock)\b", ql):
            sql += " AND stock_qty > 0"
        return {
            "sql": sql,
            "entities": {"category": cat},
            "prefer_rule_sql": True,
        }

    if re.search(r"\btotal\b.*\b(value|worth)\b|\b(value|worth)\b.*\b(inventory|stock)\b", ql):
        return {"sql": "SELECT SUM(price * stock_qty) AS total_inventory_value FROM v_products WHERE stock_qty > 0", "entities": {}}

    if re.search(r"\b(?:average|avg)\b.*\b(?:price|cost)\b.*\b(?:category|categories)\b", ql):
        return {
            "sql": ("SELECT category, AVG(price) AS average_price FROM v_products "
                    "GROUP BY category ORDER BY category"),
            "entities": {},
        }

    if re.search(
        r"\b(?:what|which)\s+(?:are\s+)?(?:the\s+)?(?:product\s+)?categories\b"
        r"|\b(?:list|show)\s+(?:me\s+)?(?:all\s+)?(?:the\s+)?(?:product\s+)?categories\b"
        r"|\bcategories\s+(?:do you sell|are available)\b",
        ql,
    ) and not cat:
        return {
            "sql": "SELECT category, description, product_count FROM v_categories ORDER BY category",
            "entities": {},
            "prefer_rule_sql": True,
        }

    extreme = re.search(r"\b(lowest|cheapest|least expensive|minimum)\b", ql), re.search(r"\b(highest|most expensive|costliest|priciest|maximum)\b", ql)
    if extreme[0] or extreme[1]:
        fn, direction = ("MIN", "lowest") if extreme[0] else ("MAX", "highest")
        scope = f" WHERE category = {_lit(cat)}" if cat else ""
        scope_sub = scope
        sql = (f"SELECT name, category, price, stock_qty FROM v_products WHERE price = (SELECT {fn}(price) FROM v_products{scope_sub})"
               + (f" AND category = {_lit(cat)}" if cat else ""))
        return {"sql": sql, "entities": {"category": cat} if cat else {}}

    if re.search(r"\bout of stock\b|\bsold out\b", ql):
        return {"sql": "SELECT name, category, price FROM v_products WHERE stock_qty = 0 ORDER BY name", "entities": {}}

    price_limit = re.search(
        r"\b(?:price|cost)\s*(?:of\s*)?"
        r"(under|below|less than|cheaper than|within|up to|upto|above|over|greater than|more than|at least)"
        r"\s*(?:rs\.?|inr|rupees)?\s*₹?\s*(\d[\d,]*)\b"
        r"|"
        r"\b(under|below|less than|cheaper than|within|up to|upto|above|over|greater than|more than|at least)"
        r"\s*(?:rs\.?|inr|rupees)?\s*₹?\s*(\d[\d,]*)\b",
        ql,
    )
    has_price_signal = wants_price or re.search(r"\b(?:rs\.?|inr|rupees)\b|₹", ql)
    if price_limit and has_price_signal and not re.search(r"\b(?:units|pieces)\b", ql):
        comparator = price_limit.group(1) or price_limit.group(3)
        amount = price_limit.group(2) or price_limit.group(4)
        operator = ">=" if comparator == "at least" else (
            ">" if comparator in {"above", "over", "greater than", "more than"} else "<"
        )
        filters = [f"price {operator} {int(amount.replace(',', ''))}"]
        if cat:
            filters.append(f"category = {_lit(cat)}")
        if prods:
            filters.append(f"name IN ({', '.join(_lit(p) for p in prods)})")
        return {
            "sql": ("SELECT name, category, price, stock_qty, availability FROM v_products WHERE "
                    + " AND ".join(filters) + " ORDER BY price, name"),
            "entities": {"category": cat} if cat else ({"products": prods} if prods else {}),
            "prefer_rule_sql": True,
        }

    n = re.search(r"\b(?:fewer|less|lower)\s+than\s+(\d+)|\b(?:below|under)\s+(\d+)\s+(?:units|pieces|items)|\bstock\s*(?:<|below|under)\s*(\d+)", ql)
    if n or re.search(r"\b(low stock|running low|running out|low inventory|need restock|reorder)\b", ql):
        lim = int(next((g for g in n.groups() if g), 10)) if n else 10
        return {"sql": f"SELECT name, category, stock_qty FROM v_products WHERE stock_qty < {lim} ORDER BY stock_qty, name", "entities": {}}

    if not prods and ctx.get("products") and (wants_stock or wants_price) and not cat:
        prods = ctx["products"]
    if prods and (wants_stock or wants_price):
        names = ", ".join(_lit(p) for p in prods)
        cols = "name, price, stock_qty, availability" if (wants_price and wants_stock) else "name, price" if wants_price else "name, stock_qty, availability"
        return {"sql": f"SELECT {cols} FROM v_products WHERE name IN ({names}) ORDER BY name", "entities": {"products": prods}}

    if cat and re.search(r"\b(show|list|products|items|under|in|category|what about|and|all|have|sell)\b", ql):
        filters = [f"category = {_lit(cat)}"]
        if re.search(r"\b(?:available|in stock)\b", ql):
            filters.append("stock_qty > 0")
        return {
            "sql": ("SELECT name, price, stock_qty, availability FROM v_products WHERE "
                    + " AND ".join(filters) + " ORDER BY name"),
            "entities": {"category": cat},
            "prefer_rule_sql": True,
        }

    if re.search(r"\b(products?|items?)\b.*\b(available|in stock|currently)\b|\b(available|in stock)\b.*\b(products?|items?)\b|\bin stock\b", ql):
        return {"sql": "SELECT name, category, price, stock_qty FROM v_products WHERE stock_qty > 0 ORDER BY category, name", "entities": {}}

    if re.search(r"\b(all|every|full)\b.*\b(products?|items?|catalogue|catalog)\b", ql):
        return {"sql": "SELECT name, category, price, stock_qty, availability FROM v_products ORDER BY category, name", "entities": {}}

    return None


def route(q, catalog, ctx):
    """Rule-based routing. Returns (route, interpretation|None)."""
    if is_greeting(q):
        return "chitchat", None
    hit = interpret(q, catalog, ctx)
    if hit:
        return "db", hit
    return "kb", None
