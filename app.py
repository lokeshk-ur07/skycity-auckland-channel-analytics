import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px

st.set_page_config(
    page_title="SkyCity Auckland | Order Channel & Market Share Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    .block-container {padding-top: 1.5rem; padding-bottom: 2rem;}
    div[data-testid="metric-container"] {
        background-color: #F8FAFC;
        border: 1px solid #E2E8F0;
        padding: 14px 18px;
        border-radius: 10px;
    }
</style>
""", unsafe_allow_html=True)

@st.cache_data
def load_data():
    for path in ["data/cleaned_skycity_auckland_restaurants.csv", "cleaned_skycity_auckland_restaurants.csv"]:
        try:
            return pd.read_csv(path)
        except FileNotFoundError:
            continue
    raise FileNotFoundError("Could not find cleaned_skycity_auckland_restaurants.csv")

df = load_data()

# --- SIDEBAR FILTERS ---
st.sidebar.title("🔍 Analytics Controls")
st.sidebar.markdown("Filter Auckland hospitality branches by geography, cuisine, segment, and channel mode.")

subregions = sorted(df["Subregion"].unique())
selected_subregions = st.sidebar.multiselect("Subregion", options=subregions, default=subregions)

cuisines = sorted(df["CuisineType"].unique())
selected_cuisines = st.sidebar.multiselect("Cuisine Type", options=cuisines, default=cuisines)

segments = sorted(df["Segment"].unique())
selected_segments = st.sidebar.multiselect("Business Segment", options=segments, default=segments)

channel_toggle = st.sidebar.radio(
    "Channel View Mode",
    options=["All Channels (4-Way)", "In-Store vs. Delivery (2-Way)"],
    index=0
)

filtered_df = df[
    (df["Subregion"].isin(selected_subregions)) &
    (df["CuisineType"].isin(selected_cuisines)) &
    (df["Segment"].isin(selected_segments))
].copy()

if filtered_df.empty:
    st.warning("No restaurants match the selected filter combination. Please adjust your sidebar filters.")
    st.stop()

# --- HEADER ---
st.title("🏙️ SkyCity Auckland Restaurants & Bars")
st.subheader("Multi-Channel Order Performance, Profitability & Market Share Analytics")
st.markdown(f"**Active Portfolio:** `{len(filtered_df):,}` branches across `{filtered_df['Subregion'].nunique()}` subregions | **Monthly Order Volume:** `{filtered_df['MonthlyOrders'].sum():,}`")

# --- TOP KPI ROW ---
tot_orders = filtered_df["MonthlyOrders"].sum()
instore_orders = filtered_df["InStoreOrders"].sum()
deliv_orders = filtered_df["TotalDeliveryOrders"].sum()
agg_orders = filtered_df["TotalAggregatorOrders"].sum()

adi_pct = (agg_orders / tot_orders) * 100
instore_ratio = (instore_orders / tot_orders) * 100
avg_div_score = filtered_df["ChannelDiversificationScore"].mean()
high_risk_count = (filtered_df["CombinedAgg70Flag"]).sum()

col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("Total Monthly Orders", f"{tot_orders:,}", f"Proj. Next Mo: {filtered_df['ProjectedNextMonthOrders'].sum():,}")
col2.metric("Aggregator Dependence (ADI)", f"{adi_pct:.1f}%", f"{agg_orders:,} UE + DD orders", delta_color="inverse")
col3.metric("In-Store Reliance Ratio", f"{instore_ratio:.1f}%", f"{instore_orders:,} walk-in orders")
col4.metric("Diversification Score", f"{avg_div_score:.1f} / 100", "Normalized 1 - HHI")
col5.metric("High-Risk Branches (≥70% Agg)", f"{high_risk_count:,}", f"{(high_risk_count/len(filtered_df)*100):.1f}% of filtered")

st.markdown("---")

# --- MODULE 1: CHANNEL MIX OVERVIEW DASHBOARD ---
st.header("1. Channel Mix & Unit Economics Overview")
c1, c2 = st.columns(2)

if channel_toggle == "All Channels (4-Way)":
    ch_summary = pd.DataFrame({
        "Channel": ["Uber Eats", "DoorDash", "Self-Delivery", "In-Store"],
        "Orders": [
            filtered_df["UberEatsOrders"].sum(),
            filtered_df["DoorDashOrders"].sum(),
            filtered_df["SelfDeliveryOrders"].sum(),
            filtered_df["InStoreOrders"].sum()
        ],
        "Revenue": [
            filtered_df["UberEatsRevenue"].sum(),
            filtered_df["DoorDashRevenue"].sum(),
            filtered_df["SelfDeliveryRevenue"].sum(),
            filtered_df["InStoreRevenue"].sum()
        ],
        "NetProfit": [
            filtered_df["UberEatsNetProfit"].sum(),
            filtered_df["DoorDashNetProfit"].sum(),
            filtered_df["SelfDeliveryNetProfit"].sum(),
            filtered_df["InStoreNetProfit"].sum()
        ]
    })
    color_map = {"Uber Eats": "#10B981", "DoorDash": "#EF4444", "Self-Delivery": "#3B82F6", "In-Store": "#1E293B"}
else:
    ch_summary = pd.DataFrame({
        "Channel": ["Total Delivery (UE + DD + SD)", "In-Store Dining"],
        "Orders": [deliv_orders, instore_orders],
        "Revenue": [
            filtered_df["UberEatsRevenue"].sum() + filtered_df["DoorDashRevenue"].sum() + filtered_df["SelfDeliveryRevenue"].sum(),
            filtered_df["InStoreRevenue"].sum()
        ],
        "NetProfit": [
            filtered_df["UberEatsNetProfit"].sum() + filtered_df["DoorDashNetProfit"].sum() + filtered_df["SelfDeliveryNetProfit"].sum(),
            filtered_df["InStoreNetProfit"].sum()
        ]
    })
    color_map = {"Total Delivery (UE + DD + SD)": "#10B981", "In-Store Dining": "#1E293B"}

ch_summary["OrderSharePct"] = (ch_summary["Orders"] / ch_summary["Orders"].sum()) * 100
ch_summary["NetMarginPct"] = (ch_summary["NetProfit"] / ch_summary["Revenue"]) * 100

with c1:
    fig_share = px.pie(
        ch_summary, names="Channel", values="Orders", hole=0.45,
        color="Channel", color_discrete_map=color_map,
        title="Order Volume Share by Channel"
    )
    fig_share.update_traces(textinfo="percent+label")
    st.plotly_chart(fig_share, use_container_width=True)

with c2:
    fig_prof = px.bar(
        ch_summary, x="Channel", y=["Revenue", "NetProfit"], barmode="group",
        title="Gross Revenue vs. Net Profit by Channel ($ NZD)",
        color_discrete_sequence=["#94A3B8", "#0F172A"]
    )
    st.plotly_chart(fig_prof, use_container_width=True)

st.dataframe(
    ch_summary.style.format({
        "Orders": "{:,.0f}",
        "Revenue": "${:,.2f}",
        "NetProfit": "${:,.2f}",
        "OrderSharePct": "{:.2f}%",
        "NetMarginPct": "{:.2f}%"
    }),
    use_container_width=True
)

# --- MODULE 2: SUBREGION-WISE CHANNEL HEATMAPS ---
st.header("2. Subregion Channel Dominance & Heatmaps")
sub_grp = filtered_df.groupby("Subregion")[["InStoreOrders", "UberEatsOrders", "DoorDashOrders", "SelfDeliveryOrders"]].sum()
sub_pct = sub_grp.div(sub_grp.sum(axis=1), axis=0) * 100
sub_pct.columns = ["In-Store (%)", "Uber Eats (%)", "DoorDash (%)", "Self-Delivery (%)"]

col_h1, col_h2 = st.columns([1.3, 1])
with col_h1:
    fig_heat = px.imshow(
        sub_pct, text_auto=".2f", aspect="auto",
        color_continuous_scale="YlGnBu",
        title="Subregion Channel Order Share Heatmap (%)"
    )
    st.plotly_chart(fig_heat, use_container_width=True)

with col_h2:
    sub_summary = filtered_df.groupby("Subregion").agg(
        Branches=("RestaurantID", "count"),
        TotalOrders=("MonthlyOrders", "sum"),
        Avg_ADI=("AggregatorDependenceIndex", "mean"),
        Avg_DivScore=("ChannelDiversificationScore", "mean"),
        NetProfit=("TotalNetProfit", "sum")
    ).reset_index()
    st.markdown("**Subregion Performance Summary**")
    st.dataframe(
        sub_summary.style.format({
            "TotalOrders": "{:,.0f}",
            "Avg_ADI": "{:.2f}%",
            "Avg_DivScore": "{:.2f}",
            "NetProfit": "${:,.2f}"
        }),
        use_container_width=True
    )

# --- MODULE 3: CUISINE & SEGMENT CHANNEL DISTRIBUTION ---
st.header("3. Cuisine Type & Business Segment Channel Patterns")
col_cs1, col_cs2 = st.columns(2)

with col_cs1:
    cui_grp = filtered_df.groupby("CuisineType")[["InStoreOrders", "UberEatsOrders", "DoorDashOrders", "SelfDeliveryOrders"]].sum()
    cui_pct = (cui_grp.div(cui_grp.sum(axis=1), axis=0) * 100).reset_index()
    cui_melt = cui_pct.melt(id_vars="CuisineType", var_name="Channel", value_name="SharePct")
    cui_melt["Channel"] = cui_melt["Channel"].str.replace("Orders", "")
    fig_cui = px.bar(
        cui_melt, x="SharePct", y="CuisineType", color="Channel", orientation="h",
        title="Channel Mix by Cuisine Type (%)",
        color_discrete_map={"InStore": "#1E293B", "UberEats": "#10B981", "DoorDash": "#EF4444", "SelfDelivery": "#3B82F6"}
    )
    st.plotly_chart(fig_cui, use_container_width=True)

with col_cs2:
    seg_grp = filtered_df.groupby("Segment")[["InStoreOrders", "UberEatsOrders", "DoorDashOrders", "SelfDeliveryOrders"]].sum()
    seg_pct = (seg_grp.div(seg_grp.sum(axis=1), axis=0) * 100).reset_index()
    seg_melt = seg_pct.melt(id_vars="Segment", var_name="Channel", value_name="SharePct")
    seg_melt["Channel"] = seg_melt["Channel"].str.replace("Orders", "")
    fig_seg = px.bar(
        seg_melt, x="Segment", y="SharePct", color="Channel", barmode="stack",
        title="Channel Distribution by Business Segment (%)",
        color_discrete_map={"InStore": "#1E293B", "UberEats": "#10B981", "DoorDash": "#EF4444", "SelfDelivery": "#3B82F6"}
    )
    st.plotly_chart(fig_seg, use_container_width=True)

# --- MODULE 4: DEPENDENCY RISK INDICATOR PANELS ---
st.header("4. Channel Dependency Risk & Diversification Matrix")
r1, r2 = st.columns([1, 1.4])

with r1:
    risk_counts = filtered_df["DependencyRiskTier"].value_counts().reset_index()
    risk_counts.columns = ["RiskTier", "Branches"]
    fig_risk = px.pie(
        risk_counts, names="RiskTier", values="Branches",
        title="Portfolio Distribution by Aggregator Risk Tier",
        color_discrete_sequence=["#F59E0B", "#EF4444", "#10B981", "#7F1D1D"]
    )
    st.plotly_chart(fig_risk, use_container_width=True)

with r2:
    fig_scatter = px.scatter(
        filtered_df, x="AggregatorDependenceIndex", y="OverallNetMarginPct",
        color="Segment", size="MonthlyOrders", hover_data=["RestaurantName", "CuisineType", "Subregion"],
        title="Aggregator Dependence (%) vs. Net Profit Margin (%)",
        labels={"AggregatorDependenceIndex": "Aggregator Dependence Index (%)", "OverallNetMarginPct": "Net Profit Margin (%)"}
    )
    fig_scatter.add_vline(x=70, line_dash="dash", line_color="red", annotation_text="70% High-Risk Threshold")
    st.plotly_chart(fig_scatter, use_container_width=True)

st.subheader("🚨 High-Dependency Watchlist (Top 25 Most Aggregator-Reliant Branches)")
watchlist = filtered_df.sort_values(by="AggregatorDependenceIndex", ascending=False)[
    ["RestaurantID", "RestaurantName", "Subregion", "CuisineType", "Segment", "MonthlyOrders",
     "AggregatorDependenceIndex", "InStoreOrderSharePct", "ChannelDiversificationScore", "TotalNetProfit"]
].head(25)
st.dataframe(watchlist, use_container_width=True)
