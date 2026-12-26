from typing import Any
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest


def detect_anomalies(df: pd.DataFrame, dataset_name: str) -> list[dict[str, Any]]:
    """Run Z-score, IQR, and Isolation Forest on numeric columns."""
    anomalies: list[dict[str, Any]] = []
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    if not numeric_cols or len(df) < 5:
        return anomalies

    # 1. Statistical Z-score & IQR per numeric column
    for col in numeric_cols:
        series = df[col].dropna()
        if len(series) < 5 or series.std() == 0:
            continue
        z_scores = np.abs((series - series.mean()) / series.std())
        z_outliers = int((z_scores > 2.5).sum())

        q1, q3 = series.quantile(0.25), series.quantile(0.75)
        iqr = q3 - q1
        iqr_outliers = int(((series < (q1 - 1.5 * iqr)) | (series > (q3 + 1.5 * iqr))).sum()) if iqr > 0 else 0

        if z_outliers > 0 or iqr_outliers > 0:
            anomalies.append(
                {
                    "dataset": dataset_name,
                    "metric": col,
                    "method": "Z-Score / IQR",
                    "outlier_count": max(z_outliers, iqr_outliers),
                    "severity": "high" if max(z_outliers, iqr_outliers) > max(3, int(len(series) * 0.05)) else "medium",
                    "description": (
                        f"{col} in {dataset_name} has {z_outliers} Z-score (>2.5) and "
                        f"{iqr_outliers} IQR outliers (mean={series.mean():.2f}, std={series.std():.2f})."
                    ),
                }
            )

    # 2. Multivariate Isolation Forest
    clean_numeric = df[numeric_cols].dropna()
    if len(clean_numeric) >= 10:
        iso = IsolationForest(contamination=0.05, random_state=42)
        preds = iso.fit_predict(clean_numeric)
        n_iso = int((preds == -1).sum())
        if n_iso > 0:
            anomalies.append(
                {
                    "dataset": dataset_name,
                    "metric": ", ".join(numeric_cols[:4]),
                    "method": "Isolation Forest",
                    "outlier_count": n_iso,
                    "severity": "high" if n_iso > max(3, int(len(clean_numeric) * 0.06)) else "medium",
                    "description": (
                        f"Isolation Forest flagged {n_iso} anomalous records ({round(n_iso / len(clean_numeric) * 100, 1)}%) "
                        f"across {len(numeric_cols)} numeric features in {dataset_name}."
                    ),
                }
            )

    return anomalies
