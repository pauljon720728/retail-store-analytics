Retail Store Analytics

An end-to-end data project for a small Indian retail (kirana) store: design a database, simulate a year of realistic sales, analyze it with SQL and pandas, forecast demand, and explore everything in an interactive dashboard.

Note on the data: all data is simulated by generate_sales.py (fixed random seed, so results are reproducible). Realistic patterns such as weekend peaks, festival rushes and summer demand are built in on purpose, so the analysis has real findings to uncover.

What this project demonstrates
Database design: a normalized SQLite schema with five related tables
SQL: joins, aggregations, CTEs, window-style analysis and self-joins (basket analysis)
Python and pandas: data loading, cleaning, feature creation and aggregation
Visualization: matplotlib charts and a Streamlit dashboard
Forecasting: a seasonal baseline model with a proper backtest
Inventory logic: reorder levels, lead times, wastage and stock-outs
Project structure
retail-store-analytics/
├── create_db.py        # Step 1: creates the SQLite database and tables
├── load_products.py    # Step 2: loads 65 products and 101 customers
├── generate_sales.py   # Step 3: simulates 12 months of sales and inventory
├── sql_analysis.py     # Step 4: 13 business questions answered in SQL
├── charts.py           # Step 5: charts and 30-day forecast (saved to charts/)
├── dashboard.py        # Step 6: interactive Streamlit dashboard
├── requirements.txt
└── charts/             # generated PNG charts
Data model
places
contains
sold_as
tracked_in
customers
int
customer_id
PK
text
name
text
city
text
customer_type
sales
int
sale_id
PK
text
date_time
int
customer_id
FK
text
payment_method
real
total_amount
real
discount
sale_items
int
sale_item_id
PK
int
sale_id
FK
int
product_id
FK
int
quantity
real
unit_price
products
int
product_id
PK
text
name
text
category
real
cost_price
real
selling_price
int
stock_qty
int
reorder_level
inventory_log
int
log_id
PK
int
product_id
FK
text
date
int
change_qty
text
reason

Splitting sales (one row per bill) from sale_items (one row per product on a bill) is what makes basket analysis possible.

How to run
bash
# 1. Clone and enter the project
git clone https://github.com/<your-username>/retail-store-analytics.git
cd retail-store-analytics

# 2. Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Mac / Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Build the database and generate the data
python create_db.py
python load_products.py
python generate_sales.py

# 5. Explore
python sql_analysis.py          # prints 13 SQL analyses
python charts.py                # saves charts to charts/
streamlit run dashboard.py      # opens the dashboard in your browser

To start over, delete retail_store.db and repeat step 4.

Dataset at a glance
Item	Value
Period	15 Dec 2025 to 14 Dec 2026
Bills	26,753
Line items	82,848
Products	65 across 7 categories
Customers	100 regulars plus walk-ins
Revenue	about Rs 71.8 lakh
Gross profit	about Rs 11.2 lakh (15.6% margin)
Key findings
Weekends drive sales. Sunday averages about Rs 23,800 a day versus about Rs 17,700 on Monday, roughly 35% higher.
Festivals matter. The 5 days before Diwali average about Rs 30,500 a day, around 59% above a normal day (about Rs 19,200).
Revenue is not profit. Paneer is the second-largest product by revenue (Rs 3.3 lakh) but earns only about Rs 23,000 in profit. Dairy has the lowest category margin (8.7%), while Fresh Produce has the highest (23.8%).
Summer lifts beverages. Beverage revenue peaks in May at roughly double its November level.
Evening is rush hour. The busiest slots are 8-10 am and 5-8 pm.
A few regulars matter a lot. The top regular customer made nearly 1,000 visits.
Stock-outs cluster around festival rushes, when demand outpaces the reorder levels.
Charts

Daily revenue Revenue vs margin by category Hour and weekday heatmap

Dashboard

Dashboard

Filters for date range, category, payment method and customer type; KPI cards with period-over-period change; tabs for sales trends, products, customers and inventory health (days of cover and reorder alerts).

Forecasting

The 30-day forecast predicts each day as the average of the same weekday over the last 8 weeks. Backtested on the final 28 days:

Method	Error (MAPE)
Always predict the recent average	22.8%
Same-weekday average	18.0%

Limitations: the model ignores festivals, and daily revenue is inherently noisy. Weekly forecasts would be more accurate.

Possible next steps
Forecast per category, and add festival and month features (for example with gradient boosting or Prophet)
Basket analysis with support, confidence and lift (association rules) to find genuinely related products rather than just popular ones
Customer segmentation (RFM analysis) and churn detection for regulars
Smarter reorder quantities based on forecast demand
Replace the simulated data with a real shop's sales
Tools

Python, SQLite, pandas, matplotlib, Streamlit

Author

Paul Jonathan | (https://www.linkedin.com/in/sambathini-paul-jonathan-9a3542361/) | (https://github.com/pauljon720728)