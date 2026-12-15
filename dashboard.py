"""Step 11: Interactive Streamlit dashboard for the retail store.

Run:  streamlit run dashboard.py
"""
import sqlite3

import pandas as pd
import streamlit as st

DB_NAME = "retail_store.db"
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

st.set_page_config(page_title="Retail Store Dashboard", page_icon="🛒", layout="wide")


# ------------------------------------------------------------------ data
@st.cache_data
def load_lines():
    """One row per bill line, with product, customer and bill details attached."""
    conn = sqlite3.connect(DB_NAME)
    df = pd.read_sql_query(
        """
        SELECT s.sale_id, s.date_time, s.payment_method, s.total_amount, s.discount,
               c.name AS customer, c.customer_type,
               p.product_id, p.name AS product, p.category, p.cost_price,
               si.quantity, si.unit_price
        FROM sale_items si
        JOIN sales s       ON s.sale_id = si.sale_id
        JOIN products p    ON p.product_id = si.product_id
        LEFT JOIN customers c ON c.customer_id = s.customer_id
        """,
        conn, parse_dates=["date_time"])
    conn.close()

    # Spread each bill's discount across its lines so revenue matches sales.total_amount
    gross = df.quantity * df.unit_price
    df["revenue"] = gross * df.total_amount / (df.total_amount + df.discount)
    df["profit"] = df.revenue - df.quantity * df.cost_price
    df["date"] = df.date_time.dt.normalize()
    df["hour"] = df.date_time.dt.hour
    df["weekday"] = df.date_time.dt.day_name()
    df["month"] = df.date_time.dt.to_period("M").astype(str)
    return df


@st.cache_data
def load_products():
    conn = sqlite3.connect(DB_NAME)
    df = pd.read_sql_query(
        "SELECT product_id, name, category, stock_qty, reorder_level FROM products", conn)
    conn.close()
    return df


try:
    data = load_lines()
    products = load_products()
except Exception as exc:  # database missing or empty
    st.error(f"Could not load retail_store.db: {exc}")
    st.info("Run create_db.py, load_products.py and generate_sales.py first.")
    st.stop()

# ------------------------------------------------------------------ sidebar filters
st.sidebar.header("Filters")
min_d, max_d = data.date.min().date(), data.date.max().date()
picked = st.sidebar.date_input("Date range", (min_d, max_d), min_value=min_d, max_value=max_d)
if len(picked) != 2:
    st.info("Pick an end date to apply the date range.")
    st.stop()
start, end = picked

cats = st.sidebar.multiselect("Category", sorted(data.category.unique()),
                              default=sorted(data.category.unique()))
pays = st.sidebar.multiselect("Payment method", sorted(data.payment_method.unique()),
                              default=sorted(data.payment_method.unique()))
ctypes = st.sidebar.multiselect("Customer type", sorted(data.customer_type.unique()),
                                default=sorted(data.customer_type.unique()))


def apply_filters(df, d_from, d_to):
    mask = (
        (df.date >= pd.Timestamp(d_from)) & (df.date <= pd.Timestamp(d_to))
        & df.category.isin(cats) & df.payment_method.isin(pays) & df.customer_type.isin(ctypes)
    )
    return df[mask]


f = apply_filters(data, start, end)
if f.empty:
    st.warning("No sales match these filters. Try widening them.")
    st.stop()

# previous period of the same length, for the KPI comparison arrows
span = (end - start).days + 1
prev = apply_filters(data, start - pd.Timedelta(days=span), start - pd.Timedelta(days=1))


def kpis(df):
    bills = df.sale_id.nunique()
    revenue = df.revenue.sum()
    profit = df.profit.sum()
    return {"revenue": revenue, "profit": profit, "bills": bills,
            "avg_bill": revenue / bills if bills else 0, "units": df.quantity.sum()}


def delta(key):
    if prev.empty:
        return None
    old = kpis(prev)[key]
    return f"{(now[key] - old) / old:+.1%} vs previous period" if old else None


now = kpis(f)

# ------------------------------------------------------------------ header + KPI cards
st.title("🛒 Retail Store Dashboard")
st.caption(f"{start:%d %b %Y} to {end:%d %b %Y}  |  {f.sale_id.nunique():,} bills")

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Revenue", f"Rs {now['revenue']:,.0f}", delta("revenue"))
c2.metric("Gross profit", f"Rs {now['profit']:,.0f}", delta("profit"))
c3.metric("Margin", f"{now['profit'] / now['revenue']:.1%}")
c4.metric("Bills", f"{now['bills']:,}", delta("bills"))
c5.metric("Avg bill", f"Rs {now['avg_bill']:,.0f}", delta("avg_bill"))
st.caption("With a category filter on, 'Bills' counts bills containing that category "
           "and 'Avg bill' is the spend on that category per bill.")

tab_sales, tab_products, tab_customers, tab_stock = st.tabs(
    ["📈 Sales trends", "📦 Products", "👥 Customers", "🏬 Inventory"])

# ------------------------------------------------------------------ tab 1: sales trends
with tab_sales:
    daily = f.groupby("date").revenue.sum().to_frame("Daily revenue")
    daily["7-day average"] = daily["Daily revenue"].rolling(7).mean()
    st.subheader("Daily revenue")
    st.line_chart(daily)

    left, right = st.columns(2)
    with left:
        st.subheader("Revenue by month")
        st.bar_chart(f.groupby("month").revenue.sum())
    with right:
        st.subheader("Average daily revenue by weekday")
        per_day = f.groupby(["date", "weekday"]).revenue.sum().reset_index()
        st.bar_chart(per_day.groupby("weekday").revenue.mean().reindex(WEEKDAYS))

    st.subheader("Bills by hour of day")
    st.bar_chart(f.drop_duplicates("sale_id").groupby("hour").size())

    st.download_button("Download daily summary (CSV)",
                       daily.round(0).to_csv().encode(), "daily_summary.csv", "text/csv")

# ------------------------------------------------------------------ tab 2: products
with tab_products:
    st.subheader("Top products")
    top_n = st.slider("How many products", 5, 20, 10)
    top = (f.groupby(["product", "category"])
             .agg(units=("quantity", "sum"), revenue=("revenue", "sum"), profit=("profit", "sum"))
             .sort_values("revenue", ascending=False).head(top_n).reset_index())
    top["margin %"] = (100 * top.profit / top.revenue).round(1)
    left, right = st.columns([3, 2])
    left.bar_chart(top.set_index("product")[["revenue", "profit"]])
    right.dataframe(top.round(0), hide_index=True, width="stretch")

    st.subheader("Category performance")
    cat = (f.groupby("category").agg(revenue=("revenue", "sum"), profit=("profit", "sum"))
             .sort_values("revenue", ascending=False))
    cat["margin %"] = (100 * cat.profit / cat.revenue).round(1)
    left, right = st.columns(2)
    left.bar_chart(cat["revenue"])
    right.bar_chart(cat["margin %"])

# ------------------------------------------------------------------ tab 3: customers
with tab_customers:
    left, right = st.columns(2)
    with left:
        st.subheader("Regular vs walk-in")
        ct = (f.groupby("customer_type")
                .agg(bills=("sale_id", "nunique"), revenue=("revenue", "sum")).round(0))
        st.dataframe(ct, width="stretch")
    with right:
        st.subheader("Payment method (share of bills)")
        st.bar_chart(f.drop_duplicates("sale_id").payment_method.value_counts(normalize=True) * 100)

    st.subheader("Top 10 regular customers by spend")
    reg = (f[f.customer_type == "regular"].groupby("customer")
             .agg(visits=("sale_id", "nunique"), total_spent=("revenue", "sum")))
    reg["avg_bill"] = reg.total_spent / reg.visits
    st.dataframe(reg.sort_values("total_spent", ascending=False).head(10).round(0),
                 width="stretch")

# ------------------------------------------------------------------ tab 4: inventory
with tab_stock:
    st.subheader("Stock health (as of the last day in the data)")
    last30 = data[data.date > data.date.max() - pd.Timedelta(days=30)]
    avg_daily = last30.groupby("product_id").quantity.sum() / 30

    inv = products.copy()
    inv["avg_daily_units"] = inv.product_id.map(avg_daily).fillna(0).round(1)
    inv["days_of_cover"] = (inv.stock_qty / inv.avg_daily_units.where(inv.avg_daily_units > 0)).round(1)
    inv["status"] = "OK"
    inv.loc[inv.days_of_cover < 3, "status"] = "LOW (under 3 days)"
    inv.loc[inv.stock_qty <= inv.reorder_level, "status"] = "REORDER NOW"
    if inv.status.eq("REORDER NOW").any():
        st.error(f"{inv.status.eq('REORDER NOW').sum()} product(s) at or below reorder level.")
    else:
        st.success("No products are below their reorder level.")

    order = {"REORDER NOW": 0, "LOW (under 3 days)": 1, "OK": 2}
    inv = inv.sort_values(["status", "days_of_cover"], key=lambda s: s.map(order) if s.name == "status" else s)
    st.dataframe(inv.drop(columns="product_id"), hide_index=True, width="stretch")