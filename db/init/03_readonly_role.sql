-- Defence in depth: even if the SQL validator were bypassed, this role can
-- only SELECT from four views. It cannot read base tables or write anything.
CREATE ROLE chatbot_ro LOGIN PASSWORD 'chatbot_ro_pw' NOSUPERUSER NOCREATEDB NOCREATEROLE;
ALTER ROLE chatbot_ro SET default_transaction_read_only = on;
ALTER ROLE chatbot_ro SET statement_timeout = '5s';
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM chatbot_ro;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO chatbot_ro;
GRANT SELECT ON v_products, v_categories, v_orders, v_order_items TO chatbot_ro;
