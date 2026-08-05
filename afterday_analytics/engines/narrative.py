"""
Smart narrative generator.
"""

from typing import List, Dict, Any, Tuple


class SmartNarrativeGenerator:
    """Generate smart narratives from data."""

    def __init__(self, data: List[Dict[str, Any]]):
        self.data = data

    def generate(self, x_col: str, y_col: str, aggregated_data: List[Tuple[str, float]]) -> str:
        """Generate a narrative from aggregated data."""
        if not aggregated_data:
            return "No data available for narrative."

        total = sum(val for _, val in aggregated_data)

        narrative = []
        narrative.append(f"📝 Smart Narrative: {y_col} by {x_col}")
        narrative.append("=" * 50)
        narrative.append("")

        # Overview
        narrative.append(f"Based on the analysis of {len(self.data):,} records, ")

        # Find top and bottom
        top_item = aggregated_data[0] if aggregated_data else None
        bottom_item = aggregated_data[-1] if aggregated_data else None

        if top_item and bottom_item:
            narrative.append(f"the highest {y_col} is found in '{top_item[0]}' ")
            if len(aggregated_data) > 1:
                narrative.append(f"with {top_item[1]:,.1f}, while the lowest is ")
                narrative.append(f"'{bottom_item[0]}' with {bottom_item[1]:,.1f}.")
            else:
                narrative.append(f"with {top_item[1]:,.1f}.")

        narrative.append("")

        # Trends and patterns
        if len(aggregated_data) > 2:
            narrative.append("Key observations:")
            for i, (label, value) in enumerate(aggregated_data[:5]):
                pct = (value / total * 100) if total else 0
                narrative.append(f"• '{label}' accounts for {value:,.1f} ({pct:.1f}%)")

            if len(aggregated_data) > 5:
                remaining = sum(val for _, val in aggregated_data[5:])
                pct_remaining = (remaining / total * 100) if total else 0
                narrative.append(f"• The remaining {len(aggregated_data) - 5} categories account for {remaining:,.1f} ({pct_remaining:.1f}%)")

        narrative.append("")

        # Recommendation
        if top_item:
            narrative.append("💡 Recommendation:")
            narrative.append(f"Focus resources on '{top_item[0]}' as it has the highest {y_col}.")

            if bottom_item and bottom_item[1] > 0:
                narrative.append(f"Also consider optimizing '{bottom_item[0]}' to improve overall performance.")

        return "\n".join(narrative)