from typing import Any
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler


def run_kmeans_segmentation(df: pd.DataFrame, dataset_name: str, n_clusters: int = 3) -> dict[str, Any]:
    """Segment customers or products using K-Means on numeric features."""
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    if len(numeric_cols) < 2 or len(df) < n_clusters * 2:
        return {"dataset": dataset_name, "clusters": [], "note": "Insufficient numeric data for K-Means."}

    clean = df[numeric_cols].dropna()
    if len(clean) < n_clusters * 2:
        return {"dataset": dataset_name, "clusters": [], "note": "Insufficient non-null rows for K-Means."}

    scaler = StandardScaler()
    scaled = scaler.fit_transform(clean)
    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init="auto")
    labels = kmeans.fit_predict(scaled)

    clean_with_label = clean.copy()
    clean_with_label["cluster"] = labels
    clusters = []
    for cid in range(n_clusters):
        sub = clean_with_label[clean_with_label["cluster"] == cid]
        summary = {col: round(float(sub[col].mean()), 2) for col in numeric_cols[:4]}
        clusters.append({"cluster_id": cid, "size": int(len(sub)), "means": summary})

    return {"dataset": dataset_name, "features": numeric_cols[:4], "clusters": clusters}
