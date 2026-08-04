from typing import Dict, List, Any, Optional

class DashboardBookmark:
    """Represents a saved state of interactive filters and selected page."""
    def __init__(self, name: str, active_page: str, active_filters: Dict[str, Any]):
        self.name = name
        self.active_page = active_page
        self.active_filters = active_filters


class InteractiveViewer:
    """
    Manages the read-only viewer state.
    Intentionally restricts editing capabilities to preserve dashboard security.
    """
    def __init__(self, dashboard_structure: Dict[str, Any]):
        self.dashboard_structure = dashboard_structure
        self.active_filters: Dict[str, Any] = {}
        self.bookmarks: Dict[str, DashboardBookmark] = {}
        self.current_page: str = dashboard_structure.get("pages", ["Overview"])[0]
        self.presentation_mode: bool = False
        self.zoom_level: float = 1.0  # e.g., 1.0 = 100%

    def set_editing_mode(self, enabled: bool) -> str:
        """Viewer mode is strictly view-only. Modification is blocked."""
        if enabled:
            raise PermissionError("Access Denied: Viewer mode is read-only. Editing is disabled.")
        return "Viewer mode is active."

    def apply_filter(self, key: str, value: Any):
        """Applies an interactive visual dashboard-wide filter."""
        self.active_filters[key] = value

    def clear_filter(self, key: str):
        if key in self.active_filters:
            del self.active_filters[key]

    def clear_all_filters(self):
        self.active_filters.clear()

    def drill_down(self, visualization_id: str, field: str, value: Any) -> Dict[str, Any]:
        """
        Simulates a drill-down operation by narrowing filters for a specific visualization
        and returning updated focus metadata.
        """
        self.apply_filter(field, value)
        return {
            "status": "drilled_down",
            "visualization": visualization_id,
            "focused_field": field,
            "focused_value": value,
            "current_filters": self.active_filters,
        }

    def drill_through(self, source_viz_id: str, target_page_id: str, row_keys: Dict[str, Any]) -> Dict[str, Any]:
        """
        Simulates navigation to another detailed dashboard page, carrying over context filters.
        """
        self.current_page = target_page_id
        for k, v in row_keys.items():
            self.apply_filter(k, v)
        return {
            "status": "drilled_through",
            "navigated_to": target_page_id,
            "active_filters": self.active_filters,
        }

    def save_bookmark(self, bookmark_name: str) -> str:
        """Saves current interactive state (filters and active page) as a bookmark."""
        bookmark = DashboardBookmark(bookmark_name, self.current_page, self.active_filters.copy())
        self.bookmarks[bookmark_name] = bookmark
        return f"Bookmark '{bookmark_name}' saved successfully."

    def apply_bookmark(self, bookmark_name: str) -> bool:
        """Restores a saved bookmark state."""
        bookmark = self.bookmarks.get(bookmark_name)
        if not bookmark:
            return False
        self.current_page = bookmark.active_page
        self.active_filters = bookmark.active_filters.copy()
        return True

    def toggle_presentation_mode(self) -> bool:
        """Toggles full-screen viewer presentation mode."""
        self.presentation_mode = not self.presentation_mode
        return self.presentation_mode

    def set_zoom(self, level: float) -> float:
        """Zoom in or out of visualizations."""
        if level <= 0.1:
            level = 0.1
        elif level >= 5.0:
            level = 5.0
        self.zoom_level = level
        return self.zoom_level
