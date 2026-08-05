"""
Constants and configuration for Afterday Analytics.
"""

# Color Palettes - 100+ Colors for Rich Visualization
COLOR_PALETTES = {
    "Classic Blue": [
        "#2563EB", "#3B82F6", "#60A5FA", "#93C5FD", "#BFDBFE",
        "#1D4ED8", "#1E40AF", "#1E3A8A", "#172554", "#0F172A",
        "#06B6D4", "#22D3EE", "#67E8F9", "#A5F3FC", "#CFFAFE"
    ],
    "Emerald Forest": [
        "#047857", "#059669", "#10B981", "#34D399", "#6EE7B7",
        "#A7F3D0", "#D1FAE5", "#ECFDF5", "#064E3B", "#065F46"
    ],
    "Sunset Spark": [
        "#F97316", "#F59E0B", "#FBBF24", "#FCD34D", "#FDE68A",
        "#FEF3C7", "#FFFBEB", "#D97706", "#B45309", "#92400E"
    ],
    "Purple Rain": [
        "#7C3AED", "#8B5CF6", "#A78BFA", "#C084FC", "#D8B4FE",
        "#EDE9FE", "#F5F3FF", "#6D28D9", "#5B21B6", "#4C1D95"
    ],
    "Ocean Breeze": [
        "#0EA5E9", "#38BDF8", "#7DD3FC", "#BAE6FD", "#E0F2FE",
        "#0284C7", "#0369A1", "#075985", "#0C4A6E", "#082F49"
    ],
    "Monochrome Slate": [
        "#0F172A", "#1E293B", "#334155", "#475569", "#64748B",
        "#94A3B8", "#CBD5E1", "#E2E8F0", "#F1F5F9", "#F8FAFC"
    ],
    "Arctic Chill": [
        "#E0E7FF", "#C7D2FE", "#A5B4FC", "#818CF8", "#6366F1",
        "#4F46E5", "#4338CA", "#3730A3", "#312E81", "#1E1B4B"
    ],
    "Forest Canopy": [
        "#D1FAE5", "#A7F3D0", "#6EE7B7", "#34D399", "#10B981",
        "#059669", "#047857", "#065F46", "#064E3B", "#022C22"
    ],
    "Rose Garden": [
        "#FCE4EC", "#F8BBD0", "#F48FB1", "#F06292", "#EC407A",
        "#E91E63", "#D81B60", "#C2185B", "#AD1457", "#880E4F"
    ],
    "Golden Hour": [
        "#FFF3E0", "#FFE0B2", "#FFCC80", "#FFB74D", "#FFA726",
        "#FF9800", "#F57C00", "#EF6C00", "#E65100", "#BF360C"
    ],
    "Cyber Punk": [
        "#00FF41", "#00FF00", "#39FF14", "#7FFF00", "#ADFF2F",
        "#00FF7F", "#00FA9A", "#00FFCC", "#00FFFF", "#00BFFF"
    ],
    "Pastel Dream": [
        "#FFB3BA", "#FFDFBA", "#FFFFBA", "#BAFFC9", "#BAE1FF",
        "#E8BAFF", "#FFB3E6", "#FFD1DC", "#C9E4FF", "#E8D5B7"
    ],
    "Vintage Vinyl": [
        "#8D6E63", "#A1887F", "#BCAAA4", "#D7CCC8", "#EFEBE9",
        "#5D4037", "#4E342E", "#3E2723", "#2C1A0E", "#1A0A0A"
    ],
    "Tropical Sunset": [
        "#FF6B35", "#FF8C42", "#FFA047", "#FFB44A", "#FFC94A",
        "#FFD93D", "#FFE74A", "#FFF54A", "#FFF94A", "#FFF94A"
    ],
    "Deep Space": [
        "#0B0C10", "#1F2833", "#2C3E50", "#34495E", "#4A6A8B",
        "#6C8DA8", "#8DB4C2", "#B0D4D1", "#D4E6F1", "#F2F8FB"
    ],
    "Candy Shop": [
        "#FF1493", "#FF69B4", "#FFB6C1", "#FFC0CB", "#FFE4E1",
        "#FF6EB4", "#FF3E96", "#DB7093", "#C71585", "#8B008B"
    ],
    "Neon Nights": [
        "#FF00FF", "#FF00CC", "#FF0099", "#FF0066", "#FF0033",
        "#CC00FF", "#9900FF", "#6600FF", "#3300FF", "#0000FF"
    ],
    "Earth Tones": [
        "#8B4513", "#A0522D", "#CD853F", "#D2691E", "#C4A882",
        "#B8860B", "#DAA520", "#D2B48C", "#F5DEB3", "#FFF8DC"
    ],
    "Minty Fresh": [
        "#98FB98", "#90EE90", "#7CFC00", "#00FF7F", "#00FA9A",
        "#00FF00", "#32CD32", "#228B22", "#006400", "#004D00"
    ],
    "Royal Purple": [
        "#800080", "#9400D3", "#8B008B", "#4B0082", "#6A0DAD",
        "#7B68EE", "#9370DB", "#BA55D3", "#DA70D6", "#EE82EE"
    ],
    "Warm Amber": [
        "#FF7F50", "#FFA07A", "#FF8C00", "#FFA500", "#FFD700",
        "#FFB347", "#FFB833", "#FFC125", "#FFD700", "#FFE4B5"
    ],
    "Cool Mint": [
        "#E0F7FA", "#B2EBF2", "#80DEEA", "#4DD0E1", "#26C6DA",
        "#00BCD4", "#00ACC1", "#0097A7", "#00838F", "#006064"
    ],
    "Berry Blast": [
        "#E8D5B7", "#D4A5A5", "#C08497", "#B56A8C", "#A05080",
        "#8B3A6F", "#6B2A5A", "#4A1A45", "#2A0A30", "#1A0A20"
    ],
    "Desert Dune": [
        "#F4A460", "#D2B48C", "#C4A882", "#B8956A", "#A87B5A",
        "#8B6B4A", "#6B4A3A", "#4A2A2A", "#2A1A1A", "#1A0A0A"
    ],
    "Forest Moss": [
        "#556B2F", "#6B8E23", "#808000", "#9ACD32", "#BDB76B",
        "#8FBC8F", "#2E8B57", "#228B22", "#006400", "#004D00"
    ],
    "Ocean Deep": [
        "#006994", "#0077B6", "#0096C7", "#00B4D8", "#48CAE4",
        "#90E0EF", "#ADE8F4", "#CAF0F8", "#E3F2F9", "#F5F9FC"
    ],
    "Lavender Fields": [
        "#E6E6FA", "#D8BFD8", "#DDA0DD", "#EE82EE", "#DA70D6",
        "#BA55D3", "#9370DB", "#8A2BE2", "#7B68EE", "#6A5ACD"
    ],
    "Sunflower": [
        "#FFD700", "#FFC125", "#FFB833", "#FFA500", "#FF8C00",
        "#FF7F50", "#FF6347", "#FF4500", "#FF3B30", "#FF2D00"
    ],
    "Sapphire": [
        "#0F52BA", "#1A5276", "#1F618D", "#2471A3", "#2E86C1",
        "#3498DB", "#5DADE2", "#85C1E9", "#A9CCE3", "#D6EAF8"
    ],
    "Ruby": [
        "#9B111E", "#C41E24", "#D32F2F", "#E53935", "#F44336",
        "#EF5350", "#E57373", "#EF9A9A", "#FFCDD2", "#FFEBEE"
    ],
    "Jade": [
        "#00A86B", "#009970", "#008B74", "#007D78", "#006F7C",
        "#006680", "#005C84", "#005288", "#00488C", "#003E90"
    ],
    "Amethyst": [
        "#9966CC", "#9370DB", "#8B69D9", "#7B68EE", "#6A5ACD",
        "#5B4CBF", "#4C3DB1", "#3D2EA3", "#2E1F95", "#1F1087"
    ],
    "Coral Reef": [
        "#FF7F50", "#FF6B6B", "#FF6B6B", "#FF6347", "#FF4500",
        "#FF3B30", "#FF2D00", "#FF1A00", "#FF0000", "#CC0000"
    ],
    "Mystic Blue": [
        "#191970", "#1A1A8A", "#1A1A9A", "#1A1AAA", "#1A1ABA",
        "#1A1ACA", "#1A1ADA", "#1A1AEA", "#1A1AFA", "#1A1AFF"
    ],
    "Custom": []
}

# Styling constants
HEADER_BG = "#0F172A"
NAV_BG = "#1E293B"
NAV_HOVER = "#334155"
BG = "#F1F5F9"
PANEL_BG = "#FFFFFF"
CHIP_BG = "#F8FAFC"
BORDER = "#E2E8F0"
TEXT = "#0F172A"
SUBTEXT = "#64748B"
ACCENT = "#2563EB"
ACCENT_CYAN = "#06B6D4"
ACCENT_LIGHT = "#EFF6FF"
FONT_NORMAL = ("Segoe UI", 9)
FONT_SMALL = ("Segoe UI", 8)
FONT_BOLD = ("Segoe UI", 9, "bold")