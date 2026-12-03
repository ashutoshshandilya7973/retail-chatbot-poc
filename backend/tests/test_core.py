import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import pytest
from app.sql_guard import validate_and_prepare, SQLValidationError
from app.kb import KnowledgeBase
from app import chat_service, rules

GOOD = [
    "SELECT name FROM v_products WHERE stock_qty > 0",
    "select sum(price*stock_qty) as v from v_products;",
    "SELECT name FROM v_products WHERE name ILIKE '%men''s%'",
    "WITH low AS (SELECT * FROM v_products WHERE stock_qty < 10) SELECT name FROM low",
    "SELECT EXTRACT(month FROM order_date) m, COUNT(*) FROM v_orders GROUP BY 1",
    "SELECT * FROM public.v_categories",
]
BAD = [
    "DELETE FROM products", "DROP TABLE products", "UPDATE inventory SET stock_qty=0",
    "SELECT * FROM v_products; DROP TABLE products", "SELECT * FROM products", "SELECT * FROM customers",
    "SELECT * FROM v_products -- hi", "SELECT * INTO x FROM v_products", "SELECT pg_sleep(10)",
    "SELECT * FROM information_schema.tables", "SELECT * FROM v_products, customers",
    "SELECT * FROM v_products FOR UPDATE", 'SELECT * FROM "products"', "SET ROLE postgres", "",
    "SELECT * FROM v_products WHERE name = 'a' OR 1=1; DELETE FROM orders",
]

@pytest.mark.parametrize("sql", GOOD)
def test_good(sql):
    assert "LIMIT" in validate_and_prepare(sql).upper()

@pytest.mark.parametrize("sql", BAD)
def test_bad(sql):
    with pytest.raises(SQLValidationError):
        validate_and_prepare(sql)

def test_limit_cap():
    assert validate_and_prepare("SELECT name FROM v_products LIMIT 5000").endswith("LIMIT 100")
    assert validate_and_prepare("SELECT name FROM v_products LIMIT 5").endswith("LIMIT 5")

def test_kb():
    kb = KnowledgeBase()
    assert "Return" in kb.search("what is the return policy")[0]["title"]
    assert "Payment" in kb.search("which payment options do you accept")[0]["title"]
    assert "Delivery" in kb.search("delivery options and charges")[0]["title"]

CAT = {"products": ["Yoga Mat 6mm", "Wireless Earbuds Pro", "Men's Cotton Polo T-Shirt", "Cotton Bedsheet Set (Double)"],
       "categories": ["Electronics", "Home & Kitchen", "Fashion", "Sports & Fitness"]}

@pytest.mark.parametrize("q,frag", [
    ("What products are currently available?", "stock_qty > 0"),
    ("What is the availability quantity of Yoga Mat?", "Yoga Mat 6mm"),
    ("Which product has the lowest price?", "MIN(price)"),
    ("Which products have fewer than 10 units in stock?", "stock_qty < 10"),
    ("What is the total value of the available inventory?", "SUM(price * stock_qty)"),
    ("Show all products under Fashion", "category = 'Fashion'"),
    ("Show products in home and kitchen", "Home & Kitchen"),
    ("Where is order ORD-1003?", "ORD-1003"),
    ("products under Rs 1000", "price < 1000"),
])
def test_rules_db(q, frag):
    r, hit = rules.route(q, CAT, {})
    assert r == "db" and frag in hit["sql"]
    validate_and_prepare(hit["sql"])


def test_category_listing_rule_does_not_match_aggregate_question():
    route, hit = rules.route("What is the average price of products in each category?", CAT, {})
    assert route == "db"
    assert "AVG(price)" in hit["sql"]
    assert not hit.get("prefer_rule_sql")

    route, hit = rules.route("What categories do you sell?", CAT, {})
    assert route == "db"
    assert hit["sql"].startswith("SELECT category, description, product_count FROM v_categories")
    assert hit["prefer_rule_sql"]

    route, hit = rules.route("List all product categories", CAT, {})
    assert route == "db"
    assert hit["sql"].startswith("SELECT category, description, product_count FROM v_categories")


def test_average_by_category_uses_llm_sql(monkeypatch):
    responses = iter([
        "SELECT category, AVG(price) AS average_price FROM v_products GROUP BY category ORDER BY category",
    ])
    monkeypatch.setattr(chat_service.llm, "enabled", lambda: True)
    llm_calls = []

    def fake_chat(*args, **kwargs):
        llm_calls.append((args, kwargs))
        return next(responses)

    monkeypatch.setattr(chat_service.llm, "chat", fake_chat)
    executed_sql = []

    def run_readonly(sql):
        executed_sql.append(sql)
        return ["category", "average_price"], [{"category": "Fashion", "average_price": 1599}]

    monkeypatch.setattr(chat_service.db, "run_readonly", run_readonly)

    question = "What is the average price of products in each category?"
    route, standalone, hit, mode = chat_service.decide_route(question, [], CAT)
    assert route == "db"
    assert "AVG(price)" in hit["sql"]
    assert mode == "rules"

    attempts = []
    sql, columns, rows, _ = chat_service.answer_from_db(standalone, [], CAT, hit, attempts)
    assert "AVG(price)" in sql
    assert columns == ["category", "average_price"]
    assert rows == [{"category": "Fashion", "average_price": 1599}]
    assert executed_sql == [sql]
    assert len(llm_calls) == 1
    assert attempts[0]["source"] == "llm"
    assert attempts[0]["status"] == "executed"


def test_average_by_category_uses_rule_sql_when_llm_disabled(monkeypatch):
    monkeypatch.setattr(chat_service.llm, "enabled", lambda: False)
    executed_sql = []

    def run_readonly(sql):
        executed_sql.append(sql)
        return ["category", "average_price"], [{"category": "Fashion", "average_price": 1599}]

    monkeypatch.setattr(chat_service.db, "run_readonly", run_readonly)
    _, hit = rules.route("What is the average price of products in each category?", CAT, {})
    attempts = []

    sql, columns, rows, _ = chat_service.answer_from_db(
        "What is the average price of products in each category?", [], CAT, hit, attempts
    )

    assert "AVG(price)" in sql
    assert executed_sql == [sql]
    assert columns == ["category", "average_price"]
    assert rows == [{"category": "Fashion", "average_price": 1599}]
    assert attempts[0]["source"] == "rules"
    assert attempts[0]["status"] == "executed"


@pytest.mark.parametrize("q", ["What payment and delivery options are available?", "What is the return and refund policy?", "How do I cancel an order?"])
def test_rules_kb(q):
    assert rules.route(q, CAT, {})[0] == "kb"

def test_followup_and_write():
    r, hit = rules.route("and its price?", CAT, {"products": ["Yoga Mat 6mm"]})
    assert r == "db" and "Yoga Mat 6mm" in hit["sql"]
    assert rules.is_write_attempt("delete all products from the table")
    assert not rules.is_write_attempt("Can I update my delivery address?")

@pytest.mark.parametrize("q,category", [
    ("give to tal number of all the products available in fahion category", "Fashion"),
    ("give total number of all products available in electonics category", "Electronics"),
    ("give total number of products available in sports category", "Sports & Fitness"),
])
def test_category_available_product_counts(q, category):
    route, hit = rules.route(q, CAT, {})
    assert route == "db"
    assert "SELECT COUNT(*) AS product_count" in hit["sql"]
    assert f"category = '{category}'" in hit["sql"]
    assert "stock_qty > 0" in hit["sql"]
    validate_and_prepare(hit["sql"])

def test_total_stock_and_category_followup():
    route, hit = rules.route("total number of stock in fasion category", CAT, {})
    assert route == "db"
    assert "SUM(stock_qty) AS total_stock" in hit["sql"]
    assert "category = 'Fashion'" in hit["sql"]

    route, hit = rules.route("and what about fahion category", CAT, {})
    assert route == "db"
    assert "category = 'Fashion'" in hit["sql"]

def test_category_query_bypasses_incorrect_llm_route(monkeypatch):
    calls = []
    monkeypatch.setattr(chat_service.llm, "enabled", lambda: True)
    monkeypatch.setattr(chat_service.llm, "chat", lambda *args, **kwargs: calls.append(args) or
                        '{"route":"out_of_scope","standalone_question":"..."}')

    route, question, hit, mode = chat_service.decide_route(
        "give to tal number of all the products available in fahion category", [], CAT
    )

    assert route == "db"
    assert question == "give to tal number of all the products available in fahion category"
    assert hit["sql"].startswith("SELECT COUNT(*) AS product_count")
    assert mode == "rules"
    assert calls == []

def test_aggregate_summary_uses_count_value():
    assert chat_service.summarize_rows(
        "How many products are available?",
        ["product_count"],
        [{"product_count": 5}],
    ) == "There are 5 products matching your request."
