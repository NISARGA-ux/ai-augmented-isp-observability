from datetime import datetime, timezone

import pytest

from isp_observability.simulator import SITES, simulate_metrics
from isp_observability.detection import detect_anomalies, build_alerts
from isp_observability.insights import generate_insights
from isp_observability.storage import MetricsStore


def test_simulator_shape_and_reproducibility():
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    a = simulate_metrics(10, scenario="Normal operations", seed=3, start=start)
    b = simulate_metrics(10, scenario="Normal operations", seed=3, start=start)
    assert len(a) == 10 * len(SITES)
    assert a.equals(b)
    assert set(a.data_source) == {"SIMULATED"}


def test_scenarios_have_distinguishable_outcomes():
    normal = simulate_metrics(20, scenario="Normal operations", seed=10)
    cut = simulate_metrics(20, scenario="Fiber cut — North ring", seed=10)
    normal_north = normal[normal.site == "North ring"].bandwidth_mbps.mean()
    cut_north = cut[cut.site == "North ring"].bandwidth_mbps.mean()
    assert cut_north < normal_north * .55


def test_bad_simulator_inputs():
    with pytest.raises(ValueError):
        simulate_metrics(0)
    with pytest.raises(ValueError):
        simulate_metrics(5, scenario="unrecognized")


def test_anomaly_detector_flags_extreme_point():
    frame = simulate_metrics(35, seed=21)
    idx = frame.index[-1]
    frame.loc[idx, ["latency_ms", "packet_loss_pct", "utilization_pct"]] = [900, 40, 145]
    result = detect_anomalies(frame, contamination=.03)
    assert result.is_anomaly.any()
    assert (result.anomaly_score >= 0).all()


def test_alert_thresholds_and_insights():
    frame = simulate_metrics(1, seed=1)
    frame.loc[0, ["latency_ms", "packet_loss_pct", "uptime_pct", "utilization_pct"]] = [180, 4, 90, 98]
    result = detect_anomalies(frame)
    alerts = build_alerts(result)
    assert "Critical latency" in set(alerts.alert)
    assert "Critical packet loss" in set(alerts.alert)
    assert any(item["level"] == "critical" for item in generate_insights(result))


def test_healthy_uptime_does_not_trigger_availability_alert():
    frame = simulate_metrics(1, seed=8)
    alerts = build_alerts(detect_anomalies(frame))
    assert "Uptime below target" not in set(alerts.alert)

    frame.loc[0, "uptime_pct"] = 98.5
    alerts = build_alerts(detect_anomalies(frame))
    assert "Uptime below target" in set(alerts.alert)


def test_sqlite_roundtrip_and_empty_load():
    store = MetricsStore(":memory:")
    assert store.load_metrics().empty
    frame = simulate_metrics(2, seed=1)
    assert store.save_metrics(frame) == len(frame)
    loaded = store.load_metrics()
    assert len(loaded) == len(frame)
    assert set(loaded.data_source) == {"SIMULATED"}
    store.clear()
    assert store.load_metrics().empty
