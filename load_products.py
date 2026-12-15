"""Step 5: Load products and customers into retail_store.db."""
import random
import sqlite3

DB_NAME = "retail_store.db"
random.seed(42)  # same data every run

# (name, category, selling_price in INR)
PRODUCTS = [
    # Grocery
    ("Basmati Rice 1kg", "Grocery", 95), ("Sona Masoori Rice 5kg", "Grocery", 320),
    ("Toor Dal 1kg", "Grocery", 160), ("Moong Dal 1kg", "Grocery", 140),
    ("Wheat Flour 5kg", "Grocery", 240), ("Sugar 1kg", "Grocery", 48),
    ("Salt 1kg", "Grocery", 22), ("Sunflower Oil 1L", "Grocery", 135),
    ("Groundnut Oil 1L", "Grocery", 190), ("Turmeric Powder 100g", "Grocery", 40),
    ("Red Chilli Powder 100g", "Grocery", 55), ("Tea Powder 250g", "Grocery", 130),
    ("Coffee Powder 200g", "Grocery", 210), ("Poha 500g", "Grocery", 45),
    ("Besan 500g", "Grocery", 70),
    # Dairy
    ("Milk 500ml", "Dairy", 30), ("Curd 400g", "Dairy", 35), ("Butter 100g", "Dairy", 56),
    ("Paneer 200g", "Dairy", 90), ("Cheese Slices", "Dairy", 130),
    ("Ghee 500ml", "Dairy", 340), ("Eggs (6 pack)", "Dairy", 48),
    # Snacks
    ("Potato Chips 50g", "Snacks", 20), ("Namkeen Mixture 200g", "Snacks", 60),
    ("Biscuits - Glucose", "Snacks", 10), ("Biscuits - Cream", "Snacks", 30),
    ("Chocolate Bar", "Snacks", 40), ("Instant Noodles", "Snacks", 14),
    ("Popcorn 100g", "Snacks", 35), ("Peanut Chikki", "Snacks", 25),
    ("Rusk 200g", "Snacks", 38),
    # Beverages
    ("Cola 750ml", "Beverages", 40), ("Orange Drink 750ml", "Beverages", 40),
    ("Packaged Water 1L", "Beverages", 20), ("Fruit Juice 1L", "Beverages", 110),
    ("Energy Drink 250ml", "Beverages", 125), ("Buttermilk Pack", "Beverages", 15),
    ("Green Tea Box", "Beverages", 180), ("Soda 600ml", "Beverages", 20),
    # Household
    ("Detergent Powder 1kg", "Household", 120), ("Dishwash Liquid 500ml", "Household", 99),
    ("Floor Cleaner 1L", "Household", 175), ("Toilet Cleaner 500ml", "Household", 95),
    ("Bath Soap", "Household", 38), ("Matchbox (10 pack)", "Household", 20),
    ("Garbage Bags", "Household", 85), ("Tissue Roll", "Household", 45),
    ("Agarbatti Pack", "Household", 30),
    # Personal Care
    ("Shampoo Sachet (10)", "Personal Care", 20), ("Shampoo 340ml", "Personal Care", 260),
    ("Toothpaste 150g", "Personal Care", 95), ("Toothbrush", "Personal Care", 35),
    ("Face Wash", "Personal Care", 150), ("Hair Oil 200ml", "Personal Care", 110),
    ("Body Lotion 200ml", "Personal Care", 190), ("Deodorant", "Personal Care", 210),
    ("Sanitary Pads", "Personal Care", 85),
    # Fresh Produce
    ("Onion 1kg", "Fresh Produce", 35), ("Tomato 1kg", "Fresh Produce", 30),
    ("Potato 1kg", "Fresh Produce", 32), ("Banana (dozen)", "Fresh Produce", 60),
    ("Apple 1kg", "Fresh Produce", 160), ("Lemon (4 pcs)", "Fresh Produce", 20),
    ("Coriander Bunch", "Fresh Produce", 10), ("Green Chilli 100g", "Fresh Produce", 12),
]

# Margin range per category (cost = selling price * (1 - margin))
MARGINS = {
    "Grocery": (0.08, 0.15), "Dairy": (0.05, 0.12), "Snacks": (0.12, 0.22),
    "Beverages": (0.10, 0.20), "Household": (0.12, 0.25),
    "Personal Care": (0.15, 0.28), "Fresh Produce": (0.15, 0.30),
}

FIRST_NAMES = ["Ravi", "Sita", "Anil", "Lakshmi", "Suresh", "Priya", "Kiran", "Anjali",
               "Venkat", "Divya", "Rahul", "Meena", "Srinivas", "Pooja", "Arjun", "Swathi",
               "Mahesh", "Kavya", "Naveen", "Harika", "Ramesh", "Sandhya", "Vijay", "Neha"]
LAST_NAMES = ["Reddy", "Sharma", "Rao", "Kumar", "Naidu", "Patel", "Goud", "Singh",
              "Varma", "Yadav", "Chowdary", "Gupta", "Khan", "Das", "Nair"]
CITIES = ["Hyderabad", "Secunderabad", "Kukatpally", "Gachibowli", "Madhapur", "Ameerpet"]


def load_products(conn):
    rows = []
    for name, category, price in PRODUCTS:
        low, high = MARGINS[category]
        cost = round(price * (1 - random.uniform(low, high)), 2)
        stock = random.randint(40, 200)
        reorder = random.choice([10, 15, 20, 25])
        rows.append((name, category, cost, price, stock, reorder))
    conn.executemany(
        "INSERT INTO products (name, category, cost_price, selling_price, stock_qty, reorder_level) "
        "VALUES (?, ?, ?, ?, ?, ?)", rows)
    return len(rows)


def load_customers(conn):
    # Customer 1 is a generic walk-in for anonymous bills
    rows = [("Walk-in Customer", None, None, "walk-in")]
    seen = set()
    while len(rows) < 101:
        name = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
        if name in seen:
            continue
        seen.add(name)
        phone = "9" + "".join(random.choice("0123456789") for _ in range(9))
        rows.append((name, phone, random.choice(CITIES), "regular"))
    conn.executemany(
        "INSERT INTO customers (name, phone, city, customer_type) VALUES (?, ?, ?, ?)", rows)
    return len(rows)


def main():
    conn = sqlite3.connect(DB_NAME)
    if conn.execute("SELECT COUNT(*) FROM products").fetchone()[0] > 0:
        print("Products already loaded. Delete retail_store.db and rerun create_db.py to start fresh.")
        conn.close()
        return

    n_products = load_products(conn)
    n_customers = load_customers(conn)
    conn.commit()

    print(f"Loaded {n_products} products and {n_customers} customers.\n")
    print("Products per category:")
    for cat, count in conn.execute(
            "SELECT category, COUNT(*) FROM products GROUP BY category ORDER BY COUNT(*) DESC"):
        print(f"  {cat:<15} {count}")
    conn.close()


if __name__ == "__main__":
    main()