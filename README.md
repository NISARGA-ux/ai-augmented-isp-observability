# Nexus ISP Network Observability

An AI augmented Network Management System demonstration for ISP operations teams. Nexus combines generated network telemetry, performance analytics, anomaly detection, threshold alerts, and operator guidance in an interactive Streamlit dashboard.

> **Simulation only:** all measurements and incidents shown here are synthetic. The application does not connect to live ISP devices, probes, customers, or traffic. Recommendations are decision support and do not change network equipment.

![Nexus dashboard screenshot](docs/screenshots/dashboard.png)

## Project overview

ISP teams need a quick way to see service health across points of presence, spot performance changes, and prioritize investigation. This project demonstrates that workflow locally using a deterministic telemetry simulator and a lightweight dashboard.

### Objectives

- Track bandwidth, traffic, latency, packet loss, uptime, and capacity utilization across simulated network sites.
- Present network trends and site-level health in an interactive operations dashboard.
- Detect unusual multivariate telemetry with a Scikit-learn Isolation Forest model.
- Raise threshold alerts and provide measurement-based troubleshooting suggestions.
- Persist generated samples locally in SQLite for historical analysis.
- Keep synthetic monitoring visibly distinct from real ISP monitoring.

## Architecture

```mermaid
flowchart LR
    SIM[Scenario simulator<br/>NumPy + Pandas] --> APP[Streamlit dashboard]
    SIM --> DB[(SQLite history)]
    DB --> APP
    APP --> CHARTS[Plotly charts and KPIs]
    APP --> ML[Isolation Forest<br/>Scikit-learn]
    ML --> ALERTS[Anomaly flags]
    APP --> RULES[Threshold rules and insights]
    ALERTS --> VIEW[Alerts and operator guidance]
    RULES --> VIEW
```

## Features

- Interactive dashboard with overview, site health, alerts, and AI insights tabs.
- Per-site series for available bandwidth, carried traffic, latency, packet loss, uptime, and utilization.
- Six simulation modes: normal operations, fiber cut, DDoS traffic surge, aggregation congestion, power instability, and routing flap.
- Isolation Forest anomaly scores and detections with adjustable contamination sensitivity.
- Threshold alerts for latency, packet loss, uptime, and utilization, with CSV export.
- Rule-based corrective recommendations tied to observed conditions.
- SQLite persistence with controls to generate sample windows or clear local history.
- In-memory preview on first launch; telemetry is persisted only after selecting **Generate**.

## Technologies

| Technology | Role |
| --- | --- |
| Python | Application and simulation logic |
| Streamlit | Interactive dashboard |
| Pandas, NumPy | Telemetry generation and analysis |
| Plotly | Interactive network charts |
| Scikit-learn | Isolation Forest anomaly detection |
| SQLite | Local telemetry history |
| Pytest | Automated unit tests |

## Installation (Windows)

Use Python 3.10 or later. From PowerShell in the project directory:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks activation, call the environment directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The same Python commands work on macOS and Linux when using the appropriate virtual environment activation path.

## Execution

```powershell
streamlit run app.py
```

Open the local URL printed by Streamlit, usually `http://localhost:8501`. Choose a scenario and select **Generate** to add a simulated telemetry window to `data/observability.db`. **Reset DB** clears local history. Without generated history, the dashboard presents an in-memory preview that is not saved.

## Screenshots

`docs/screenshots/dashboard.png` shows the overview tab from a running dashboard with in-memory simulated telemetry.

## Testing

Run the complete test suite from the project root:

```powershell
python -m pytest -q
```

Tests cover deterministic simulation, scenario differences, invalid simulator input, anomaly detection, alert and insight behavior, and SQLite round trips.

## Repository layout

```text
app.py                          Streamlit application
src/isp_observability/
  simulator.py                  Synthetic sites, metrics, and scenarios
  detection.py                  Isolation Forest and threshold alerts
  insights.py                   Operator recommendations
  storage.py                    SQLite persistence
tests/                          Unit tests
docs/screenshots/dashboard.png  Dashboard screenshot for the project page
requirements.txt                Runtime and test dependencies
```

## Limitations

- Telemetry is generated for demonstration and is not a measure of an actual ISP network.
- Failure modes are simplified per-site effects; they do not model routing protocols, physical topology, customer impact, or realistic event propagation.
- The Isolation Forest is fit to the selected local telemetry window. Its anomaly flag is statistical evidence for review, not proof of a fault.
- Alert thresholds are illustrative defaults and should be tuned to a network's service objectives before operational use.
- Insights use transparent rules and do not automatically remediate conditions.
- SQLite is intended for local demonstration history, not concurrent or large-scale production telemetry retention.
- No device polling, external telemetry ingestion, authentication, or secret-backed credentials are implemented.

## Extending to real monitoring

A production adaptation would need an explicitly configured telemetry source (such as SNMP, streaming telemetry, or flow records), secure credentials, site inventory, timestamp and freshness handling, retention controls, operationally approved thresholds, and validation against real network behavior. Any live source should be identified separately from simulated data in the UI.
