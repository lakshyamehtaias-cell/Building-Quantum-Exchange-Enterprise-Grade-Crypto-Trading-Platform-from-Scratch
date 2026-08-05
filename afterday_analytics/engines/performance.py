"""
Performance analyzer.
"""

from typing import Dict, Any


class PerformanceAnalyzer:
    """Performance analysis and reporting."""

    def __init__(self):
        self.metrics: Dict[str, float] = {
            'render_time': 0,
            'data_load_time': 0,
            'query_time': 0,
            'row_count': 0,
            'column_count': 0,
        }

    def record_render_time(self, time_ms: float) -> None:
        self.metrics['render_time'] = time_ms

    def record_data_load(self, time_ms: float, rows: int, cols: int) -> None:
        self.metrics['data_load_time'] = time_ms
        self.metrics['row_count'] = rows
        self.metrics['column_count'] = cols

    def get_report(self) -> str:
        """Generate performance report."""
        lines = []
        lines.append("⚡ Performance Analyzer Report")
        lines.append("=" * 50)
        lines.append("")
        lines.append(f"Render Time: {self.metrics['render_time']:.2f} ms")
        lines.append(f"Data Load Time: {self.metrics['data_load_time']:.2f} ms")
        lines.append(f"Rows: {self.metrics['row_count']:,.0f}")
        lines.append(f"Columns: {self.metrics['column_count']:,.0f}")
        lines.append("")

        # Recommendations
        if self.metrics['row_count'] > 100000:
            lines.append("⚠️ Large dataset detected (>100K rows). Consider filtering or aggregating.")
        if self.metrics['render_time'] > 500:
            lines.append("⚠️ Render time is high (>500ms). Consider simplifying the visual.")
        if self.metrics['column_count'] > 50:
            lines.append("⚠️ Many columns (>50). Consider removing unused columns.")

        if len(lines) == 6:  # Only header and metrics
            lines.append("✅ Performance is good!")

        return "\n".join(lines)