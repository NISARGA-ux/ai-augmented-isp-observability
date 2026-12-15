from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from isp_observability.simulator import SCENARIOS, SITES, simulate_metrics
from isp_observability.storage import MetricsStore
from isp_observability.detection import detect_anomalies, build_alerts
from isp_observability.insights import generate_insights

st.set_page_config(page_title="Nexus | ISP Network Observability", page_icon="🌐", layout="wide", initial_sidebar_state="expanded")
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');
.stApp { background:radial-gradient(ellipse at 10% 0%,#152844 0%,#0a111e 48%,#080d16 100%); color:#e8edf7; font-family:'DM Sans',sans-serif; }
h1,h2,h3 { font-family:'Space Grotesk',sans-serif !important; letter-spacing:-.03em; }
[data-testid="stMetric"] { background:linear-gradient(145deg,#111e31,#0d1726); border:1px solid #22324a; padding:17px 19px; border-radius:13px; }
[data-testid="stMetricLabel"] { color:#91a2bb; } [data-testid="stMetricValue"] { color:#f4f7fc; }
section[data-testid="stSidebar"] { background:#0b1422; border-right:1px solid #1e2c40; }
section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"],
section[data-testid="stSidebar"] label { color:#a9b8cd; }
button[role="tab"] { color:#a9b8cd; }
button[role="tab"][aria-selected="true"] { color:#f0f5ff; }
.js-plotly-plot .gtitle, .js-plotly-plot .legend text,
.js-plotly-plot .xtick text, .js-plotly-plot .ytick text { fill:#c5d2e6 !important; }
div[data-testid="stVerticalBlockBorderWrapper"] { background:rgba(16,26,43,.70); border:1px solid #22324a; border-radius:14px; }
</style>
""", unsafe_allow_html=True)

@st.cache_resource
def get_store():
    return MetricsStore(ROOT / "data" / "observability.db")

db = get_store()
with st.sidebar:
    st.markdown("# 🌐 NEXUS")
    st.caption("ISP NETWORK OPERATIONS CENTER")
    st.markdown("---")
    st.markdown("#### Simulation controls")
    scenario = st.selectbox("Failure scenario", list(SCENARIOS), help="Choose a simulated condition. No live ISP devices or traffic are queried.")
    st.caption(SCENARIOS[scenario])
    points = st.slider("History window (minutes)", 30, 360, 180, 30)
    contamination = st.slider("Anomaly sensitivity", .01, .20, .06, .01, format="%.2f")
    selected_sites = st.multiselect("Sites", SITES, default=SITES)
    col_a, col_b = st.columns(2)
    with col_a:
        if st.button("▶ Generate", use_container_width=True, type="primary"):
            now = datetime.now(timezone.utc)
            db.save_metrics(simulate_metrics(points, scenario=scenario, seed=int(now.timestamp()) % (2**32), start=now))
            st.session_state["generated_at"] = now.isoformat()
            st.rerun()
    with col_b:
        if st.button("↻ Reset DB", use_container_width=True):
            db.clear()
            st.rerun()
    st.markdown("---")
    st.markdown("**Data mode** · 🟠 SIMULATED")
    st.caption("Generated demonstration telemetry only. This app is not connected to a live ISP network.")
    st.caption(f"Local SQLite · `{Path(db.path).name}`")

st.markdown("# Network Observability")
st.markdown("Unified performance, service health, and AI assisted triage for a simulated ISP network.")
st.markdown("<div style='border:1px solid #6b4a22;background:#3a2a19;padding:10px 14px;border-radius:10px;color:#ffcf8a;margin:12px 0 20px'>🟠 <b>SIMULATED MONITORING</b> — All telemetry and failure events are synthetic. No real ISP devices, customers, or live traffic are monitored.</div>", unsafe_allow_html=True)

raw = db.load_metrics()
if raw.empty:
    data = simulate_metrics(points=points, scenario=scenario, seed=7)
    st.info("Preview mode: showing an in-memory simulated sample. Select **Generate** to persist it to local SQLite.")
else:
    data = raw
data = data[data.site.isin(selected_sites)].copy()

if not data.empty:
    analyzed = detect_anomalies(data, contamination=contamination)
    alerts = build_alerts(analyzed)
    latest = analyzed.sort_values("timestamp").groupby("site", as_index=False).tail(1)
    healthy = int((latest.uptime_pct >= 99).sum())
    latency = latest.latency_ms.mean()
    loss = latest.packet_loss_pct.mean()
    uptime = latest.uptime_pct.mean()
    traffic = latest.traffic_mbps.sum()
    alert_count = len(alerts)
    anomaly_count = int(analyzed.is_anomaly.sum())
    c1,c2,c3,c4,c5,c6 = st.columns(6)
    c1.metric("Sites healthy", f"{healthy}/{len(latest)}", delta="≥ 99% uptime")
    c2.metric("Avg latency", f"{latency:.1f} ms", delta="across sites", delta_color="off")
    c3.metric("Packet loss", f"{loss:.2f}%", delta="latest sample", delta_color="inverse")
    c4.metric("Availability", f"{uptime:.3f}%", delta="latest sample")
    c5.metric("Traffic", f"{traffic:,.0f} Mbps", delta="aggregate")
    c6.metric("Alerts / anomalies", f"{alert_count} / {anomaly_count}", delta="in selected window", delta_color="inverse")

    overview, site_tab, alert_tab, ai_tab = st.tabs(["◈ Overview", "⌖ Site health", "⚑ Alerts", "✧ AI insights"])
    with overview:
        left,right=st.columns([1.7,1])
        trend=analyzed.groupby("timestamp",as_index=False).agg(bandwidth_mbps=("bandwidth_mbps","sum"),traffic_mbps=("traffic_mbps","sum"))
        with left:
            fig=go.Figure()
            fig.add_trace(go.Scatter(x=trend.timestamp,y=trend.traffic_mbps,mode="lines",name="Traffic",line=dict(color="#43d6a1",width=2),fill="tozeroy",fillcolor="rgba(67,214,161,.10)"))
            fig.add_trace(go.Scatter(x=trend.timestamp,y=trend.bandwidth_mbps,mode="lines",name="Available bandwidth",line=dict(color="#42c7f4",width=2)))
            fig.update_layout(title="Aggregate traffic & available bandwidth",height=350,template="plotly_dark",paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",margin=dict(l=10,r=10,t=48,b=10),legend=dict(orientation="h",y=1.12),yaxis_title="Mbps",hovermode="x unified")
            st.plotly_chart(fig,use_container_width=True)
        with right:
            current=latest.sort_values("utilization_pct",ascending=True)
            fig=px.bar(current,x="utilization_pct",y="site",orientation="h",color="utilization_pct",color_continuous_scale=["#43d6a1","#f7c75d","#ff726f"],title="Current capacity utilization",text=current.utilization_pct.map(lambda x:f"{x:.1f}%"))
            fig.update_layout(height=350,template="plotly_dark",paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",margin=dict(l=10,r=10,t=48,b=10),coloraxis_showscale=False,xaxis_title="Utilization (%)",yaxis_title="")
            st.plotly_chart(fig,use_container_width=True)
        l2,r2=st.columns(2)
        with l2:
            fig=px.line(analyzed,x="timestamp",y="latency_ms",color="site",title="Latency by site",color_discrete_sequence=px.colors.qualitative.Bold)
            fig.add_hline(y=80,line_dash="dash",line_color="#ff726f",annotation_text="80 ms warning")
            fig.update_layout(height=320,template="plotly_dark",paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",margin=dict(l=10,r=10,t=48,b=10),yaxis_title="ms")
            st.plotly_chart(fig,use_container_width=True)
        with r2:
            fig=px.area(analyzed,x="timestamp",y="traffic_mbps",color="site",title="Traffic mix by site",color_discrete_sequence=px.colors.qualitative.Pastel)
            fig.update_layout(height=320,template="plotly_dark",paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",margin=dict(l=10,r=10,t=48,b=10),yaxis_title="Mbps")
            st.plotly_chart(fig,use_container_width=True)
    with site_tab:
        st.markdown("#### Latest site measurements")
        display=latest[["site","bandwidth_mbps","latency_ms","packet_loss_pct","uptime_pct","traffic_mbps","utilization_pct","is_anomaly"]].sort_values("site")
        st.dataframe(display,use_container_width=True,hide_index=True,column_config={"bandwidth_mbps":st.column_config.NumberColumn("Bandwidth",format="%.1f Mbps"),"latency_ms":st.column_config.NumberColumn("Latency",format="%.1f ms"),"packet_loss_pct":st.column_config.NumberColumn("Packet loss",format="%.2f%%"),"uptime_pct":st.column_config.NumberColumn("Uptime",format="%.3f%%"),"traffic_mbps":st.column_config.NumberColumn("Traffic",format="%.1f Mbps"),"utilization_pct":st.column_config.ProgressColumn("Capacity",format="%.1f%%",min_value=0,max_value=100),"is_anomaly":"ML anomaly"})
        fig=px.scatter(analyzed,x="timestamp",y="latency_ms",color="is_anomaly",symbol="is_anomaly",hover_data=["site","packet_loss_pct","utilization_pct"],title="Isolation Forest detections",color_discrete_map={True:"#ff726f",False:"#42c7f4"})
        fig.update_layout(height=360,template="plotly_dark",paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",margin=dict(l=10,r=10,t=48,b=10),yaxis_title="Latency (ms)")
        st.plotly_chart(fig,use_container_width=True)
    with alert_tab:
        st.markdown("#### Alert events")
        if alerts.empty:
            st.success("No threshold breaches or model anomalies in the selected window.")
        else:
            alerts["timestamp"]=pd.to_datetime(alerts["timestamp"],utc=True)
            st.dataframe(alerts,use_container_width=True,hide_index=True,column_config={"timestamp":st.column_config.DatetimeColumn("Time (UTC)",format="YYYY-MM-DD HH:mm:ss"),"severity":st.column_config.TextColumn("Severity"),"value":st.column_config.NumberColumn("Value",format="%.3f")})
            st.download_button("Download alerts CSV",alerts.to_csv(index=False),file_name="isp_alerts.csv",mime="text/csv")
        st.caption("Thresholds: latency 80/150 ms · packet loss 1/3% · uptime below 99% · utilization 85/95%. ML anomalies use Isolation Forest.")
    with ai_tab:
        st.markdown("#### AI assisted operator guidance")
        st.caption("Insights combine Isolation Forest anomaly scores with transparent operational rules. Recommendations are decision support; validate them before action.")
        for insight in generate_insights(analyzed):
            icon={"critical":"🔴","warning":"🟡","success":"🟢","info":"🔵"}.get(insight["level"],"•")
            st.markdown(f"**{icon} {insight['title']}**  \n{insight['detail']}")
        st.markdown("#### Selected simulation")
        st.info(SCENARIOS.get(scenario,"Persisted telemetry may include several scenarios; Generate adds the selected one."))
        st.caption("Suggested actions do not make automated changes to network equipment.")
    st.markdown("---")
    st.caption(f"Telemetry window: {analyzed.timestamp.min().strftime('%Y-%m-%d %H:%M UTC')} — {analyzed.timestamp.max().strftime('%Y-%m-%d %H:%M UTC')} · {len(analyzed):,} simulated samples · Last generated: {st.session_state.get('generated_at','preview / session not recorded')}")
else:
    st.warning("Choose at least one site to see telemetry.")
