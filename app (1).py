import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="Decision-Making Under Disruption",
    layout="wide",
)

# Clean warm/neutral palette (avoids navy and green)
COLOR_MAP = {
    "Delayed": "#c2410c",
    "Delivered": "#2563eb",
    "In Transit": "#d97706",
    "Weather": "#0284c7",
    "Traffic": "#dc2626",
    "Mechanical Failure": "#7c3aed",
    "Unknown": "#64748b",
}


@st.cache_data
def load_data(file_path: str = "smart_logistics_dataset.csv") -> pd.DataFrame:
    df = pd.read_csv(file_path)
    df["Timestamp"] = pd.to_datetime(df["Timestamp"], errors="coerce")
    df["Logistics_Delay_Reason"] = df["Logistics_Delay_Reason"].fillna("Unknown")
    return df


try:
    df = load_data("smart_logistics_dataset.csv")
except FileNotFoundError:
    st.error("Could not find `smart_logistics_dataset.csv` in the repository root.")
    st.stop()

st.title("Decision-Making Under Disruption: Operational Mechanisms for Systemic Optimization")
st.caption("Interactive analysis of temporal, environmental, and behavioral disruptions alongside inventory and asset utilization levers.")

# Filters in the main workspace for a clean layout
f1, f2, f3 = st.columns(3)
with f1:
    asset_options = ["ALL"] + sorted(df["Asset_ID"].dropna().unique().tolist())
    selected_asset = st.selectbox("Select Asset ID", asset_options, index=0)
with f2:
    status_options = ["ALL"] + sorted(df["Shipment_Status"].dropna().unique().tolist())
    selected_status = st.selectbox("Select Shipment Status", status_options, index=0)
with f3:
    traffic_options = ["ALL"] + sorted(df["Traffic_Status"].dropna().unique().tolist())
    selected_traffic = st.selectbox("Select Traffic Status", traffic_options, index=0)

filtered_df = df.copy()
if selected_asset != "ALL":
    filtered_df = filtered_df[filtered_df["Asset_ID"] == selected_asset]
if selected_status != "ALL":
    filtered_df = filtered_df[filtered_df["Shipment_Status"] == selected_status]
if selected_traffic != "ALL":
    filtered_df = filtered_df[filtered_df["Traffic_Status"] == selected_traffic]

total_shipments = len(filtered_df)
delayed_shipments = int(filtered_df["Logistics_Delay"].sum()) if total_shipments > 0 else 0
delay_rate = f"{(delayed_shipments / total_shipments * 100):.1f}%" if total_shipments > 0 else "0.0%"
avg_wait = f"{filtered_df['Waiting_Time'].mean():.1f} min" if total_shipments > 0 else "0.0 min"

k1, k2, k3, k4 = st.columns(4)
k1.metric("Total Shipments", f"{total_shipments:,}")
k2.metric("Delayed Count", f"{delayed_shipments:,}")
k3.metric("Delay Rate", delay_rate)
k4.metric("Avg Waiting Time", avg_wait)

if total_shipments == 0:
    st.warning("No records match the selected filter combination.")
    st.stop()

c1, c2 = st.columns(2)

with c1:
    reason_df = filtered_df[filtered_df["Logistics_Delay_Reason"] != "Unknown"]
    if len(reason_df) > 0:
        reason_counts = (
            reason_df["Logistics_Delay_Reason"]
            .value_counts()
            .reset_index(name="Count")
            .rename(columns={"index": "Logistics_Delay_Reason"})
        )
        fig_reasons = px.bar(
            reason_counts,
            x="Logistics_Delay_Reason",
            y="Count",
            color="Logistics_Delay_Reason",
            color_discrete_map=COLOR_MAP,
            title="Delay Causes Analysis",
            template="plotly_white",
        )
        fig_reasons.update_layout(showlegend=False, margin=dict(l=20, r=20, t=45, b=20))
    else:
        fig_reasons = px.bar(title="Delay Causes Analysis (No known delay reasons in filter)", template="plotly_white")
    st.plotly_chart(fig_reasons, use_container_width=True)

with c2:
    fig_util = px.box(
        filtered_df,
        y="Asset_Utilization",
        color_discrete_sequence=["#d97706"],
        title="Asset Utilization Profile",
        template="plotly_white",
    )
    fig_util.update_layout(margin=dict(l=20, r=20, t=45, b=20))
    st.plotly_chart(fig_util, use_container_width=True)

fig_scatter = px.scatter(
    filtered_df,
    x="Inventory_Level",
    y="Demand_Forecast",
    color="Shipment_Status",
    color_discrete_map=COLOR_MAP,
    size="Waiting_Time",
    hover_data=["Asset_ID", "Traffic_Status", "Logistics_Delay_Reason", "Asset_Utilization"],
    title="Inventory Level vs Demand Forecast",
    template="plotly_white",
)
fig_scatter.update_layout(margin=dict(l=20, r=20, t=45, b=20))
st.plotly_chart(fig_scatter, use_container_width=True)
