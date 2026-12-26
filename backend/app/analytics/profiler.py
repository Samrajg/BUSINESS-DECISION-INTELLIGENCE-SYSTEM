from pathlib import Path
from typing import Any
import numpy as np
import pandas as pd


DOMAIN_KEYWORDS = {
    "sales": ["revenue", "sales", "quantity", "order", "region", "product_id", "unit_price"],
    "inventory": ["stock", "inventory", "reorder", "warehouse", "stock_movement", "lead_time"],
    "customer": ["customer_id", "segment", "churn", "frequency", "purchase_history", "tenure"],
    "financial": ["expense", "expenses", "operating_cost", "profit", "margin", "cost_center"],
}


def load_dataframe(file_path: str | Path) -> pd.DataFrame:
    path = Path(file_path)
    if path.suffix.lower() == ".csv":
        return pd.read_csv(path)
    if path.suffix.lower() in {".xlsx", ".xls"}:
        return pd.read_excel(path)
    raise ValueError(f"Unsupported file format: {path.suffix}")


def infer_domain(columns: list[str], filename: str = "") -> str:
    cols_lower = {c.lower() for c in columns}
    fname_lower = filename.lower()
    scores: dict[str, int] = {}
    for domain, keywords in DOMAIN_KEYWORDS.items():
        score = sum(1 for kw in keywords if any(kw in c for c in cols_lower))
        if domain in fname_lower:
            score += 2
        scores[domain] = score
    best_domain, best_score = max(scores.items(), key=lambda x: x[1])
    return best_domain if best_score > 0 else "other"


def profile_dataset(df: pd.DataFrame, filename: str = "") -> dict[str, Any]:
    row_count, col_count = df.shape
    total_cells = max(row_count * col_count, 1)
    missing_cells = int(df.isna().sum().sum())
    duplicate_rows = int(df.duplicated().sum())
    completeness = round((1 - missing_cells / total_cells) * 100, 2)

    columns_info = []
    key_identifiers = []
    for col in df.columns:
        null_count = int(df[col].isna().sum())
        nunique = int(df[col].nunique(dropna=True))
        dtype = str(df[col].dtype)
        col_lower = col.lower()
        if any(k in col_lower for k in ("id", "sku", "date", "region", "segment", "warehouse")):
            key_identifiers.append(col)
        columns_info.append(
            {
                "name": col,
                "dtype": dtype,
                "missing": null_count,
                "missing_pct": round((null_count / max(row_count, 1)) * 100, 2),
                "unique": nunique,
            }
        )

    issues = []
    if missing_cells > 0:
        issues.append(f"{missing_cells} missing values detected ({round(100 - completeness, 2)}%)")
    if duplicate_rows > 0:
        issues.append(f"{duplicate_rows} duplicate rows detected")

    quality_status = "Verified (100% complete)" if not issues else f"Issues Flagged ({completeness}% complete)"

    return {
        "filename": filename,
        "domain": infer_domain(list(df.columns), filename),
        "row_count": row_count,
        "column_count": col_count,
        "completeness_pct": completeness,
        "duplicate_rows": duplicate_rows,
        "key_identifiers": key_identifiers,
        "quality_status": quality_status,
        "issues": issues,
        "columns": columns_info,
    }


def detect_relationships(datasets: dict[str, pd.DataFrame]) -> list[dict[str, Any]]:
    """Find shared join keys across uploaded datasets."""
    relationships = []
    names = list(datasets.keys())
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            d1, d2 = names[i], names[j]
            cols1 = {c.lower(): c for c in datasets[d1].columns}
            cols2 = {c.lower(): c for c in datasets[d2].columns}
            shared = set(cols1.keys()) & set(cols2.keys())
            for key in sorted(shared):
                relationships.append(
                    {
                        "dataset_a": d1,
                        "dataset_b": d2,
                        "join_key": cols1[key],
                    }
                )
    return relationships
