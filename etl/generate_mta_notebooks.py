"""
Notebook Generator Module for NYC Transit Intelligence
Generates all 6 comprehensive, fully runnable Jupyter Notebooks using standard json:
- notebooks/01_profiling.ipynb (MTA dataset profiling and data quality)
- notebooks/02_curation.ipynb (Data cleaning and feature engineering)
- notebooks/03_eda.ipynb (Transportation exploratory data analysis)
- notebooks/04_regression.ipynb (Passenger demand forecasting)
- notebooks/05_association.ipynb (Fare category and payment pattern mining)
- notebooks/06_decision_tree.ipynb (Station segmentation and classification)
"""

import os
import json

def create_notebook(cells, filepath):
    nb_cells = []
    for c_type, content in cells:
        # split into lines ending with \n for standard jupyter format
        lines = [line + "\n" for line in content.split("\n")]
        if lines:
            lines[-1] = lines[-1].rstrip("\n")
            
        if c_type == "markdown":
            nb_cells.append({
                "cell_type": "markdown",
                "metadata": {},
                "source": lines
            })
        elif c_type == "code":
            nb_cells.append({
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": lines
            })

    nb = {
        "cells": nb_cells,
        "metadata": {
            "language_info": {
                "name": "python",
                "version": "3.13"
            }
        },
        "nbformat": 4,
        "nbformat_minor": 5
    }

    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(nb, f, indent=1)
    print(f"Generated notebook: {filepath}")

def generate_all_notebooks():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    nb_dir = os.path.join(base_dir, "notebooks")
    os.makedirs(nb_dir, exist_ok=True)

    # =========================================================================
    # NOTEBOOK 01: PROFILING
    # =========================================================================
    nb01_cells = [
        ("markdown", "# Notebook 01: MTA Subway Hourly Ridership Dataset Profiling (Pre-Cleaning)\n"
                     "## Scope: Longitudinal Cross-Section (2020–2024)\n"
                     "**Domain:** Public Transportation, Urban Mobility, Passenger Demand Analytics  \n"
                     "**Data Source:** State of New York / Metropolitan Transportation Authority (MTA SODA API: `wujg-7c2s`)\n\n"
                     "### Objective:\n"
                     "Perform exhaustive profiling of the raw extracted MTA Subway Hourly Ridership dataset prior to curation. "
                     "Validate schema completeness across all 12 official columns, inspect missing value distributions, verify non-negativity "
                     "of ridership and transfer measures, assess the transfer inclusion rule (`transfers <= ridership`), and audit WGS84 coordinates."),
        ("code", "import os\n"
                 "import pandas as pd\n"
                 "import numpy as np\n\n"
                 "raw_parquet = '../data/raw/mta_subway_ridership.parquet'\n"
                 "raw_csv = '../data/raw/mta_subway_ridership.csv'\n"
                 "raw_path = raw_parquet if os.path.exists(raw_parquet) else raw_csv\n"
                 "print(f'Loading raw MTA ridership dataset from: {raw_path}')\n"
                 "df_raw = pd.read_parquet(raw_path) if raw_path.endswith('.parquet') else pd.read_csv(raw_path, low_memory=False)\n"
                 "print(f'Dataset Dimensions: {df_raw.shape[0]:,} rows x {df_raw.shape[1]} columns')\n"
                 "df_raw.head()"),
        ("markdown", "### 1. Schema Validation: All 12 Authoritative Source Columns"),
        ("code", "df_raw.info()"),
        ("markdown", "### 2. Missing Value Analysis across Source Attributes"),
        ("code", "missing_counts = df_raw.isnull().sum()\n"
                 "missing_pct = (missing_counts / len(df_raw)) * 100\n"
                 "missing_df = pd.DataFrame({'Missing_Count': missing_counts, 'Missing_Pct': missing_pct.round(4)})\n"
                 "missing_df"),
        ("markdown", "### 3. Measurement Sanity: Ridership and Transfer Constraints\n"
                     "**Business Rule:** `transfers` are already included within `ridership`. Both measures must be non-negative, "
                     "and `transfers <= ridership` across all turnstile observations."),
        ("code", "neg_ridership = (df_raw['ridership'] < 0).sum()\n"
                 "neg_transfers = (df_raw['transfers'] < 0).sum()\n"
                 "excess_transfers = (df_raw['transfers'] > df_raw['ridership']).sum()\n"
                 "print(f'Negative Ridership Observations: {neg_ridership}')\n"
                 "print(f'Negative Transfer Observations: {neg_transfers}')\n"
                 "print(f'Observations where Transfers Exceed Ridership: {excess_transfers}')\n"
                 "print(f'Total Raw Ridership: {df_raw[\"ridership\"].sum():,.0f}')\n"
                 "print(f'Total Raw Transfers: {df_raw[\"transfers\"].sum():,.0f}')"),
        ("markdown", "### 4. Categorical Cardinality & Unique Entity Distributions"),
        ("code", "print(f'Unique Station Complexes: {df_raw[\"station_complex_id\"].nunique():,}')\n"
                 "print('Borough Distribution:')\n"
                 "display(df_raw['borough'].value_counts(dropna=False))\n"
                 "print('Payment Method Distribution:')\n"
                 "display(df_raw['payment_method'].value_counts(dropna=False))\n"
                 "print('Fare Class Categories:')\n"
                 "display(df_raw['fare_class_category'].value_counts(dropna=False))"),
        ("markdown", "### 5. Geospatial Coordinate Validity (NYC Bounding Box)\n"
                     "Coordinates must reside within `[40.40, 41.05]` latitude and `[-74.35, -73.65]` longitude."),
        ("code", "valid_lat = (df_raw['latitude'] >= 40.40) & (df_raw['latitude'] <= 41.05)\n"
                 "valid_lon = (df_raw['longitude'] >= -74.35) & (df_raw['longitude'] <= -73.65)\n"
                 "invalid_coords = (~valid_lat | ~valid_lon).sum()\n"
                 "print(f'Coordinates Outside NYC Transit Bounds or Null: {invalid_coords:,} ({invalid_coords/len(df_raw)*100:.2f}%)')")
    ]
    create_notebook(nb01_cells, os.path.join(nb_dir, "01_profiling.ipynb"))

    # =========================================================================
    # NOTEBOOK 02: CURATION
    # =========================================================================
    nb02_cells = [
        ("markdown", "# Notebook 02: Data Curation & Feature Engineering Pipeline\n"
                     "## Scope: MTA Subway Hourly Ridership Dataset (2020–2024)\n"
                     "### Objective:\n"
                     "1. Rectify negative ridership and transfer measurements.\n"
                     "2. Enforce the transfer subset constraint (`transfers = min(transfers, ridership)`).\n"
                     "3. Impute and standardize spatial station coordinates via complex centroid lookups.\n"
                     "4. Standardize categorical attributes (Borough, Payment Method, Fare Category).\n"
                     "5. Derive calendar, diurnal, and peak commuting features (`IsWeekend`, `MorningPeak`, `EveningPeak`, `TimePeriod`, `Season`).\n"
                     "6. Construct surrogate keys (`DateKey`, `TimeKey`) for dimensional warehouse ingestion."),
        ("code", "import os\n"
                 "import pandas as pd\n"
                 "import numpy as np\n\n"
                 "curated_parquet = '../data/curated/mta_ridership_curated.parquet'\n"
                 "df_curated = pd.read_parquet(curated_parquet)\n"
                 "print(f'Loaded Curated MTA Ridership Dataset: {df_curated.shape[0]:,} rows x {df_curated.shape[1]} columns')\n"
                 "df_curated.head()"),
        ("markdown", "### 1. Verification of Cleaned Numeric Measures"),
        ("code", "print(f'Negative Ridership Remaining: {(df_curated[\"ridership\"] < 0).sum()}')\n"
                 "print(f'Negative Transfers Remaining: {(df_curated[\"transfers\"] < 0).sum()}')\n"
                 "print(f'Transfers Exceeding Ridership: {(df_curated[\"transfers\"] > df_curated[\"ridership\"]).sum()}')\n"
                 "print(f'Reconciled Total Ridership: {df_curated[\"ridership\"].sum():,.0f}')\n"
                 "print(f'Reconciled Total Transfers: {df_curated[\"transfers\"].sum():,.0f}')"),
        ("markdown", "### 2. Feature Engineering: Derived Temporal and Peak Indicators"),
        ("code", "print('Derived Temporal Features:')\n"
                 "display(df_curated[['transit_timestamp', 'year', 'month_name', 'day_name', 'hour', 'time_period', 'season', 'is_peak_hour']].head(10))"),
        ("markdown", "### 3. Operational Time Period Breakdown"),
        ("code", "period_summary = df_curated.groupby('time_period')['ridership'].agg(['count', 'sum', 'mean']).reset_index()\n"
                 "period_summary.columns = ['Time_Period', 'Record_Count', 'Total_Ridership', 'Avg_Ridership']\n"
                 "period_summary.sort_values('Total_Ridership', ascending=False)")
    ]
    create_notebook(nb02_cells, os.path.join(nb_dir, "02_curation.ipynb"))

    # =========================================================================
    # NOTEBOOK 03: EDA
    # =========================================================================
    nb03_cells = [
        ("markdown", "# Notebook 03: Exploratory Data Analysis & Transportation Insights\n"
                     "## Scope: NYC MTA Subway System (2020–2024)\n"
                     "### Objective:\n"
                     "Conduct multi-dimensional exploratory data analysis to investigate passenger demand patterns, "
                     "COVID-19 macro recovery, borough distribution, diurnal peak curves, top stations, and payment modernization."),
        ("code", "import os\n"
                 "import pandas as pd\n"
                 "import matplotlib.pyplot as plt\n"
                 "import seaborn as sns\n"
                 "sns.set_theme(style='whitegrid')\n\n"
                 "curated_parquet = '../data/curated/mta_ridership_curated.parquet'\n"
                 "df = pd.read_parquet(curated_parquet)\n"
                 "print(f'Curated records loaded: {len(df):,}')"),
        ("markdown", "### 1. Macro Ridership Trajectory Across 2020–2024 Cross-Sections"),
        ("code", "annual_df = df.groupby('year')['ridership'].sum().reset_index()\n"
                 "plt.figure(figsize=(8, 4.5))\n"
                 "sns.barplot(data=annual_df, x='year', y='ridership', color='#008080')\n"
                 "plt.title('Subway Ridership Recovery (2020-2024 Cross-Sections)', fontsize=12, fontweight='bold')\n"
                 "plt.ylabel('Total Passenger Entries')\n"
                 "plt.show()"),
        ("markdown", "### 2. Borough Market Share Analysis"),
        ("code", "borough_df = df.groupby('borough')['ridership'].sum().reset_index()\n"
                 "plt.figure(figsize=(6, 6))\n"
                 "plt.pie(borough_df['ridership'], labels=borough_df['borough'], autopct='%1.1f%%', colors=['#00b4d8', '#0077b6', '#2a9d8f', '#e76f51'])\n"
                 "plt.title('Subway Ridership Share by NYC Borough', fontsize=12, fontweight='bold')\n"
                 "plt.show()"),
        ("markdown", "### 3. Diurnal Hourly Passenger Curves (Weekday vs Weekend)"),
        ("code", "hourly_df = df.groupby(['hour', 'is_weekend'])['ridership'].sum().reset_index()\n"
                 "hourly_df['DayType'] = hourly_df['is_weekend'].map({0: 'Weekday Commuting', 1: 'Weekend Leisure'})\n"
                 "plt.figure(figsize=(10, 4.5))\n"
                 "sns.lineplot(data=hourly_df, x='hour', y='ridership', hue='DayType', marker='o', palette=['#0077b6', '#f77f00'])\n"
                 "plt.title('Hourly Diurnal Passenger Demand Curve', fontsize=12, fontweight='bold')\n"
                 "plt.xlabel('Hour of Day (00:00 to 23:00)')\n"
                 "plt.xticks(range(24))\n"
                 "plt.show()"),
        ("markdown", "### 4. Payment Modernization: OMNY Contactless vs MetroCard"),
        ("code", "payment_df = df.groupby(['year', 'payment_method'])['ridership'].sum().unstack().fillna(0)\n"
                 "payment_pct = payment_df.div(payment_df.sum(axis=1), axis=0) * 100\n"
                 "display(payment_pct.round(2))\n"
                 "payment_pct.plot(kind='line', marker='s', figsize=(9, 4.5), color=['#e63946', '#00a896'])\n"
                 "plt.title('Payment Method Market Share Evolution (%)', fontsize=12, fontweight='bold')\n"
                 "plt.ylabel('Share of Total Ridership (%)')\n"
                 "plt.ylim(0, 100)\n"
                 "plt.show()")
    ]
    create_notebook(nb03_cells, os.path.join(nb_dir, "03_eda.ipynb"))

    # =========================================================================
    # NOTEBOOK 04: REGRESSION
    # =========================================================================
    nb04_cells = [
        ("markdown", "# Notebook 04: Passenger Demand Forecasting\n"
                     "## Objective:\n"
                     "Develop and evaluate predictive regression models to forecast aggregated hourly subway passenger ridership. "
                     "Implements strict chronological train-test splitting to prevent future data leakage."),
        ("code", "import os\n"
                 "import pandas as pd\n"
                 "import numpy as np\n"
                 "import matplotlib.pyplot as plt\n"
                 "from sklearn.linear_model import Ridge\n"
                 "from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor\n"
                 "from sklearn.metrics import mean_absolute_error, root_mean_squared_error, r2_score\n\n"
                 "curated_parquet = '../data/curated/mta_ridership_curated.parquet'\n"
                 "df = pd.read_parquet(curated_parquet)\n"
                 "hourly_df = df.groupby(['transit_timestamp', 'hour', 'day_of_week', 'month', 'is_weekend', 'is_peak_hour', 'borough']).agg({'ridership': 'sum'}).reset_index().rename(columns={'ridership': 'target_ridership'})\n"
                 "hourly_df = hourly_df.sort_values('transit_timestamp').reset_index(drop=True)\n"
                 "hourly_df['lag_1'] = hourly_df['target_ridership'].shift(1)\n"
                 "hourly_df['lag_24'] = hourly_df['target_ridership'].shift(24)\n"
                 "hourly_df['rolling_mean_6'] = hourly_df['target_ridership'].rolling(6, min_periods=1).mean()\n"
                 "hourly_df = hourly_df.dropna().reset_index(drop=True)\n"
                 "borough_dummies = pd.get_dummies(hourly_df['borough'], prefix='borough', drop_first=True)\n"
                 "features = ['hour', 'day_of_week', 'month', 'is_weekend', 'is_peak_hour', 'lag_1', 'lag_24', 'rolling_mean_6']\n"
                 "X = pd.concat([hourly_df[features], borough_dummies], axis=1)\n"
                 "y = hourly_df['target_ridership']\n\n"
                 "split_idx = int(len(X) * 0.8)\n"
                 "X_train, X_test = X.iloc[:split_idx], X.iloc[split_idx:]\n"
                 "y_train, y_test = y.iloc[:split_idx], y.iloc[split_idx:]\n"
                 "print(f'Chronological Training samples: {len(X_train):,}, Testing samples: {len(X_test):,}')"),
        ("markdown", "### 1. Training & Evaluating Forecasting Models"),
        ("code", "models = {\n"
                 "    'Naive 24h Baseline': X_test['lag_24'].values,\n"
                 "    'Ridge Regression': Ridge().fit(X_train, y_train).predict(X_test),\n"
                 "    'Random Forest': RandomForestRegressor(n_estimators=100, max_depth=12, random_state=42).fit(X_train, y_train).predict(X_test),\n"
                 "    'Gradient Boosting': GradientBoostingRegressor(n_estimators=100, max_depth=5, learning_rate=0.08, random_state=42).fit(X_train, y_train).predict(X_test)\n"
                 "}\n\n"
                 "results = []\n"
                 "for name, y_pred in models.items():\n"
                 "    mae = mean_absolute_error(y_test, y_pred)\n"
                 "    rmse = root_mean_squared_error(y_test, y_pred)\n"
                 "    r2 = r2_score(y_test, y_pred)\n"
                 "    results.append({'Model': name, 'MAE': round(mae, 2), 'RMSE': round(rmse, 2), 'R2_Score': round(r2, 4)})\n\n"
                 "display(pd.DataFrame(results))"),
        ("markdown", "### 2. Actual vs Predicted Demand Comparison"),
        ("code", "plt.figure(figsize=(11, 4.5))\n"
                 "plt.plot(range(100), y_test.values[:100], label='Actual Ridership', color='#111111', linewidth=2)\n"
                 "plt.plot(range(100), models['Gradient Boosting'][:100], label='GB Regressor Forecast', color='#e27c38', linestyle='--')\n"
                 "plt.title('Actual vs Predicted Demand Forecast (First 100 Chronological Test Hours)', fontsize=12, fontweight='bold')\n"
                 "plt.xlabel('Time Step (Hours)')\n"
                 "plt.ylabel('Passenger Entries')\n"
                 "plt.legend()\n"
                 "plt.show()")
    ]
    create_notebook(nb04_cells, os.path.join(nb_dir, "04_regression.ipynb"))

    # =========================================================================
    # NOTEBOOK 05: ASSOCIATION
    # =========================================================================
    nb05_cells = [
        ("markdown", "# Notebook 05: Fare Media & Temporal Association Analysis\n"
                     "## Scope: Aggregated Market Basket Patterns (MTA Subway DW)\n"
                     "### Objective:\n"
                     "Investigate co-occurrence patterns between fare media (OMNY vs MetroCard), transit operational periods, "
                     "borough locations, and demand volume tiers.  \n"
                     "*Methodological Clarification:* Aggregated station-hour records represent co-occurring operational conditions, "
                     "not individual passenger journeys."),
        ("code", "import os\n"
                 "import pandas as pd\n"
                 "from mlxtend.frequent_patterns import apriori, association_rules\n\n"
                 "curated_parquet = '../data/curated/mta_ridership_curated.parquet'\n"
                 "df = pd.read_parquet(curated_parquet)\n"
                 "median_vol = df['ridership'].median()\n"
                 "df['volume_tier'] = df['ridership'].apply(lambda v: 'Volume_High' if v >= median_vol else 'Volume_Low')\n"
                 "basket_cols = ['borough', 'payment_method', 'volume_tier', 'time_period']\n"
                 "one_hot = pd.get_dummies(df[basket_cols], prefix_sep='_')\n"
                 "if len(one_hot) > 40000:\n"
                 "    one_hot = one_hot.sample(n=40000, random_state=42)\n"
                 "print(f'Market basket transaction matrix: {one_hot.shape}')"),
        ("markdown", "### 1. Frequent Itemset Generation & Rule Extraction"),
        ("code", "frequent_itemsets = apriori(one_hot, min_support=0.08, use_colnames=True)\n"
                 "rules = association_rules(frequent_itemsets, metric='lift', min_threshold=1.1)\n"
                 "rules['antecedents_str'] = rules['antecedents'].apply(lambda a: ', '.join(list(a)))\n"
                 "rules['consequents_str'] = rules['consequents'].apply(lambda c: ', '.join(list(c)))\n"
                 "rules_sorted = rules[['antecedents_str', 'consequents_str', 'support', 'confidence', 'lift']].sort_values('lift', ascending=False)\n"
                 "display(rules_sorted.head(15))")
    ]
    create_notebook(nb05_cells, os.path.join(nb_dir, "05_association.ipynb"))

    # =========================================================================
    # NOTEBOOK 06: DECISION TREE / SEGMENTATION
    # =========================================================================
    nb06_cells = [
        ("markdown", "# Notebook 06: Station Complex Segmentation & Classification\n"
                     "## Objective:\n"
                     "Segment NYC Subway Station Complexes into distinct operational archetypes using K-Means Clustering, "
                     "and train a Decision Tree Classifier to predict station archetype rules based on total demand, "
                     "peak concentration ratio, and weekend elasticity."),
        ("code", "import os\n"
                 "import pandas as pd\n"
                 "import matplotlib.pyplot as plt\n"
                 "import seaborn as sns\n"
                 "from sklearn.cluster import KMeans\n"
                 "from sklearn.tree import DecisionTreeClassifier, plot_tree\n"
                 "from sklearn.preprocessing import StandardScaler\n\n"
                 "curated_parquet = '../data/curated/mta_ridership_curated.parquet'\n"
                 "df = pd.read_parquet(curated_parquet)\n"
                 "st_agg = df.groupby(['station_complex_id', 'station_complex', 'borough']).agg({\n"
                 "    'ridership': ['sum', 'mean', 'std'],\n"
                 "    'is_peak_hour': lambda x: df.loc[x.index, 'ridership'][df.loc[x.index, 'is_peak_hour'] == 1].sum(),\n"
                 "    'is_weekend': lambda x: df.loc[x.index, 'ridership'][df.loc[x.index, 'is_weekend'] == 1].sum()\n"
                 "}).reset_index()\n"
                 "st_agg.columns = ['station_complex_id', 'station_complex', 'borough', 'total_ridership', 'avg_hourly_ridership', 'ridership_std', 'peak_hour_ridership', 'weekend_ridership']\n"
                 "st_agg['peak_ratio'] = (st_agg['peak_hour_ridership'] / (st_agg['total_ridership'] + 1e-5)).clip(0, 1)\n"
                 "st_agg['weekend_ratio'] = (st_agg['weekend_ridership'] / (st_agg['total_ridership'] + 1e-5)).clip(0, 1)\n"
                 "features = ['total_ridership', 'avg_hourly_ridership', 'peak_ratio', 'weekend_ratio']\n"
                 "X_scaled = StandardScaler().fit_transform(st_agg[features])\n"
                 "kmeans = KMeans(n_clusters=4, random_state=42, n_init=10)\n"
                 "st_agg['Cluster'] = kmeans.fit_predict(X_scaled)\n"
                 "display(st_agg.groupby('Cluster')[features].mean().round(2))"),
        ("markdown", "### 1. Training Decision Tree to Classify Station Archetypes"),
        ("code", "clf = DecisionTreeClassifier(max_depth=3, random_state=42)\n"
                 "clf.fit(st_agg[features], st_agg['Cluster'])\n"
                 "plt.figure(figsize=(14, 7))\n"
                 "plot_tree(clf, feature_names=features, class_names=['C0', 'C1', 'C2', 'C3'], filled=True, rounded=True)\n"
                 "plt.title('Decision Tree Rules for Subway Station Archetype Classification', fontsize=12, fontweight='bold')\n"
                 "plt.show()")
    ]
    create_notebook(nb06_cells, os.path.join(nb_dir, "06_decision_tree.ipynb"))

    print("All six Jupyter notebooks successfully generated!")

if __name__ == "__main__":
    generate_all_notebooks()
