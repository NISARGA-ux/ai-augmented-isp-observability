from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

import numpy as np
import pandas as pd

SCENARIOS = {
    "Normal operations": "Healthy baseline traffic with ordinary variation.",
    "Fiber cut — North ring": "Severe capacity loss, elevated latency and packet loss on the North ring.",
    "DDoS traffic surge — Metro POP": "Sudden inbound traffic surge and packet loss at the Metro point of presence.",
    "Congestion — East aggregation": "Sustained peak utilization with rising latency and packet loss in the East.",
    "Power instability — West POP": "Intermittent availability and packet loss at the West point of presence.",
    "Routing flap — Core transit": "A core route instability event with elevated latency and intermittent loss.",
}
SITES = ["North ring", "Metro POP", "East aggregation", "West POP", "Core transit"]


@dataclass(frozen=True)
class ScenarioConfig:
    bandwidth_factor: float = 1.0
    latency_add_ms: float = 0.0
    loss_add_pct: float = 0.0
    uptime_drop_pct: float = 0.0
    traffic_factor: float = 1.0
    target_site: str | None = None


SCENARIO_CONFIGS = {
    "Normal operations": ScenarioConfig(),
    "Fiber cut — North ring": ScenarioConfig(.36, 82, 2.8, .10, .54, "North ring"),
    "DDoS traffic surge — Metro POP": ScenarioConfig(.58, 46, 4.5, .02, 2.8, "Metro POP"),
    "Congestion — East aggregation": ScenarioConfig(.69, 105, 1.9, .03, 1.35, "East aggregation"),
    "Power instability — West POP": ScenarioConfig(.62, 36, 8.5, 3.8, .68, "West POP"),
    "Routing flap — Core transit": ScenarioConfig(.83, 128, 3.4, .65, .92, "Core transit"),
}


def simulate_metrics(points: int = 180, interval_seconds: int = 60, scenario: str = "Normal operations", seed: int | None = 7, start: datetime | None = None) -> pd.DataFrame:
    """Generate reproducible, explicitly simulated per-site telemetry."""
    if points < 1:
        raise ValueError("points must be at least 1")
    if interval_seconds < 1:
        raise ValueError("interval_seconds must be at least 1")
    if scenario not in SCENARIO_CONFIGS:
        raise ValueError(f"Unknown scenario: {scenario}")
    rng = np.random.default_rng(seed)
    config = SCENARIO_CONFIGS[scenario]
    end = start or datetime.now(timezone.utc)
    times = pd.date_range(end=end, periods=points, freq=f"{interval_seconds}s", tz="UTC")
    capacities = [1000, 800, 600, 500, 2000]
    base_latency = [14, 9, 21, 18, 7]
    rows = []
    for i, ts in enumerate(times):
        for site_index, site in enumerate(SITES):
            factor = config if config.target_site == site else ScenarioConfig()
            wave = np.sin(i / 12 + site_index) * 3.5
            capacity = capacities[site_index]
            traffic = np.clip((capacity * (.48 + .12 * np.sin(i / 18 + site_index * .7)) + rng.normal(0, capacity * .025)) * factor.traffic_factor, 1, capacity * 1.5)
            utilization = np.clip(traffic / capacity * 100, 0, 150)
            bandwidth = np.clip(capacity * (.98 - utilization / 100 * .32) * factor.bandwidth_factor + rng.normal(0, 7), 5, capacity)
            latency = max(1, base_latency[site_index] + wave + rng.normal(0, 2.0) + factor.latency_add_ms)
            loss = np.clip(abs(rng.normal(.10, .08)) + factor.loss_add_pct, 0, 100)
            uptime = np.clip(99.99 - abs(rng.normal(.005, .004)) - factor.uptime_drop_pct, 0, 100)
            rows.append({"timestamp": ts, "site": site, "bandwidth_mbps": round(float(bandwidth), 2), "latency_ms": round(float(latency), 2), "packet_loss_pct": round(float(loss), 3), "uptime_pct": round(float(uptime), 4), "traffic_mbps": round(float(traffic), 2), "utilization_pct": round(float(utilization), 2), "scenario": scenario, "data_source": "SIMULATED"})
    return pd.DataFrame(rows)
