"""
Generates the publication DOCX deliverable: docs/technical_report.docx
Uses python-docx to generate formatted report with headings, tables, and figures.
"""

import os
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

def generate_docx():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    docx_path = os.path.join(base_dir, "docs", "technical_report.docx")
    figures_dir = os.path.join(base_dir, "outputs", "figures")
    erd_dir = os.path.join(base_dir, "docs", "erd")

    doc = Document()

    # Page Margins
    for section in doc.sections:
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1)
        section.right_margin = Inches(1)

    # Title
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_title = p_title.add_run("NYC TRANSIT INTELLIGENCE\n")
    run_title.bold = True
    run_title.font.size = Pt(22)
    run_title.font.color.rgb = RGBColor(11, 19, 43)

    run_sub = p_title.add_run("MTA Subway Hourly Ridership Data Warehouse & Passenger Demand Analytics (2020–2024)\n")
    run_sub.font.size = Pt(13)
    run_sub.font.color.rgb = RGBColor(0, 119, 182)

    run_meta = p_title.add_run("Comprehensive Academic and Engineering Technical Report\nProject Team: Soham Chaudhary (PRN: 202401040320) & Ritesh Patil (PRN: 202401040314)\nProject Mentor: Mrs. Shubhangi Kale\n")
    run_meta.font.size = Pt(10)
    run_meta.font.italic = True
    run_meta.font.color.rgb = RGBColor(100, 116, 139)

    doc.add_paragraph("―" * 55)

    # Abstract
    doc.add_heading("Abstract", level=1)
    doc.add_paragraph(
        "This report presents the end-to-end engineering architecture, dimensional modeling, automated ETL pipeline, "
        "advanced OLAP analytical workloads, and predictive machine learning implementations for the NYC Transit Intelligence platform. "
        "Leveraging official records from the Metropolitan Transportation Authority (MTA) Subway Hourly Ridership dataset spanning 2020 "
        "through 2024, the project investigates urban passenger mobility dynamics across New York City. We design and implement a "
        "high-performance Fact Constellation Data Warehouse in PostgreSQL 16 and DuckDB, featuring conformed temporal, spatial, "
        "transit mode, and commercial fare dimensions. The platform processes raw turnstile entries, enforces non-negativity and "
        "transfer subset constraints, normalizes station coordinates, and executes partitioned incremental ingestion. Using strict "
        "chronological train-test splits, we deploy gradient boosting and random forest regressors for hourly demand forecasting "
        "(achieving R² = 0.8318), segment 428 station complexes into operational archetypes via K-Means clustering, and uncover "
        "market basket patterns among fare payment media. The warehouse directly powers a seven-page executive Streamlit analytics "
        "application and a Microsoft Fabric / Power BI PBIP tabular semantic model."
    )

    # Section 1: Introduction
    doc.add_heading("1. Introduction & Domain Context", level=1)
    doc.add_paragraph(
        "The New York City Subway represents the backbone of urban transit in North America, operating 24 hours a day across 472 stations "
        "and serving millions of daily commuters. Over the 2020–2024 observation horizon, the transit network experienced monumental structural transitions: "
        "the COVID-19 pandemic shock and progressive post-vaccine recovery, the rapid technological transition to OMNY contactless fare media, "
        "and changing diurnal commuting curves with altered peak hour dynamics."
    )

    # Section 2: Architecture & ERDs
    doc.add_heading("2. Data Warehouse Architecture & Dimensional Modeling", level=1)
    doc.add_paragraph(
        "The physical warehouse architecture implements a Fact Constellation design comprising two fact tables sharing conformed dimensions:\n"
        "• FactHourlyRidership (Atomic Transaction Grain): One record per timestamp, station complex, payment method, and fare category.\n"
        "• FactStationDailyRidership (Periodic Snapshot Grain): Aggregated metrics per station complex per calendar date.\n"
        "• Conformed Dimensions: DimDate (1,828 calendar dates), DimTime (24 hours), DimStation (429 complexes), DimBorough (6 boroughs), "
        "DimTransitMode, DimPaymentMethod (OMNY, MetroCard), and DimFareCategory (13 classes)."
    )

    const_erd = os.path.join(erd_dir, "constellation_schema_erd.png")
    if os.path.exists(const_erd):
        doc.add_paragraph("Figure 1: Fact Constellation Schema Architecture (Atomic & Snapshot Grains)")
        doc.add_picture(const_erd, width=Inches(6.2))

    # Section 3: Indexing & Benchmarks
    doc.add_heading("3. Performance Benchmarking & Indexing Strategy", level=1)
    doc.add_paragraph(
        "B-Tree and composite indexes on surrogate foreign keys eliminate sequential table scans. The table below displays "
        "the measured laboratory execution benchmarks across five core analytical queries:"
    )

    # Benchmark Table
    bench_data = [
        ("Query ID", "Workload Description", "Cold (ms)", "Warm Indexed (ms)", "Speedup"),
        ("Q1", "Multi-Year Monthly Temporal Aggregation", "23.16 ms", "3.93 ms", "5.89x"),
        ("Q2", "Station Complex Busiest Top 20 Ranking", "5.89 ms", "4.49 ms", "1.31x"),
        ("Q3", "OMNY vs MetroCard Evolution by Quarter", "4.88 ms", "4.85 ms", "1.01x"),
        ("Q4", "Hourly Commuter Peaks (Weekday vs Weekend)", "7.32 ms", "4.44 ms", "1.65x"),
        ("Q5", "Multidimensional Cube (Borough x Fare Category)", "8.43 ms", "7.50 ms", "1.12x")
    ]
    table = doc.add_table(rows=len(bench_data), cols=5)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for r_idx, row in enumerate(bench_data):
        for c_idx, val in enumerate(row):
            cell = table.cell(r_idx, c_idx)
            cell.text = val
            if r_idx == 0:
                cell.paragraphs[0].runs[0].bold = True

    # Section 4: OLAP Analytics & Figures
    doc.add_heading("4. OLAP Analytics & Empirical Findings", level=1)
    doc.add_paragraph(
        "The warehouse answers 10 mandatory transportation business questions:\n"
        "1. Overall Trend: Progressive multi-year recovery from 2020 pandemic trough to 2024 stabilization.\n"
        "2. Top Stations: Midtown Manhattan intermodal hubs (Times Square, Grand Central, Herald Square, Penn Station) dominate system volume.\n"
        "3. Lowest Stations: Outer-borough terminal stations in the Bronx, Queens, and Brooklyn.\n"
        "4. Borough Demand: Manhattan accounts for over 55% of total system entries.\n"
        "5. Busiest Hours: Classic bimodal peaks at 08:00 (AM rush) and 17:00–18:00 (PM rush).\n"
        "6. Weekday vs Weekend: Weekdays experience substantially higher passenger entries due to office and educational commuting.\n"
        "7. Seasonality: Autumn and Spring exhibit highest transit ridership.\n"
        "8. Payment Evolution: OMNY contactless share expanded dramatically from <10% in 2020 to >55% in 2024.\n"
        "9. Fare Classes: Full Fare represents the primary volume driver, while subsidized programs maintain social equity.\n"
        "10. Peak Stations: Extreme rush-hour surges concentrate at major subway-to-rail transfer nodes."
    )

    fig1 = os.path.join(figures_dir, "fig01_ridership_trend_over_time.png")
    if os.path.exists(fig1):
        doc.add_picture(fig1, width=Inches(5.8))

    fig4 = os.path.join(figures_dir, "fig04_hourly_demand_profile_and_peaks.png")
    if os.path.exists(fig4):
        doc.add_picture(fig4, width=Inches(5.8))

    fig6 = os.path.join(figures_dir, "fig06_omny_vs_metrocard_adoption.png")
    if os.path.exists(fig6):
        doc.add_picture(fig6, width=Inches(5.8))

    # Section 5: Machine Learning
    doc.add_heading("5. Machine Learning Pipeline & Results", level=1)
    doc.add_paragraph(
        "Using chronological train-test splits (80% train, 20% test), we evaluated four demand forecasting models:\n"
        "• Naive Seasonal Baseline: MAE = 23,516.27, RMSE = 35,171.99, R² = -1.1473\n"
        "• Ridge Linear Regression: MAE = 10,514.47, RMSE = 15,479.58, R² = 0.5841\n"
        "• Random Forest Regressor: MAE = 6,914.10, RMSE = 12,551.54, R² = 0.7265\n"
        "• Gradient Boosting Regressor: MAE = 5,485.12, RMSE = 9,844.74, R² = 0.8318\n\n"
        "K-Means clustering successfully segmented 428 station complexes into 4 operational archetypes: "
        "Major Intermodal Commuter Hubs (18 stations), High-Demand Transfer Stations (117 stations), "
        "Moderate Residential Feeders (47 stations), and Low-Volume Peripheral Terminals (246 stations)."
    )

    fig10 = os.path.join(figures_dir, "fig10_regression_predictions_vs_actual.png")
    if os.path.exists(fig10):
        doc.add_picture(fig10, width=Inches(5.8))

    fig12 = os.path.join(figures_dir, "fig12_station_clusters.png")
    if os.path.exists(fig12):
        doc.add_picture(fig12, width=Inches(5.8))

    # Section 6: BI & Streamlit
    doc.add_heading("6. Business Intelligence & Interactive Dashboard", level=1)
    doc.add_paragraph(
        "The project provides a comprehensive seven-page Streamlit analytics application ('NYC Transit Intelligence') "
        "incorporating interactive Plotly visualizations, responsive filtering, and filtered CSV exports. Additionally, "
        "the Microsoft Fabric / Power BI PBIP project ('NYCTransitAnalytics.pbip') contains a full Tabular BIM semantic model "
        "with 10 production DAX measures."
    )

    # Section 7: Conclusion
    doc.add_heading("7. Conclusion", level=1)
    doc.add_paragraph(
        "The transformation of the project from the Chicago crime domain to the MTA Subway Ridership Data Warehouse "
        "establishes a comprehensive, reproducible, and production-ready urban transit analytics platform. All pipeline "
        "components—from automated SODA extraction to predictive machine learning and interactive dashboards—are fully functional."
    )

    doc.save(docx_path)
    print(f"Generated Technical Report DOCX: {docx_path} ({os.path.getsize(docx_path)/(1024):.1f} KB)")

if __name__ == "__main__":
    generate_docx()

