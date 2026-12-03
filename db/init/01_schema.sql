-- Core tables (owned by the application role)
CREATE TABLE categories (
    category_id SERIAL PRIMARY KEY,
    name        VARCHAR(80) UNIQUE NOT NULL,
    description TEXT
);

CREATE TABLE products (
    product_id  SERIAL PRIMARY KEY,
    sku         VARCHAR(20) UNIQUE NOT NULL,
    name        VARCHAR(120) NOT NULL,
    category_id INT NOT NULL REFERENCES categories(category_id),
    description TEXT,
    price       NUMERIC(10,2) NOT NULL CHECK (price >= 0),
    is_active   BOOLEAN NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE inventory (
    product_id    INT PRIMARY KEY REFERENCES products(product_id),
    stock_qty     INT NOT NULL CHECK (stock_qty >= 0),
    reorder_level INT NOT NULL DEFAULT 10,
    warehouse     VARCHAR(60) NOT NULL,
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE customers (
    customer_id SERIAL PRIMARY KEY,
    full_name   VARCHAR(120) NOT NULL,
    email       VARCHAR(160) UNIQUE NOT NULL,
    phone       VARCHAR(20),
    city        VARCHAR(80),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE orders (
    order_id          SERIAL PRIMARY KEY,
    order_number      VARCHAR(20) UNIQUE NOT NULL,
    customer_id       INT NOT NULL REFERENCES customers(customer_id),
    order_date        DATE NOT NULL,
    status            VARCHAR(20) NOT NULL CHECK (status IN ('Pending','Processing','Shipped','Delivered','Cancelled','Returned')),
    payment_method    VARCHAR(30) NOT NULL,
    payment_status    VARCHAR(20) NOT NULL,
    delivery_method   VARCHAR(20) NOT NULL,
    shipping_fee      NUMERIC(10,2) NOT NULL DEFAULT 0,
    total_amount      NUMERIC(10,2) NOT NULL,
    expected_delivery DATE
);

CREATE TABLE order_items (
    order_item_id SERIAL PRIMARY KEY,
    order_id      INT NOT NULL REFERENCES orders(order_id),
    product_id    INT NOT NULL REFERENCES products(product_id),
    quantity      INT NOT NULL CHECK (quantity > 0),
    unit_price    NUMERIC(10,2) NOT NULL
);

-- Chatbot audit log (written by the app role only)
CREATE TABLE chat_log (
    log_id            BIGSERIAL PRIMARY KEY,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    session_id        VARCHAR(64),
    question          TEXT NOT NULL,
    standalone_q      TEXT,
    route             VARCHAR(20),
    generated_sql     TEXT,
    validation_status VARCHAR(20),
    attempts          JSONB,
    row_count         INT,
    response          TEXT,
    error             TEXT,
    latency_ms        INT
);

-- Chatbot-facing views: the ONLY objects the read-only role can touch.
-- They expose no customer PII (no names, emails, phones or addresses).
CREATE VIEW v_products AS
SELECT p.product_id, p.sku, p.name, c.name AS category, p.description, p.price,
       i.stock_qty, i.reorder_level,
       CASE WHEN i.stock_qty = 0 THEN 'Out of Stock'
            WHEN i.stock_qty < 10 THEN 'Low Stock'
            ELSE 'In Stock' END AS availability,
       p.is_active
FROM products p
JOIN categories c ON c.category_id = p.category_id
JOIN inventory i  ON i.product_id = p.product_id;

CREATE VIEW v_categories AS
SELECT c.name AS category, c.description, COUNT(p.product_id) AS product_count
FROM categories c LEFT JOIN products p ON p.category_id = c.category_id
GROUP BY c.name, c.description;

CREATE VIEW v_orders AS
SELECT o.order_number, o.order_date, o.status, o.payment_method, o.payment_status,
       o.delivery_method, o.shipping_fee, o.total_amount, o.expected_delivery,
       (SELECT COALESCE(SUM(oi.quantity), 0) FROM order_items oi WHERE oi.order_id = o.order_id) AS item_count
FROM orders o;

CREATE VIEW v_order_items AS
SELECT o.order_number, p.sku, p.name AS product_name, oi.quantity, oi.unit_price,
       oi.quantity * oi.unit_price AS line_total
FROM order_items oi
JOIN orders o   ON o.order_id = oi.order_id
JOIN products p ON p.product_id = oi.product_id;
