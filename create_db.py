"""Step 1: Create the SQLite database and tables for the retail store project."""
import sqlite3

DB_NAME = "retail_store.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
    product_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL,
    category      TEXT NOT NULL,
    cost_price    REAL NOT NULL,
    selling_price REAL NOT NULL,
    stock_qty     INTEGER NOT NULL DEFAULT 0,
    reorder_level INTEGER NOT NULL DEFAULT 10
);

CREATE TABLE IF NOT EXISTS customers (
    customer_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL,
    phone         TEXT,
    city          TEXT,
    customer_type TEXT NOT NULL DEFAULT 'walk-in'   -- walk-in / regular
);

CREATE TABLE IF NOT EXISTS sales (
    sale_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    date_time      TEXT NOT NULL,
    customer_id    INTEGER,
    payment_method TEXT NOT NULL,                   -- cash / upi / card
    total_amount   REAL NOT NULL,
    discount       REAL NOT NULL DEFAULT 0,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

CREATE TABLE IF NOT EXISTS sale_items (
    sale_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
    sale_id      INTEGER NOT NULL,
    product_id   INTEGER NOT NULL,
    quantity     INTEGER NOT NULL,
    unit_price   REAL NOT NULL,
    FOREIGN KEY (sale_id) REFERENCES sales(sale_id),
    FOREIGN KEY (product_id) REFERENCES products(product_id)
);

CREATE TABLE IF NOT EXISTS inventory_log (
    log_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL,
    date       TEXT NOT NULL,
    change_qty INTEGER NOT NULL,
    reason     TEXT NOT NULL,                       -- purchase / sale / wastage
    FOREIGN KEY (product_id) REFERENCES products(product_id)
);
"""


def main():
    conn = sqlite3.connect(DB_NAME)
    conn.executescript(SCHEMA)
    conn.commit()

    tables = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
    ).fetchall()
    print("Database created:", DB_NAME)
    print("Tables:", [t[0] for t in tables])
    conn.close()


if __name__ == "__main__":
    main()
