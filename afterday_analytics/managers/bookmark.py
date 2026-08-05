"""
Bookmark Manager - Save and restore views.
"""

import copy
from datetime import datetime
from typing import Dict, Any, Optional


class BookmarkManager:
    """Manages saved views/bookmarks for the dashboard."""

    def __init__(self, app):
        self.app = app
        self.bookmarks: Dict[str, Dict] = {}

    def save_bookmark(self, name: str, description: str = "") -> Dict:
        """Save current view as a bookmark."""
        bookmark = {
            'name': name,
            'description': description,
            'timestamp': datetime.now().isoformat(),
            'state': self.app._snapshot_state(),
            'active_sheet': self.app.active_sheet,
            'selected_x': list(self.app.selected_x_fields),
            'selected_y': list(self.app.selected_y_fields),
            'selected_group': self.app.selected_group,
            'filters': list(self.app.active_filters),
            'drill_filters': list(self.app.drill_filters),
            'chart_type': self.app.current_chart_type,
            'dashboard_mode': self.app.dashboard_mode,
            'dashboard_layout': self.app.dashboard_layout,
            'theme': self.app.current_theme_name,
            'palette_colors': self.app.current_theme,
        }
        self.bookmarks[name] = bookmark
        return bookmark

    def restore_bookmark(self, name: str) -> bool:
        """Restore a saved bookmark."""
        if name not in self.bookmarks:
            return False

        bookmark = self.bookmarks[name]
        self.app._apply_snapshot(bookmark['state'])
        self.app.active_sheet = bookmark['active_sheet']
        self.app.selected_x_fields = list(bookmark['selected_x'])
        self.app.selected_y_fields = list(bookmark['selected_y'])
        self.app.selected_group = bookmark['selected_group']
        self.app.active_filters = list(bookmark['filters'])
        self.app.drill_filters = list(bookmark['drill_filters'])
        self.app.current_chart_type = bookmark['chart_type']
        self.app.dashboard_mode = bookmark.get('dashboard_mode', False)
        self.app.dashboard_layout = bookmark.get('dashboard_layout', [])

        if 'theme' in bookmark:
            self.app.current_theme_name = bookmark['theme']
        if 'palette_colors' in bookmark:
            self.app.current_theme = bookmark['palette_colors']

        self.app._update_palette_combo()
        self.app._update_drop_zones()
        self.app._render_canvas_graphics()
        self.app._push_history()
        return True

    def delete_bookmark(self, name: str) -> bool:
        """Delete a bookmark."""
        if name in self.bookmarks:
            del self.bookmarks[name]
            return True
        return False