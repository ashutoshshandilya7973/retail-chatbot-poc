"""Validates LLM-generated SQL before it reaches the database.

Layer 1 (this file): single read-only SELECT/WITH statement, allow-listed views, no comments,
                     no quoted identifiers, no dangerous keywords or functions, row cap enforced.
Layer 2 (db.py):     read-only transaction + statement timeout.
Layer 3 (03_readonly_role.sql): DB role that can only SELECT from the four views.
"""
import re
from . import config

ALLOWED_RELATIONS = {"v_products", "v_categories", "v_orders", "v_order_items"}

FORBIDDEN_KEYWORDS = [
    "insert", "update", "delete", "drop", "alter", "truncate", "create", "grant", "revoke", "copy",
    "execute", "call", "do", "merge", "vacuum", "analyze", "reindex", "cluster", "comment", "lock",
    "listen", "notify", "unlisten", "set", "reset", "show", "begin", "commit", "rollback", "savepoint",
    "prepare", "deallocate", "discard", "refresh", "into", "security", "owner", "replace",
]
FORBIDDEN_PATTERNS = [
    r"\bpg_\w*", r"\binformation_schema\b", r"\bcurrent_setting\b", r"\bset_config\b", r"\blo_\w+",
    r"\bdblink\w*", r"\bfor\s+(?:no\s+key\s+)?(?:update|share)\b", r"\bgenerate_series\b", r"\bversion\s*\(",
]


class SQLValidationError(Exception):
    pass


def _strip_literals(sql: str) -> str:
    return re.sub(r"'(?:[^']|'')*'", "''", sql)


def validate_and_prepare(sql: str) -> str:
    """Return a safe SQL string (with row cap) or raise SQLValidationError."""
    if not sql or not sql.strip():
        raise SQLValidationError("Empty query")
    s = sql.strip()
    while s.endswith(";"):
        s = s[:-1].rstrip()
    lit_free = _strip_literals(s)
    low = lit_free.lower()

    if ";" in lit_free:
        raise SQLValidationError("Multiple statements are not allowed")
    if "--" in lit_free or "/*" in lit_free or "*/" in lit_free:
        raise SQLValidationError("SQL comments are not allowed")
    if '"' in lit_free or "$" in lit_free or "\\" in lit_free:
        raise SQLValidationError("Quoted identifiers, dollar quoting and escapes are not allowed")
    if not re.match(r"^\s*(select|with)\b", low):
        raise SQLValidationError("Only SELECT queries are allowed")
    for kw in FORBIDDEN_KEYWORDS:
        if re.search(rf"\b{kw}\b", low):
            raise SQLValidationError(f"Forbidden keyword: {kw.upper()}")
    for pat in FORBIDDEN_PATTERNS:
        if re.search(pat, low):
            raise SQLValidationError("Forbidden function or schema access")

    # Relation allow-list
    ctes = set(re.findall(r"\bwith\s+(?:recursive\s+)?(\w+)\s+as\b", low)) | set(re.findall(r",\s*(\w+)\s+as\s*\(", low))
    scan = re.sub(r"\b(?:extract|substring|trim|overlay|position)\s*\([^()]*\)", "", low)
    if re.search(r"\bfrom\s+[a-z_][\w\.]*(?:\s+(?:as\s+)?\w+)?\s*,", scan):
        raise SQLValidationError("Comma joins are not allowed; use explicit JOIN")
    relations = re.findall(r"\b(?:from|join)\s+(?:only\s+)?([a-z_][\w\.]*)", scan)
    if not relations:
        raise SQLValidationError("Query must read from an allowed view")
    for rel in relations:
        name = rel[len("public."):] if rel.startswith("public.") else rel
        if name not in ALLOWED_RELATIONS and name not in ctes:
            raise SQLValidationError(f"Relation not allowed: {rel}")

    # Row cap
    m = re.search(r"(\blimit\s+)(\d+)(\s+offset\s+\d+)?\s*$", s, re.I)
    if m:
        if int(m.group(2)) > config.MAX_ROWS:
            s = s[: m.start(2)] + str(config.MAX_ROWS) + s[m.end(2):]
    else:
        s = f"{s}\nLIMIT {config.MAX_ROWS}"
    return s
