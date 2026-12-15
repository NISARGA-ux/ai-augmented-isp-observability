from __future__ import annotations

import pandas as pd


def generate_insights(frame: pd.DataFrame) -> list[dict[str, str]]:
    """Translate measurements into concise, rule-based operator guidance."""
    if frame.empty:
        return [{"level": "info", "title": "Waiting for telemetry", "detail": "Generate a simulated time window to see network insights."}]
    latest = frame.sort_values("timestamp").groupby("site", as_index=False).tail(1)
    insights: list[dict[str, str]] = []
    for _, row in latest.iterrows():
        site = row["site"]
        if row["packet_loss_pct"] >= 3:
            insights.append({"level": "critical", "title": f"Severe packet loss at {site}", "detail": "Inspect interface errors and optical power, verify routing convergence, and engage the field or transit team if the loss persists."})
        elif row["packet_loss_pct"] >= 1:
            insights.append({"level": "warning", "title": f"Packet loss rising at {site}", "detail": "Check interface counters, queue drops, and recent path changes; compare against adjacent POPs."})
        if row["latency_ms"] >= 100:
            insights.append({"level": "critical", "title": f"High latency at {site}", "detail": "Check link saturation and route changes, then compare hop-by-hop latency to isolate the affected segment."})
        elif row["latency_ms"] >= 50:
            insights.append({"level": "warning", "title": f"Latency elevated at {site}", "detail": "Review queue depth and upstream path health; confirm whether the increase is persistent."})
        if row["utilization_pct"] >= 90:
            insights.append({"level": "critical", "title": f"Capacity pressure at {site}", "detail": "Review top talkers and traffic policy, shift eligible traffic, and plan a capacity increase if demand is sustained."})
        elif row["utilization_pct"] >= 80:
            insights.append({"level": "warning", "title": f"Utilization approaching headroom at {site}", "detail": "Monitor the busy-hour trend and validate capacity headroom before the next demand peak."})
        if row["uptime_pct"] < 99:
            insights.append({"level": "critical", "title": f"Availability below target at {site}", "detail": "Check device and power alarms, confirm redundant path failover, and correlate with the site's maintenance window."})
    if not insights:
        insights.append({"level": "success", "title": "Network operating within guardrails", "detail": "Current simulated measurements are within configured latency, loss, availability, and utilization thresholds."})
    return insights
