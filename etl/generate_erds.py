"""
ERD Generator for NYC Transit Intelligence Dimensional Warehouse
Generates publication-quality architectural diagrams:
- docs/erd/star_schema_erd.png
- docs/erd/snowflake_schema_erd.png
- docs/erd/constellation_schema_erd.png
- docs/erd/data_flow_architecture.png
- docs/erd/etl_pipeline_diagram.png
"""

import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches

def draw_box(ax, x, y, width, height, title, fields, color="#e6f2ff", border="#3182ce"):
    rect = patches.FancyBboxPatch((x, y), width, height,
                                  boxstyle="round,pad=0.02,rounding_size=0.03",
                                  linewidth=1.5, edgecolor=border, facecolor=color)
    ax.add_patch(rect)
    header_height = 0.075
    header_rect = patches.FancyBboxPatch((x, y + height - header_height), width, header_height,
                                         boxstyle="round,pad=0.01,rounding_size=0.02",
                                         linewidth=1, edgecolor=border, facecolor=border)
    ax.add_patch(header_rect)
    ax.text(x + width/2, y + height - header_height/2, title,
            ha='center', va='center', fontsize=9.5, fontweight='bold', color='white')
    
    line_spacing = (height - header_height) / (len(fields) + 1)
    for i, field in enumerate(fields):
        field_y = y + height - header_height - (i + 1) * line_spacing
        is_pk = "[PK]" in field
        is_fk = "[FK]" in field
        fcolor = '#990000' if is_pk else ('#0055aa' if is_fk else '#222222')
        fweight = 'bold' if (is_pk or is_fk) else 'normal'
        ax.text(x + 0.02, field_y, field, ha='left', va='center', fontsize=8, color=fcolor, fontweight=fweight)

def generate_star_erd(save_path):
    fig, ax = plt.subplots(figsize=(13, 8.5))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis('off')
    plt.title("NYC Transit Intelligence: Star Schema ERD (MTA Subway DW)", fontsize=14, fontweight='bold', pad=15)

    # Center Fact
    draw_box(ax, 0.36, 0.28, 0.28, 0.44, "FactHourlyRidership", [
        "[PK] HourlyRidershipKey",
        "[FK] DateKey",
        "[FK] TimeKey",
        "[FK] StationKey",
        "[FK] TransitModeKey",
        "[FK] PaymentMethodKey",
        "[FK] FareCategoryKey",
        "StationComplexID (Degenerate)",
        "Ridership (Additive Measure)",
        "Transfers (Included in Ridership)",
        "batch_id, load_timestamp"
    ], color="#fff9db", border="#f59f00")

    # Dimensions
    draw_box(ax, 0.05, 0.62, 0.24, 0.30, "DimDate", [
        "[PK] DateKey (YYYYMMDD)",
        "FullDate (DATE)",
        "Day, DayName, DayOfWeek",
        "Week, Month, MonthName",
        "Quarter, Year",
        "IsWeekend (0/1)"
    ], color="#e7f5ff", border="#1c7ed6")

    draw_box(ax, 0.71, 0.62, 0.24, 0.25, "DimTime", [
        "[PK] TimeKey (HH00)",
        "Hour (0-23)",
        "TimePeriod (Transit Period)",
        "IsPeakHour (0/1)"
    ], color="#e7f5ff", border="#1c7ed6")

    draw_box(ax, 0.05, 0.25, 0.24, 0.30, "DimStation", [
        "[PK] StationKey",
        "StationComplexID",
        "StationComplex",
        "[FK] BoroughKey",
        "Latitude, Longitude"
    ], color="#e7f5ff", border="#1c7ed6")

    draw_box(ax, 0.71, 0.30, 0.24, 0.22, "DimTransitMode", [
        "[PK] TransitModeKey",
        "TransitMode (subway)"
    ], color="#e7f5ff", border="#1c7ed6")

    draw_box(ax, 0.05, 0.02, 0.24, 0.20, "DimPaymentMethod", [
        "[PK] PaymentMethodKey",
        "PaymentMethod (OMNY/MetroCard)"
    ], color="#e7f5ff", border="#1c7ed6")

    draw_box(ax, 0.71, 0.02, 0.25, 0.24, "DimFareCategory", [
        "[PK] FareCategoryKey",
        "FareClassCategory"
    ], color="#e7f5ff", border="#1c7ed6")

    # Arrows from Fact to Dimensions
    ax.annotate('', xy=(0.29, 0.72), xytext=(0.36, 0.62), arrowprops=dict(arrowstyle="->", color="#555555", lw=1.5))
    ax.annotate('', xy=(0.71, 0.72), xytext=(0.64, 0.62), arrowprops=dict(arrowstyle="->", color="#555555", lw=1.5))
    ax.annotate('', xy=(0.29, 0.40), xytext=(0.36, 0.45), arrowprops=dict(arrowstyle="->", color="#555555", lw=1.5))
    ax.annotate('', xy=(0.71, 0.40), xytext=(0.64, 0.45), arrowprops=dict(arrowstyle="->", color="#555555", lw=1.5))
    ax.annotate('', xy=(0.29, 0.12), xytext=(0.40, 0.28), arrowprops=dict(arrowstyle="->", color="#555555", lw=1.5))
    ax.annotate('', xy=(0.71, 0.12), xytext=(0.60, 0.28), arrowprops=dict(arrowstyle="->", color="#555555", lw=1.5))

    plt.tight_layout()
    plt.savefig(save_path, dpi=200)
    plt.close()
    print(f"Generated Star ERD: {save_path}")

def generate_snowflake_erd(save_path):
    fig, ax = plt.subplots(figsize=(13, 8.5))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis('off')
    plt.title("NYC Transit Intelligence: Snowflake Schema ERD (Normalized Spatial Hierarchy)", fontsize=14, fontweight='bold', pad=15)

    # Center Fact
    draw_box(ax, 0.36, 0.28, 0.28, 0.44, "FactHourlyRidership", [
        "[PK] HourlyRidershipKey",
        "[FK] DateKey",
        "[FK] TimeKey",
        "[FK] StationKey",
        "[FK] TransitModeKey",
        "[FK] PaymentMethodKey",
        "[FK] FareCategoryKey",
        "Ridership, Transfers"
    ], color="#fff9db", border="#f59f00")

    # DimStation
    draw_box(ax, 0.05, 0.35, 0.24, 0.26, "DimStation", [
        "[PK] StationKey",
        "StationComplexID",
        "StationComplex",
        "[FK] BoroughKey",
        "Latitude, Longitude"
    ], color="#e7f5ff", border="#1c7ed6")

    # Normalized Sub-Dimension: DimBorough
    draw_box(ax, 0.05, 0.06, 0.24, 0.20, "DimBorough", [
        "[PK] BoroughKey",
        "BoroughName"
    ], color="#d3f9d8", border="#2b8a3e")

    # Other dimensions
    draw_box(ax, 0.05, 0.68, 0.24, 0.25, "DimDate", [
        "[PK] DateKey",
        "FullDate, Day, Month, Year"
    ], color="#e7f5ff", border="#1c7ed6")

    draw_box(ax, 0.71, 0.68, 0.24, 0.25, "DimTime", [
        "[PK] TimeKey",
        "Hour, TimePeriod, IsPeakHour"
    ], color="#e7f5ff", border="#1c7ed6")

    draw_box(ax, 0.71, 0.38, 0.24, 0.20, "DimPaymentMethod", [
        "[PK] PaymentMethodKey",
        "PaymentMethod"
    ], color="#e7f5ff", border="#1c7ed6")

    draw_box(ax, 0.71, 0.08, 0.24, 0.20, "DimFareCategory", [
        "[PK] FareCategoryKey",
        "FareClassCategory"
    ], color="#e7f5ff", border="#1c7ed6")

    # Arrows
    ax.annotate('', xy=(0.29, 0.45), xytext=(0.36, 0.45), arrowprops=dict(arrowstyle="->", color="#555555", lw=1.5))
    ax.annotate('', xy=(0.17, 0.26), xytext=(0.17, 0.35), arrowprops=dict(arrowstyle="->", color="#2b8a3e", lw=1.5))
    ax.text(0.19, 0.30, "Snowflake Normalization", fontsize=8, color="#2b8a3e", fontweight="bold")

    plt.tight_layout()
    plt.savefig(save_path, dpi=200)
    plt.close()
    print(f"Generated Snowflake ERD: {save_path}")

def generate_constellation_erd(save_path):
    fig, ax = plt.subplots(figsize=(14, 9))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis('off')
    plt.title("NYC Transit Intelligence: Fact Constellation ERD (Atomic & Snapshot Grains)", fontsize=14, fontweight='bold', pad=15)

    # Atomic Fact Table
    draw_box(ax, 0.15, 0.35, 0.28, 0.40, "FactHourlyRidership", [
        "[PK] HourlyRidershipKey",
        "[FK] DateKey",
        "[FK] TimeKey",
        "[FK] StationKey",
        "[FK] TransitModeKey",
        "[FK] PaymentMethodKey",
        "[FK] FareCategoryKey",
        "Ridership (Measure)",
        "Transfers (Measure)"
    ], color="#fff9db", border="#f59f00")

    # Aggregated Fact Table
    draw_box(ax, 0.57, 0.35, 0.28, 0.40, "FactStationDailyRidership", [
        "[PK] StationDailyKey",
        "[FK] DateKey",
        "[FK] StationKey",
        "[FK] BoroughKey",
        "TotalRidership (Measure)",
        "TotalTransfers (Measure)",
        "AverageHourlyRidership",
        "PeakHourlyRidership",
        "PeakHour (Measure)"
    ], color="#ffe8cc", border="#d9480f")

    # Shared Conformed Dimensions
    draw_box(ax, 0.38, 0.82, 0.24, 0.15, "DimDate (Conformed)", [
        "[PK] DateKey",
        "FullDate, Year, Month, Day, IsWeekend"
    ], color="#e7f5ff", border="#1c7ed6")

    draw_box(ax, 0.38, 0.05, 0.24, 0.18, "DimStation (Conformed)", [
        "[PK] StationKey",
        "StationComplexID, StationComplex",
        "[FK] BoroughKey, Lat, Lon"
    ], color="#e7f5ff", border="#1c7ed6")

    draw_box(ax, 0.70, 0.05, 0.22, 0.18, "DimBorough (Conformed)", [
        "[PK] BoroughKey",
        "BoroughName"
    ], color="#d3f9d8", border="#2b8a3e")

    # Dimension specific to Hourly
    draw_box(ax, 0.02, 0.82, 0.22, 0.15, "DimTime", [
        "[PK] TimeKey, Hour, TimePeriod"
    ], color="#e7f5ff", border="#1c7ed6")

    # Arrows showing conformed joins
    ax.annotate('', xy=(0.45, 0.82), xytext=(0.30, 0.75), arrowprops=dict(arrowstyle="->", color="#1c7ed6", lw=1.5))
    ax.annotate('', xy=(0.55, 0.82), xytext=(0.65, 0.75), arrowprops=dict(arrowstyle="->", color="#1c7ed6", lw=1.5))

    ax.annotate('', xy=(0.45, 0.23), xytext=(0.30, 0.35), arrowprops=dict(arrowstyle="->", color="#1c7ed6", lw=1.5))
    ax.annotate('', xy=(0.55, 0.23), xytext=(0.65, 0.35), arrowprops=dict(arrowstyle="->", color="#1c7ed6", lw=1.5))
    ax.annotate('', xy=(0.75, 0.23), xytext=(0.75, 0.35), arrowprops=dict(arrowstyle="->", color="#2b8a3e", lw=1.5))

    plt.tight_layout()
    plt.savefig(save_path, dpi=200)
    plt.close()
    print(f"Generated Constellation ERD: {save_path}")

def generate_flow_diagrams(base_dir):
    erd_dir = os.path.join(base_dir, "docs", "erd")
    os.makedirs(erd_dir, exist_ok=True)

    # 1. Data Flow Architecture
    fig, ax = plt.subplots(figsize=(12, 5))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis('off')
    plt.title("NYC Transit Intelligence: End-to-End Data Flow Architecture", fontsize=13, fontweight='bold', pad=12)

    boxes = [
        (0.02, 0.3, 0.16, 0.4, "Source Ingestion", ["MTA SODA API (wujg-7c2s)", "NYS Open Data Portal", "12 Source Columns", "Resumable Checkpoints"], "#e7f5ff", "#1c7ed6"),
        (0.22, 0.3, 0.16, 0.4, "Raw Staging & Parquet", ["data/raw/ Chunks", "Apache Parquet Cache", "Deduplication & Audit", "Bounding Box Validation"], "#fff3bf", "#f59f00"),
        (0.42, 0.3, 0.16, 0.4, "Curated DW Layer", ["PostgreSQL 16 / DuckDB", "Star & Constellation Facts", "Conformed Dimensions", "Indexed B-Trees"], "#d3f9d8", "#2b8a3e"),
        (0.62, 0.3, 0.16, 0.4, "Machine Learning", ["Chronological Forecasting", "Station Segmentation", "Apriori Association", "Residual Audit"], "#f3d9fa", "#ae3ec9"),
        (0.82, 0.3, 0.16, 0.4, "BI & Analytics", ["Streamlit (7 Pages)", "Power BI PBIP Project", "VertiPaq Semantic Model", "OLAP Query Engine"], "#ffe3e3", "#e03131")
    ]
    for x, y, w, h, title, fields, bg, bd in boxes:
        draw_box(ax, x, y, w, h, title, fields, color=bg, border=bd)

    for i in range(len(boxes) - 1):
        x_from = boxes[i][0] + boxes[i][2]
        x_to = boxes[i+1][0]
        ax.annotate('', xy=(x_to, 0.5), xytext=(x_from, 0.5), arrowprops=dict(arrowstyle="->", color="#333333", lw=2))

    plt.tight_layout()
    plt.savefig(os.path.join(erd_dir, "data_flow_architecture.png"), dpi=200)
    plt.close()

    # 2. ETL Pipeline Diagram
    fig, ax = plt.subplots(figsize=(12, 5))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis('off')
    plt.title("NYC Transit Intelligence: Modular ETL Loading Pipeline", fontsize=13, fontweight='bold', pad=12)

    etl_steps = [
        (0.04, 0.35, 0.18, 0.32, "1. Extraction", ["Chunked SODA API Client", "Exponential Backoff (429)", "Local Parquet Storage"], "#e7f5ff", "#1c7ed6"),
        (0.28, 0.35, 0.18, 0.32, "2. Curation", ["Coordinate Imputation", "Transfer Inclusion Rule", "Temporal Features"], "#fff3bf", "#f59f00"),
        (0.52, 0.35, 0.18, 0.32, "3. Initial Warehouse Load", ["DimDate & DimTime", "Surrogate Key Mapping", "FactHourly & Daily Facts"], "#d3f9d8", "#2b8a3e"),
        (0.76, 0.35, 0.18, 0.32, "4. Incremental Merge", ["Holdout 2024 Partition", "Late-Arriving Handling", "Reconciliation Audit"], "#ffe3e3", "#e03131")
    ]
    for x, y, w, h, title, fields, bg, bd in boxes[:4]:
        draw_box(ax, x, y, w, h, title, fields, color=bg, border=bd)

    for i in range(len(etl_steps) - 1):
        x_from = etl_steps[i][0] + etl_steps[i][2]
        x_to = etl_steps[i+1][0]
        ax.annotate('', xy=(x_to, 0.5), xytext=(x_from, 0.5), arrowprops=dict(arrowstyle="->", color="#333333", lw=2))

    plt.tight_layout()
    plt.savefig(os.path.join(erd_dir, "etl_pipeline_diagram.png"), dpi=200)
    plt.close()
    print("Generated Architectural Diagrams: data_flow_architecture.png and etl_pipeline_diagram.png")

def main():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    erd_dir = os.path.join(base_dir, "docs", "erd")
    os.makedirs(erd_dir, exist_ok=True)
    generate_star_erd(os.path.join(erd_dir, "star_schema_erd.png"))
    generate_snowflake_erd(os.path.join(erd_dir, "snowflake_schema_erd.png"))
    generate_constellation_erd(os.path.join(erd_dir, "constellation_schema_erd.png"))
    generate_flow_diagrams(base_dir)

if __name__ == "__main__":
    main()
