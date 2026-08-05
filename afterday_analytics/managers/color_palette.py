"""
Color Palette Manager - 100+ Colors.
"""

from typing import List, Optional
# Use absolute import instead of relative
from core.constants import COLOR_PALETTES


class ColorPaletteManager:
    """Manages the 100+ color palettes for the dashboard."""

    def __init__(self, app):
        self.app = app
        self.palette_names = list(COLOR_PALETTES.keys())
        self.current_palette = "Classic Blue"
        self.custom_colors: List[str] = []

    def get_colors(self, palette_name: Optional[str] = None) -> List[str]:
        """Get colors for a specific palette."""
        if palette_name is None:
            palette_name = self.current_palette

        if palette_name == "Custom" and self.custom_colors:
            return self.custom_colors

        return COLOR_PALETTES.get(palette_name, COLOR_PALETTES["Classic Blue"])

    def set_palette(self, palette_name: str) -> bool:
        """Set the current palette."""
        if palette_name in self.palette_names or palette_name == "Custom":
            self.current_palette = palette_name
            colors = self.get_colors(palette_name)
            self.app.current_theme = colors
            self.app.current_theme_name = palette_name
            self.app._render_canvas_graphics()
            self.app._update_palette_combo()
            return True
        return False

    def add_custom_color(self, color: str) -> None:
        """Add a custom color to the custom palette."""
        self.custom_colors.append(color)
        if self.current_palette == "Custom":
            self.app.current_theme = self.custom_colors
            self.app._render_canvas_graphics()

    def get_all_palettes(self) -> List[str]:
        """Get all available palette names."""
        return self.palette_names

    def get_color_count(self, palette_name: Optional[str] = None) -> int:
        """Get the number of colors in a palette."""
        colors = self.get_colors(palette_name)
        return len(colors)