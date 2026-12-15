from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

FEATURES = ["bandwidth_mbps", "latency_ms", "packet_loss_pct", "uptime_pct", "traffic_mbps", "utilization_pct"]


def detect_anomalies(frame: pd.DataFrame, contamination: float = 0.06, random_state: int = 42) -> pd.DataFrame:
    """Fit an Isolation Forest to telemetry and add anomaly scores/flags."""
    if not 0 < contamination <= .5:
        raise ValueError("contamination must be between 0 and 0.5")
    result = frame.copy()
    result["is_anomaly"] = False
    result["anomaly_score"] = 0.0
    if len(result) < 8 or not set(FEATURES).issubset(result.columns):
        return result
    values = result[FEATURES].replace([np.inf, -np.inf], np.nan)
    values = values.fillna(values.median()).fillna(0)
    scaled = StandardScaler().fit_transform(values)
    model = IsolationForest(n_estimators=160, contamination=contamination, random_state=random_state)
    result["is_anomaly"] = model.fit_predict(scaled) == -1
    result["anomaly_score"] = -model.score_samples(scaled)
    return result


def build_alerts(frame: pd.DataFrame) -> pd.DataFrame:
    """Create operator-friendly threshold alerts and model detections."""
    columns = ["timestamp", "site", "severity", "alert", "value", "metric"]
    if frame.empty:
        return pd.DataFrame(columns=columns)
    rules = [("latency_ms", 80, "warning", "High latency"), ("latency_ms", 150, "critical", "Critical latency"), ("packet_loss_pct", 1, "warning", "Packet loss elevated"), ("packet_loss_pct", 3, "critical", "Critical packet loss"), ("uptime_pct", 99, "warning", "Uptime below target"), ("utilization_pct", 85, "warning", "Capacity utilization high"), ("utilization_pct", 95, "critical", "Capacity utilization critical")]
    records = []
    for _, row in frame.iterrows():
        for metric, threshold, severity, label in rules:
            if metric not in row or pd.isna(row[metric]):
                continue
            crossed = row[metric] < threshold if metric == "uptime_pct" else row[metric] >= threshold
            if crossed:
                records.append({"timestamp": row.get("timestamp"), "site": row.get("site", "Unknown"), "severity": severity, "alert": label, "value": float(row[metric]), "metric": metric})
        if bool(row.get("is_anomaly", False)):
            records.append({"timestamp": row.get("timestamp"), "site": row.get("site", "Unknown"), "severity": "warning", "alert": "ML anomaly detected", "value": float(row.get("anomaly_score", 0)), "metric": "anomaly_score"})
    if not records:
        return pd.DataFrame(columns=columns)
    return pd.DataFrame(records).sort_values("timestamp", ascending=False).reset_index(drop=True)
