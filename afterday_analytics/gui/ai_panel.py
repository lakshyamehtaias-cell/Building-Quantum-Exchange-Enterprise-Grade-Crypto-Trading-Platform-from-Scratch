import json
import re
from typing import Dict, List, Any, Optional

class LocalAIAssistant:
    """
    Coordinates local LLM (Ollama API) and built-in heuristic AI engines.
    Provides Natural Language Query (NLQ) parsing, forecasting, trend/outlier
    detections, automated SQL / Python / DAX generation, and visual suggestions.
    """
    def __init__(self, model_name: str = "llama3"):
        self.model_name = model_name
        self.ollama_endpoint: str = "http://localhost:11434/api/generate"

    def ask_natural_language_query(self, query: str) -> Dict[str, Any]:
        """
        Processes natural language inputs (e.g. 'Show total sales by region')
        and parses them into structured analytical commands.
        """
        q_lower = query.lower()
        response = {
            "query": query,
            "detected_intent": "Unknown",
            "suggested_visual": "Table",
            "actionable_aggregates": []
        }

        # Match Intent
        if "sales" in q_lower or "revenue" in q_lower:
            response["detected_intent"] = "SumRevenue"
            response["actionable_aggregates"].append("SUM(Revenue)")
            response["suggested_visual"] = "BarChart"
        if "region" in q_lower or "country" in q_lower:
            response["group_by"] = "Country"
            response["suggested_visual"] = "ChoroplethMap"
        if "trend" in q_lower or "forecast" in q_lower:
            response["detected_intent"] = "TimeTrend"
            response["suggested_visual"] = "LineChart"

        return response

    def generate_dax_expression(self, measure_name: str, formula_desc: str) -> str:
        """Generates dynamic DAX-style formulas for calculated measures."""
        desc_lower = formula_desc.lower()
        if "sum" in desc_lower:
            return f"{measure_name} = SUM(Orders[Revenue])"
        elif "average" in desc_lower or "avg" in desc_lower:
            return f"{measure_name} = AVERAGE(Orders[Revenue])"
        elif "count" in desc_lower:
            return f"{measure_name} = DISTINCTCOUNT(Orders[OrderID])"
        return f"{measure_name} = CALCULATE(SUM(Orders[Revenue]))"

    def generate_sql_script(self, table_name: str, group_by_col: str, metric_col: str) -> str:
        """Generates ANSI standard SQL queries."""
        return f"SELECT {group_by_col}, SUM({metric_col}) AS Total_{metric_col} FROM {table_name} GROUP BY {group_by_col} ORDER BY Total_{metric_col} DESC;"

    def generate_python_code(self, df_name: str, col: str) -> str:
        """Generates standard pandas/polars script snippets for custom script blocks."""
        return (
            f"import pandas as pd\n"
            f"# Auto-generated Python script by Afterday AI Assistant\n"
            f"df = {df_name}.copy()\n"
            f"df['{col}_cleaned'] = df['{col}'].fillna(df['{col}'].mean())\n"
            f"print('Data Cleaned Successfully!')"
        )

    def detect_anomalies_and_outliers(self, data_points: List[float]) -> List[Dict[str, Any]]:
        """
        Uses mathematical statistical modeling (z-score) to find anomalies
        and outlier metrics.
        """
        if not data_points or len(data_points) < 3:
            return []

        mean = sum(data_points) / len(data_points)
        # Standard deviation
        variance = sum((x - mean) ** 2 for x in data_points) / len(data_points)
        std_dev = variance ** 0.5
        if std_dev == 0:
            return []

        anomalies = []
        for idx, val in enumerate(data_points):
            z_score = (val - mean) / std_dev
            # standard threshold of 1.5 for smaller datasets
            if abs(z_score) > 1.5:
                anomalies.append({
                    "index": idx,
                    "value": val,
                    "z_score": z_score,
                    "type": "High Outlier" if z_score > 0 else "Low Outlier"
                })
        return anomalies

    def generate_forecast(self, past_series: List[float], periods: int = 3) -> List[float]:
        """
        Calculates simple linear extrapolation time-series forecasting.
        """
        if len(past_series) < 2:
            return past_series + [0.0] * periods

        # Calculate average historical growth step
        diffs = [past_series[i] - past_series[i-1] for i in range(1, len(past_series))]
        avg_step = sum(diffs) / len(diffs)

        forecasted = []
        last_val = past_series[-1]
        for _ in range(periods):
            last_val += avg_step
            forecasted.append(round(last_val, 2))

        return forecasted
