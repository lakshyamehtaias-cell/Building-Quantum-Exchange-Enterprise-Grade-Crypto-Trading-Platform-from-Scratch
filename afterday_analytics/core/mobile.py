from typing import Dict, List, Any

class MobileExperience:
    """
    Manages layout adaptation, touch gesture simulation,
    and mobile-specific styling overrides.
    """
    def __init__(self, device_type: str = "mobile"):
        self.device_type = device_type
        self.dark_mode: bool = False
        self.gesture_history: List[str] = []

    def adapt_layout(self, desktop_layout: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Adapts side-by-side desktop visualization grids to vertical-scrolling mobile lists
        to maintain responsiveness and performance on smaller screens.
        """
        if self.device_type not in ["mobile", "tablet"]:
            return desktop_layout # Return unchanged for desktop

        adapted = []
        # Sort by desktop coordinates (top, left) to preserve logical reading order
        sorted_cards = sorted(
            desktop_layout,
            key=lambda card: (card.get("y", 0), card.get("x", 0))
        )

        for i, card in enumerate(sorted_cards):
            mobile_card = card.copy()
            # Vertically stack everything with full width (12 grid columns)
            mobile_card["x"] = 0
            mobile_card["y"] = i * 4 # offset down
            mobile_card["w"] = 12
            mobile_card["h"] = card.get("h", 4)
            adapted.append(mobile_card)

        return adapted

    def handle_gesture(self, gesture_name: str, args: Dict[str, Any]) -> Dict[str, Any]:
        """
        Simulates and logs touch-based gestures such as pinch-to-zoom,
        swipe (page navigation), and tap (item selection).
        """
        self.gesture_history.append(gesture_name)
        if len(self.gesture_history) > 50:
            self.gesture_history.pop(0)

        response = {"gesture": gesture_name, "status": "processed"}
        if gesture_name == "pinch-to-zoom":
            scale = args.get("scale", 1.0)
            response["zoom_factor"] = "Zooming" if scale > 1.0 else "Shrinking"
        elif gesture_name == "swipe":
            direction = args.get("direction", "left")
            response["action"] = f"Navigate {direction}"
        elif gesture_name == "tap":
            response["action"] = "Select element"

        return response

    def toggle_dark_mode(self) -> bool:
        """Toggles the app dark mode preference."""
        self.dark_mode = not self.dark_mode
        return self.dark_mode
