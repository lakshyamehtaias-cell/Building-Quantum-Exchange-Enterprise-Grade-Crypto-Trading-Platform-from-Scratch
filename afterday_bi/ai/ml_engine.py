import pandas as pd
import numpy as np

class MLAnalyticsEngine:
    """
    Core ML Capabilities of Afterday BI:
    - Anomaly detection
    - Forecasting (Time Series)
    - Feature Importance / Correlation Matrix
    - Linear Regression model comparison
    """
    @staticmethod
    def detect_anomalies(df: pd.DataFrame, col_name: str, threshold_std: float = 2.0) -> pd.DataFrame:
        """
        Flags rows exceeding standard deviation bounds.
        """
        df = df.copy()
        if col_name not in df.columns:
            return df

        series = pd.to_numeric(df[col_name], errors='coerce')
        mean = series.mean()
        std = series.std()

        if pd.isnull(std) or std == 0:
            df["is_anomaly"] = False
            return df

        df["anomaly_score"] = (series - mean).abs() / std
        df["is_anomaly"] = df["anomaly_score"] > threshold_std
        return df

    @staticmethod
    def forecast_values(df: pd.DataFrame, date_col: str, value_col: str, periods: int = 12) -> pd.DataFrame:
        """
        Builds trend-based linear extrapolation forecasting for time series visual representation.
        """
        df = df.copy()
        df[date_col] = pd.to_datetime(df[date_col])
        df = df.sort_values(by=date_col).reset_index(drop=True)

        vals = pd.to_numeric(df[value_col], errors='coerce').interpolate().tolist()
        n = len(vals)
        if n < 2:
            # Not enough values, replicate last value
            forecast_vals = [vals[-1] if n > 0 else 0] * periods
        else:
            # Linear trend fitting
            x = np.arange(n)
            slope, intercept = np.polyfit(x, vals, 1)
            forecast_vals = [slope * (n + i) + intercept for i in range(periods)]

        # Extrapolate date indexes
        last_date = df[date_col].max()
        forecast_dates = pd.date_range(start=last_date, periods=periods + 1, freq='D')[1:]

        forecast_df = pd.DataFrame({
            date_col: forecast_dates,
            value_col: forecast_vals,
            "type": "Forecast"
        })

        df["type"] = "Actual"
        return pd.concat([df, forecast_df], ignore_index=True)

    @staticmethod
    def compute_correlation_matrix(df: pd.DataFrame) -> pd.DataFrame:
        """
        Returns Pearson correlation matrix for numeric columns.
        """
        numeric_df = df.select_dtypes(include=[np.number])
        return numeric_df.corr()

    @staticmethod
    def feature_importance(df: pd.DataFrame, target_col: str) -> dict:
        """
        Computes absolute correlation importance relative to a numeric target column.
        """
        if target_col not in df.columns:
            return {}

        corr_matrix = MLAnalyticsEngine.compute_correlation_matrix(df)
        if target_col not in corr_matrix.columns:
            return {}

        corrs = corr_matrix[target_col].abs().drop(target_col, errors='ignore')
        corrs = corrs.fillna(0.0).sort_values(ascending=False)
        return corrs.to_dict()
