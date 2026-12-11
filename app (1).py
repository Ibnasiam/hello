from pathlib import Path
import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Decision-Making Under Disruption",
    layout="wide",
)


def find_dataset() -> Path | None:
    candidates = [
        Path("smart_logistics_dataset.csv"),
        Path("dashboard_data.csv"),
        Path("data/smart_logistics_dataset.csv"),
    ]
    for path in candidates:
        if path.exists():
            return path
    for csv_path in Path(".").rglob("*.csv"):
        if "logistics" in csv_path.name.lower() or "dashboard" in csv_path.name.lower():
            return csv_path
    return None


@st.cache_data
def load_data(csv_path_str: str) -> pd.DataFrame:
    df = pd.read_csv(csv_path_str)
    if "Timestamp" in df.columns:
        df["Timestamp"] = pd.to_datetime(df["Timestamp"], errors="coerce")
        df["Month"] = df["Timestamp"].dt.to_period("M").astype(str)
    if "Logistics_Delay_Reason" in df.columns:
        df["Logistics_Delay_Reason"] = df["Logistics_Delay_Reason"].fillna("Unknown")
    return df


dataset_path = find_dataset()
if dataset_path is None:
    st.error("CSV file not found in the repository. Upload `smart_logistics_dataset.csv` to your GitHub repo.")
    st.stop()

df = load_data(str(dataset_path))

st.title("Decision-Making Under Disruption: Operational Mechanisms for Systemic Optimization")
st.write(
    "Interactive view of temporal, environmental, and behavioral disruptions and how inventory and asset utilization shape shipment delays."
)

col_f1, col_f2, col_f3 = st.columns(3)
with col_f1:
    assets = ["ALL"] + sorted(df["Asset_ID"].dropna().unique().tolist()) if "Asset_ID" in df.columns else ["ALL"]
    selected_asset = st.selectbox("Asset ID", assets, index=0)
with col_f2:
    statuses = ["ALL"] + sorted(df["Shipment_Status"].dropna().unique().tolist()) if "Shipment_Status" in df.columns else ["ALL"]
    selected_status = st.selectbox("Shipment Status", statuses, index=0)
with col_f3:
    traffics = ["ALL"] + sorted(df["Traffic_Status"].dropna().unique().tolist()) if "Traffic_Status" in df.columns else ["ALL"]
    selected_traffic = st.selectbox("Traffic Status", traffics, index=0)

filtered_df = df.copy()
if selected_asset != "ALL":
    filtered_df = filtered_df[filtered_df["Asset_ID"] == selected_asset]
if selected_status != "ALL":
    filtered_df = filtered_df[filtered_df["Shipment_Status"] == selected_status]
if selected_traffic != "ALL":
    filtered_df = filtered_df[filtered_df["Traffic_Status"] == selected_traffic]

total_shipments = len(filtered_df)
delayed_count = int(filtered_df["Logistics_Delay"].sum()) if "Logistics_Delay" in filtered_df.columns and total_shipments > 0 else 0
delay_rate = f"{(delayed_count / total_shipments * 100):.1f}%" if total_shipments > 0 else "0.0%"
avg_wait = f"{filtered_df['Waiting_Time'].mean():.1f} min" if "Waiting_Time" in filtered_df.columns and total_shipments > 0 else "0.0 min"

m1, m2, m3, m4 = st.columns(4)
m1.metric("Total Shipments", f"{total_shipments:,}")
m2.metric("Delayed Shipments", f"{delayed_count:,}")
m3.metric("Delay Rate", delay_rate)
m4.metric("Avg Waiting Time", avg_wait)

if total_shipments == 0:
    st.warning("No rows match these filter choices. Reset one of the filters.")
    st.stop()

chart_left, chart_right = st.columns(2)

with chart_left:
    st.subheader("Delay Causes Analysis")
    reason_df = filtered_df[filtered_df["Logistics_Delay_Reason"] != "Unknown"]
    if len(reason_df) > 0:
        reason_counts = (
            reason_df["Logistics_Delay_Reason"]
            .value_counts()
            .reset_index()
        )
        reason_counts.columns = ["Logistics_Delay_Reason", "Count"]
        bar_reasons = (
            alt.Chart(reason_counts)
            .mark_bar(color="#d97706")
            .encode(
                x=alt.X("Logistics_Delay_Reason:N", title="Delay Reason", sort="-y"),
                y=alt.Y("Count:Q", title="Shipments"),
                tooltip=["Logistics_Delay_Reason", "Count"],
            )
            .properties(height=320)
        )
        st.altair_chart(bar_reasons, use_container_width=True)
    else:
        st.info("No labeled delay reasons in the current selection.")

with chart_right:
    st.subheader("Delay Rate by Traffic Status")
    if "Traffic_Status" in filtered_df.columns and "Logistics_Delay" in filtered_df.columns:
        traffic_agg = (
            filtered_df.groupby("Traffic_Status", as_index=False)
            .agg(
                Shipments=("Logistics_Delay", "count"),
                Delayed=("Logistics_Delay", "sum"),
                Avg_Wait=("Waiting_Time", "mean"),
            )
        )
        traffic_agg["Delay_Rate_Pct"] = (traffic_agg["Delayed"] / traffic_agg["Shipments"] * 100).round(1)
        bar_traffic = (
            alt.Chart(traffic_agg)
            .mark_bar(color="#ea580c")
            .encode(
                x=alt.X("Traffic_Status:N", title="Traffic Status"),
                y=alt.Y("Delay_Rate_Pct:Q", title="Delay Rate (%)"),
                tooltip=["Traffic_Status", "Shipments", "Delayed", "Delay_Rate_Pct"],
            )
            .properties(height=320)
        )
        st.altair_chart(bar_traffic, use_container_width=True)

st.subheader("Inventory Level vs. Demand Forecast")
scatter_chart = (
    alt.Chart(filtered_df)
    .mark_circle(opacity=0.75)
    .encode(
        x=alt.X("Inventory_Level:Q", title="Inventory Level"),
        y=alt.Y("Demand_Forecast:Q", title="Demand Forecast"),
        color=alt.Color("Shipment_Status:N", title="Shipment Status"),
        size=alt.Size("Waiting_Time:Q", title="Waiting Time (min)", scale=alt.Scale(range=[40, 360])),
        tooltip=[
            "Asset_ID",
            "Shipment_Status",
            "Traffic_Status",
            "Inventory_Level",
            "Demand_Forecast",
            "Waiting_Time",
            "Asset_Utilization",
        ],
    )
    .properties(height=360)
)
st.altair_chart(scatter_chart, use_container_width=True)

st.subheader("Operational Buffer & Utilization What-If Check")
s1, s2 = st.columns(2)
with s1:
    extra_buffer = st.slider("Safety Inventory Buffer (+units)", min_value=0, max_value=200, value=50, step=10)
with s2:
    max_util = st.slider("Target Asset Utilization Cap (%)", min_value=60, max_value=100, value=85, step=5)

sim_view = filtered_df[["Asset_ID", "Inventory_Level", "Demand_Forecast", "Asset_Utilization", "Waiting_Time", "Logistics_Delay"]].copy()
sim_view["Buffered_Inventory"] = sim_view["Inventory_Level"] + extra_buffer
sim_view["Capped_Utilization"] = np.minimum(sim_view["Asset_Utilization"], float(max_util))
st.dataframe(sim_view.head(25), use_container_width=True)
