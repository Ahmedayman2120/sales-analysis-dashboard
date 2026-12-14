"""Generate a synthetic (fake) sales dataset for an electronics store in Egypt."""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).parent
rng = np.random.default_rng(42)
N = 5000

# product: (category, unit price EGP, unit cost EGP, popularity)
PRODUCTS = {
    "Laptop": ("Computers", 28000, 23500, 8),
    "Monitor": ("Computers", 6500, 5100, 9),
    "Keyboard": ("Accessories", 900, 520, 16),
    "Mouse": ("Accessories", 450, 230, 20),
    "Headphones": ("Audio", 1800, 1100, 15),
    "Speaker": ("Audio", 2400, 1650, 8),
    "Smartphone": ("Mobiles", 14500, 12400, 14),
    "Tablet": ("Mobiles", 9800, 8200, 7),
}
REGIONS = {"Cairo": 32, "Giza": 18, "Alexandria": 17, "Delta": 18, "Upper Egypt": 9, "Canal": 6}

days = pd.date_range("2024-01-01", "2025-12-31")
weights = np.ones(len(days))
weights[days.month == 11] = 1.8          # White Friday
weights[days.month.isin([8, 9])] = 1.3   # back to school
weights[days.year == 2025] *= 1.15       # yearly growth


def pick(options, weight):
    weight = np.array(weight, dtype=float)
    return rng.choice(options, N, p=weight / weight.sum())


names = list(PRODUCTS)
df = pd.DataFrame({
    "order_date": pick(days, weights),
    "product": pick(names, [PRODUCTS[p][3] for p in names]),
    "region": pick(list(REGIONS), list(REGIONS.values())),
    "quantity": rng.choice([1, 2, 3, 4], N, p=[0.62, 0.23, 0.10, 0.05]),
    "discount": rng.choice([0, 0.05, 0.10, 0.15], N, p=[0.55, 0.2, 0.17, 0.08]),
})
df["category"] = df["product"].map(lambda p: PRODUCTS[p][0])
df["unit_price"] = df["product"].map(lambda p: PRODUCTS[p][1])
df["unit_cost"] = df["product"].map(lambda p: PRODUCTS[p][2])
df = df.sort_values("order_date").reset_index(drop=True)
df.insert(0, "order_id", [f"ORD-{i:05d}" for i in range(1, N + 1)])

# Add realistic problems so the cleaning step has real work to do
df.loc[rng.choice(N, 60, replace=False), "region"] = np.nan
df.loc[rng.choice(N, 40, replace=False), "discount"] = np.nan
df = pd.concat([df, df.sample(50, random_state=1)], ignore_index=True)

(ROOT / "data").mkdir(exist_ok=True)
df.to_csv(ROOT / "data" / "sales_raw.csv", index=False)
print(f"Saved {len(df)} rows")
