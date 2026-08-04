import json
from typing import List, Dict, Any, Optional

class InteractiveChartWidget:
    """
    Simulates interactive visualization widgets (Plotly / Apache ECharts).
    Supports animations, cross-filtering, pan, zoom, legends, and drill-downs.
    """
    def __init__(self, chart_id: str, chart_type: str, title: str):
        self.chart_id = chart_id
        self.chart_type = chart_type  # Bar, Stacked, Line, Pie, Treemap, Sankey, Choropleth
        self.title = title
        self.animations_enabled: bool = True
        self.zoom_level: float = 1.0
        self.legend_visible: bool = True
        self.selected_elements: List[Any] = []
        self.cross_filtered_keys: Dict[str, Any] = {}

    def toggle_animation(self) -> bool:
        self.animations_enabled = not self.animations_enabled
        return self.animations_enabled

    def set_zoom(self, zoom_val: float):
        self.zoom_level = max(0.2, min(5.0, zoom_val))

    def trigger_selection(self, item_key: Any) -> List[Any]:
        """Simulates cross-highlighting selection of elements in a chart."""
        if item_key in self.selected_elements:
            self.selected_elements.remove(item_key)
        else:
            self.selected_elements.append(item_key)
        return self.selected_elements

    def get_plotly_spec(self, labels: List[str], values: List[float]) -> Dict[str, Any]:
        """Generates real declarative JSON schema compatible with Plotly.js."""
        return {
            "data": [{
                "type": self.chart_type.lower() if self.chart_type in ["Bar", "Pie"] else "scatter",
                "x": labels if self.chart_type != "Pie" else None,
                "y": values if self.chart_type != "Pie" else None,
                "labels": labels if self.chart_type == "Pie" else None,
                "values": values if self.chart_type == "Pie" else None,
                "marker": {"colors": ["#1F3B68", "#5C7599", "#F2994A", "#CF6679"]},
                "animate": self.animations_enabled,
            }],
            "layout": {
                "title": self.title,
                "showlegend": self.legend_visible,
                "xaxis": {"range": [0, len(labels)] if self.zoom_level != 1.0 else None}
            }
        }

    def get_echarts_spec(self, labels: List[str], values: List[float]) -> str:
        """Generates dynamic JavaScript configuration for Apache ECharts."""
        echarts_dict = {
            "title": {"text": self.title},
            "tooltip": {"trigger": "axis" if self.chart_type != "Pie" else "item"},
            "legend": {"show": self.legend_visible},
            "xAxis": {"type": "category", "data": labels} if self.chart_type != "Pie" else None,
            "yAxis": {"type": "value"} if self.chart_type != "Pie" else None,
            "series": [{
                "data": values,
                "type": "bar" if self.chart_type == "Bar" else "line",
                "smooth": True,
                "animation": self.animations_enabled,
            }]
        }
        return json.dumps(echarts_dict)
