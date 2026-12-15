"""Step 9: SQL analysis. Each query answers one business question.

Run:  python sql_analysis.py
Tip:  copy any query into the SQLite Viewer / a SQL file and tweak it to learn.
"""
import sqlite3

import pandas as pd

DB_NAME = "retail_store.db"
pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 20)

QUERIES = [
    ("1. Overall KPIs", """
        SELECT COUNT(*)                           AS bills,
               ROUND(SUM(total_amount))           AS revenue,
               ROUND(AVG(total_amount), 1)        AS avg_bill_value,
               ROUND(SUM(discount))               AS discounts_given
        FROM sales
    """),

    ("2. Top 10 products by revenue (with profit)", """
        SELECT p.name, p.category,
               SUM(si.quantity)                                          AS units_sold,
               ROUND(SUM(si.quantity * si.unit_price))                   AS revenue,
               ROUND(SUM(si.quantity * (si.unit_price - p.cost_price)))  AS profit
        FROM sale_items si
        JOIN products p ON p.product_id = si.product_id
        GROUP BY p.product_id
        ORDER BY revenue DESC
        LIMIT 10
    """),

    ("3. Profit and margin by category", """
        SELECT p.category,
               ROUND(SUM(si.quantity * si.unit_price))                   AS revenue,
               ROUND(SUM(si.quantity * (si.unit_price - p.cost_price)))  AS profit,
               ROUND(100.0 * SUM(si.quantity * (si.unit_price - p.cost_price))
                     / SUM(si.quantity * si.unit_price), 1)              AS margin_pct
        FROM sale_items si
        JOIN products p ON p.product_id = si.product_id
        GROUP BY p.category
        ORDER BY profit DESC
    """),

    ("4. Weekday vs weekend: average daily revenue", """
        WITH daily AS (
            SELECT date(date_time) AS d, SUM(total_amount) AS rev
            FROM sales GROUP BY d
        )
        SELECT CASE strftime('%w', d)
                   WHEN '0' THEN '7 Sunday'    WHEN '1' THEN '1 Monday'
                   WHEN '2' THEN '2 Tuesday'   WHEN '3' THEN '3 Wednesday'
                   WHEN '4' THEN '4 Thursday'  WHEN '5' THEN '5 Friday'
                   ELSE '6 Saturday' END      AS weekday,
               COUNT(*)                       AS days,
               ROUND(AVG(rev))                AS avg_daily_revenue
        FROM daily
        GROUP BY weekday
        ORDER BY weekday
    """),

    ("5. Festival impact: 5 days before each festival vs normal days", """
        WITH daily AS (
            SELECT date(date_time) AS d, SUM(total_amount) AS rev
            FROM sales GROUP BY d
        ),
        flagged AS (
            SELECT d, rev,
                   CASE
                     WHEN d BETWEEN '2026-01-10' AND '2026-01-14' THEN 'Sankranti rush'
                     WHEN d BETWEEN '2026-03-15' AND '2026-03-19' THEN 'Ugadi rush'
                     WHEN d BETWEEN '2026-09-10' AND '2026-09-14' THEN 'Ganesh Chaturthi rush'
                     WHEN d BETWEEN '2026-10-16' AND '2026-10-20' THEN 'Dasara rush'
                     WHEN d BETWEEN '2026-11-04' AND '2026-11-08' THEN 'Diwali rush'
                     ELSE 'Normal days'
                   END AS period
            FROM daily
        )
        SELECT period, COUNT(*) AS days, ROUND(AVG(rev)) AS avg_daily_revenue
        FROM flagged
        GROUP BY period
        ORDER BY avg_daily_revenue DESC
    """),

    ("6. Beverage revenue by month (summer effect)", """
        SELECT substr(s.date_time, 1, 7)                      AS month,
               ROUND(SUM(si.quantity * si.unit_price))        AS beverage_revenue
        FROM sale_items si
        JOIN sales s    ON s.sale_id = si.sale_id
        JOIN products p ON p.product_id = si.product_id
        WHERE p.category = 'Beverages'
        GROUP BY month
        ORDER BY month
    """),

    ("7. Bills by hour of day", """
        SELECT CAST(substr(date_time, 12, 2) AS INTEGER)  AS hour,
               COUNT(*)                                   AS bills,
               ROUND(SUM(total_amount))                   AS revenue
        FROM sales
        GROUP BY hour
        ORDER BY hour
    """),

    ("8. Payment method share", """
        SELECT payment_method,
               COUNT(*)                                          AS bills,
               ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM sales), 1) AS pct_of_bills
        FROM sales
        GROUP BY payment_method
        ORDER BY bills DESC
    """),

    ("9. Top 10 customers by spend", """
        SELECT c.name, c.city,
               COUNT(*)                   AS visits,
               ROUND(SUM(s.total_amount)) AS total_spent,
               ROUND(AVG(s.total_amount)) AS avg_bill
        FROM sales s
        JOIN customers c ON c.customer_id = s.customer_id
        WHERE c.customer_type = 'regular'
        GROUP BY c.customer_id
        ORDER BY total_spent DESC
        LIMIT 10
    """),

    ("10. Regular vs walk-in customers", """
        SELECT c.customer_type,
               COUNT(*)                   AS bills,
               ROUND(SUM(s.total_amount)) AS revenue,
               ROUND(AVG(s.total_amount)) AS avg_bill
        FROM sales s
        JOIN customers c ON c.customer_id = s.customer_id
        GROUP BY c.customer_type
    """),

    ("11. Slowest 10 products (candidates to stop stocking)", """
        SELECT p.name, p.category,
               COALESCE(SUM(si.quantity), 0)  AS units_sold,
               p.stock_qty                    AS stock_now
        FROM products p
        LEFT JOIN sale_items si ON si.product_id = p.product_id
        GROUP BY p.product_id
        ORDER BY units_sold ASC
        LIMIT 10
    """),

    ("12. Products at or below reorder level right now", """
        SELECT name, category, stock_qty, reorder_level
        FROM products
        WHERE stock_qty <= reorder_level
        ORDER BY stock_qty - reorder_level
    """),

    ("13. Products most often bought together (top 10 pairs)", """
        SELECT p1.name AS product_a, p2.name AS product_b, COUNT(*) AS times_together
        FROM sale_items a
        JOIN sale_items b  ON a.sale_id = b.sale_id AND a.product_id < b.product_id
        JOIN products p1   ON p1.product_id = a.product_id
        JOIN products p2   ON p2.product_id = b.product_id
        GROUP BY a.product_id, b.product_id
        ORDER BY times_together DESC
        LIMIT 10
    """),
]


def main():
    conn = sqlite3.connect(DB_NAME)
    for title, sql in QUERIES:
        print("=" * 70)
        print(title)
        print("=" * 70)
        df = pd.read_sql_query(sql, conn)
        print(df.to_string(index=False))
        print()
    conn.close()


if __name__ == "__main__":
    main()