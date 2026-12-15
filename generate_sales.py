"""Step 7: Generate 12 months of realistic sales data into retail_store.db.

Patterns built in (so your analysis has real things to find):
  - Weekends busier than weekdays, month-start (salary week) bump
  - Festival rushes: Sankranti, Ugadi, Ganesh Chaturthi, Dasara, Diwali (dates approximate)
  - Summer boost for beverages
  - Popular staples (milk, onion, tomato...) vs slow-moving items
  - Peak hours: morning and evening
  - Regular customers (some visit far more than others) vs walk-ins
  - Fresh produce prices fluctuate day to day
  - Restocking with lead time, wastage on perishables, occasional stock-outs
"""
import math
import random
import sqlite3
from collections import defaultdict
from datetime import date, datetime, time, timedelta
from itertools import accumulate

DB_NAME = "retail_store.db"
random.seed(7)

START = date(2025, 12, 15)
END = date(2026, 12, 14)

# name: (date, strength of the rush)
FESTIVALS = {
    "Sankranti": (date(2026, 1, 14), 1.4),
    "Ugadi": (date(2026, 3, 19), 1.3),
    "Ganesh Chaturthi": (date(2026, 9, 14), 1.3),
    "Dasara": (date(2026, 10, 20), 1.5),
    "Diwali": (date(2026, 11, 8), 1.7),
}
FEST_CATEGORY_BOOST = {"Snacks": 1.4, "Dairy": 1.2, "Grocery": 1.2, "Household": 1.2}
STAPLES = ["Milk 500ml", "Onion 1kg", "Tomato 1kg", "Eggs (6 pack)", "Sugar 1kg",
           "Basmati Rice 1kg", "Potato 1kg", "Curd 400g", "Biscuits - Glucose", "Packaged Water 1L"]

BASE_BILLS_PER_DAY = 65
AVG_UNITS_PER_DAY = 430        # rough estimate, used to size stock and orders
HOURS = list(range(8, 22))
HOUR_WEIGHTS = [8, 10, 7, 4, 4, 5, 4, 3, 5, 9, 12, 11, 8, 4]


def festival_multiplier(d):
    """Return (traffic multiplier, is_in_festival_window)."""
    best = 1.0
    for fest_date, strength in FESTIVALS.values():
        delta = (fest_date - d).days
        if 0 <= delta <= 4:
            best = max(best, 1 + (strength - 1) * (1 - delta / 6))
    return best, best > 1.0


def day_multiplier(d):
    m = 1.0
    if d.weekday() == 5:
        m *= 1.25
    elif d.weekday() == 6:
        m *= 1.35
    if 1 <= d.day <= 5:
        m *= 1.15
    fest_mult, in_fest = festival_multiplier(d)
    return m * fest_mult, in_fest


def category_factor(cat, d, in_fest):
    f = 1.0
    if cat == "Beverages":
        if d.month in (4, 5):
            f *= 1.9
        elif d.month in (3, 6):
            f *= 1.4
        elif d.month in (11, 12, 1):
            f *= 0.8
    if cat in ("Snacks", "Beverages") and d.weekday() >= 5:
        f *= 1.15
    if in_fest:
        f *= FEST_CATEGORY_BOOST.get(cat, 1.0)
    return f


def fresh_price(base_price, d, pid):
    """Fresh produce prices drift and wobble daily."""
    drift = 0.12 * math.sin(d.toordinal() / 30 + pid)
    noise = random.gauss(0, 0.03)
    factor = min(1.25, max(0.93, 1 + drift + noise))
    return round(base_price * factor)


def main():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()

    if cur.execute("SELECT COUNT(*) FROM sales").fetchone()[0] > 0:
        print("Sales already exist. Delete retail_store.db and rerun steps 1 and 5 to start fresh.")
        return

    # ---- load products ----
    products = cur.execute(
        "SELECT product_id, name, category, cost_price, selling_price FROM products").fetchall()
    if not products:
        print("No products found. Run load_products.py first.")
        return
    pids = [p[0] for p in products]
    info = {p[0]: {"name": p[1], "cat": p[2], "cost": p[3], "price": p[4]} for p in products}

    # ---- popularity weights ----
    base_w = {}
    for pid in pids:
        w = random.lognormvariate(0, 0.7) * (100 / info[pid]["price"]) ** 0.3
        if info[pid]["name"] in STAPLES:
            w *= 2.5
        base_w[pid] = w
    total_w = sum(base_w.values())
    expected_daily = {pid: AVG_UNITS_PER_DAY * base_w[pid] / total_w for pid in pids}

    # ---- calibrate reorder level and opening stock to demand ----
    stock, reorder_level = {}, {}
    for pid in pids:
        reorder_level[pid] = max(10, math.ceil(expected_daily[pid] * 3))
        stock[pid] = max(60, math.ceil(expected_daily[pid] * 12))

    # ---- regular customer weights (some customers visit much more) ----
    regular_ids = [r[0] for r in cur.execute(
        "SELECT customer_id FROM customers WHERE customer_type = 'regular'")]
    walkin_id = cur.execute(
        "SELECT customer_id FROM customers WHERE customer_type = 'walk-in' LIMIT 1").fetchone()[0]
    reg_cum = list(accumulate(random.lognormvariate(0, 0.9) for _ in regular_ids))

    sales_rows, item_rows, log_rows = [], [], []
    for pid in pids:  # opening stock counts as a purchase on day one
        log_rows.append((pid, START.isoformat(), stock[pid], "purchase"))

    pending = defaultdict(list)       # delivery date -> [(pid, qty)]
    on_order = set()
    sale_id = 0
    sale_item_id = 0
    stockout_days = 0

    d = START
    while d <= END:
        # 1. deliveries arriving today
        for pid, qty in pending.pop(d, []):
            stock[pid] += qty
            on_order.discard(pid)
            log_rows.append((pid, d.isoformat(), qty, "purchase"))

        # 2. today's demand
        mult, in_fest = day_multiplier(d)
        n_bills = max(10, int(random.gauss(BASE_BILLS_PER_DAY * mult, BASE_BILLS_PER_DAY * mult * 0.1)))
        day_w = [base_w[pid] * category_factor(info[pid]["cat"], d, in_fest) for pid in pids]
        day_cum = list(accumulate(day_w))

        times = sorted(
            time(random.choices(HOURS, HOUR_WEIGHTS)[0], random.randint(0, 59), random.randint(0, 59))
            for _ in range(n_bills))

        sold_today = defaultdict(int)

        for t in times:
            # customer and payment
            if random.random() < 0.45:
                cust = random.choices(regular_ids, cum_weights=reg_cum)[0]
                pay = random.choices(["upi", "cash", "card"], [65, 25, 10])[0]
            else:
                cust = walkin_id
                pay = random.choices(["cash", "upi", "card"], [45, 48, 7])[0]

            # basket
            n_items = random.choices(range(1, 9), [18, 22, 20, 15, 10, 7, 5, 3])[0]
            chosen = list(dict.fromkeys(random.choices(pids, cum_weights=day_cum, k=n_items)))

            lines, subtotal = [], 0.0
            for pid in chosen:
                if stock[pid] <= 0:
                    continue  # stock-out: customer can't buy it
                qty = random.choices([1, 2, 3, 4], [60, 25, 10, 5])[0]
                qty = min(qty, stock[pid])
                price = info[pid]["price"]
                if info[pid]["cat"] == "Fresh Produce":
                    price = fresh_price(price, d, pid)
                lines.append((pid, qty, price))
                subtotal += qty * price
                stock[pid] -= qty
                sold_today[pid] += qty

            if not lines:
                continue

            discount = 0.0
            if cust != walkin_id and subtotal >= 500 and random.random() < 0.6:
                discount = round(subtotal * 0.05)

            sale_id += 1
            sales_rows.append((sale_id, datetime.combine(d, t).strftime("%Y-%m-%d %H:%M:%S"),
                               cust, pay, subtotal - discount, discount))
            for pid, qty, price in lines:
                sale_item_id += 1
                item_rows.append((sale_item_id, sale_id, pid, qty, price))

        # 3. wastage on perishables
        for pid in pids:
            if info[pid]["cat"] in ("Dairy", "Fresh Produce") and stock[pid] > 0 and random.random() < 0.15:
                lost = min(stock[pid], random.randint(1, 3))
                stock[pid] -= lost
                log_rows.append((pid, d.isoformat(), -lost, "wastage"))

        # 4. daily sales log (aggregated per product)
        for pid, qty in sold_today.items():
            log_rows.append((pid, d.isoformat(), -qty, "sale"))

        # 5. end of day: place restock orders
        for pid in pids:
            if stock[pid] == 0:
                stockout_days += 1
            if stock[pid] <= reorder_level[pid] and pid not in on_order:
                lead = random.choices([1, 2, 3], [45, 50, 5])[0]  # occasional supplier delay
                qty = max(60, math.ceil(expected_daily[pid] * 10))
                pending[d + timedelta(days=lead)].append((pid, qty))
                on_order.add(pid)

        d += timedelta(days=1)

    # ---- write everything to the database ----
    cur.executemany("INSERT INTO sales VALUES (?, ?, ?, ?, ?, ?)", sales_rows)
    cur.executemany("INSERT INTO sale_items VALUES (?, ?, ?, ?, ?)", item_rows)
    cur.executemany(
        "INSERT INTO inventory_log (product_id, date, change_qty, reason) VALUES (?, ?, ?, ?)", log_rows)
    for pid in pids:
        cur.execute("UPDATE products SET stock_qty = ?, reorder_level = ? WHERE product_id = ?",
                    (stock[pid], reorder_level[pid], pid))
    conn.commit()

    # ---- summary ----
    print(f"Generated {len(sales_rows):,} bills and {len(item_rows):,} line items "
          f"from {START} to {END}.\n")

    revenue, discounts = cur.execute("SELECT SUM(total_amount), SUM(discount) FROM sales").fetchone()
    profit = cur.execute(
        "SELECT SUM(si.quantity * (si.unit_price - p.cost_price)) "
        "FROM sale_items si JOIN products p USING (product_id)").fetchone()[0] - discounts
    print(f"Revenue:       Rs {revenue:,.0f}")
    print(f"Gross profit:  Rs {profit:,.0f}  ({profit / revenue:.1%} margin)")
    print(f"Stock-out product-days: {stockout_days}\n")

    print("Revenue by month:")
    for month, rev in cur.execute(
            "SELECT substr(date_time, 1, 7), SUM(total_amount) FROM sales GROUP BY 1 ORDER BY 1"):
        print(f"  {month}  Rs {rev:>10,.0f}")

    print("\nTop 5 products by revenue:")
    for name, rev in cur.execute(
            "SELECT p.name, SUM(si.quantity * si.unit_price) AS r FROM sale_items si "
            "JOIN products p USING (product_id) GROUP BY p.product_id ORDER BY r DESC LIMIT 5"):
        print(f"  {name:<25} Rs {rev:>10,.0f}")

    # sanity check: inventory log must reconcile with final stock
    bad = cur.execute(
        "SELECT COUNT(*) FROM products p WHERE p.stock_qty != "
        "(SELECT COALESCE(SUM(change_qty), 0) FROM inventory_log l WHERE l.product_id = p.product_id)"
    ).fetchone()[0]
    print(f"\nInventory reconciliation check: {'PASSED' if bad == 0 else f'{bad} mismatches'}")
    conn.close()


if __name__ == "__main__":
    main()