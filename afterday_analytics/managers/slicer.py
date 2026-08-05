"""
Slicer Manager - Power BI style slicers.
"""

from typing import Dict, List, Any


class SlicerManager:
    """Manages slicers (visual filters) for the dashboard."""

    def __init__(self, app):
        self.app = app
        self.slicers: Dict[str, Dict] = {}
        self.slicer_filters: Dict[str, List[str]] = {}
        self.sync_groups: Dict[str, List[str]] = {}

    def add_slicer(self, col: str, title: str = "", slicer_type: str = "dropdown") -> str:
        """Add a new slicer."""
        slicer_id = f"slicer_{len(self.slicers)}"
        self.slicers[slicer_id] = {
            'col': col,
            'title': title or col,
            'type': slicer_type,
            'values': sorted(set(str(r.get(col, '')) for r in self.app.loaded_data if r.get(col, '') != '')),
        }
        self.slicer_filters[slicer_id] = []
        return slicer_id

    def update_slicer(self, slicer_id: str, selected_values: List[str]) -> None:
        """Update a slicer's selected values."""
        if slicer_id in self.slicer_filters:
            self.slicer_filters[slicer_id] = selected_values
            self._apply_slicer_filters()

    def sync_slicers(self, group_name: str, slicer_ids: List[str]) -> None:
        """Sync slicers in a group."""
        self.sync_groups[group_name] = slicer_ids

    def _apply_slicer_filters(self) -> None:
        """Apply all slicer filters to the app."""
        filters = []
        for sid, values in self.slicer_filters.items():
            if values:
                col = self.slicers[sid]['col']
                for val in values:
                    filters.append((col, val))

        self.app.slicer_filters = filters
        self.app._render_canvas_graphics()
        self.app._render_filter_breadcrumbs()