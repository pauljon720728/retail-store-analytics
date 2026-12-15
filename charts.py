"""Step 10: pandas analysis, charts and a simple sales forecast.

Run:  python charts.py
Output: PNG images saved in a 'charts' folder (open them in VS Code).
"""
import sqlite3
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

DB_NAME = "retail_store.db"
OUT = Path("charts")
OUT.mkdir(exist_ok=True)

DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
FESTIVAL_WINDOWS = {
    "Sankranti": ("2026-01-10", "2026-01-14"),
    "Ugadi": ("2026-03-15", "2026-03-19"),
    "Ganesh Ch.": ("2026-09-10", "2026-09-14"),
    "Dasara": ("2026-10-16", "2026-10-20"),
    "Diwali": ("2026-11-04", "2026-11-08"),
}

plt.rcParams.update({"figure.dpi": 110, "axes.spines.top": False, "axes.spines.right": False})


def load_data():
    conn = sqlite3.connect(DB_NAME)
    sales = pd.read_sql_query(
        "SELECT sale_id, date_time, total_amount FROM sales", conn, parse_dates=["date_time"])
    items = pd.read_sql_query(
        "SELECT p.category, si.quantity, si.unit_price, p.cost_price "
        "FROM sale_items si JOIN products p ON p.product_id = si.product_id", conn)
    conn.close()

    daily = sales.groupby(sales["date_time"].dt.normalize())["total_amount"].sum()
    daily.index.name = "date"
    return sales, items, daily


# ---------------------------------------------------------------- chart 1
def chart_daily_trend(daily):
    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(daily.index, daily.values, color="#B8C4D6", linewidth=0.8, label="Daily revenue")
    ax.plot(daily.index, daily.rolling(7).mean(), color="#1F4E8C", linewidth=2, label="7-day average")
    for name, (start, end) in FESTIVAL_WINDOWS.items():
        ax.axvspan(pd.Timestamp(start), pd.Timestamp(end), color="#F4A261", alpha=0.35)
        ax.text(pd.Timestamp(end), daily.max() * 1.02, name, ha="right", fontsize=8, color="#B35C00")
    ax.set_title("Daily revenue with festival rush windows (shaded)")
    ax.set_ylabel("Revenue (Rs)")
    ax.legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(OUT / "1_daily_trend.png")
    plt.close(fig)


# ---------------------------------------------------------------- chart 2
def chart_weekday(daily):
    avg = daily.groupby(daily.index.day_of_week).mean()
    fig, ax = plt.subplots(figsize=(7, 4.5))
    colors = ["#1F4E8C"] * 5 + ["#E76F51"] * 2
    bars = ax.bar(DAY_NAMES, avg.values, color=colors)
    ax.bar_label(bars, labels=[f"{v:,.0f}" for v in avg.values], fontsize=8, padding=2)
    ax.set_title("Average revenue by weekday")
    ax.set_ylabel("Revenue (Rs)")
    fig.tight_layout()
    fig.savefig(OUT / "2_weekday_pattern.png")
    plt.close(fig)


# ---------------------------------------------------------------- chart 3
def chart_categories(items):
    items = items.assign(revenue=items.quantity * items.unit_price,
                         profit=items.quantity * (items.unit_price - items.cost_price))
    cat = items.groupby("category")[["revenue", "profit"]].sum()
    cat["margin_pct"] = 100 * cat.profit / cat.revenue
    cat = cat.sort_values("revenue")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.5), sharey=True)
    ax1.barh(cat.index, cat.revenue / 1e5, color="#1F4E8C")
    ax1.set_title("Revenue (Rs lakh)")
    ax2.barh(cat.index, cat.margin_pct, color="#2A9D8F")
    ax2.set_title("Profit margin (%)")
    for ax in (ax1, ax2):
        for patch in ax.patches:
            ax.text(patch.get_width(), patch.get_y() + patch.get_height() / 2,
                    f" {patch.get_width():.1f}", va="center", fontsize=8)
    fig.suptitle("Biggest categories are not always the most profitable")
    fig.tight_layout()
    fig.savefig(OUT / "3_category_revenue_vs_margin.png")
    plt.close(fig)


# ---------------------------------------------------------------- chart 4
def chart_heatmap(sales, daily):
    counts = sales.groupby([sales.date_time.dt.day_of_week, sales.date_time.dt.hour]).size().unstack(fill_value=0)
    days_each = daily.index.day_of_week.value_counts().sort_index()
    avg_bills = counts.div(days_each, axis=0)  # average bills per hour on that weekday

    fig, ax = plt.subplots(figsize=(11, 4.5))
    im = ax.imshow(avg_bills.values, aspect="auto", cmap="YlOrRd")
    ax.set_xticks(range(len(avg_bills.columns)), [f"{h}:00" for h in avg_bills.columns], fontsize=8)
    ax.set_yticks(range(7), DAY_NAMES)
    fig.colorbar(im, ax=ax, label="Avg bills per hour")
    ax.set_title("When are customers in the shop? (average bills per hour)")
    fig.tight_layout()
    fig.savefig(OUT / "4_hour_weekday_heatmap.png")
    plt.close(fig)


# ---------------------------------------------------------------- chart 5
def weekday_forecast(history, target_dates, weeks=8):
    """Forecast = average of the last `weeks` same-weekday values."""
    preds = []
    for d in target_dates:
        same_day = history[history.index.day_of_week == d.day_of_week].tail(weeks)
        preds.append(same_day.mean())
    return pd.Series(preds, index=target_dates)


def chart_forecast(daily, holdout=28, horizon=30):
    train, test = daily.iloc[:-holdout], daily.iloc[-holdout:]

    # Backtest: pretend we are 28 days ago, forecast, compare with what really happened
    pred = weekday_forecast(train, test.index)
    baseline = pd.Series(train.tail(56).mean(), index=test.index)  # "always predict the average"
    mape = (abs(test - pred) / test).mean() * 100
    mape_base = (abs(test - baseline) / test).mean() * 100

    # Real forecast for the next `horizon` days
    future_dates = pd.date_range(daily.index[-1] + pd.Timedelta(days=1), periods=horizon)
    future = weekday_forecast(daily, future_dates)

    recent = daily.tail(90)
    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(recent.index, recent.values, color="#1F4E8C", label="Actual")
    ax.plot(pred.index, pred.values, color="#2A9D8F", linestyle="--", label=f"Backtest (MAPE {mape:.1f}%)")
    ax.plot(future.index, future.values, color="#E76F51", linestyle="--", label="30-day forecast")
    ax.axvline(daily.index[-1], color="grey", linewidth=0.8)
    ax.set_title("Sales forecast: same-weekday average of the last 8 weeks")
    ax.set_ylabel("Revenue (Rs)")
    ax.legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(OUT / "5_forecast.png")
    plt.close(fig)

    print("Forecast backtest (last 28 days)")
    print(f"  Simple average baseline : MAPE {mape_base:.1f}%")
    print(f"  Same-weekday forecast   : MAPE {mape:.1f}%")
    print(f"  Forecast total for next {horizon} days: Rs {future.sum():,.0f}")
    print("  Note: this method knows nothing about festivals, so treat rush periods with care.")


def main():
    sales, items, daily = load_data()
    print(f"Loaded {len(sales):,} bills covering {len(daily)} days.\n")

    chart_daily_trend(daily)
    chart_weekday(daily)
    chart_categories(items)
    chart_heatmap(sales, daily)
    chart_forecast(daily)

    print("\nCharts saved in the 'charts' folder:")
    for f in sorted(OUT.glob("*.png")):
        print("  ", f.name)


if __name__ == "__main__":
    main()