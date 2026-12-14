"""Clean the raw data, compute KPIs and build the dashboard. Run: python analysis.py"""
from pathlib import Path

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

ROOT = Path(__file__).parent
OUT = ROOT / "output"
OUT.mkdir(exist_ok=True)

# ---------- 1. Cleaning ----------
df = pd.read_csv(ROOT / "data" / "sales_raw.csv", parse_dates=["order_date"])
raw_rows = len(df)
df = df.drop_duplicates()
duplicates = raw_rows - len(df)
missing_region = int(df["region"].isna().sum())
missing_discount = int(df["discount"].isna().sum())
df["region"] = df["region"].fillna("Unknown")
df["discount"] = df["discount"].fillna(0)  # assumption: empty means no discount

# ---------- 2. New columns ----------
df["sales"] = df["quantity"] * df["unit_price"] * (1 - df["discount"])
df["profit"] = df["sales"] - df["quantity"] * df["unit_cost"]
df["year"] = df["order_date"].dt.year
df["month"] = df["order_date"].dt.month
df.to_csv(OUT / "sales_clean.csv", index=False)

# ---------- 3. Analysis ----------
def summary(col):
    t = df.groupby(col)[["sales", "profit"]].sum().sort_values("sales", ascending=False)
    t["margin_%"] = (t["profit"] / t["sales"] * 100).round(1)
    return t

products, regions, categories = summary("product"), summary("region"), summary("category")
monthly = df.pivot_table(index="month", columns="year", values="sales", aggfunc="sum")
yearly = df.groupby("year")["sales"].sum()
discounts = df.groupby("discount")[["sales", "profit"]].sum()
discounts["margin_%"] = (discounts["profit"] / discounts["sales"] * 100).round(1)

total_sales, total_profit = df["sales"].sum(), df["profit"].sum()
growth = (yearly[2025] / yearly[2024] - 1) * 100

lines = [
    f"Rows: {raw_rows} raw, {len(df)} after removing {duplicates} duplicates",
    f"Filled: {missing_region} missing regions, {missing_discount} missing discounts",
    f"Total sales: {total_sales:,.0f} EGP",
    f"Total profit: {total_profit:,.0f} EGP",
    f"Profit margin: {total_profit / total_sales:.1%}",
    f"Average order value: {total_sales / len(df):,.0f} EGP",
    f"Sales growth 2025 vs 2024: {growth:.1f}%",
    "", "PRODUCTS", products.round(0).to_string(),
    "", "REGIONS", regions.round(0).to_string(),
    "", "CATEGORIES", categories.round(0).to_string(),
    "", "MONTHLY SALES", monthly.round(0).to_string(),
    "", "DISCOUNT IMPACT", discounts.round(0).to_string(),
]
(OUT / "report.txt").write_text("\n".join(lines), encoding="utf-8")
print("\n".join(lines))

# ---------- 4. Dashboard ----------
BLUE, GREY, GREEN = "#2563eb", "#cbd5e1", "#059669"
plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titleweight": "bold", "axes.titlelocation": "left"})
millions = FuncFormatter(lambda x, _: f"{x / 1e6:g}M")

fig = plt.figure(figsize=(16, 11), facecolor="white")
grid = fig.add_gridspec(3, 2, height_ratios=[0.45, 2, 2], hspace=0.45, wspace=0.25)
fig.suptitle("Sales Analysis Dashboard | 2024 - 2025 (synthetic data)",
             fontsize=20, fontweight="bold", y=0.96)

kpis = grid[0, :].subgridspec(1, 4)
cards = [("Total Sales (EGP)", f"{total_sales / 1e6:.1f}M"),
         ("Total Profit (EGP)", f"{total_profit / 1e6:.1f}M"),
         ("Profit Margin", f"{total_profit / total_sales:.1%}"),
         ("Growth 2025 vs 2024", f"{growth:+.1f}%")]
for i, (label, value) in enumerate(cards):
    ax = fig.add_subplot(kpis[i])
    ax.set(xticks=[], yticks=[], facecolor="#f1f5f9")
    for s in ax.spines.values():
        s.set_visible(False)
    ax.text(0.5, 0.62, value, ha="center", va="center", fontsize=24, fontweight="bold", color=BLUE)
    ax.text(0.5, 0.18, label, ha="center", va="center", fontsize=11, color="#475569")

ax = fig.add_subplot(grid[1, 0])
for year, color in ((2024, "#94a3b8"), (2025, BLUE)):
    ax.plot(monthly.index, monthly[year], marker="o", lw=2.5, color=color, label=str(year))
ax.set_title("Monthly Sales (EGP)")
ax.set_xticks(range(1, 13), "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())
ax.set_ylim(0)
ax.yaxis.set_major_formatter(millions)
ax.legend(frameon=False)


def bars(cell, table, column, title, color):
    ax = fig.add_subplot(cell)
    data = table[column].sort_values()
    ax.barh(data.index, data.values, color=[GREY] * (len(data) - 3) + [color] * 3)
    ax.set_title(title)
    ax.xaxis.set_major_formatter(millions)


bars(grid[1, 1], products, "sales", "Sales by Product (EGP)", BLUE)
bars(grid[2, 0], regions, "sales", "Sales by Region (EGP)", BLUE)
bars(grid[2, 1], products, "profit", "Profit by Product (EGP)", GREEN)

fig.savefig(OUT / "dashboard.png", dpi=150, bbox_inches="tight")
