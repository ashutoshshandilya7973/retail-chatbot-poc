"""Two separate connections on purpose:
  * app_conn()      - application role: serves the website API and writes the audit log.
  * run_readonly()  - chatbot_ro role: SELECT on four views only, read-only transaction, timeout.
"""
from decimal import Decimal
import psycopg
from psycopg.rows import dict_row
from . import config


def app_conn():
    return psycopg.connect(config.DATABASE_URL, row_factory=dict_row, autocommit=True)


def _clean(v):
    if isinstance(v, Decimal):
        return int(v) if v == v.to_integral_value() else float(v)
    return v


def run_readonly(sql: str):
    """Execute an already-validated SELECT. Returns (columns, rows)."""
    with psycopg.connect(
        config.READONLY_DATABASE_URL,
        row_factory=dict_row,
        options=f"-c statement_timeout={config.STATEMENT_TIMEOUT_MS} -c default_transaction_read_only=on",
    ) as conn:
        conn.read_only = True
        with conn.cursor() as cur:
            cur.execute(sql)
            cols = [d.name for d in cur.description]
            rows = [{k: _clean(v) for k, v in r.items()} for r in cur.fetchmany(config.MAX_ROWS)]
        conn.rollback()
    return cols, rows


def fetch_products(category=None, in_stock=False, search=None):
    where, params = ["is_active"], []
    if category:
        where.append("category = %s"); params.append(category)
    if in_stock:
        where.append("stock_qty > 0")
    if search:
        where.append("(name ILIKE %s OR description ILIKE %s)"); params += [f"%{search}%"] * 2
    sql = ("SELECT sku, name, category, description, price, stock_qty, availability FROM v_products "
           f"WHERE {' AND '.join(where)} ORDER BY category, name")
    with app_conn() as conn:
        return [{k: _clean(v) for k, v in r.items()} for r in conn.execute(sql, params).fetchall()]


def fetch_categories():
    with app_conn() as conn:
        return [{k: _clean(v) for k, v in r.items()} for r in
                conn.execute("SELECT category, description, product_count FROM v_categories ORDER BY category").fetchall()]
