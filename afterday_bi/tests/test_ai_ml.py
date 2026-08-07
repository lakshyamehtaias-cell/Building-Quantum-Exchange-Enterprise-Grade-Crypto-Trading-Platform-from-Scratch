import pandas as pd
import pytest
from afterday_bi.ai.ml_engine import MLAnalyticsEngine
from afterday_bi.ai.chat_assistant import AIChatAssistant

def test_anomaly_detection():
    df = pd.DataFrame({
        "vals": [10, 11, 10, 12, 10, 100, 11, 10] # 100 is clearly anomalous
    })
    res = MLAnalyticsEngine.detect_anomalies(df, "vals", threshold_std=1.5)
    assert res.loc[5, "is_anomaly"] == True
    assert res.loc[0, "is_anomaly"] == False

def test_forecasting():
    df = pd.DataFrame({
        "date": pd.date_range("2025-01-01", periods=5),
        "sales": [10, 20, 30, 40, 50]
    })
    res = MLAnalyticsEngine.forecast_values(df, "date", "sales", periods=3)
    assert len(res) == 8 # 5 original + 3 forecasts
    assert res.iloc[-1]["type"] == "Forecast"
    # Linear trend should output 60, 70, 80 for forecast
    assert res.iloc[-1]["sales"] == 80.0

def test_ai_assistant():
    assistant = AIChatAssistant()
    resp = assistant.ask_ai("Show me total sales by region")
    assert "SELECT Region" in resp

    resp2 = assistant.ask_ai("generate a summary narrative")
    assert "Trend" in resp2

    layout = assistant.generate_dashboard_layout("SaaS Metrics")
    assert "SaaS Metrics" in layout["title"]
    assert len(layout["visuals"]) == 3
