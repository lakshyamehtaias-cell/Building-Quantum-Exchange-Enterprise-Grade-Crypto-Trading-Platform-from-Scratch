"""
Explain Data engine (Tableau-style).
"""

from typing import List, Dict, Any


class ExplainDataEngine:
    """Explain data points (Tableau-style)."""

    def __init__(self, data: List[Dict[str, Any]]):
        self.data = data

    def explain_point(self, x_col: str, y_col: str, value: Any) -> str:
        """Explain a specific data point."""
        # Find the data point
        target_rows = [r for r in self.data if str(r.get(x_col, '')) == str(value)]

        if not target_rows:
            return f"Data point '{value}' not found in column '{x_col}'."

        # Calculate statistics
        all_vals = []
        for r in self.data:
            try:
                all_vals.append(float(r.get(y_col, 0)))
            except (ValueError, TypeError):
                pass

        target_vals = []
        for r in target_rows:
            try:
                target_vals.append(float(r.get(y_col, 0)))
            except (ValueError, TypeError):
                pass

        if not all_vals or not target_vals:
            return f"Could not calculate statistics for '{value}'."

        avg_all = sum(all_vals) / len(all_vals)
        avg_target = sum(target_vals) / len(target_vals)
        diff = avg_target - avg_all
        pct_diff = (diff / avg_all * 100) if avg_all else 0

        explanation = []
        explanation.append(f"📊 Explaining '{value}' in column '{x_col}'")
        explanation.append("=" * 50)
        explanation.append(f"Column analyzed: {y_col}")
        explanation.append(f"Rows matching: {len(target_rows):,}")
        explanation.append(f"Average overall: {avg_all:,.2f}")
        explanation.append(f"Average for '{value}': {avg_target:,.2f}")
        explanation.append(f"Difference: {diff:+,.2f} ({pct_diff:+.1f}%)")

        # Additional context
        if pct_diff > 20:
            explanation.append("🔺 This value is significantly ABOVE average.")
        elif pct_diff < -20:
            explanation.append("🔻 This value is significantly BELOW average.")
        else:
            explanation.append("📌 This value is near the average.")

        # Show distribution
        explanation.append("\n📊 Distribution of values for this point:")
        for r in target_rows[:5]:
            explanation.append(f"  {r.get(x_col, '')}: {r.get(y_col, '')}")

        if len(target_rows) > 5:
            explanation.append(f"  ... and {len(target_rows) - 5} more records.")

        return "\n".join(explanation)