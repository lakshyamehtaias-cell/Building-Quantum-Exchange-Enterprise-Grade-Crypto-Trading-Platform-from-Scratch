import json
from typing import Dict, Any, Optional

class SettingsModule:
    """
    Manages global application settings and administrator preferences.
    """
    def __init__(self):
        self.settings: Dict[str, Any] = {
            "language": "English",
            "default_theme": "Corporate",
            "default_font": "Segoe UI",
            "memory_allocation_limit_mb": 4096,
            "gpu_acceleration_enabled": True,
            "ai_model_configuration": {
                "provider": "builtin",
                "model_name": "Afterday-Insight-v2",
                "temperature": 0.2
            },
            "database_preferences": {
                "default_cache_limit": 500,
                "allow_parallel_queries": True
            },
            "autosave_interval_seconds": 300,
            "privacy_and_security": {
                "enforce_aes_encryption": True,
                "require_digital_signatures": False,
                "allow_usage_telemetry": False
            },
            "update_management": {
                "auto_check_updates": True,
                "channel": "Stable"
            },
            "rendering_quality": "High",
            "backup_policy": {
                "max_backups_retained": 10,
                "backup_on_export": True
            }
        }

    def update_setting(self, key: str, value: Any, sub_key: Optional[str] = None) -> bool:
        """Updates a configuration preference."""
        if sub_key:
            if key in self.settings and isinstance(self.settings[key], dict):
                self.settings[key][sub_key] = value
                return True
        else:
            if key in self.settings:
                self.settings[key] = value
                return True
        return False

    def get_setting(self, key: str, sub_key: Optional[str] = None) -> Any:
        """Retrieves a configuration preference."""
        if sub_key:
            return self.settings.get(key, {}).get(sub_key)
        return self.settings.get(key)

    def load_from_json(self, json_str: str) -> bool:
        """Loads and updates global preferences from a JSON string."""
        try:
            data = json.loads(json_str)
            for k, v in data.items():
                if k in self.settings:
                    if isinstance(v, dict) and isinstance(self.settings[k], dict):
                        self.settings[k].update(v)
                    else:
                        self.settings[k] = v
            return True
        except Exception:
            return False

    def export_to_json(self) -> str:
        """Exports global preferences to a JSON string."""
        return json.dumps(self.settings, indent=2)
