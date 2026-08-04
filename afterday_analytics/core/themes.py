from typing import Dict, Any, Optional

THEMES: Dict[str, Dict[str, Any]] = {
    "Corporate": {
        "colors": {
            "background": "#F4F6F9",
            "card_bg": "#FFFFFF",
            "primary": "#1F3B68",
            "secondary": "#5C7599",
            "accent": "#F2994A",
            "text": "#333333",
            "text_muted": "#777777",
            "border": "#E2E8F0"
        },
        "typography": {
            "font_family": "Segoe UI, sans-serif",
            "font_size_base": "14px",
            "font_size_header": "22px"
        },
        "spacing": "8px",
        "border_radius": "4px"
    },
    "Dark": {
        "colors": {
            "background": "#121212",
            "card_bg": "#1E1E1E",
            "primary": "#BB86FC",
            "secondary": "#03DAC6",
            "accent": "#CF6679",
            "text": "#FFFFFF",
            "text_muted": "#A0A0A0",
            "border": "#2D2D2D"
        },
        "typography": {
            "font_family": "Inter, sans-serif",
            "font_size_base": "14px",
            "font_size_header": "22px"
        },
        "spacing": "10px",
        "border_radius": "6px"
    },
    "Light": {
        "colors": {
            "background": "#FFFFFF",
            "card_bg": "#F9F9F9",
            "primary": "#000000",
            "secondary": "#4A5568",
            "accent": "#3182CE",
            "text": "#1A202C",
            "text_muted": "#718096",
            "border": "#E2E8F0"
        },
        "typography": {
            "font_family": "System-UI, sans-serif",
            "font_size_base": "14px",
            "font_size_header": "20px"
        },
        "spacing": "8px",
        "border_radius": "2px"
    },
    "Blue": {
        "colors": {
            "background": "#F0F4F8",
            "card_bg": "#FFFFFF",
            "primary": "#2B6CB0",
            "secondary": "#4299E1",
            "accent": "#ED8936",
            "text": "#2D3748",
            "text_muted": "#718096",
            "border": "#E2E8F0"
        },
        "typography": {
            "font_family": "Segoe UI, sans-serif",
            "font_size_base": "14px",
            "font_size_header": "22px"
        },
        "spacing": "8px",
        "border_radius": "6px"
    },
    "Green": {
        "colors": {
            "background": "#F0F7F4",
            "card_bg": "#FFFFFF",
            "primary": "#2F855A",
            "secondary": "#48BB78",
            "accent": "#D69E2E",
            "text": "#22543D",
            "text_muted": "#4A5568",
            "border": "#E2E8F0"
        },
        "typography": {
            "font_family": "Helvetica Neue, sans-serif",
            "font_size_base": "14px",
            "font_size_header": "22px"
        },
        "spacing": "8px",
        "border_radius": "4px"
    },
    "Minimal": {
        "colors": {
            "background": "#FAFAFA",
            "card_bg": "#FFFFFF",
            "primary": "#1A1A1A",
            "secondary": "#7F7F7F",
            "accent": "#000000",
            "text": "#111111",
            "text_muted": "#999999",
            "border": "#EAEAEA"
        },
        "typography": {
            "font_family": "Arial, sans-serif",
            "font_size_base": "13px",
            "font_size_header": "18px"
        },
        "spacing": "6px",
        "border_radius": "0px"
    },
    "Material": {
        "colors": {
            "background": "#EEEEEE",
            "card_bg": "#FFFFFF",
            "primary": "#6200EE",
            "secondary": "#03DAC6",
            "accent": "#018786",
            "text": "#212121",
            "text_muted": "#666666",
            "border": "#E0E0E0"
        },
        "typography": {
            "font_family": "Roboto, sans-serif",
            "font_size_base": "14px",
            "font_size_header": "24px"
        },
        "spacing": "12px",
        "border_radius": "8px"
    },
    "Modern": {
        "colors": {
            "background": "#F5F3FF",
            "card_bg": "#FFFFFF",
            "primary": "#7C3AED",
            "secondary": "#A78BFA",
            "accent": "#F43F5E",
            "text": "#1F2937",
            "text_muted": "#6B7280",
            "border": "#E5E7EB"
        },
        "typography": {
            "font_family": "Outfit, sans-serif",
            "font_size_base": "14px",
            "font_size_header": "24px"
        },
        "spacing": "10px",
        "border_radius": "12px"
    }
}

class ThemeManager:
    """
    Retrieves and customizes report themes, styling palettes,
    and visual elements.
    """
    @staticmethod
    def get_theme(name: str) -> Dict[str, Any]:
        """Gets a built-in theme or defaults to Corporate."""
        return THEMES.get(name, THEMES["Corporate"])

    @staticmethod
    def create_custom_theme(
        base_theme_name: str,
        color_overrides: Dict[str, str],
        spacing: Optional[str] = None,
        border_radius: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Clones a theme and applies custom overrides."""
        theme = ThemeManager.get_theme(base_theme_name)
        # Deep copy
        custom_theme = {
            "colors": theme["colors"].copy(),
            "typography": theme["typography"].copy(),
            "spacing": theme["spacing"],
            "border_radius": theme["border_radius"]
        }

        # Apply overrides
        for k, v in color_overrides.items():
            if k in custom_theme["colors"]:
                custom_theme["colors"][k] = v

        if spacing:
            custom_theme["spacing"] = spacing
        if border_radius:
            custom_theme["border_radius"] = border_radius

        return custom_theme
