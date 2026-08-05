from typing import Dict, Any, Optional

DEFAULT_SHORTCUTS = {
    "open_project": {"keys": "Ctrl+O", "desc": "Open a project package"},
    "save_project": {"keys": "Ctrl+S", "desc": "Save current report package"},
    "export_pdf": {"keys": "Ctrl+Shift+E", "desc": "Export current view to PDF"},
    "copy_visualization": {"keys": "Ctrl+C", "desc": "Copy active visualization data"},
    "duplicate_page": {"keys": "Ctrl+D", "desc": "Duplicate active dashboard page"},
    "undo": {"keys": "Ctrl+Z", "desc": "Undo last action"},
    "redo": {"keys": "Ctrl+Y", "desc": "Redo last undone action"},
    "refresh_data": {"keys": "Ctrl+R", "desc": "Refresh data from source"},
    "search_objects": {"keys": "Ctrl+F", "desc": "Search dashboard objects"},
    "switch_view": {"keys": "Ctrl+V", "desc": "Toggle full screen / presentation mode"},
    "show_help": {"keys": "?", "desc": "Show keyboard shortcut map"}
}

class KeyboardShortcutManager:
    """
    Registers, configures, and resolves keyboard shortcuts.
    Allows power-user productivity optimizations.
    """
    def __init__(self):
        self.shortcuts = DEFAULT_SHORTCUTS.copy()

    def update_shortcut(self, action: str, keys: str) -> bool:
        """Configures a custom shortcut key for an action."""
        if action in self.shortcuts:
            self.shortcuts[action]["keys"] = keys
            return True
        return False

    def get_action_for_keys(self, key_combination: str) -> Optional[str]:
        """Resolves which action matches the given key combination."""
        for action, info in self.shortcuts.items():
            if info["keys"].lower() == key_combination.lower():
                return action
        return None

    def list_shortcuts(self) -> Dict[str, Dict[str, str]]:
        """Returns the dictionary of all shortcuts."""
        return self.shortcuts
