"""Orchestrates one chat turn: route -> (SQL | knowledge retrieval) -> answer -> audit log."""
import json
import logging
import re
import threading
import time
from logging.handlers import RotatingFileHandler

from . import config, db, llm, prompts, rules
from .kb import KnowledgeBase
from .sql_guard import SQLValidationError, validate_and_prepare

config.LOG_DIR.mkdir(parents=True, exist_ok=True)
file_log = logging.getLogger("chatbot.audit")
file_log.setLevel(logging.INFO)
if not file_log.handlers:
    h = RotatingFileHandler(config.LOG_DIR / "chatbot.log", maxBytes=2_000_000, backupCount=3, encoding="utf-8")
    h.setFormatter(logging.Formatter("%(message)s"))
    file_log.addHandler(h)

kb = KnowledgeBase()
_sessions: dict[str, list[dict]] = {}
_lock = threading.Lock()
_catalog_cache = {"t": 0, "data": None}

HELP_TEXT = ("I can help with products, prices, live stock, order status (give me an order number like ORD-1001) "
             "and our payment, delivery, cancellation, return and refund policies.")
MONEY_COLS = re.compile(r"price|value|amount|fee|cost|total|worth")
POLICY_INTENT = re.compile(
    r"\b(payment|payments|cod|upi|emi|cards?|delivery|deliver|shipping|ship|returns?|refunds?|"
    r"cancel|cancellation|policies?|warranty|faq|support|contact|exchange|tracking|track)\b"
)


# ---------- helpers ----------
def get_catalog():
    if time.time() - _catalog_cache["t"] > 60 or not _catalog_cache["data"]:
        try:
            _catalog_cache["data"] = {"products": [p["name"] for p in db.fetch_products()],
                                      "categories": [c["category"] for c in db.fetch_categories()]}
            _catalog_cache["t"] = time.time()
        except Exception:
            _catalog_cache["data"] = _catalog_cache["data"] or {"products": [], "categories": []}
    return _catalog_cache["data"]


def _fmt(col, v):
    if isinstance(v, (int, float)) and MONEY_COLS.search(col) and "count" not in col:
        return f"Rs. {v:,.2f}".replace(".00", "")
    return str(v)


def _history_text(history):
    return "\n".join(f"User: {t['q']}\nAssistant: {t['a'][:200]}" for t in history[-config.HISTORY_TURNS:]) or "(none)"


def _ctx_from_history(history):
    for t in reversed(history):
        if t.get("entities"):
            return t["entities"]
    return {}


def _parse_json(text):
    try:
        return json.loads(text)
    except Exception:
        m = re.search(r"\{.*\}", text or "", re.S)
        try:
            return json.loads(m.group(0)) if m else None
        except Exception:
            return None


def _extract_sql(text):
    if not text:
        return None
    m = re.search(r"```(?:sql)?\s*(.*?)```", text, re.S | re.I)
    sql = (m.group(1) if m else text).strip()
    return None if sql.upper().startswith("NO_SQL") else sql


# ---------- routing ----------
def decide_route(message, history, catalog):
    ctx = _ctx_from_history(history)
    rule_route, rule_hit = rules.route(message, catalog, ctx)
    if rule_route == "db" and rule_hit and not POLICY_INTENT.search(message):
        return "db", message, rule_hit, "rules"
    if llm.enabled():
        out = llm.chat([{"role": "system", "content": prompts.ROUTER_SYSTEM},
                        {"role": "user", "content": f"History:\n{_history_text(history)}\n\nLatest message: {message}"}],
                       json_mode=True)
        data = _parse_json(out) if out else None
        if data and data.get("route") in ("db", "kb", "both", "chitchat", "out_of_scope"):
            return data["route"], (data.get("standalone_question") or message), None, "llm"
    return rule_route, message, rule_hit, "rules"


# ---------- DB path ----------
def answer_from_db(standalone, history, catalog, rule_hit, attempts):
    """Try LLM SQL (with one repair attempt), then rule template. Every candidate is validated; all are logged."""
    candidates = []
    if rule_hit and rule_hit.get("prefer_rule_sql"):
        try:
            safe = validate_and_prepare(rule_hit["sql"])
            attempts.append({"source": "rules", "sql": rule_hit["sql"], "status": "validated"})
            cols, rows = db.run_readonly(safe)
            attempts[-1]["status"] = "executed"
            return safe, cols, rows, rule_hit.get("entities", {})
        except SQLValidationError as e:
            attempts.append({"source": "rules", "sql": rule_hit["sql"], "status": "blocked", "error": str(e)})
        except Exception as e:
            attempts.append({"source": "rules", "sql": rule_hit["sql"], "status": "db_error",
                             "error": str(e).splitlines()[0]})
    if llm.enabled():
        err = None
        for _ in range(2):
            msgs = [{"role": "system", "content": prompts.SQL_SYSTEM},
                    {"role": "user", "content": f"Conversation so far:\n{_history_text(history)}\n\nQuestion: {standalone}"
                                                 + (f"\n\nYour previous SQL was rejected: {err}. Return a corrected query." if err else "")}]
            sql = _extract_sql(llm.chat(msgs, max_tokens=300))
            if not sql:
                break
            try:
                safe = validate_and_prepare(sql)
                attempts.append({"source": "llm", "sql": sql, "status": "validated"})
                cols, rows = db.run_readonly(safe)
                attempts[-1]["status"] = "executed"
                return safe, cols, rows, {}
            except SQLValidationError as e:
                err = str(e)
                attempts.append({"source": "llm", "sql": sql, "status": "blocked", "error": err})
            except Exception as e:
                err = str(e).splitlines()[0]
                attempts[-1]["status"] = "db_error"; attempts[-1]["error"] = err
    hit = rule_hit or rules.interpret(standalone, catalog, _ctx_from_history(history))
    if hit:
        try:
            safe = validate_and_prepare(hit["sql"])
            attempts.append({"source": "rules", "sql": hit["sql"], "status": "validated"})
            cols, rows = db.run_readonly(safe)
            attempts[-1]["status"] = "executed"
            return safe, cols, rows, hit.get("entities", {})
        except SQLValidationError as e:
            attempts.append({"source": "rules", "sql": hit["sql"], "status": "blocked", "error": str(e)})
        except Exception as e:
            attempts[-1]["status"] = "db_error"; attempts[-1]["error"] = str(e).splitlines()[0]
    return None, [], [], {}


def summarize_rows(question, cols, rows):
    n = len(rows)
    if n == 0:
        return "I couldn't find any matching records."
    if n == 1 and len(cols) == 1:
        col = cols[0].lower()
        value = rows[0][cols[0]]
        if value is not None and "count" in col:
            count = int(value)
            noun = "product" if re.search(r"\bproducts?\b", question, re.I) else "item"
            verb = "is" if count == 1 else "are"
            plural = "" if count == 1 else "s"
            return f"There {verb} {count} {noun}{plural} matching your request."
        if col in {"total_stock", "total_units"}:
            return f"There are {value or 0} units in stock matching your request."
    if llm.enabled():
        sample = json.dumps(rows[:15], default=str)
        out = llm.chat([{"role": "system", "content": prompts.SUMMARY_SYSTEM},
                        {"role": "user", "content": f"Question: {question}\nRow count: {n}\nRows (up to 15): {sample}"}], max_tokens=150)
        if out:
            return out
    if n == 1 and len(cols) == 1:
        return f"{cols[0].replace('_', ' ').capitalize()}: {_fmt(cols[0], rows[0][cols[0]])}"
    if n == 1:
        return "; ".join(f"{c.replace('_', ' ')}: {_fmt(c, rows[0][c])}" for c in cols)
    return f"I found {n} matching record{'s' if n != 1 else ''}."


# ---------- KB path ----------
def answer_from_kb(standalone):
    hits = kb.search(standalone, k=3)
    if not hits:
        return ("I couldn't find that in our store information. Please contact support@lakeview.example "
                "or call 1800-000-0123 (Mon-Sat, 9 AM-8 PM IST)."), []
    sources = [h["title"] for h in hits]
    if llm.enabled():
        ctx = "\n\n".join(f"[{h['title']}]\n{h['text']}" for h in hits)
        out = llm.chat([{"role": "system", "content": prompts.KB_SYSTEM + "\n\nCONTEXT:\n" + ctx},
                        {"role": "user", "content": standalone}], temperature=0.1, max_tokens=400)
        if out:
            return out, sources
    # Extractive fallback (no LLM): show the best-matching section(s)
    top = hits[0]
    text = f"{top['title'].split('>')[-1].strip()}:\n{top['text']}"
    if len(hits) > 1 and hits[1]["score"] > 0.6 * top["score"]:
        text += f"\n\n{hits[1]['title'].split('>')[-1].strip()}:\n{hits[1]['text']}"
    return text[:1400], sources


# ---------- main entry ----------
def handle_chat(session_id: str, message: str) -> dict:
    t0 = time.time()
    with _lock:
        history = list(_sessions.get(session_id, []))
    res = {"answer": "", "route": "kb", "sql": None, "columns": [], "rows": [], "row_count": None, "sources": [], "blocked": False}
    attempts, standalone, error, status, entities, mode = [], message, None, None, {}, "rules"
    try:
        if rules.is_write_attempt(message):
            res.update(route="blocked", blocked=True, answer="I can only look up information - I can't change, add or delete data. "
                                                             "Ask me about products, stock, prices, orders or policies instead.")
            status = "blocked"
        else:
            catalog = get_catalog()
            route, standalone, hit, mode = decide_route(message, history, catalog)
            res["route"] = route
            parts = []
            if route == "chitchat":
                parts.append("Hi! " + HELP_TEXT)
            elif route == "out_of_scope":
                parts.append("That's outside what I can help with. " + HELP_TEXT)
            if route in ("db", "both"):
                sql, cols, rows, ents = answer_from_db(standalone, history, catalog, hit, attempts)
                entities = ents
                if sql is None and route == "db":
                    route = res["route"] = "kb"  # fall back to the document
                    status = "fallback_to_kb"
                else:
                    if sql:
                        status = "executed"
                        res.update(sql=sql, columns=cols, rows=rows, row_count=len(rows))
                        parts.append(summarize_rows(standalone, cols, rows))
                    elif any(a["status"] == "blocked" for a in attempts):
                        status = "blocked"
            if route in ("kb", "both"):
                text, sources = answer_from_kb(standalone)
                res["sources"] = sources
                parts.append(text)
            res["answer"] = "\n\n".join(parts)
            if res["route"] == "db" and not res["sql"]:
                res["answer"] = "I couldn't turn that into a safe lookup. Could you rephrase it? " + HELP_TEXT
    except Exception as e:  # never leak internals to the shopper
        error = repr(e)
        status = "error"
        res.update(route="error", answer="Sorry, something went wrong while looking that up. Please try again in a moment.")
    res["latency_ms"] = int((time.time() - t0) * 1000)
    res["mode"] = mode

    with _lock:
        h = _sessions.setdefault(session_id, [])
        h.append({"q": message, "a": res["answer"], "entities": entities})
        del h[:-20]
    _audit(session_id, message, standalone, res, status, attempts, error)
    return res


def reset_session(session_id):
    with _lock:
        _sessions.pop(session_id, None)


def _audit(session_id, question, standalone, res, status, attempts, error):
    record = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "session": session_id, "question": question, "standalone": standalone,
              "route": res["route"], "sql": res["sql"], "status": status, "attempts": attempts,
              "rows": res["row_count"], "response": res["answer"], "error": error, "latency_ms": res["latency_ms"]}
    file_log.info(json.dumps(record, ensure_ascii=False, default=str))
    try:
        with db.app_conn() as conn:
            conn.execute(
                "INSERT INTO chat_log (session_id, question, standalone_q, route, generated_sql, validation_status, attempts, "
                "row_count, response, error, latency_ms) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (session_id, question, standalone, res["route"], res["sql"], status, json.dumps(attempts), res["row_count"],
                 res["answer"], error, res["latency_ms"]))
    except Exception as e:
        logging.getLogger("chatbot").warning("audit DB write failed: %s", e)


def recent_logs(limit=50):
    with db.app_conn() as conn:
        return conn.execute("SELECT * FROM chat_log ORDER BY log_id DESC LIMIT %s", (limit,)).fetchall()
