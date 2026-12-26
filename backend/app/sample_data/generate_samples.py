from pathlib import Path
import numpy as np
import pandas as pd


def generate_sample_datasets(out_dir: Path | None = None) -> list[Path]:
    target = out_dir or Path(__file__).resolve().parent
    target.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(42)

    # 1. Sales data (with South region Q2 revenue drop)
    n_sales = 300
    regions = rng.choice(["North", "South", "East", "West"], size=n_sales, p=[0.25, 0.30, 0.25, 0.20])
    products = [f"SKU-{100 + i}" for i in range(1, 21)]
    product_ids = rng.choice(products, size=n_sales)
    dates = pd.date_range("2026-01-01", "2026-06-30", periods=n_sales)
    quantities = rng.integers(1, 25, size=n_sales)
    unit_prices = rng.uniform(25, 180, size=n_sales)
    revenues = quantities * unit_prices

    # Plant Q2 South region drop for top SKUs
    for i in range(n_sales):
        if regions[i] == "South" and dates[i].month >= 4 and product_ids[i] in {"SKU-101", "SKU-102", "SKU-103"}:
            revenues[i] *= 0.25
            quantities[i] = max(1, int(quantities[i] * 0.25))

    sales_df = pd.DataFrame(
        {
            "Product_ID": product_ids,
            "Sales_Date": dates.strftime("%Y-%m-%d"),
            "Quantity": quantities,
            "Revenue": np.round(revenues, 2),
            "Region": regions,
        }
    )

    # 2. Inventory data (with stockouts on SKU-101, SKU-102, SKU-103 in South)
    inv_rows = []
    for p in products:
        is_stockout = p in {"SKU-101", "SKU-102", "SKU-103", "SKU-104", "SKU-105"}
        avail = int(rng.integers(0, 8)) if is_stockout else int(rng.integers(40, 200))
        inv_rows.append(
            {
                "Product_ID": p,
                "Warehouse": "South-WH" if is_stockout else rng.choice(["North-WH", "East-WH", "West-WH"]),
                "Available_Stock": avail,
                "Reorder_Level": 25,
                "Stock_Movement": int(rng.integers(-30, 50)),
            }
        )
    inv_df = pd.DataFrame(inv_rows)

    # 3. Customer data
    n_cust = 150
    cust_df = pd.DataFrame(
        {
            "Customer_ID": [f"CUST-{1000 + i}" for i in range(n_cust)],
            "Purchase_History": rng.integers(1, 40, size=n_cust),
            "Transaction_Frequency": np.round(rng.uniform(0.5, 6.0, size=n_cust), 2),
            "Customer_Segment": rng.choice(["Enterprise", "Mid-Tier", "SMB"], size=n_cust, p=[0.2, 0.45, 0.35]),
            "Region": rng.choice(["North", "South", "East", "West"], size=n_cust),
        }
    )

    # 4. Financial data
    months = pd.date_range("2026-01-01", "2026-06-01", freq="MS")
    fin_rows = []
    for m in months:
        rev = float(rng.uniform(180000, 240000))
        if m.month >= 4:
            rev *= 0.82
        exp = float(rng.uniform(90000, 115000))
        op_cost = float(rng.uniform(35000, 48000))
        fin_rows.append(
            {
                "Date": m.strftime("%Y-%m-%d"),
                "Cost_Center": "Operations",
                "Revenue": round(rev, 2),
                "Expenses": round(exp, 2),
                "Operating_Costs": round(op_cost, 2),
                "Profit": round(rev - exp - op_cost, 2),
            }
        )
    fin_df = pd.DataFrame(fin_rows)

    paths = [
        target / "sales_q1_q2.csv",
        target / "inventory_levels.csv",
        target / "customer_segments.csv",
        target / "financial_ledger.csv",
    ]
    sales_df.to_csv(paths[0], index=False)
    inv_df.to_csv(paths[1], index=False)
    cust_df.to_csv(paths[2], index=False)
    fin_df.to_csv(paths[3], index=False)
    return paths


if __name__ == "__main__":
    created = generate_sample_datasets()
    print("Generated:", [str(p) for p in created])
