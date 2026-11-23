"""
Power BI PBIP Project Generator for NYC Transit Intelligence
Generates:
- powerbi/NYCTransitAnalytics.pbip
- powerbi/NYCTransitAnalytics.Report/definition.pbir
- powerbi/NYCTransitAnalytics.SemanticModel/definition.pbism
- powerbi/NYCTransitAnalytics.SemanticModel/model.bim
Configures complete tabular star schema, conformed dimensions, relationships, and all 10 required DAX measures.
"""

import json
import os
import sys

def generate_pbip():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    target_root = os.path.join(base_dir, "powerbi")
    export_dir = os.path.join(base_dir, "outputs", "powerbi_exports").replace("\\", "/")

    report_dir = os.path.join(target_root, "NYCTransitAnalytics.Report")
    model_dir = os.path.join(target_root, "NYCTransitAnalytics.SemanticModel")
    os.makedirs(report_dir, exist_ok=True)
    os.makedirs(model_dir, exist_ok=True)

    # 1. PBIP file
    pbip_path = os.path.join(target_root, "NYCTransitAnalytics.pbip")
    with open(pbip_path, "w", encoding="utf-8") as f:
        json.dump({
            "version": "1.0",
            "artifacts": [
                {"report": {"path": "NYCTransitAnalytics.Report"}}
            ],
            "settings": {"enableAutoAuth": True}
        }, f, indent=2)

    # 2. PBIR file
    pbir_path = os.path.join(report_dir, "definition.pbir")
    with open(pbir_path, "w", encoding="utf-8") as f:
        json.dump({
            "version": "1.0",
            "datasetReference": {
                "byPath": {"path": "../NYCTransitAnalytics.SemanticModel"},
                "byConnection": None
            }
        }, f, indent=2)

    # 3. PBISM file
    pbism_path = os.path.join(model_dir, "definition.pbism")
    with open(pbism_path, "w", encoding="utf-8") as f:
        json.dump({"version": "1.0"}, f, indent=2)

    # 4. model.bim Semantic Model
    model = {
        "name": "NYCTransitAnalyticsDW",
        "compatibilityLevel": 1550,
        "model": {
            "culture": "en-US",
            "dataAccessOptions": {
                "legacyRedirects": True,
                "returnErrorValuesAsNull": True
            },
            "defaultPowerBIDataSourceVersion": "powerBI_V3",
            "sourceQueryCulture": "en-US",
            "tables": [
                {
                    "name": "dim_date",
                    "columns": [
                        {"name": "DateKey", "dataType": "int64", "sourceColumn": "DateKey", "isKey": True, "summarizeBy": "none"},
                        {"name": "FullDate", "dataType": "dateTime", "sourceColumn": "FullDate"},
                        {"name": "Day", "dataType": "int64", "sourceColumn": "Day", "summarizeBy": "none"},
                        {"name": "DayName", "dataType": "string", "sourceColumn": "DayName"},
                        {"name": "DayOfWeek", "dataType": "int64", "sourceColumn": "DayOfWeek", "summarizeBy": "none"},
                        {"name": "Week", "dataType": "int64", "sourceColumn": "Week", "summarizeBy": "none"},
                        {"name": "Month", "dataType": "int64", "sourceColumn": "Month", "summarizeBy": "none"},
                        {"name": "MonthName", "dataType": "string", "sourceColumn": "MonthName"},
                        {"name": "Quarter", "dataType": "int64", "sourceColumn": "Quarter", "summarizeBy": "none"},
                        {"name": "Year", "dataType": "int64", "sourceColumn": "Year", "summarizeBy": "none"},
                        {"name": "IsWeekend", "dataType": "int64", "sourceColumn": "IsWeekend", "summarizeBy": "none"}
                    ],
                    "partitions": [{
                        "name": "dim_date-Partition",
                        "mode": "import",
                        "source": {
                            "type": "m",
                            "expression": [
                                "let",
                                f'    Source = Csv.Document(File.Contents("{export_dir}/dim_date.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),',
                                '    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),',
                                '    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{{"DateKey", Int64.Type}, {"FullDate", type date}, {"Day", Int64.Type}, {"DayName", type text}, {"DayOfWeek", Int64.Type}, {"Week", Int64.Type}, {"Month", Int64.Type}, {"MonthName", type text}, {"Quarter", Int64.Type}, {"Year", Int64.Type}, {"IsWeekend", Int64.Type}})',
                                "in",
                                '    #"Changed Type"'
                            ]
                        }
                    }]
                },
                {
                    "name": "dim_time",
                    "columns": [
                        {"name": "TimeKey", "dataType": "int64", "sourceColumn": "TimeKey", "isKey": True, "summarizeBy": "none"},
                        {"name": "Hour", "dataType": "int64", "sourceColumn": "Hour", "summarizeBy": "none"},
                        {"name": "TimePeriod", "dataType": "string", "sourceColumn": "TimePeriod"},
                        {"name": "IsPeakHour", "dataType": "int64", "sourceColumn": "IsPeakHour", "summarizeBy": "none"}
                    ],
                    "partitions": [{
                        "name": "dim_time-Partition",
                        "mode": "import",
                        "source": {
                            "type": "m",
                            "expression": [
                                "let",
                                f'    Source = Csv.Document(File.Contents("{export_dir}/dim_time.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),',
                                '    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),',
                                '    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{{"TimeKey", Int64.Type}, {"Hour", Int64.Type}, {"TimePeriod", type text}, {"IsPeakHour", Int64.Type}})',
                                "in",
                                '    #"Changed Type"'
                            ]
                        }
                    }]
                },
                {
                    "name": "dim_borough",
                    "columns": [
                        {"name": "BoroughKey", "dataType": "int64", "sourceColumn": "BoroughKey", "isKey": True, "summarizeBy": "none"},
                        {"name": "BoroughName", "dataType": "string", "sourceColumn": "BoroughName"}
                    ],
                    "partitions": [{
                        "name": "dim_borough-Partition",
                        "mode": "import",
                        "source": {
                            "type": "m",
                            "expression": [
                                "let",
                                f'    Source = Csv.Document(File.Contents("{export_dir}/dim_borough.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),',
                                '    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),',
                                '    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{{"BoroughKey", Int64.Type}, {"BoroughName", type text}})',
                                "in",
                                '    #"Changed Type"'
                            ]
                        }
                    }]
                },
                {
                    "name": "dim_station",
                    "columns": [
                        {"name": "StationKey", "dataType": "int64", "sourceColumn": "StationKey", "isKey": True, "summarizeBy": "none"},
                        {"name": "StationComplexID", "dataType": "string", "sourceColumn": "StationComplexID"},
                        {"name": "StationComplex", "dataType": "string", "sourceColumn": "StationComplex"},
                        {"name": "BoroughKey", "dataType": "int64", "sourceColumn": "BoroughKey", "summarizeBy": "none"},
                        {"name": "Latitude", "dataType": "double", "sourceColumn": "Latitude"},
                        {"name": "Longitude", "dataType": "double", "sourceColumn": "Longitude"}
                    ],
                    "partitions": [{
                        "name": "dim_station-Partition",
                        "mode": "import",
                        "source": {
                            "type": "m",
                            "expression": [
                                "let",
                                f'    Source = Csv.Document(File.Contents("{export_dir}/dim_station.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),',
                                '    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),',
                                '    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{{"StationKey", Int64.Type}, {"StationComplexID", type text}, {"StationComplex", type text}, {"BoroughKey", Int64.Type}, {"Latitude", type number}, {"Longitude", type number}})',
                                "in",
                                '    #"Changed Type"'
                            ]
                        }
                    }]
                },
                {
                    "name": "dim_payment_method",
                    "columns": [
                        {"name": "PaymentMethodKey", "dataType": "int64", "sourceColumn": "PaymentMethodKey", "isKey": True, "summarizeBy": "none"},
                        {"name": "PaymentMethod", "dataType": "string", "sourceColumn": "PaymentMethod"}
                    ],
                    "partitions": [{
                        "name": "dim_payment_method-Partition",
                        "mode": "import",
                        "source": {
                            "type": "m",
                            "expression": [
                                "let",
                                f'    Source = Csv.Document(File.Contents("{export_dir}/dim_payment_method.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),',
                                '    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),',
                                '    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{{"PaymentMethodKey", Int64.Type}, {"PaymentMethod", type text}})',
                                "in",
                                '    #"Changed Type"'
                            ]
                        }
                    }]
                },
                {
                    "name": "dim_fare_category",
                    "columns": [
                        {"name": "FareCategoryKey", "dataType": "int64", "sourceColumn": "FareCategoryKey", "isKey": True, "summarizeBy": "none"},
                        {"name": "FareClassCategory", "dataType": "string", "sourceColumn": "FareClassCategory"}
                    ],
                    "partitions": [{
                        "name": "dim_fare_category-Partition",
                        "mode": "import",
                        "source": {
                            "type": "m",
                            "expression": [
                                "let",
                                f'    Source = Csv.Document(File.Contents("{export_dir}/dim_fare_category.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),',
                                '    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),',
                                '    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{{"FareCategoryKey", Int64.Type}, {"FareClassCategory", type text}})',
                                "in",
                                '    #"Changed Type"'
                            ]
                        }
                    }]
                },
                {
                    "name": "fact_hourly_ridership",
                    "columns": [
                        {"name": "HourlyRidershipKey", "dataType": "int64", "sourceColumn": "HourlyRidershipKey", "isKey": True, "summarizeBy": "none"},
                        {"name": "DateKey", "dataType": "int64", "sourceColumn": "DateKey", "summarizeBy": "none"},
                        {"name": "TimeKey", "dataType": "int64", "sourceColumn": "TimeKey", "summarizeBy": "none"},
                        {"name": "StationKey", "dataType": "int64", "sourceColumn": "StationKey", "summarizeBy": "none"},
                        {"name": "TransitModeKey", "dataType": "int64", "sourceColumn": "TransitModeKey", "summarizeBy": "none"},
                        {"name": "PaymentMethodKey", "dataType": "int64", "sourceColumn": "PaymentMethodKey", "summarizeBy": "none"},
                        {"name": "FareCategoryKey", "dataType": "int64", "sourceColumn": "FareCategoryKey", "summarizeBy": "none"},
                        {"name": "StationComplexID", "dataType": "string", "sourceColumn": "StationComplexID"},
                        {"name": "Ridership", "dataType": "double", "sourceColumn": "Ridership"},
                        {"name": "Transfers", "dataType": "double", "sourceColumn": "Transfers"}
                    ],
                    "measures": [
                        {"name": "Total Ridership", "expression": "SUM(fact_hourly_ridership[Ridership])", "formatString": "#,0"},
                        {"name": "Average Daily Ridership", "expression": "AVERAGEX(VALUES(dim_date[FullDate]), [Total Ridership])", "formatString": "#,0.0"},
                        {"name": "Total Transfers", "expression": "SUM(fact_hourly_ridership[Transfers])", "formatString": "#,0"},
                        {"name": "Transfer Percentage", "expression": "DIVIDE([Total Transfers], [Total Ridership], 0) * 100", "formatString": "0.00\"%\""},
                        {"name": "Average Hourly Ridership", "expression": "AVERAGEX(VALUES(dim_time[Hour]), [Total Ridership])", "formatString": "#,0.0"},
                        {"name": "Peak Hour Ridership", "expression": "CALCULATE([Total Ridership], dim_time[IsPeakHour] = 1)", "formatString": "#,0"},
                        {"name": "Year-over-Year Ridership Growth", "expression": "VAR Curr = [Total Ridership] VAR Prior = CALCULATE([Total Ridership], SAMEPERIODLASTYEAR(dim_date[FullDate])) RETURN DIVIDE(Curr - Prior, Prior, 0) * 100", "formatString": "0.00\"%\""},
                        {"name": "OMNY Share", "expression": "DIVIDE(CALCULATE([Total Ridership], dim_payment_method[PaymentMethod] = \"OMNY\"), [Total Ridership], 0) * 100", "formatString": "0.00\"%\""},
                        {"name": "MetroCard Share", "expression": "DIVIDE(CALCULATE([Total Ridership], dim_payment_method[PaymentMethod] = \"MetroCard\"), [Total Ridership], 0) * 100", "formatString": "0.00\"%\""},
                        {"name": "Borough Ridership Share", "expression": "DIVIDE([Total Ridership], CALCULATE([Total Ridership], ALLSELECTED(dim_borough)), 0) * 100", "formatString": "0.00\"%\""}
                    ],
                    "partitions": [{
                        "name": "fact_hourly_ridership-Partition",
                        "mode": "import",
                        "source": {
                            "type": "m",
                            "expression": [
                                "let",
                                f'    Source = Csv.Document(File.Contents("{export_dir}/fact_hourly_ridership.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),',
                                '    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),',
                                '    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{{"HourlyRidershipKey", Int64.Type}, {"DateKey", Int64.Type}, {"TimeKey", Int64.Type}, {"StationKey", Int64.Type}, {"TransitModeKey", Int64.Type}, {"PaymentMethodKey", Int64.Type}, {"FareCategoryKey", Int64.Type}, {"StationComplexID", type text}, {"Ridership", type number}, {"Transfers", type number}})',
                                "in",
                                '    #"Changed Type"'
                            ]
                        }
                    }]
                },
                {
                    "name": "fact_station_daily_ridership",
                    "columns": [
                        {"name": "StationDailyKey", "dataType": "int64", "sourceColumn": "StationDailyKey", "isKey": True, "summarizeBy": "none"},
                        {"name": "DateKey", "dataType": "int64", "sourceColumn": "DateKey", "summarizeBy": "none"},
                        {"name": "StationKey", "dataType": "int64", "sourceColumn": "StationKey", "summarizeBy": "none"},
                        {"name": "BoroughKey", "dataType": "int64", "sourceColumn": "BoroughKey", "summarizeBy": "none"},
                        {"name": "TotalRidership", "dataType": "double", "sourceColumn": "TotalRidership"},
                        {"name": "TotalTransfers", "dataType": "double", "sourceColumn": "TotalTransfers"},
                        {"name": "AverageHourlyRidership", "dataType": "double", "sourceColumn": "AverageHourlyRidership"},
                        {"name": "PeakHourlyRidership", "dataType": "double", "sourceColumn": "PeakHourlyRidership"},
                        {"name": "PeakHour", "dataType": "int64", "sourceColumn": "PeakHour", "summarizeBy": "none"}
                    ],
                    "partitions": [{
                        "name": "fact_station_daily_ridership-Partition",
                        "mode": "import",
                        "source": {
                            "type": "m",
                            "expression": [
                                "let",
                                f'    Source = Csv.Document(File.Contents("{export_dir}/fact_station_daily_ridership.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),',
                                '    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),',
                                '    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{{"StationDailyKey", Int64.Type}, {"DateKey", Int64.Type}, {"StationKey", Int64.Type}, {"BoroughKey", Int64.Type}, {"TotalRidership", type number}, {"TotalTransfers", type number}, {"AverageHourlyRidership", type number}, {"PeakHourlyRidership", type number}, {"PeakHour", Int64.Type}})',
                                "in",
                                '    #"Changed Type"'
                            ]
                        }
                    }]
                }
            ],
            "relationships": [
                {
                    "name": "rel_date_fact_hourly",
                    "fromTable": "fact_hourly_ridership",
                    "fromColumn": "DateKey",
                    "toTable": "dim_date",
                    "toColumn": "DateKey"
                },
                {
                    "name": "rel_time_fact_hourly",
                    "fromTable": "fact_hourly_ridership",
                    "fromColumn": "TimeKey",
                    "toTable": "dim_time",
                    "toColumn": "TimeKey"
                },
                {
                    "name": "rel_station_fact_hourly",
                    "fromTable": "fact_hourly_ridership",
                    "fromColumn": "StationKey",
                    "toTable": "dim_station",
                    "toColumn": "StationKey"
                },
                {
                    "name": "rel_borough_station",
                    "fromTable": "dim_station",
                    "fromColumn": "BoroughKey",
                    "toTable": "dim_borough",
                    "toColumn": "BoroughKey"
                },
                {
                    "name": "rel_payment_fact_hourly",
                    "fromTable": "fact_hourly_ridership",
                    "fromColumn": "PaymentMethodKey",
                    "toTable": "dim_payment_method",
                    "toColumn": "PaymentMethodKey"
                },
                {
                    "name": "rel_fare_fact_hourly",
                    "fromTable": "fact_hourly_ridership",
                    "fromColumn": "FareCategoryKey",
                    "toTable": "dim_fare_category",
                    "toColumn": "FareCategoryKey"
                },
                {
                    "name": "rel_date_fact_daily",
                    "fromTable": "fact_station_daily_ridership",
                    "fromColumn": "DateKey",
                    "toTable": "dim_date",
                    "toColumn": "DateKey"
                },
                {
                    "name": "rel_station_fact_daily",
                    "fromTable": "fact_station_daily_ridership",
                    "fromColumn": "StationKey",
                    "toTable": "dim_station",
                    "toColumn": "StationKey"
                },
                {
                    "name": "rel_borough_fact_daily",
                    "fromTable": "fact_station_daily_ridership",
                    "fromColumn": "BoroughKey",
                    "toTable": "dim_borough",
                    "toColumn": "BoroughKey"
                }
            ]
        }
    }

    target_bim = os.path.join(model_dir, "model.bim")
    with open(target_bim, "w", encoding="utf-8") as f:
        json.dump(model, f, indent=2)

    print(f"Generated Power BI PBIP Project successfully: {pbip_path}")
    print(f"Generated Semantic Model BIM: {target_bim}")

if __name__ == "__main__":
    generate_pbip()
