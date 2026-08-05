"""
Worksheet Manager for Afterday Analytics Studio.
Handles creation, reordering, state persistence, and field configurations.
"""

import uuid
from typing import Any, Dict, List, Optional


class WorksheetModel:
    """Model representing a single Worksheet's state and visual parameters."""

    def __init__(self, ws_id: str, name: str):
        self.id = ws_id
        self.name = name
        self.chart_type = "Bar"
        self.selected_x_fields: List[str] = []
        self.selected_y_fields: List[str] = []
        self.selected_legend_fields: List[str] = []
        self.selected_color_fields: List[str] = []
        self.selected_size_fields: List[str] = []
        self.selected_tooltip_fields: List[str] = []
        self.selected_filter_fields: List[str] = []
        self.selected_group_fields: List[str] = []
        self.agg_type = "Auto"
        self.sort_order = "Descending"
        self.top_n = 8
        self.show_trendline = False
        self.show_data_labels = True
        self.theme_name = "Classic Blue"
        self.filters = {}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "chart_type": self.chart_type,
            "selected_x_fields": self.selected_x_fields,
            "selected_y_fields": self.selected_y_fields,
            "selected_legend_fields": self.selected_legend_fields,
            "selected_color_fields": self.selected_color_fields,
            "selected_size_fields": self.selected_size_fields,
            "selected_tooltip_fields": self.selected_tooltip_fields,
            "selected_filter_fields": self.selected_filter_fields,
            "selected_group_fields": self.selected_group_fields,
            "agg_type": self.agg_type,
            "sort_order": self.sort_order,
            "top_n": self.top_n,
            "show_trendline": self.show_trendline,
            "show_data_labels": self.show_data_labels,
            "theme_name": self.theme_name,
            "filters": self.filters,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WorksheetModel":
        ws = cls(ws_id=data.get("id", str(uuid.uuid4())), name=data.get("name", "Worksheet"))
        ws.chart_type = data.get("chart_type", "Bar")
        ws.selected_x_fields = data.get("selected_x_fields", [])
        ws.selected_y_fields = data.get("selected_y_fields", [])
        ws.selected_legend_fields = data.get("selected_legend_fields", [])
        ws.selected_color_fields = data.get("selected_color_fields", [])
        ws.selected_size_fields = data.get("selected_size_fields", [])
        ws.selected_tooltip_fields = data.get("selected_tooltip_fields", [])
        ws.selected_filter_fields = data.get("selected_filter_fields", [])
        ws.selected_group_fields = data.get("selected_group_fields", [])
        ws.agg_type = data.get("agg_type", "Auto")
        ws.sort_order = data.get("sort_order", "Descending")
        ws.top_n = data.get("top_n", 8)
        ws.show_trendline = data.get("show_trendline", False)
        ws.show_data_labels = data.get("show_data_labels", True)
        ws.theme_name = data.get("theme_name", "Classic Blue")
        ws.filters = data.get("filters", {})
        return ws


class WorksheetManager:
    """Manages the full lifecycle of worksheets in the project."""

    def __init__(self, app):
        self.app = app
        self.worksheets: Dict[str, WorksheetModel] = {}
        self.order: List[str] = []
        self.active_worksheet_id: Optional[str] = None
        self._init_defaults()

    def _init_defaults(self):
        ws1 = self.create_worksheet("Sales")
        ws2 = self.create_worksheet("Profit")
        ws3 = self.create_worksheet("Customers")
        self.active_worksheet_id = ws1.id

    def create_worksheet(self, name: str = "New Worksheet") -> WorksheetModel:
        ws_id = str(uuid.uuid4())
        ws = WorksheetModel(ws_id, name)
        self.worksheets[ws_id] = ws
        self.order.append(ws_id)
        if self.app and hasattr(self.app, "_update_project_tree"):
            self.app._update_project_tree()
        return ws

    def duplicate_worksheet(self, ws_id: str) -> Optional[WorksheetModel]:
        if ws_id not in self.worksheets:
            return None
        orig = self.worksheets[ws_id]
        data = orig.to_dict()
        data["id"] = str(uuid.uuid4())
        data["name"] = f"{orig.name} (Copy)"
        new_ws = WorksheetModel.from_dict(data)
        self.worksheets[new_ws.id] = new_ws
        idx = self.order.index(ws_id)
        self.order.insert(idx + 1, new_ws.id)
        if self.app and hasattr(self.app, "_update_project_tree"):
            self.app._update_project_tree()
        return new_ws

    def rename_worksheet(self, ws_id: str, new_name: str) -> bool:
        if ws_id in self.worksheets:
            self.worksheets[ws_id].name = new_name
            if self.app and hasattr(self.app, "_update_project_tree"):
                self.app._update_project_tree()
            return True
        return False

    def delete_worksheet(self, ws_id: str) -> bool:
        if ws_id in self.worksheets and len(self.order) > 1:
            del self.worksheets[ws_id]
            self.order.remove(ws_id)
            if self.active_worksheet_id == ws_id:
                self.active_worksheet_id = self.order[0]
            if self.app and hasattr(self.app, "_update_project_tree"):
                self.app._update_project_tree()
            return True
        return False

    def reorder_worksheet(self, ws_id: str, new_index: int):
        if ws_id in self.order and 0 <= new_index < len(self.order):
            self.order.remove(ws_id)
            self.order.insert(new_index, ws_id)
            if self.app and hasattr(self.app, "_update_project_tree"):
                self.app._update_project_tree()

    def get_active_worksheet(self) -> Optional[WorksheetModel]:
        if self.active_worksheet_id and self.active_worksheet_id in self.worksheets:
            return self.worksheets[self.active_worksheet_id]
        return None