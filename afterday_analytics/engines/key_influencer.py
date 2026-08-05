"""
Key Influencer analyzer.
"""

from typing import List, Dict, Any


class KeyInfluencerAnalyzer:
    """Analyze key influencers in the data."""

    def __init__(self, data: List[Dict[str, Any]], target_col: str, target_val: Any):
        self.data = data
        self.target_col = target_col
        self.target_val = target_val

    def analyze(self, max_influencers: int = 10) -> List[Dict[str, Any]]:
        """Find key influencers for the target."""
        # Calculate baseline
        total_rows = len(self.data)
        target_rows = sum(1 for r in self.data if str(r.get(self.target_col, '')) == str(self.target_val))
        baseline_pct = target_rows / total_rows if total_rows else 0

        influencers = []

        # Check each categorical column
        for col in self.data[0].keys() if self.data else []:
            if col == self.target_col:
                continue

            # Group by this column
            groups = {}
            for r in self.data:
                key = str(r.get(col, ''))
                if not key:
                    continue
                if key not in groups:
                    groups[key] = {'total': 0, 'target': 0}
                groups[key]['total'] += 1
                if str(r.get(self.target_col, '')) == str(self.target_val):
                    groups[key]['target'] += 1

            # Calculate impact for each value
            for val, stats in groups.items():
                if stats['total'] < 3:  # Skip small groups
                    continue
                pct = stats['target'] / stats['total'] if stats['total'] else 0
                impact = pct - baseline_pct

                if abs(impact) > 0.05:  # Only significant impacts
                    influencers.append({
                        'dimension': col,
                        'value': val,
                        'impact': impact,
                        'count': stats['total'],
                        'target_count': stats['target'],
                    })

        # Sort by absolute impact
        influencers.sort(key=lambda x: abs(x['impact']), reverse=True)
        return influencers[:max_influencers]