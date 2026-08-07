import json
import os

class SettingsManager:
    """Manages application preferences, dark/light mode, themes, caching config."""
    def __init__(self, filepath=None):
        self.filepath = filepath
        self.settings = {
            "theme": "dark",
            "autosave_interval_mins": 5,
            "recent_files": [],
            "ai_provider": "local_ollama",
            "openai_api_key": "",
            "ollama_endpoint": "http://localhost:11434",
            "language": "en",
            "license_key": "ENTERPRISE-EVAL-TRIAL"
        }
        if filepath and os.path.exists(filepath):
            try:
                with open(filepath, 'r') as f:
                    self.settings.update(json.load(f))
            except Exception:
                pass

    def get(self, key, default=None):
        return self.settings.get(key, default)

    def set(self, key, val):
        self.settings[key] = val
        if self.filepath:
            try:
                with open(self.filepath, 'w') as f:
                    json.dump(self.settings, f, indent=4)
            except Exception:
                pass

    def add_recent_file(self, filepath):
        recents = self.settings.get("recent_files", [])
        if filepath in recents:
            recents.remove(filepath)
        recents.insert(0, filepath)
        self.settings["recent_files"] = recents[:10]
        if self.filepath:
            try:
                with open(self.filepath, 'w') as f:
                    json.dump(self.settings, f, indent=4)
            except Exception:
                pass
