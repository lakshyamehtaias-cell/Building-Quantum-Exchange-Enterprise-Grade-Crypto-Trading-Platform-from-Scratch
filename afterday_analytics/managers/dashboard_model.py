"""
Dashboard Object Model for Afterday Analytics Studio.
Supports Worksheet Visual References, KPI Cards, Shapes, Text, Buttons, Images, Tables, Gauges, and Maps.
"""

import uuid
from typing import Any, Dict, List, Optional, Tuple


class DashboardObject:
    """Base model for any object placed on a Dashboard canvas."""

    def __init__(
        self,
        obj_id: Optional[str] = None,
        obj_type: str = "generic",
        x: int = 50,
        y: int = 50,
        width: int = 300,
        height: int = 200,
        z_index: int = 1,
        title: str = "New Object",
        locked: bool = False,
        properties: Optional[Dict[str, Any]] = None,
    ):
        self.id = obj_id or str(uuid.uuid4())
        self.type = obj_type
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.z_index = z_index
        self.title = title
        self.locked = locked
        self.properties = properties or {
            "bg_color": "#FFFFFF",
            "border_color": "#CBD5E1",
            "border_width": 1,
            "opacity": 1.0,
            "shadow": False,
            "font_family": "Segoe UI",
            "font_size": 10,
            "font_color": "#0F172A",
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "type": self.type,
            "x": self.x,
            "y": self.y,
            "width": self.width,
            "height": self.height,
            "z_index": self.z_index,
            "title": self.title,
            "locked": self.locked,
            "properties": self.properties,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DashboardObject":
        obj_type = data.get("type", "generic")
        if obj_type == "worksheet_ref":
            return VisualReferenceObject.from_dict(data)
        elif obj_type == "kpi":
            return KPICardObject.from_dict(data)
        return cls(
            obj_id=data.get("id"),
            obj_type=obj_type,
            x=data.get("x", 50),
            y=data.get("y", 50),
            width=data.get("width", 300),
            height=data.get("height", 200),
            z_index=data.get("z_index", 1),
            title=data.get("title", "New Object"),
            locked=data.get("locked", False),
            properties=data.get("properties", {}),
        )


class VisualReferenceObject(DashboardObject):
    """Refers to an existing Worksheet Visualization without duplicating chart code or data."""

    def __init__(self, worksheet_id: str, visual_id: str, **kwargs):
        kwargs["obj_type"] = "worksheet_ref"
        super().__init__(**kwargs)
        self.worksheet_id = worksheet_id
        self.visual_id = visual_id

    def to_dict(self) -> Dict[str, Any]:
        d = super().to_dict()
        d.update({
            "worksheet_id": self.worksheet_id,
            "visual_id": self.visual_id,
        })
        return d

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "VisualReferenceObject":
        return cls(
            worksheet_id=data.get("worksheet_id", ""),
            visual_id=data.get("visual_id", ""),
            obj_id=data.get("id"),
            x=data.get("x", 50),
            y=data.get("y", 50),
            width=data.get("width", 400),
            height=data.get("height", 300),
            z_index=data.get("z_index", 1),
            title=data.get("title", "Worksheet Visual Reference"),
            locked=data.get("locked", False),
            properties=data.get("properties", {}),
        )


class KPICardObject(DashboardObject):
    """Standalone KPI Summary Card object."""

    def __init__(self, metric_name: str = "", value: str = "0", target: str = "0", **kwargs):
        kwargs["obj_type"] = "kpi"
        super().__init__(**kwargs)
        self.metric_name = metric_name
        self.value = value
        self.target = target

    def to_dict(self) -> Dict[str, Any]:
        d = super().to_dict()
        d.update({
            "metric_name": self.metric_name,
            "value": self.value,
            "target": self.target,
        })
        return d

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "KPICardObject":
        return cls(
            metric_name=data.get("metric_name", ""),
            value=data.get("value", "0"),
            target=data.get("target", "0"),
            obj_id=data.get("id"),
            x=data.get("x", 50),
            y=data.get("y", 50),
            width=data.get("width", 200),
            height=data.get("height", 120),
            z_index=data.get("z_index", 1),
            title=data.get("title", "KPI Card"),
            locked=data.get("locked", False),
            properties=data.get("properties", {}),
        )


class DashboardModel:
    """Represents a single Dashboard containing multiple objects."""

    def __init__(self, dashboard_id: str, name: str, theme: str = "Classic Blue"):
        self.id = dashboard_id
        self.name = name
        self.theme = theme
        self.objects: Dict[str, DashboardObject] = {}
        self.grid_size = 20
        self.snap_to_grid = True
        self.show_grid = True
        self.width = 1920
        self.height = 1080

    def add_object(self, obj: DashboardObject):
        self.objects[obj.id] = obj

    def remove_object(self, obj_id: str):
        if obj_id in self.objects:
            del self.objects[obj_id]

    def get_object(self, obj_id: str) -> Optional[DashboardObject]:
        return self.objects.get(obj_id)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "theme": self.theme,
            "grid_size": self.grid_size,
            "snap_to_grid": self.snap_to_grid,
            "show_grid": self.show_grid,
            "width": self.width,
            "height": self.height,
            "objects": [obj.to_dict() for obj in self.objects.values()],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DashboardModel":
        model = cls(
            dashboard_id=data.get("id", str(uuid.uuid4())),
            name=data.get("name", "New Dashboard"),
            theme=data.get("theme", "Classic Blue"),
        )
        model.grid_size = data.get("grid_size", 20)
        model.snap_to_grid = data.get("snap_to_grid", True)
        model.show_grid = data.get("show_grid", True)
        model.width = data.get("width", 1920)
        model.height = data.get("height", 1080)

        for obj_dict in data.get("objects", []):
            obj = DashboardObject.from_dict(obj_dict)
            model.add_object(obj)

        return model