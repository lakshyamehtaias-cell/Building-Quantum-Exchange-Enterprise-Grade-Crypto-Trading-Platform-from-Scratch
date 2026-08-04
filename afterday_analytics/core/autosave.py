import time
import json
import os
from typing import Dict, Any, List, Optional

class AutosaveManager:
    """
    Implements a robust autosave, local backup, and crash recovery system.
    Safeguards unsaved work and permits unlimited rollbacks to previous snapshots.
    """
    def __init__(self, backup_dir: str = "backups", save_interval: int = 5):
        self.backup_dir = backup_dir
        self.save_interval = save_interval
        self.history: List[Dict[str, Any]] = []
        self.current_index: int = -1

        if not os.path.exists(backup_dir):
            os.makedirs(backup_dir, exist_ok=True)

    def trigger_save(self, active_state: Dict[str, Any]) -> str:
        """Saves a state snapshot, updating version history and clearing redo branches."""
        # Clean forward history if we are in an undo state and make a new save
        if self.current_index < len(self.history) - 1:
            self.history = self.history[:self.current_index + 1]

        # Add state to history
        self.history.append({
            "timestamp": time.time(),
            "state": active_state
        })
        self.current_index = len(self.history) - 1

        # Write crash recovery file
        recovery_path = os.path.join(self.backup_dir, "crash_recovery.json")
        with open(recovery_path, "w") as f:
            json.dump(active_state, f, indent=2)

        return f"Autosave snapshot #{self.current_index} completed."

    def undo(self) -> Optional[Dict[str, Any]]:
        """Restores the previous state in history."""
        if self.current_index > 0:
            self.current_index -= 1
            return self.history[self.current_index]["state"]
        return None

    def redo(self) -> Optional[Dict[str, Any]]:
        """Re-applies the next state in history."""
        if self.current_index < len(self.history) - 1:
            self.current_index += 1
            return self.history[self.current_index]["state"]
        return None

    def attempt_crash_recovery(self) -> Optional[Dict[str, Any]]:
        """Loads and returns the recovery snapshot after an unexpected shutdown."""
        recovery_path = os.path.join(self.backup_dir, "crash_recovery.json")
        if os.path.exists(recovery_path):
            try:
                with open(recovery_path, "r") as f:
                    return json.load(f)
            except Exception:
                return None
        return None

    def rollback_to_index(self, index: int) -> Optional[Dict[str, Any]]:
        """Rollback to any point in the version history."""
        if 0 <= index < len(self.history):
            self.current_index = index
            return self.history[index]["state"]
        return None

    def create_named_backup(self, backup_name: str, active_state: Dict[str, Any]) -> str:
        """Generates an explicit named backup file on local storage."""
        backup_path = os.path.join(self.backup_dir, f"{backup_name}.json")
        with open(backup_path, "w") as f:
            json.dump(active_state, f, indent=2)
        return backup_path
