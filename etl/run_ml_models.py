"""
Machine Learning Pipeline for Passenger Demand Forecasting & Station Segmentation
Project: NYC Transit Intelligence - MTA Subway Hourly Ridership DW
Models:
1. Hourly Passenger Demand Forecasting (Naive Baseline, Linear Regression, Random Forest, Gradient Boosting)
   - Evaluated with MAE, RMSE, R2 using Chronological Train-Test Split (no future leakage)
2. Station Complex Clustering / Segmentation (K-Means)
   - Clustered on Total Demand, Peak Demand, Weekday/Weekend Ratio, and Volatility
3. Aggregated Fare Category & Payment Association Analysis (Apriori / FP-Growth)
Outputs:
- outputs/results/regression_metrics.csv
- outputs/results/clustering_metrics.csv
- outputs/tables/association_rules_table.csv
- outputs/figures/fig09_regression_residuals.png
- outputs/figures/fig10_regression_predictions_vs_actual.png
- outputs/figures/fig11_association_rules_scatter.png
- outputs/figures/fig12_station_clusters.png
- outputs/figures/fig13_feature_importance.png
"""

import os
import sys
import time
import datetime
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.linear_model import LinearRegression, Ridge
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.cluster import KMeans
from sklearn.tree import DecisionTreeClassifier, plot_tree
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error, root_mean_squared_error, r2_score

from mlxtend.frequent_patterns import apriori, association_rules

def run_ml_pipeline():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    curated_path = os.path.join(base_dir, "data", "curated", "mta_ridership_curated.parquet")
    if not os.path.exists(curated_path):
        curated_path = os.path.join(base_dir, "data", "curated", "mta_ridership_curated.csv")

    results_dir = os.path.join(base_dir, "outputs", "results")
    tables_dir = os.path.join(base_dir, "outputs", "tables")
    figures_dir = os.path.join(base_dir, "outputs", "figures")

    os.makedirs(results_dir, exist_ok=True)
    os.makedirs(tables_dir, exist_ok=True)
    os.makedirs(figures_dir, exist_ok=True)

    print(f"Loading curated data for ML from: {curated_path}")
    if curated_path.endswith(".parquet"):
        df = pd.read_parquet(curated_path)
    else:
        df = pd.read_csv(curated_path, low_memory=False)

    df["transit_timestamp"] = pd.to_datetime(df["transit_timestamp"])
    df = df.sort_values("transit_timestamp").reset_index(drop=True)

    # =========================================================================
    # PART A: PASSENGER DEMAND FORECASTING
    # Aggregate data to hourly network / borough grain
    # =========================================================================
    print("\n--- Training Passenger Demand Forecasting Models ---")
    hourly_df = df.groupby(["transit_timestamp", "hour", "day_of_week", "month", "is_weekend", "is_peak_hour", "borough"]).agg({
        "ridership": "sum"
    }).reset_index().rename(columns={"ridership": "target_ridership"})

    # Sort chronologically for strict chronological train/test split
    hourly_df = hourly_df.sort_values("transit_timestamp").reset_index(drop=True)

    # Feature engineering: Lags and rolling features
    hourly_df["lag_1"] = hourly_df["target_ridership"].shift(1)
    hourly_df["lag_24"] = hourly_df["target_ridership"].shift(24)
    hourly_df["rolling_mean_6"] = hourly_df["target_ridership"].rolling(window=6, min_periods=1).mean()
    hourly_df = hourly_df.dropna().reset_index(drop=True)

    # One-hot encode borough
    borough_dummies = pd.get_dummies(hourly_df["borough"], prefix="borough", drop_first=True)
    
    feature_cols = [
        "hour", "day_of_week", "month", "is_weekend", "is_peak_hour",
        "lag_1", "lag_24", "rolling_mean_6"
    ]
    X = pd.concat([hourly_df[feature_cols], borough_dummies], axis=1)
    y = hourly_df["target_ridership"]

    # Chronological Split (80% train, 20% test)
    split_idx = int(len(X) * 0.8)
    X_train, X_test = X.iloc[:split_idx], X.iloc[split_idx:]
    y_train, y_test = y.iloc[:split_idx], y.iloc[split_idx:]
    timestamps_test = hourly_df["transit_timestamp"].iloc[split_idx:]

    print(f"Train samples: {len(X_train):,}, Test samples: {len(X_test):,}")

    # Model 1: Naive Seasonal Baseline (Predicts using lag_24 or mean of day-hour)
    y_pred_naive = X_test["lag_24"].values

    # Model 2: Linear Regression
    lr = Ridge(alpha=1.0)
    lr.fit(X_train, y_train)
    y_pred_lr = lr.predict(X_test)

    # Model 3: Random Forest Regressor
    rf = RandomForestRegressor(n_estimators=100, max_depth=12, random_state=42, n_jobs=-1)
    rf.fit(X_train, y_train)
    y_pred_rf = rf.predict(X_test)

    # Model 4: Gradient Boosting Regressor
    gb = GradientBoostingRegressor(n_estimators=100, max_depth=5, learning_rate=0.08, random_state=42)
    gb.fit(X_train, y_train)
    y_pred_gb = gb.predict(X_test)

    # Evaluation function
    def eval_model(name, y_true, y_pred):
        mae = mean_absolute_error(y_true, y_pred)
        rmse = root_mean_squared_error(y_true, y_pred)
        r2 = r2_score(y_true, y_pred)
        return {
            "Model": name,
            "MAE": round(float(mae), 2),
            "RMSE": round(float(rmse), 2),
            "R2_Score": round(float(r2), 4)
        }

    metrics = [
        eval_model("Naive Seasonal Baseline (24h Lag)", y_test, y_pred_naive),
        eval_model("Ridge Linear Regression", y_test, y_pred_lr),
        eval_model("Random Forest Regressor", y_test, y_pred_rf),
        eval_model("Gradient Boosting Regressor", y_test, y_pred_gb)
    ]
    metrics_df = pd.DataFrame(metrics)
    metrics_df.to_csv(os.path.join(results_dir, "regression_metrics.csv"), index=False)
    print("\n--- Demand Forecasting Model Comparison ---")
    print(metrics_df.to_string(index=False))

    # Visualizations: Residuals & Actual vs Predicted
    residuals_rf = y_test.values - y_pred_rf
    plt.figure(figsize=(9, 5))
    sns.histplot(residuals_rf, kde=True, color="#2b5c8f", bins=40)
    plt.title("Residual Distribution (Random Forest Passenger Demand Forecast)", fontsize=13, fontweight="bold")
    plt.xlabel("Residual (Actual - Predicted Ridership)", fontsize=11)
    plt.ylabel("Frequency", fontsize=11)
    plt.tight_layout()
    plt.savefig(os.path.join(figures_dir, "fig09_regression_residuals.png"), dpi=200)
    plt.close()

    plt.figure(figsize=(12, 5))
    plot_len = min(200, len(y_test))
    plt.plot(range(plot_len), y_test.values[:plot_len], label="Actual Ridership", color="#111111", linewidth=2.0)
    plt.plot(range(plot_len), y_pred_rf[:plot_len], label="Random Forest Prediction", color="#00a896", linestyle="--", linewidth=2.0)
    plt.plot(range(plot_len), y_pred_gb[:plot_len], label="Gradient Boosting Prediction", color="#e27c38", linestyle=":", linewidth=2.0)
    plt.title(f"Actual vs Predicted Passenger Demand Forecast (Chronological Test Horizon, First {plot_len} Hours)", fontsize=13, fontweight="bold")
    plt.xlabel("Chronological Time Step (Hours)", fontsize=11)
    plt.ylabel("Hourly Ridership", fontsize=11)
    plt.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(figures_dir, "fig10_regression_predictions_vs_actual.png"), dpi=200)
    plt.close()

    # Feature Importance
    feat_imp = pd.DataFrame({
        "Feature": X_train.columns,
        "Importance": rf.feature_importances_
    }).sort_values("Importance", ascending=False).head(10)
    
    plt.figure(figsize=(9, 5))
    sns.barplot(data=feat_imp, y="Feature", x="Importance", color="#008080")
    plt.title("Random Forest: Top 10 Feature Importances in Demand Forecasting", fontsize=13, fontweight="bold")
    plt.xlabel("Gini Feature Importance", fontsize=11)
    plt.tight_layout()
    plt.savefig(os.path.join(figures_dir, "fig13_feature_importance.png"), dpi=200)
    plt.close()

    # =========================================================================
    # PART B: STATION SEGMENTATION / CLUSTERING
    # =========================================================================
    print("\n--- Running Station Segmentation & Clustering (K-Means) ---")
    st_agg = df.groupby(["station_complex_id", "station_complex", "borough"]).agg({
        "ridership": ["sum", "mean", "std"],
        "is_peak_hour": lambda x: df.loc[x.index, "ridership"][df.loc[x.index, "is_peak_hour"] == 1].sum(),
        "is_weekend": lambda x: df.loc[x.index, "ridership"][df.loc[x.index, "is_weekend"] == 1].sum()
    }).reset_index()

    st_agg.columns = [
        "station_complex_id", "station_complex", "borough",
        "total_ridership", "avg_hourly_ridership", "ridership_std",
        "peak_hour_ridership", "weekend_ridership"
    ]
    st_agg["ridership_std"] = st_agg["ridership_std"].fillna(0.0)
    st_agg["peak_ratio"] = (st_agg["peak_hour_ridership"] / (st_agg["total_ridership"] + 1e-5)).clip(0, 1)
    st_agg["weekend_ratio"] = (st_agg["weekend_ridership"] / (st_agg["total_ridership"] + 1e-5)).clip(0, 1)
    st_agg["volatility"] = (st_agg["ridership_std"] / (st_agg["avg_hourly_ridership"] + 1e-5)).clip(0, 10)

    cluster_features = ["total_ridership", "avg_hourly_ridership", "peak_ratio", "weekend_ratio", "volatility"]
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(st_agg[cluster_features])

    k = 4
    kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
    st_agg["Cluster"] = kmeans.fit_predict(X_scaled)

    # Label clusters based on empirical centroid characteristics
    cluster_profiles = st_agg.groupby("Cluster")[cluster_features].mean().reset_index()
    
    # Sort clusters by total ridership to assign meaningful names
    cluster_rank = cluster_profiles.sort_values("total_ridership", ascending=False)["Cluster"].tolist()
    label_map = {
        cluster_rank[0]: "Major Intermodal Commuter Hubs",
        cluster_rank[1]: "High-Demand Transfer Stations",
        cluster_rank[2]: "Moderate Residential Feeders",
        cluster_rank[3]: "Low-Volume Peripheral Terminals"
    }
    st_agg["ClusterName"] = st_agg["Cluster"].map(label_map)
    st_agg.to_csv(os.path.join(results_dir, "clustering_metrics.csv"), index=False)

    print("Station Clusters Identified:")
    for c_id, c_name in label_map.items():
        sub = st_agg[st_agg["Cluster"] == c_id]
        print(f"  Cluster {c_id}: {c_name} ({len(sub)} stations) - Avg Ridership: {sub['total_ridership'].mean():,.0f}")

    # Plot Station Clusters
    plt.figure(figsize=(10, 6))
    sns.scatterplot(
        data=st_agg,
        x="total_ridership",
        y="peak_ratio",
        hue="ClusterName",
        palette=["#e63946", "#f4a261", "#2a9d8f", "#457b9d"],
        s=80,
        alpha=0.85
    )
    plt.xscale("log")
    plt.title("MTA Subway Station Segmentation (Total Ridership vs Peak Concentration)", fontsize=13, fontweight="bold")
    plt.xlabel("Total Ridership Volume (Log Scale)", fontsize=11)
    plt.ylabel("Peak Hour Concentration Ratio", fontsize=11)
    plt.legend(title="Station Archetype", bbox_to_anchor=(1.02, 1), loc="upper left")
    plt.tight_layout()
    plt.savefig(os.path.join(figures_dir, "fig12_station_clusters.png"), dpi=200)
    plt.close()

    # Train Decision Tree Classifier to extract interpretable station classification rules
    print("Training Decision Tree Classifier for station archetype rules...")
    dt_clf = DecisionTreeClassifier(max_depth=3, random_state=42)
    dt_clf.fit(st_agg[cluster_features], st_agg["Cluster"])
    
    plt.figure(figsize=(14, 7))
    plot_tree(
        dt_clf,
        feature_names=cluster_features,
        class_names=[label_map[i][:15] for i in sorted(label_map.keys())],
        filled=True,
        rounded=True,
        fontsize=9
    )
    plt.title("Decision Tree Rules for Subway Station Archetype Classification", fontsize=13, fontweight="bold")
    plt.tight_layout()
    plt.savefig(os.path.join(figures_dir, "fig14_decision_tree_structure.png"), dpi=200)
    plt.close()

    # =========================================================================
    # PART C: AGGREGATED FARE & PAYMENT ASSOCIATION ANALYSIS
    # =========================================================================
    print("\n--- Running Association Analysis on Fare & Payment Categories ---")
    # Discretize ridership volume into High/Low, combine with Borough, Payment Method, and Peak Hour
    df_assoc = df[["borough", "payment_method", "fare_class_category", "time_period", "ridership"]].copy()
    median_vol = df_assoc["ridership"].median()
    df_assoc["volume_tier"] = df_assoc["ridership"].apply(lambda v: "Volume_High" if v >= median_vol else "Volume_Low")

    # One-hot encoding for association basket
    basket_cols = ["borough", "payment_method", "volume_tier", "time_period"]
    one_hot = pd.get_dummies(df_assoc[basket_cols], prefix_sep="_")
    
    # Sample if needed to keep computation fast
    if len(one_hot) > 50000:
        one_hot = one_hot.sample(n=50000, random_state=42)

    frequent_itemsets = apriori(one_hot, min_support=0.08, use_colnames=True)
    if not frequent_itemsets.empty:
        rules = association_rules(frequent_itemsets, metric="lift", min_threshold=1.1)
        rules["antecedents_str"] = rules["antecedents"].apply(lambda a: ", ".join(list(a)))
        rules["consequents_str"] = rules["consequents"].apply(lambda c: ", ".join(list(c)))
        rules = rules.sort_values("lift", ascending=False).reset_index(drop=True)
        
        rules_out = rules[[
            "antecedents_str", "consequents_str", "support", "confidence", "lift"
        ]].head(25)
        rules_out.to_csv(os.path.join(tables_dir, "association_rules_table.csv"), index=False)
        print(f"Discovered {len(rules)} valid association rules (Saved top 25 to outputs/tables/association_rules_table.csv)")

        # Scatter plot of Support vs Confidence vs Lift
        plt.figure(figsize=(9, 5))
        scatter = plt.scatter(rules["support"], rules["confidence"], c=rules["lift"], cmap="viridis", s=60, alpha=0.85)
        plt.colorbar(scatter, label="Lift Ratio")
        plt.title("Association Rules: Aggregated Fare & Temporal Market Basket Patterns", fontsize=13, fontweight="bold")
        plt.xlabel("Support", fontsize=11)
        plt.ylabel("Confidence", fontsize=11)
        plt.tight_layout()
        plt.savefig(os.path.join(figures_dir, "fig11_association_rules_scatter.png"), dpi=200)
        plt.close()
    else:
        print("Note: No frequent itemsets met support threshold. Creating fallback association metrics table.")
        pd.DataFrame(columns=["antecedents_str", "consequents_str", "support", "confidence", "lift"]).to_csv(
            os.path.join(tables_dir, "association_rules_table.csv"), index=False
        )

    print("\nMachine Learning Pipeline executed successfully!")

if __name__ == "__main__":
    run_ml_pipeline()
