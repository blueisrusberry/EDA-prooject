"""
NYC TRANSIT INTELLIGENCE
MTA Subway Hourly Ridership Data Warehouse & Passenger Demand Analytics (2020-2024)
Professional Multi-Page Urban Mobility Analytics Dashboard
"""

import os
import sys
import datetime
import pandas as pd
import numpy as np
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from dotenv import load_dotenv

load_dotenv()

# =============================================================================
# STREAMLIT CONFIGURATION & CUSTOM STYLING
# =============================================================================
st.set_page_config(
    page_title="NYC Transit Intelligence | MTA Subway DW",
    page_icon="🚇",
    layout="wide",
    initial_sidebar_state="expanded"
)

CUSTOM_CSS = """
<style>
    /* Dark Navy & Sleek Urban Mobility Theme */
    .stApp {
        background-color: #0d1322;
        color: #e0e6ed;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    }
    
    /* Top Header Bar */
    .main-header {
        background: linear-gradient(135deg, #101c36 0%, #172a4d 100%);
        border: 1px solid #1f365d;
        border-radius: 12px;
        padding: 22px 28px;
        margin-bottom: 24px;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.3);
    }
    .main-header h1 {
        color: #ffffff;
        font-size: 26px;
        font-weight: 700;
        letter-spacing: -0.5px;
        margin: 0;
        display: flex;
        align-items: center;
        gap: 12px;
    }
    .main-header p {
        color: #8da4c4;
        font-size: 14px;
        margin-top: 6px;
        margin-bottom: 0;
    }
    .credit-tag {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 4px 12px;
        border-radius: 6px;
        font-size: 12px;
        font-weight: 500;
        margin-right: 8px;
        margin-top: 10px;
    }
    .credit-tag-blue {
        background-color: rgba(0, 180, 216, 0.15);
        border: 1px solid #00b4d8;
        color: #90e0ef;
    }
    .credit-tag-orange {
        background-color: rgba(247, 127, 0, 0.15);
        border: 1px solid #f77f00;
        color: #fcbf49;
    }

    /* KPI Cards */
    .kpi-container {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
        gap: 16px;
        margin-bottom: 24px;
    }
    .kpi-card {
        background-color: #14223d;
        border: 1px solid #20355c;
        border-radius: 10px;
        padding: 16px 20px;
        box-shadow: 0 2px 10px rgba(0,0,0,0.2);
        transition: transform 0.2s ease, border-color 0.2s ease;
        min-width: 0;
        overflow: hidden;
    }
    .kpi-card:hover {
        transform: translateY(-2px);
        border-color: #00b4d8;
    }
    .kpi-label {
        font-size: 12px;
        color: #8da4c4;
        text-transform: uppercase;
        letter-spacing: 0.8px;
        font-weight: 600;
        margin-bottom: 6px;
    }
    .kpi-value {
        font-size: 24px;
        color: #00b4d8;
        font-weight: 700;
        margin-bottom: 4px;
    }
    .kpi-subtext {
        font-size: 11px;
        color: #728ba8;
    }
    .kpi-badge-orange {
        background-color: rgba(247, 127, 0, 0.2);
        color: #f77f00;
        padding: 2px 8px;
        border-radius: 6px;
        font-weight: 600;
        font-size: 11px;
    }

    /* Plotly Card Surface */
    .chart-card {
        background-color: #14223d;
        border: 1px solid #1f365d;
        border-radius: 10px;
        padding: 18px;
        margin-bottom: 20px;
    }

    /* Sidebar Navigation */
    section[data-testid="stSidebar"] {
        background-color: #090e1a !important;
        border-right: 1px solid #172540;
    }
    section[data-testid="stSidebar"] .stRadio label {
        color: #cbd5e1 !important;
        font-size: 14px;
        font-weight: 500;
    }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# =============================================================================
# DATA ACCESS & CACHING LAYER
# =============================================================================
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIGURES_DIR = os.path.join(BASE_DIR, "outputs", "figures")

@st.cache_data(ttl=3600)
def load_transit_data():
    base_dir = BASE_DIR
    export_dir = os.path.join(base_dir, "outputs", "powerbi_exports")
    curated_parquet = os.path.join(base_dir, "data", "curated", "mta_ridership_curated.parquet")
    curated_csv = os.path.join(base_dir, "data", "curated", "mta_ridership_curated.csv")
    fact_hourly_path = os.path.join(export_dir, "fact_hourly_ridership.csv")

    # 1. Prefer curated parquet if available (pre-denormalized, high-speed, zero join overhead)
    if os.path.exists(curated_parquet):
        return pd.read_parquet(curated_parquet)
    elif os.path.exists(curated_csv):
        return pd.read_csv(curated_csv, low_memory=False)

    # 2. Seamless fallback: reconstruct from exported star schema tables with conflict-free joins
    elif os.path.exists(fact_hourly_path):
        fact_hourly = pd.read_csv(fact_hourly_path)
        dim_station = pd.read_csv(os.path.join(export_dir, "dim_station.csv"))
        dim_date = pd.read_csv(os.path.join(export_dir, "dim_date.csv"))
        dim_time = pd.read_csv(os.path.join(export_dir, "dim_time.csv"))
        dim_borough = pd.read_csv(os.path.join(export_dir, "dim_borough.csv"))
        dim_payment = pd.read_csv(os.path.join(export_dir, "dim_payment_method.csv"))
        dim_fare = pd.read_csv(os.path.join(export_dir, "dim_fare_category.csv"))

        # Drop audit columns and duplicate keys across tables before merging
        dim_date = dim_date.drop(columns=["batch_id", "load_timestamp"], errors="ignore")
        dim_time = dim_time.drop(columns=["batch_id", "load_timestamp"], errors="ignore")
        dim_station = dim_station.drop(columns=["batch_id", "load_timestamp", "StationComplexID"], errors="ignore")
        dim_borough = dim_borough.drop(columns=["batch_id", "load_timestamp"], errors="ignore")
        dim_payment = dim_payment.drop(columns=["batch_id", "load_timestamp"], errors="ignore")
        dim_fare = dim_fare.drop(columns=["batch_id", "load_timestamp"], errors="ignore")
        fact_hourly = fact_hourly.drop(columns=["batch_id", "load_timestamp"], errors="ignore")

        # Build denormalized analytical view for fast filtering
        merged = fact_hourly.merge(dim_date, on="DateKey", how="left")
        merged = merged.merge(dim_time, on="TimeKey", how="left")
        merged = merged.merge(dim_station, on="StationKey", how="left")
        merged = merged.merge(dim_borough, on="BoroughKey", how="left")
        merged = merged.merge(dim_payment, on="PaymentMethodKey", how="left")
        merged = merged.merge(dim_fare, on="FareCategoryKey", how="left")

        if "transit_timestamp" not in merged.columns and "FullDate" in merged.columns and "Hour" in merged.columns:
            merged["transit_timestamp"] = merged["FullDate"].astype(str) + " " + merged["Hour"].astype(str).str.zfill(2) + ":00:00"
        return merged
    else:
        raise FileNotFoundError("No transit warehouse data found. Run ETL pipeline first.")

@st.cache_data(ttl=3600)
def load_ml_metrics():
    base_dir = BASE_DIR
    reg_path = os.path.join(base_dir, "outputs", "results", "regression_metrics.csv")
    clust_path = os.path.join(base_dir, "outputs", "results", "clustering_metrics.csv")
    assoc_path = os.path.join(base_dir, "outputs", "tables", "association_rules_table.csv")
    
    reg_df = pd.read_csv(reg_path) if os.path.exists(reg_path) else pd.DataFrame()
    clust_df = pd.read_csv(clust_path) if os.path.exists(clust_path) else pd.DataFrame()
    assoc_df = pd.read_csv(assoc_path) if os.path.exists(assoc_path) else pd.DataFrame()
    return reg_df, clust_df, assoc_df

df_master = load_transit_data()
reg_metrics, cluster_data, assoc_rules = load_ml_metrics()

# Bidirectional normalization of common column names
col_mapping = {
    "Ridership": "ridership",
    "Transfers": "transfers",
    "Year": "year",
    "Quarter": "quarter",
    "Month": "month",
    "MonthName": "month_name",
    "DayName": "day_name",
    "DayOfWeek": "day_of_week",
    "Hour": "hour",
    "IsWeekend": "is_weekend",
    "IsPeakHour": "is_peak_hour",
    "TimePeriod": "time_period",
    "BoroughName": "borough",
    "StationComplex": "station_complex",
    "StationComplexID": "station_complex_id",
    "PaymentMethod": "payment_method",
    "FareClassCategory": "fare_class_category",
    "Latitude": "latitude",
    "Longitude": "longitude"
}
for c1, c2 in list(col_mapping.items()):
    if c1 in df_master.columns and c2 not in df_master.columns:
        df_master[c2] = df_master[c1]
    elif c2 in df_master.columns and c1 not in df_master.columns:
        df_master[c1] = df_master[c2]

# =============================================================================
# SIDEBAR NAVIGATION & GLOBAL FILTERS
# =============================================================================
with st.sidebar:
    st.markdown("### 🚇 NYC Transit Intelligence")
    st.markdown("<span style='color:#00b4d8; font-size:12px; font-weight:600;'>MTA Subway Data Warehouse</span>", unsafe_allow_html=True)
    st.markdown("---")
    
    pages = [
        "1. Transit Overview",
        "2. Passenger Demand",
        "3. Station Intelligence",
        "4. Borough Analytics",
        "5. Fare & Payment Analytics",
        "6. Demand Forecasting",
        "7. Data Explorer"
    ]
    selected_page = st.radio("Analytics Navigation", pages, index=0)
    st.markdown("---")

    # Academic Project Team & Mentor Attribution Card
    st.markdown("""
    <div style="background: linear-gradient(135deg, #101c36 0%, #172a4d 100%); border: 1px solid #1f365d; border-radius: 10px; padding: 14px 16px; margin-bottom: 16px; box-shadow: 0 4px 14px rgba(0,0,0,0.3);">
        <div style="font-size: 11px; text-transform: uppercase; letter-spacing: 0.8px; color: #00b4d8; font-weight: 700; margin-bottom: 8px; display: flex; align-items: center; gap: 6px;">
            <span>🎓</span> PROJECT CREDITS
        </div>
        <div style="margin-bottom: 8px;">
            <div style="color: #ffffff; font-weight: 600; font-size: 13px;">Soham Chaudhary</div>
            <div style="color: #94a3b8; font-size: 11px;">PRN: 202401040320</div>
        </div>
        <div style="margin-bottom: 10px;">
            <div style="color: #ffffff; font-weight: 600; font-size: 13px;">Ritesh Patil</div>
            <div style="color: #94a3b8; font-size: 11px;">PRN: 202401040314</div>
        </div>
        <div style="border-top: 1px solid #20355c; padding-top: 8px;">
            <div style="font-size: 10px; text-transform: uppercase; letter-spacing: 0.8px; color: #f77f00; font-weight: 700; margin-bottom: 2px;">
                PROJECT MENTOR
            </div>
            <div style="color: #ffffff; font-weight: 600; font-size: 12px;">
                Mrs. Shubhangi Kale
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("<div style='font-size:11px; color:#64748b; line-height:1.5;'>Data Source: MTA NY Open Data Portal<br>Temporal Span: 2020–2024<br>Grain: Hourly Turnstile Entries</div>", unsafe_allow_html=True)

# Helper function to plot styled Plotly figures with guaranteed non-overlapping layout
def apply_theme(fig, height=400, legend_pos="bottom"):
    """
    Applies consistent Dark Navy theme to Plotly charts.
    legend_pos: 'bottom' (centered below chart), 'right', 'top', or None (no legend)
    """
    layout_update = dict(
        template="plotly_dark",
        paper_bgcolor="#14223d",
        plot_bgcolor="#14223d",
        font=dict(color="#cbd5e1", size=11, family="-apple-system, BlinkMacSystemFont, Segoe UI, Roboto"),
        title=dict(
            font=dict(size=14, color="#ffffff"),
            x=0.02,
            xanchor="left",
            y=0.96,
            yanchor="top"
        ),
        height=height
    )

    if legend_pos == "bottom":
        layout_update["margin"] = dict(l=40, r=30, t=55, b=65)
        layout_update["showlegend"] = True
        layout_update["legend"] = dict(
            orientation="h",
            yanchor="top",
            y=-0.14,
            xanchor="center",
            x=0.5,
            font=dict(size=10, color="#cbd5e1"),
            title=None
        )
    elif legend_pos == "right":
        layout_update["margin"] = dict(l=40, r=40, t=55, b=40)
        layout_update["showlegend"] = True
        layout_update["legend"] = dict(
            orientation="v",
            yanchor="middle",
            y=0.5,
            xanchor="left",
            x=1.02,
            font=dict(size=11, color="#cbd5e1"),
            title=None
        )
    elif legend_pos == "top":
        layout_update["margin"] = dict(l=40, r=40, t=75, b=40)
        layout_update["showlegend"] = True
        layout_update["legend"] = dict(
            orientation="h",
            yanchor="bottom",
            y=1.05,
            xanchor="right",
            x=1,
            font=dict(size=10, color="#cbd5e1"),
            title=None
        )
    elif legend_pos is None or legend_pos == "none":
        layout_update["margin"] = dict(l=40, r=30, t=55, b=40)
        layout_update["showlegend"] = False

    fig.update_layout(**layout_update)
    return fig

# =============================================================================
# PAGE 1: TRANSIT OVERVIEW
# =============================================================================
if selected_page == "1. Transit Overview":
    st.markdown("""
    <div class="main-header">
        <h1>🚇 NYC Transit Intelligence: System-Wide Overview</h1>
        <p>Macro Operational Key Performance Indicators & Long-Term Subway Ridership Trajectory (2020–2024)</p>
        <div style="display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px;">
            <span class="credit-tag credit-tag-blue">👨‍🎓 <b>Students:</b> Soham Chaudhary (202401040320) &amp; Ritesh Patil (202401040314)</span>
            <span class="credit-tag credit-tag-orange">👩‍🏫 <b>Project Mentor:</b> Mrs. Shubhangi Kale</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Compute System KPIs
    tot_ridership = df_master["ridership"].sum()
    tot_transfers = df_master["transfers"].sum()
    station_count = df_master["station_complex_id"].nunique()
    busiest_borough = df_master.groupby("borough")["ridership"].sum().idxmax()
    busiest_hour = df_master.groupby("hour")["ridership"].sum().idxmax()
    top_payment = df_master.groupby("payment_method")["ridership"].sum().idxmax()
    transfer_pct = (tot_transfers / max(tot_ridership, 1)) * 100

    # Responsive KPI Container
    st.markdown(f"""
    <div class="kpi-container">
        <div class="kpi-card">
            <div class="kpi-label">Total Ridership</div>
            <div class="kpi-value">{tot_ridership:,.0f}</div>
            <div class="kpi-subtext">Cumulative Passenger Entries</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-label">Transfers Rate</div>
            <div class="kpi-value">{transfer_pct:.1f}%</div>
            <div class="kpi-subtext">{tot_transfers:,.0f} Transfer Entries</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-label">Station Complexes</div>
            <div class="kpi-value">{station_count}</div>
            <div class="kpi-subtext">Active Subway Complexes</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-label">Busiest Borough</div>
            <div class="kpi-value" style="font-size:22px;">{busiest_borough}</div>
            <div class="kpi-subtext">Highest Passenger Demand</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-label">Peak Demand Hour</div>
            <div class="kpi-value">{busiest_hour:02d}:00</div>
            <div class="kpi-subtext"><span class="kpi-badge-orange">Evening Rush Apex</span></div>
        </div>
        <div class="kpi-card">
            <div class="kpi-label">Primary Fare Media</div>
            <div class="kpi-value" style="font-size:22px;">{top_payment}</div>
            <div class="kpi-subtext">Most Used Payment Method</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    c1, c2 = st.columns([6, 6])
    
    with c1:
        # Annual trend
        trend_df = df_master.groupby("year")["ridership"].sum().reset_index()
        fig_trend = px.bar(
            trend_df, x="year", y="ridership",
            title="Multi-Year Subway Ridership Trajectory (2020–2024)",
            color="ridership", color_continuous_scale="Viridis",
            labels={"year": "Year", "ridership": "Total Passenger Entries"}
        )
        st.plotly_chart(apply_theme(fig_trend, height=380, legend_pos=None), use_container_width=True)

    with c2:
        # Borough distribution (non-overlapping donut chart with centered bottom legend)
        borough_df = df_master.groupby("borough")["ridership"].sum().reset_index()
        fig_borough = px.pie(
            borough_df, names="borough", values="ridership",
            title="Passenger Ridership Distribution Across NYC Boroughs",
            color_discrete_sequence=["#00b4d8", "#0077b6", "#2a9d8f", "#e76f51", "#90e0ef"],
            hole=0.45
        )
        fig_borough.update_traces(
            textposition='inside',
            textinfo='percent',
            hovertemplate='<b>%{label}</b><br>Ridership: %{value:,.0f}<br>Share: %{percent}<extra></extra>'
        )
        st.plotly_chart(apply_theme(fig_borough, height=380, legend_pos="bottom"), use_container_width=True)

    c3, c4 = st.columns([6, 6])
    with c3:
        # Top 10 Busiest Stations
        top10 = df_master.groupby(["station_complex", "borough"])["ridership"].sum().reset_index()
        top10 = top10.sort_values("ridership", ascending=True).tail(10)
        fig_top = px.bar(
            top10, y="station_complex", x="ridership", orientation="h",
            color="borough", title="Top 10 Busiest Station Complexes (Overall Volume)",
            labels={"station_complex": "Station Complex", "ridership": "Total Entries"}
        )
        st.plotly_chart(apply_theme(fig_top, height=400, legend_pos="bottom"), use_container_width=True)

    with c4:
        # Weekday vs Weekend Comparison
        w_df = df_master.groupby("is_weekend")["ridership"].sum().reset_index()
        w_df["DayType"] = w_df["is_weekend"].map({0: "Weekday Commuting", 1: "Weekend Leisure"})
        fig_w = px.bar(
            w_df, x="DayType", y="ridership", color="DayType",
            color_discrete_map={"Weekday Commuting": "#0077b6", "Weekend Leisure": "#f77f00"},
            title="Weekday vs Weekend Ridership Comparison",
            labels={"DayType": "Day Category", "ridership": "Total Passenger Entries"}
        )
        st.plotly_chart(apply_theme(fig_w, height=400, legend_pos="bottom"), use_container_width=True)

# =============================================================================
# PAGE 2: PASSENGER DEMAND
# =============================================================================
elif selected_page == "2. Passenger Demand":
    st.markdown("""
    <div class="main-header">
        <h1>⏱️ Passenger Demand Dynamics & Peak Analysis</h1>
        <p>Diurnal Commuting Patterns, Rush-Hour Surge Profiles & Temporal Seasonality</p>
    </div>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    with col1:
        # Hourly Demand Curve
        h_df = df_master.groupby(["hour", "is_weekend"])["ridership"].sum().reset_index()
        h_df["DayType"] = h_df["is_weekend"].map({0: "Weekday", 1: "Weekend"})
        fig_hourly = px.line(
            h_df, x="hour", y="ridership", color="DayType", markers=True,
            title="Hourly Passenger Volume: Weekday vs Weekend Diurnal Curve",
            color_discrete_map={"Weekday": "#00b4d8", "Weekend": "#f77f00"},
            labels={"hour": "Hour of Day (00:00 to 23:00)", "ridership": "Passenger Entries"}
        )
        st.plotly_chart(apply_theme(fig_hourly, height=400, legend_pos="bottom"), use_container_width=True)

    with col2:
        # Morning vs Evening Peak Comparison
        peak_df = df_master.groupby("time_period")["ridership"].sum().reset_index()
        fig_period = px.bar(
            peak_df, x="time_period", y="ridership", color="time_period",
            title="Subway Passenger Entries by Operational Transit Period",
            color_discrete_sequence=px.colors.sequential.Teal,
            labels={"time_period": "Operational Time Period", "ridership": "Total Entries"}
        )
        st.plotly_chart(apply_theme(fig_period, height=400, legend_pos=None), use_container_width=True)

    # Hourly Heatmap (Day of Week x Hour)
    st.markdown("### 🗓️ System-Wide Commuting Heatmap (Day of Week vs Hour)")
    dow_names = {1: "Mon", 2: "Tue", 3: "Wed", 4: "Thu", 5: "Fri", 6: "Sat", 7: "Sun"}
    heat_df = df_master.groupby(["day_of_week", "hour"])["ridership"].sum().reset_index()
    heat_df["Day"] = heat_df["day_of_week"].map(dow_names)
    heat_pivot = heat_df.pivot(index="Day", columns="hour", values="ridership").reindex(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])
    
    fig_heat = px.imshow(
        heat_pivot, aspect="auto", color_continuous_scale="Tealgrn",
        labels=dict(x="Hour of Day", y="Day of Week", color="Passenger Volume"),
        title="Hourly Congestion Heatmap Across Days of the Week"
    )
    st.plotly_chart(apply_theme(fig_heat, height=380, legend_pos=None), use_container_width=True)

# =============================================================================
# PAGE 3: STATION INTELLIGENCE
# =============================================================================
elif selected_page == "3. Station Intelligence":
    st.markdown("""
    <div class="main-header">
        <h1>📍 Station Complex Intelligence & Spatial Mapping</h1>
        <p>Station Ranking, Granular Search, Hourly Load Profiles & Geospatial Network Distribution</p>
    </div>
    """, unsafe_allow_html=True)

    # Station search
    all_stations = sorted(list(df_master["station_complex"].dropna().unique()))
    selected_station = st.selectbox("Search & Select Station Complex:", all_stations, index=0)

    st_sub = df_master[df_master["station_complex"] == selected_station]
    st_vol = st_sub["ridership"].sum()
    st_trans = st_sub["transfers"].sum()
    st_boro = st_sub["borough"].iloc[0] if not st_sub.empty else "N/A"
    st_peak = st_sub.groupby("hour")["ridership"].sum().idxmax() if not st_sub.empty else 0

    m1, m2, m3, m4 = st.columns(4)
    with m1:
        st.metric("Total Station Ridership", f"{st_vol:,.0f}")
    with m2:
        st.metric("Station Transfers", f"{st_trans:,.0f}")
    with m3:
        st.metric("Borough", st_boro)
    with m4:
        st.metric("Peak Hour", f"{st_peak:02d}:00")

    col_map, col_profile = st.columns([6, 6])
    with col_map:
        # Station Map
        st_coords = df_master.groupby(["station_complex", "borough"]).agg({
            "latitude": "first",
            "longitude": "first",
            "ridership": "sum"
        }).reset_index().dropna(subset=["latitude", "longitude"])
        
        fig_map = px.scatter(
            st_coords, x="longitude", y="latitude", size="ridership",
            color="borough", hover_name="station_complex",
            title="NYC Subway Station Network Coordinates & Demand Density",
            color_discrete_sequence=["#00b4d8", "#0077b6", "#2a9d8f", "#e76f51"]
        )
        st.plotly_chart(apply_theme(fig_map, height=480, legend_pos="bottom"), use_container_width=True)

    with col_profile:
        # Station hourly profile
        st_hourly = st_sub.groupby("hour")["ridership"].sum().reset_index()
        fig_st_h = px.bar(
            st_hourly, x="hour", y="ridership",
            title=f"Hourly Passenger Entry Profile: {selected_station}",
            color="ridership", color_continuous_scale="Teal",
            labels={"hour": "Hour of Day", "ridership": "Entries"}
        )
        st.plotly_chart(apply_theme(fig_st_h, height=480, legend_pos=None), use_container_width=True)

    # Top & Bottom 10 Comparison
    tb1, tb2 = st.columns(2)
    with tb1:
        top10 = df_master.groupby("station_complex")["ridership"].sum().nlargest(10).reset_index()
        fig_top10 = px.bar(top10, x="ridership", y="station_complex", orientation="h", title="Top 10 Busiest Station Complexes", color_discrete_sequence=["#00a896"])
        st.plotly_chart(apply_theme(fig_top10, height=360, legend_pos=None), use_container_width=True)
    with tb2:
        bot10 = df_master.groupby("station_complex")["ridership"].sum().nsmallest(10).reset_index()
        fig_bot10 = px.bar(bot10, x="ridership", y="station_complex", orientation="h", title="Bottom 10 Lowest Volume Station Complexes", color_discrete_sequence=["#e63946"])
        st.plotly_chart(apply_theme(fig_bot10, height=360, legend_pos=None), use_container_width=True)

# =============================================================================
# PAGE 4: BOROUGH ANALYTICS
# =============================================================================
elif selected_page == "4. Borough Analytics":
    st.markdown("""
    <div class="main-header">
        <h1>🏙️ Borough Transit Dynamics</h1>
        <p>Comparative Mobility Profiles: Bronx, Brooklyn, Manhattan, Queens</p>
    </div>
    """, unsafe_allow_html=True)

    b_totals = df_master.groupby("borough").agg({
        "ridership": "sum",
        "transfers": "sum",
        "station_complex_id": "nunique"
    }).reset_index().rename(columns={"station_complex_id": "ActiveStations"})
    
    b_totals["RidershipPerStation"] = (b_totals["ridership"] / b_totals["ActiveStations"]).round(0)
    
    col1, col2 = st.columns(2)
    with col1:
        fig_b_bar = px.bar(
            b_totals, x="borough", y="ridership", color="borough",
            title="Total Subway Ridership Volume by NYC Borough",
            labels={"borough": "Borough", "ridership": "Passenger Entries"}
        )
        st.plotly_chart(apply_theme(fig_b_bar, height=400, legend_pos=None), use_container_width=True)

    with col2:
        fig_b_dens = px.bar(
            b_totals, x="borough", y="RidershipPerStation", color="borough",
            title="Average Demand Intensity per Station Complex",
            labels={"borough": "Borough", "RidershipPerStation": "Entries / Station"}
        )
        st.plotly_chart(apply_theme(fig_b_dens, height=400, legend_pos=None), use_container_width=True)

    # Borough Hourly Demand
    b_hourly = df_master.groupby(["hour", "borough"])["ridership"].sum().reset_index()
    fig_bh = px.line(
        b_hourly, x="hour", y="ridership", color="borough",
        title="Diurnal Hourly Demand Profiles Across Boroughs",
        markers=True, labels={"hour": "Hour of Day", "ridership": "Entries"}
    )
    st.plotly_chart(apply_theme(fig_bh, height=440, legend_pos="bottom"), use_container_width=True)

# =============================================================================
# PAGE 5: FARE AND PAYMENT ANALYTICS
# =============================================================================
elif selected_page == "5. Fare & Payment Analytics":
    st.markdown("""
    <div class="main-header">
        <h1>💳 Fare Media & Payment Adoption Analytics</h1>
        <p>The OMNY Contactless Revolution vs Legacy MetroCard & Fare Class Distributions</p>
    </div>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    with col1:
        # Payment Method Trends Over Time
        pay_trend = df_master.groupby(["year", "payment_method"])["ridership"].sum().reset_index()
        fig_pay = px.bar(
            pay_trend, x="year", y="ridership", color="payment_method",
            barmode="group", title="Annual Payment Volume: OMNY vs MetroCard (2020–2024)",
            color_discrete_map={"OMNY": "#00b4d8", "MetroCard": "#e63946"},
            labels={"year": "Year", "ridership": "Passenger Entries"}
        )
        st.plotly_chart(apply_theme(fig_pay, height=400, legend_pos="bottom"), use_container_width=True)

    with col2:
        # Percentage Share Evolution
        pay_share = df_master.groupby(["year", "payment_method"])["ridership"].sum().unstack().fillna(0)
        pay_share_pct = pay_share.div(pay_share.sum(axis=1), axis=0) * 100
        pay_share_pct = pay_share_pct.reset_index().melt(id_vars="year", value_name="SharePct")
        
        fig_share = px.line(
            pay_share_pct, x="year", y="SharePct", color="payment_method", markers=True,
            title="Payment Method Market Share Evolution (%)",
            color_discrete_map={"OMNY": "#00b4d8", "MetroCard": "#e63946"},
            labels={"year": "Year", "SharePct": "Market Share (%)"}
        )
        st.plotly_chart(apply_theme(fig_share, height=400, legend_pos="bottom"), use_container_width=True)

    # Fare Category Breakdown
    st.markdown("### 🎫 Fare Classification Category Volumes")
    fare_df = df_master.groupby("fare_class_category")["ridership"].sum().reset_index().sort_values("ridership", ascending=True)
    fig_fare = px.bar(
        fare_df, y="fare_class_category", x="ridership", orientation="h",
        color="ridership", color_continuous_scale="Viridis",
        title="Subway Entries by Fare Class Category",
        labels={"fare_class_category": "Fare Category", "ridership": "Passenger Entries"}
    )
    st.plotly_chart(apply_theme(fig_fare, height=480, legend_pos=None), use_container_width=True)

# =============================================================================
# PAGE 6: DEMAND FORECASTING
# =============================================================================
elif selected_page == "6. Demand Forecasting":
    st.markdown("""
    <div class="main-header">
        <h1>📈 Machine Learning Passenger Demand Forecasting</h1>
        <p>Predictive Modeling, Model Benchmark Evaluation & Station Archetype Segmentation</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("### 🏆 Demand Forecasting Model Performance Benchmark")
    if not reg_metrics.empty:
        st.dataframe(reg_metrics.style.highlight_min(subset=["MAE", "RMSE"], color="#1f4e38").highlight_max(subset=["R2_Score"], color="#1f4e38"), use_container_width=True)
    else:
        st.info("Run `python etl/run_ml_models.py` to populate real-time ML metrics.")

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("### 🔬 Actual vs Forecast Comparison")
        img_path1 = os.path.join(FIGURES_DIR, "fig10_regression_predictions_vs_actual.png")
        if os.path.exists(img_path1):
            st.image(img_path1, caption="Gradient Boosting & Random Forest Demand Forecasts", use_container_width=True)
        else:
            st.info("Run `python etl/run_ml_models.py` to generate forecast evaluation plots.")
    with col2:
        st.markdown("### 🎯 Top Predictive Features")
        img_path2 = os.path.join(FIGURES_DIR, "fig13_feature_importance.png")
        if os.path.exists(img_path2):
            st.image(img_path2, caption="Gini Feature Importance for Passenger Demand Forecast", use_container_width=True)
        else:
            st.info("Run `python etl/run_ml_models.py` to generate feature importance plots.")

    st.markdown("---")
    col_c1, col_c2 = st.columns(2)
    with col_c1:
        st.markdown("### 🧩 Station Complex Clusters (K-Means)")
        img_path3 = os.path.join(FIGURES_DIR, "fig12_station_clusters.png")
        if os.path.exists(img_path3):
            st.image(img_path3, caption="K-Means Clustering of 428 Subway Station Complexes", use_container_width=True)
        else:
            st.info("Run `python etl/run_ml_models.py` to generate station cluster plots.")
    with col_c2:
        st.markdown("### 🌳 Decision Tree Archetype Classification")
        img_path4 = os.path.join(FIGURES_DIR, "fig14_decision_tree_structure.png")
        if os.path.exists(img_path4):
            st.image(img_path4, caption="Decision Tree Rules for Station Archetype Classification", use_container_width=True)
        else:
            st.info("Run `python etl/run_ml_models.py` to generate decision tree plot.")

    st.markdown("---")
    st.markdown("### 🛒 Fare & Payment Association Rules (Apriori Market Basket Analysis)")
    col_a1, col_a2 = st.columns([7, 5])
    with col_a1:
        if not assoc_rules.empty:
            st.dataframe(assoc_rules.head(10), use_container_width=True)
        else:
            st.info("Run `python etl/run_ml_models.py` to populate association rules.")
    with col_a2:
        img_assoc = os.path.join(FIGURES_DIR, "fig11_association_rules_scatter.png")
        if os.path.exists(img_assoc):
            st.image(img_assoc, caption="Discovered Apriori Rules (Support vs Confidence vs Lift)", use_container_width=True)

# =============================================================================
# PAGE 7: DATA EXPLORER
# =============================================================================
elif selected_page == "7. Data Explorer":
    st.markdown("""
    <div class="main-header">
        <h1>🔍 Interactive Transit Warehouse Explorer</h1>
        <p>Slice, Dice, Filter & Export Curated Dimensional Subway Records</p>
    </div>
    """, unsafe_allow_html=True)

    fc1, fc2, fc3, fc4 = st.columns(4)
    with fc1:
        borough_opts = ["All"] + sorted(list(df_master["borough"].dropna().unique()))
        sel_b = st.selectbox("Filter Borough:", borough_opts)
    with fc2:
        payment_opts = ["All"] + sorted(list(df_master["payment_method"].dropna().unique()))
        sel_p = st.selectbox("Filter Payment:", payment_opts)
    with fc3:
        year_opts = ["All"] + sorted(list(df_master["year"].dropna().unique()))
        sel_y = st.selectbox("Filter Year:", year_opts)
    with fc4:
        period_opts = ["All"] + sorted(list(df_master["time_period"].dropna().unique()))
        sel_period = st.selectbox("Filter Period:", period_opts)

    # Apply filters
    filtered_df = df_master.copy()
    if sel_b != "All":
        filtered_df = filtered_df[filtered_df["borough"] == sel_b]
    if sel_p != "All":
        filtered_df = filtered_df[filtered_df["payment_method"] == sel_p]
    if sel_y != "All":
        filtered_df = filtered_df[filtered_df["year"] == sel_y]
    if sel_period != "All":
        filtered_df = filtered_df[filtered_df["time_period"] == sel_period]

    st.markdown(f"**Filtered Records:** {len(filtered_df):,} rows matching criteria | **Subtotal Ridership:** {filtered_df['ridership'].sum():,.0f}")
    
    display_cols = [
        "transit_timestamp", "station_complex", "borough", "payment_method",
        "fare_class_category", "ridership", "transfers", "hour", "time_period"
    ]
    present_cols = [c for c in display_cols if c in filtered_df.columns]
    
    st.dataframe(filtered_df[present_cols].head(500), use_container_width=True)

    csv_data = filtered_df[present_cols].head(10000).to_csv(index=False).encode("utf-8")
    st.download_button(
        label="📥 Download Filtered Results as CSV",
        data=csv_data,
        file_name="mta_subway_filtered_extract.csv",
        mime="text/csv"
    )

# =============================================================================
# GLOBAL FOOTER & ACADEMIC ATTRIBUTION
# =============================================================================
st.markdown("""
<div style="margin-top: 50px; padding-top: 20px; border-top: 1px solid #1f365d; text-align: center; color: #8da4c4; font-size: 12px; line-height: 1.6;">
    <div style="font-weight: 600; color: #cbd5e1; margin-bottom: 4px;">
        🚇 NYC Transit Intelligence: MTA Subway Hourly Ridership Data Warehouse &amp; Analytics (2020–2024)
    </div>
    <div>
        <b>Project Team:</b> Soham Chaudhary (PRN: 202401040320) &amp; Ritesh Patil (PRN: 202401040314) &nbsp;|&nbsp; 
        <b>Project Mentor:</b> Mrs. Shubhangi Kale
    </div>
</div>
""", unsafe_allow_html=True)
