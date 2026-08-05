"""
Application state management.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional


@dataclass
class AppState:
    """Main application state container."""

    # Data
    loaded_data: List[Dict] = field(default_factory=list)
    all_columns: List[str] = field(default_factory=list)
    categorical_cols: List[str] = field(default_factory=list)
    numeric_cols: List[str] = field(default_factory=list)
    filename_loaded: str = ""
    full_file_path: str = ""

    # Sheet management
    active_sheet: str = "Overview"
    sheet_names: List[str] = field(default_factory=lambda: ["Data Source"])
    sheet_states: Dict[str, Dict] = field(default_factory=dict)

    # Chart configuration
    selected_x_fields: List[str] = field(default_factory=list)
    selected_y_fields: List[str] = field(default_factory=list)
    selected_group: str = ""
    selected_filter_col: str = ""
    selected_filter_val: str = ""
    current_chart_type: str = "Bar"
    show_data_labels: bool = True
    canvas_zoom: float = 1.0

    # Filters
    active_filters: List[tuple] = field(default_factory=list)
    drill_filters: List[tuple] = field(default_factory=list)
    slicer_filters: List[tuple] = field(default_factory=list)
    drill_stack: List[List[tuple]] = field(default_factory=list)
    drill_level: int = 0

    # Advanced features
    agg_type_override: str = "Auto"
    sort_order: str = "Descending"
    top_n: int = 8
    show_trendline: bool = False
    calculated_fields: Dict[str, str] = field(default_factory=dict)
    field_hierarchies: Dict[str, List[str]] = field(default_factory=dict)
    visual_level_filters: Dict[str, List[tuple]] = field(default_factory=dict)
    report_tooltips: Dict[str, str] = field(default_factory=dict)
    cross_filters: Dict[str, List[str]] = field(default_factory=dict)
    conditional_formats: Dict[str, Dict] = field(default_factory=dict)
    sync_slicer_groups: Dict[str, List[str]] = field(default_factory=dict)

    # Dashboard
    dashboard_mode: bool = False
    dashboard_edit_mode: bool = False
    dashboard_layout: List[Dict] = field(default_factory=list)

    # Stories
    stories: Dict[str, Dict] = field(default_factory=dict)
    active_story: str = "Default"

    # Presentation
    mobile_layout: bool = False
    presentation_mode: bool = False
    show_percentage: bool = False
    decimal_places: int = 1
    currency_symbol: str = "$"

    # Theme
    current_theme_name: str = "Classic Blue"
    current_theme: List[str] = field(default_factory=list)

    # History
    history: List[Dict] = field(default_factory=list)
    history_pos: int = -1

    def to_dict(self) -> Dict:
        """Convert state to dictionary for serialization."""
        return {
            'selected_x_fields': self.selected_x_fields,
            'selected_y_fields': self.selected_y_fields,
            'selected_group': self.selected_group,
            'selected_filter_col': self.selected_filter_col,
            'selected_filter_val': self.selected_filter_val,
            'active_filters': self.active_filters,
            'drill_filters': self.drill_filters,
            'slicer_filters': self.slicer_filters,
            'chart_type': self.current_chart_type,
            'agg_type_override': self.agg_type_override,
            'sort_order': self.sort_order,
            'top_n': self.top_n,
            'show_trendline': self.show_trendline,
        }

    def from_dict(self, data: Dict) -> None:
        """Restore state from dictionary."""
        self.selected_x_fields = data.get('selected_x_fields', [])
        self.selected_y_fields = data.get('selected_y_fields', [])
        self.selected_group = data.get('selected_group', '')
        self.selected_filter_col = data.get('selected_filter_col', '')
        self.selected_filter_val = data.get('selected_filter_val', '')
        self.active_filters = data.get('active_filters', [])
        self.drill_filters = data.get('drill_filters', [])
        self.slicer_filters = data.get('slicer_filters', [])
        self.current_chart_type = data.get('chart_type', 'Bar')
        self.agg_type_override = data.get('agg_type_override', 'Auto')
        self.sort_order = data.get('sort_order', 'Descending')
        self.top_n = data.get('top_n', 8)
        self.show_trendline = data.get('show_trendline', False)