import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Any, Optional, Tuple

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("afterday_analytics.core.analytics")

# Conditional imports of ML and Stats libraries
try:
    from statsmodels.tsa.arima.model import ARIMA
    HAS_STATSMODELS = True
except ImportError:
    HAS_STATSMODELS = False
    logger.warning("statsmodels is not available; ARIMA forecast fallback is enabled.")

try:
    from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
    from sklearn.tree import DecisionTreeRegressor, DecisionTreeClassifier
    from sklearn.preprocessing import LabelEncoder
    HAS_SKLEARN = True
except ImportError:
    HAS_SKLEARN = False
    logger.warning("scikit-learn is not available; Key Influencers machine learning fallback is enabled.")


class AdvancedAnalyticsEngine:
    """
    Advanced BI Analytics Engine providing Forecasting, Statistical Explanations,
    Key Influencers (Machine Learning), and Smart Narrative.
    """

    # --- FORECASTING ---

    @staticmethod
    def forecast(
        series: pd.Series,
        periods: int = 12,
        method: str = "Linear Regression",
        confidence_level: float = 0.95
    ) -> Dict[str, Any]:
        """
        Computes forecasts on numeric time-series or numerical sequence.
        Supported methods: 'Linear Regression', 'Moving Average', 'Exponential Smoothing', 'ARIMA'.
        Returns a dictionary containing forecast values, historical values, and confidence intervals.
        """
        logger.info(f"Running forecast on series of length {len(series)} using method '{method}'")
        if len(series) < 3:
            raise ValueError("Time series must have at least 3 historical points for forecasting.")

        y = series.astype(float).dropna().values
        n = len(y)
        x = np.arange(n)

        forecast_idx = np.arange(n, n + periods)
        forecast_values = np.zeros(periods)
        lower_bound = np.zeros(periods)
        upper_bound = np.zeros(periods)

        # Standard error estimation for confidence intervals
        z_score = 1.96 if confidence_level == 0.95 else (1.645 if confidence_level == 0.90 else 2.576)

        try:
            if method == "Linear Regression":
                slope, intercept = np.polyfit(x, y, 1)
                forecast_values = slope * forecast_idx + intercept
                residuals = y - (slope * x + intercept)
                se = np.std(residuals) if len(residuals) > 0 else 1.0
                margin = z_score * se * np.sqrt(1 + 1.0/n + (forecast_idx - np.mean(x))**2 / max(1e-5, np.sum((x - np.mean(x))**2)))
                lower_bound = forecast_values - margin
                upper_bound = forecast_values + margin

            elif method == "Moving Average":
                window = min(12, max(2, n // 3))
                temp_y = list(y)
                for i in range(periods):
                    ma_val = np.mean(temp_y[-window:])
                    forecast_values[i] = ma_val
                    temp_y.append(ma_val)
                se = np.std(np.diff(y)) if len(y) > 1 else np.std(y)
                margin = z_score * se * np.sqrt(np.arange(1, periods + 1))
                lower_bound = forecast_values - margin
                upper_bound = forecast_values + margin

            elif method == "Exponential Smoothing":
                alpha = 0.3
                level = y[0]
                levels = []
                for val in y:
                    level = alpha * val + (1 - alpha) * level
                    levels.append(level)
                forecast_values.fill(level)
                se = np.std(y - np.array(levels))
                margin = z_score * se * np.sqrt(1 + alpha**2 * np.arange(periods))
                lower_bound = forecast_values - margin
                upper_bound = forecast_values + margin

            elif method == "ARIMA" and HAS_STATSMODELS:
                try:
                    model = ARIMA(y, order=(1, 1, 1))
                    results = model.fit()
                    forecast_res = results.get_forecast(steps=periods)
                    forecast_values = forecast_res.predicted_mean
                    conf_int = forecast_res.conf_int(alpha=1 - confidence_level)
                    lower_bound = conf_int[:, 0]
                    upper_bound = conf_int[:, 1]
                except Exception as inner_e:
                    logger.warning(f"ARIMA fit failed, falling back to Exponential Smoothing: {inner_e}")
                    return AdvancedAnalyticsEngine.forecast(series, periods, "Exponential Smoothing", confidence_level)

            else:
                logger.warning(f"Fallback forecast method triggered for: {method}")
                return AdvancedAnalyticsEngine.forecast(series, periods, "Exponential Smoothing", confidence_level)

        except Exception as e:
            logger.error(f"Forecasting error: {e}")
            raise RuntimeError(f"Error computing forecast: {e}")

        # Map to native floats for JSON serializability
        return {
            "historical": [float(v) for v in y],
            "forecast": [float(v) for v in forecast_values],
            "lower": [float(v) for v in lower_bound],
            "upper": [float(v) for v in upper_bound],
            "index": list(range(1, n + periods + 1)),
            "historical_len": int(n),
            "forecast_len": int(periods)
        }

    # --- EXPLAIN DATA ---

    @staticmethod
    def explain_data(df: pd.DataFrame) -> Dict[str, Any]:
        """
        Performs diagnostic analysis over a dataset and returns quality scores,
        distributions, correlations, outliers, missing values, and duplicate detections.
        """
        logger.info(f"Explaining dataset of shape {df.shape}")
        total_rows = len(df)
        if total_rows == 0:
            return {"error": "Dataset is empty"}

        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        categorical_cols = df.select_dtypes(exclude=[np.number]).columns.tolist()

        # 1. Missing Values & Duplicates
        missing_counts = df.isnull().sum().to_dict()
        missing_pct = {col: float(count / total_rows * 100) for col, count in missing_counts.items()}
        duplicate_count = int(df.duplicated().sum())
        duplicate_pct = float(duplicate_count / total_rows * 100)

        # 2. Statistical summary & outliers for numeric columns
        stat_summary = {}
        outliers_detected = {}
        distributions = {}

        for col in numeric_cols:
            col_series = df[col].dropna()
            if len(col_series) == 0:
                continue

            # Core Stats
            mean_val = float(col_series.mean())
            median_val = float(col_series.median())
            std_val = float(col_series.std()) if len(col_series) > 1 else 0.0
            var_val = float(col_series.var()) if len(col_series) > 1 else 0.0
            min_val = float(col_series.min())
            max_val = float(col_series.max())

            q1 = float(col_series.quantile(0.25))
            q3 = float(col_series.quantile(0.75))
            iqr = q3 - q1

            # Mode
            mode_series = col_series.mode()
            mode_val = float(mode_series.iloc[0]) if not mode_series.empty else mean_val

            # Outlier detection (IQR)
            lower_thresh = q1 - 1.5 * iqr
            upper_thresh = q3 + 1.5 * iqr
            outlier_mask = (col_series < lower_thresh) | (col_series > upper_thresh)
            outliers_count = int(outlier_mask.sum())
            outliers_detected[col] = {
                "count": outliers_count,
                "percentage": float(outliers_count / len(col_series) * 100),
                "lower_threshold": lower_thresh,
                "upper_threshold": upper_thresh
            }

            # Distribution shape
            skew = float(col_series.skew()) if len(col_series) > 2 else 0.0
            kurt = float(col_series.kurt()) if len(col_series) > 3 else 0.0
            dist_shape = "Normal"
            if skew > 1:
                dist_shape = "Highly Right-Skewed"
            elif skew < -1:
                dist_shape = "Highly Left-Skewed"
            elif abs(skew) < 0.5:
                dist_shape = "Symmetric (Normal-like)"

            stat_summary[col] = {
                "mean": mean_val,
                "median": median_val,
                "mode": mode_val,
                "std": std_val,
                "variance": var_val,
                "min": min_val,
                "max": max_val,
                "q1": q1,
                "q3": q3,
                "iqr": iqr
            }

            distributions[col] = {
                "skewness": skew,
                "kurtosis": kurt,
                "shape": dist_shape
            }

        # 3. Correlation Matrix
        corr_matrix = {}
        if len(numeric_cols) > 1:
            try:
                corr_df = df[numeric_cols].corr()
                for col1 in numeric_cols:
                    corr_matrix[col1] = {}
                    for col2 in numeric_cols:
                        val = corr_df.loc[col1, col2]
                        corr_matrix[col1][col2] = float(val) if not pd.isna(val) else 0.0
            except Exception as ce:
                logger.error(f"Error computing correlation matrix: {ce}")

        # 4. Data Quality Score calculation
        total_fields = total_rows * len(df.columns)
        total_missing = sum(missing_counts.values())
        missing_ratio = total_missing / max(1, total_fields)
        outlier_ratio = sum([info["count"] for info in outliers_detected.values()]) / max(1, total_rows * max(1, len(numeric_cols)))

        quality_score = 100.0 - (missing_ratio * 50.0) - (duplicate_pct * 0.5) - (outlier_ratio * 30.0)
        quality_score = max(0.0, min(100.0, quality_score))

        return {
            "shape": {"rows": total_rows, "columns": len(df.columns)},
            "data_quality_score": round(quality_score, 1),
            "missing_values": {
                "counts": missing_counts,
                "percentages": missing_pct
            },
            "duplicates": {
                "count": duplicate_count,
                "percentage": duplicate_pct
            },
            "statistical_summary": stat_summary,
            "outliers": outliers_detected,
            "distributions": distributions,
            "correlations": corr_matrix,
            "column_types": {
                "numeric": numeric_cols,
                "categorical": categorical_cols
            }
        }

    # --- KEY INFLUENCERS ---

    @staticmethod
    def key_influencers(df: pd.DataFrame, target_col: str) -> Dict[str, Any]:
        """
        Determines feature importances and correlation rankings on a target variable
        using Machine Learning modeling (Random Forest/Decision Tree) or Pearson rankings.
        """
        logger.info(f"Finding key influencers for target column '{target_col}'")
        if target_col not in df.columns:
            raise KeyError(f"Target column '{target_col}' does not exist in dataset.")

        feature_cols = [c for c in df.columns if c != target_col]
        if not feature_cols:
            return {"error": "No other features available in dataset to analyze influence."}

        df_encoded = df.copy()
        encoders = {}
        for col in df_encoded.columns:
            if not pd.api.types.is_numeric_dtype(df_encoded[col]):
                df_encoded[col] = df_encoded[col].fillna("Missing")
                if HAS_SKLEARN:
                    le = LabelEncoder()
                    df_encoded[col] = le.fit_transform(df_encoded[col].astype(str))
                    encoders[col] = le
                else:
                    df_encoded[col] = df_encoded[col].astype("category").cat.codes
            else:
                mean_v = df_encoded[col].mean() if df_encoded[col].dropna().size > 0 else 0
                df_encoded[col] = df_encoded[col].fillna(mean_v)

        is_numeric = pd.api.types.is_numeric_dtype(df[target_col])
        X = df_encoded[feature_cols].values
        y = df_encoded[target_col].values

        importances = {}
        model_used = "Pearson Correlation"

        if HAS_SKLEARN and len(df) >= 5:
            try:
                if is_numeric:
                    rf = RandomForestRegressor(n_estimators=50, max_depth=5, random_state=42)
                    rf.fit(X, y)
                    feats_imp = rf.feature_importances_
                    model_used = "Random Forest Regressor"
                else:
                    rf = RandomForestClassifier(n_estimators=50, max_depth=5, random_state=42)
                    rf.fit(X, y)
                    feats_imp = rf.feature_importances_
                    model_used = "Random Forest Classifier"

                for col, imp in zip(feature_cols, feats_imp):
                    importances[col] = float(imp)
            except Exception as e:
                logger.warning(f"ML model fit failed, falling back to correlation: {e}")

        correlations = {}
        for col in feature_cols:
            if pd.api.types.is_numeric_dtype(df_encoded[col]):
                try:
                    corr_val = float(df_encoded[col].corr(df_encoded[target_col]))
                    correlations[col] = corr_val if not pd.isna(corr_val) else 0.0
                except Exception:
                    correlations[col] = 0.0
            else:
                correlations[col] = 0.0

        if not importances:
            total_corr = sum([abs(c) for c in correlations.values()]) or 1.0
            for col, corr in correlations.items():
                importances[col] = abs(corr) / total_corr

        sorted_influencers = sorted(importances.items(), key=lambda item: item[1], reverse=True)

        report = f"Key Influencers Analysis for '{target_col}' using {model_used}.\n"
        report += "=" * 60 + "\n"
        for i, (col, imp) in enumerate(sorted_influencers[:5]):
            corr_sign = ""
            corr_val = correlations.get(col, 0.0)
            if corr_val > 0.3:
                corr_sign = " (Positive association)"
            elif corr_val < -0.3:
                corr_sign = " (Negative association)"

            report += f"{i+1}. Column '{col}' is a major driver with {imp*100:.1f}% relative importance.{corr_sign}\n"

        if not sorted_influencers:
            report += "No significant drivers detected in other columns."

        return {
            "target": target_col,
            "is_numeric": is_numeric,
            "model_type": model_used,
            "importances": importances,
            "correlations": correlations,
            "ranked_influencers": sorted_influencers,
            "report": report
        }

    # --- SMART NARRATIVE ---

    @staticmethod
    def smart_narrative(df: pd.DataFrame, target_col: Optional[str] = None) -> Dict[str, Any]:
        """
        Synthesizes historical trends, key metrics, and distribution summaries
        into a natural-language narrative report comprising Executive Summaries,
        KPIs, Trends, Growth, Loss Analysis, and Business Recommendations.
        """
        logger.info("Generating smart narrative reports")
        total_rows = len(df)
        if total_rows == 0:
            return {"error": "No data available."}

        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        categorical_cols = df.select_dtypes(exclude=[np.number]).columns.tolist()

        exec_summary = (
            f"The analyzed dataset contains {total_rows} recorded entries across {len(df.columns)} columns "
            f"({len(numeric_cols)} numeric, {len(categorical_cols)} categorical). "
        )
        if categorical_cols:
            sample_cat = categorical_cols[0]
            unique_cats = df[sample_cat].nunique()
            exec_summary += f"Data is segmented across '{sample_cat}' with {unique_cats} distinct groups. "

        kpi_text = ""
        primary_kpi = None
        if numeric_cols:
            kpi_text = "Key Performance Indicators (KPIs):\n"
            primary_kpi = numeric_cols[0]
            for col in numeric_cols[:3]:
                total = df[col].sum()
                avg = df[col].mean()
                kpi_text += f" - Total {col}: {total:,.2f} (Average: {avg:,.2f})\n"
        else:
            kpi_text = "No numeric columns found to construct key KPI cards."

        trend_summary = ""
        growth_summary = ""
        if primary_kpi:
            half = total_rows // 2
            if half > 1:
                first_half_mean = df[primary_kpi].iloc[:half].mean()
                second_half_mean = df[primary_kpi].iloc[half:].mean()
                if first_half_mean > 0:
                    pct_change = ((second_half_mean - first_half_mean) / first_half_mean) * 100
                    trend_dir = "increased" if pct_change > 0 else "decreased"
                    trend_summary = (
                        f"Analyzing trends on primary metric '{primary_kpi}': "
                        f"The average values {trend_dir} from {first_half_mean:,.2f} in the first half of records "
                        f"to {second_half_mean:,.2f} in the second half. "
                    )
                    growth_summary = f"Overall growth rate stands at {pct_change:+.1f}% across chronological segments."
                else:
                    trend_summary = "Chronological analysis shows steady metrics with minor variance."
                    growth_summary = "Growth rate is neutral."
            else:
                trend_summary = "Insufficient data points to map structural trends over time."
                growth_summary = "Growth calculations require larger sequences."
        else:
            trend_summary = "Trend summaries require numerical indicators."
            growth_summary = "No growth trends detected."

        loss_summary = ""
        if primary_kpi:
            min_val = df[primary_kpi].min()
            min_indices = df[df[primary_kpi] == min_val].index.tolist()
            loss_summary = f"Performance Minimums: Metric '{primary_kpi}' reached its absolute minimum of {min_val:,.2f} "
            if min_indices:
                loss_summary += f"at record index {min_indices[0]}. "
            negatives = (df[primary_kpi] < 0).sum()
            if negatives > 0:
                loss_summary += f"There are {negatives} recorded instances where the metric dipped below zero, signaling risk."
            else:
                loss_summary += "No negative metrics were recorded, suggesting relative stability."
        else:
            loss_summary = "No numeric data columns to compute financial/operational losses."

        recs = [
            "Maintain rigorous data auditing: Check for missing categorical entries to refine group segments.",
            f"Focus strategy around major drivers: If modeling key influencers, allocate resources to high-impact variables."
        ]
        if primary_kpi:
            recs.append(f"Investigate high variance points in '{primary_kpi}' to stabilize ongoing output operations.")

        return {
            "executive_summary": exec_summary,
            "kpi_summary": kpi_text,
            "trend_summary": trend_summary,
            "growth_summary": growth_summary,
            "loss_analysis": loss_summary,
            "recommendations": recs,
            "full_narrative_text": (
                f"### Executive Summary\n{exec_summary}\n\n"
                f"### KPI Analysis\n{kpi_text}\n"
                f"### Trend Analysis\n{trend_summary}\n\n"
                f"### Growth Summary\n{growth_summary}\n\n"
                f"### Operational Risk / Loss Analysis\n{loss_summary}\n\n"
                f"### Actionable Recommendations\n" + "\n".join([f"- {r}" for r in recs])
            )
        }
