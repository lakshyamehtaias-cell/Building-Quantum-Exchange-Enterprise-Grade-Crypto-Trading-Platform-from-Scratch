"""
Forecasting engine using various methods.
"""

import math
from typing import List, Dict, Any, Optional, Tuple

try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    HAS_NUMPY = False

try:
    from sklearn.linear_model import LinearRegression
    HAS_SKLEARN = True
except ImportError:
    HAS_SKLEARN = False


class ForecastingEngine:
    # ... rest of the file remains the same
    """Simple forecasting engine using linear regression or moving averages."""

    def __init__(self, data: List[Dict[str, Any]], x_col: str, y_col: str):
        self.data = data
        self.x_col = x_col
        self.y_col = y_col

    def _prepare_time_series(self) -> Tuple[List[str], List[float]]:
        """Prepare time series data for forecasting."""
        groups = {}
        for r in self.data:
            x_val = str(r.get(self.x_col, '')).strip()
            if not x_val:
                continue
            try:
                y_val = float(str(r.get(self.y_col, 0)).replace(',', '').replace('$', '').strip())
            except (ValueError, TypeError):
                y_val = 0

            if x_val not in groups:
                groups[x_val] = []
            groups[x_val].append(y_val)

        sorted_items = sorted(groups.items())
        x_vals = [item[0] for item in sorted_items]
        y_vals = [sum(item[1]) / len(item[1]) for item in sorted_items]

        return x_vals, y_vals

    def forecast_linear(self, periods: int = 5) -> Tuple[Optional[List[str]], Optional[List[float]]]:
        """Linear regression forecast."""
        x_vals, y_vals = self._prepare_time_series()
        n = len(x_vals)
        if n < 2:
            return None, None

        if HAS_SKLEARN and HAS_NUMPY:
            X = np.array(range(n)).reshape(-1, 1)
            y = np.array(y_vals)
            model = LinearRegression()
            model.fit(X, y)
            future_X = np.array(range(n, n + periods)).reshape(-1, 1)
            predictions = model.predict(future_X)
            return x_vals, predictions.tolist()
        else:
            xs = list(range(n))
            mean_x = sum(xs) / n
            mean_y = sum(y_vals) / n
            numerator = sum((xs[i] - mean_x) * (y_vals[i] - mean_y) for i in range(n))
            denominator = sum((x - mean_x) ** 2 for x in xs)
            slope = numerator / denominator if denominator else 0
            intercept = mean_y - slope * mean_x
            predictions = [slope * (n + i) + intercept for i in range(periods)]
            return x_vals, predictions

    def forecast_ma(self, window: int = 3, periods: int = 5) -> Tuple[Optional[List[str]], Optional[List[float]]]:
        """Moving average forecast."""
        x_vals, y_vals = self._prepare_time_series()
        n = len(y_vals)
        if n < window:
            return None, None

        ma_vals = []
        for i in range(n - window + 1):
            ma_vals.append(sum(y_vals[i:i+window]) / window)

        last_ma = ma_vals[-1] if ma_vals else 0
        predictions = [last_ma] * periods
        return x_vals, predictions

    def forecast_ets(self, periods: int = 5) -> Tuple[Optional[List[str]], Optional[List[float]]]:
        """Exponential smoothing forecast."""
        x_vals, y_vals = self._prepare_time_series()
        n = len(y_vals)
        if n < 2:
            return None, None

        alpha = 0.3
        smoothed = [y_vals[0]]
        for i in range(1, n):
            smoothed.append(alpha * y_vals[i] + (1 - alpha) * smoothed[-1])

        last_val = smoothed[-1]
        predictions = [last_val] * periods
        return x_vals, predictions