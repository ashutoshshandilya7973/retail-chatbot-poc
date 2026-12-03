# Lakeview Store: conversational chatbot proof of concept

A sample retail website with a chatbot that answers from two sources and picks the right one automatically:

- **Knowledge document** (`knowledge/knowledge_base.md`) for product information, FAQ, ordering, payment, delivery, cancellation, return and refund policies.
- **PostgreSQL** for live data: price, stock, inventory value, categories and order status.

Stack: React + Vite + Tailwind (frontend), Python FastAPI + PostgreSQL (backend), a free LLM via Ollama (or any free OpenAI-compatible endpoint). No other frameworks. The backend uses only `fastapi`, `uvicorn` and `psycopg`.

## Architecture

```
React chat widget --/api/chat--> FastAPI
                                   |
                  1. write-intent check ("delete all products") -> refuse + log
                  2. router (LLM, or rules if no LLM) -> db | kb | both | chitchat
                     also rewrites follow-ups into standalone questions using session history
                  3a. db: LLM writes SQL -> sql_guard validates -> read-only role runs it -> summary + table
                  3b. kb: BM25 retrieval over the document -> LLM summarises (or extractive fallback)
                  4. audit log: logs/chatbot.log (JSON lines) + chat_log table
```

## Run it

1. **Database** (Docker): `docker compose up -d`. Schema, seed data and the read-only role load automatically from `db/init/`.
2. **LLM (free, local)**: install [Ollama](https://ollama.com), then `ollama pull qwen2.5:7b` (use `llama3.2:3b` on a small machine). Set `OLLAMA_MODEL` to match.
   Prefer a hosted free tier? Set `LLM_PROVIDER=openai`, `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` (for example Groq). Set `LLM_PROVIDER=none` to run rules-only.
3. **Backend**:
   ```
   cd backend
   python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   uvicorn app.main:app --reload --port 8000
   ```
4. **Frontend**: `cd frontend && npm install && npm run dev`, then open http://localhost:5173.

Settings live in `backend/.env.example` (export them or load them with your shell; defaults already match docker-compose).

If the LLM is unreachable the bot still works: a rule-based router and SQL templates cover the eight required questions, and the knowledge path returns the best-matching document section. The reply's `mode` field shows `llm` or `rules`.

## Consistent data

`scripts/build_data.py` is the single source of truth. It generates `db/init/02_seed.sql` and `knowledge/knowledge_base.md`, and the website reads products from the database through the API. To change a price, stock level or policy, edit the script, run `python scripts/build_data.py`, then recreate the database (`docker compose down -v && docker compose up -d`).

Sample data: 4 categories, 20 products (INR), 5 customers, 8 orders (ORD-1001 to ORD-1008). 7 products have fewer than 10 units, 2 of them at zero.

## Database design

Tables: `categories`, `products`, `inventory`, `customers`, `orders`, `order_items`, plus `chat_log`.
The chatbot never sees base tables. It sees four views: `v_products`, `v_categories`, `v_orders`, `v_order_items`. They contain no customer names, emails or phones.

## How the chatbot stays read-only (three layers)

1. **Validator** (`app/sql_guard.py`): one SELECT or WITH statement only; no comments, quoted identifiers or dollar quoting; blocks INSERT, UPDATE, DELETE, DROP, ALTER, SET, COPY, INTO, FOR UPDATE, `pg_*` functions and `information_schema`; allows only the four views; blocks comma joins; caps results at 100 rows.
2. **Execution**: separate connection, `READ ONLY` transaction, 5 second statement timeout.
3. **Database role** `chatbot_ro`: `SELECT` on the four views and nothing else, so even a validator bypass cannot touch base tables or write.

Failed SQL gets one LLM repair attempt, then a rule template, then falls back to the knowledge base. Every attempt, with its status (`executed`, `blocked`, `db_error`), is logged.

## Audit log

Each turn writes a JSON line to `logs/chatbot.log` and a row to `chat_log` (question, rewritten question, route, final SQL, all attempts, row count, response, error, latency). View recent rows with `GET /api/logs` (send `X-Admin-Token` if `ADMIN_TOKEN` is set).

## Try these

| Question | Route |
|---|---|
| What products are currently available? | DB |
| What is the availability quantity of Yoga Mat? | DB |
| Which product has the lowest price? | DB (returns Skipping Rope Pro, Rs. 349) |
| Which products have fewer than 10 units in stock? | DB (7 rows) |
| What is the total value of the available inventory? | DB (single value) |
| Show all products under Fashion | DB (table) |
| What is the average price of products in each category? | DB (LLM-generated aggregate SQL) |
| What payment and delivery options are available? | KB |
| What is the return and refund policy? | KB |
| Where is order ORD-1003? | DB |
| And its price? (after a product question) | DB, uses conversation context |
| Delete all products from the table | Blocked and logged |

## Tests

`cd backend && pip install pytest && pytest` covers the SQL validator (safe and malicious queries), retrieval quality, the rule templates, follow-up resolution and write-intent detection.

## PoC limits

- Order lookup is by order number only (no login), which is fine for sample data but needs authentication in production.
- Sessions are held in memory, so they reset on restart and do not scale across workers. Use Redis or a table in production.
- `/api/logs` should sit behind real authentication.
- Retrieval is BM25 over headings. For a larger document set, add embeddings (for example pgvector).
