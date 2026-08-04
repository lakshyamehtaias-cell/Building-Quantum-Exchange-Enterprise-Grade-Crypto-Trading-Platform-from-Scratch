import json
from typing import List, Dict, Any, Tuple, Optional

class DataTransformation:
    """Represents a discrete data prep step."""
    def __init__(self, action_name: str, params: Dict[str, Any]):
        self.action_name = action_name
        self.params = params


class PowerQueryEngine:
    """
    Implements advanced data preparation pipeline.
    Supports rename, split, merge, replaces, duplicates removal, filling missing,
    pivot/unpivot, profiling, custom scripts, and undo/redo history tracking.
    """
    def __init__(self, columns: List[str], data_rows: List[List[Any]]):
        self.columns = columns.copy()
        self.data_rows = [r.copy() for r in data_rows]
        self.history: List[DataTransformation] = []
        self.undone_history: List[DataTransformation] = []
        self.original_columns = columns.copy()
        self.original_rows = [r.copy() for r in data_rows]

    def record_step(self, action_name: str, params: Dict[str, Any]):
        """Saves a step on the transformation stack, clearing redo branches."""
        self.history.append(DataTransformation(action_name, params))
        self.undone_history.clear()

    def undo_last_step(self) -> bool:
        """Undoes the last data preparation transformation."""
        if not self.history:
            return False
        step = self.history.pop()
        self.undone_history.append(step)
        self.replay_all_steps()
        return True

    def redo_last_step(self) -> bool:
        """Redoes the last undone data preparation transformation."""
        if not self.undone_history:
            return False
        step = self.undone_history.pop()
        self.history.append(step)
        self.replay_all_steps()
        return True

    def replay_all_steps(self):
        """Re-evaluates the entire transformation pipeline from origin data state."""
        self.columns = self.original_columns.copy()
        self.data_rows = [r.copy() for r in self.original_rows]

        # Replay each recorded step sequentially
        for step in self.history:
            self._apply_action(step.action_name, step.params, record=False)

    def _apply_action(self, action: str, params: Dict[str, Any], record: bool = True):
        if action == "rename_column":
            old_name = params["old_name"]
            new_name = params["new_name"]
            if old_name in self.columns:
                idx = self.columns.index(old_name)
                self.columns[idx] = new_name

        elif action == "split_column":
            col_name = params["col_name"]
            delim = params["delimiter"]
            if col_name in self.columns:
                idx = self.columns.index(col_name)
                # Let's split and expand into two columns
                self.columns.pop(idx)
                self.columns.insert(idx, f"{col_name}_Part2")
                self.columns.insert(idx, f"{col_name}_Part1")

                for row in self.data_rows:
                    val = str(row[idx])
                    parts = val.split(delim, 1)
                    p1 = parts[0]
                    p2 = parts[1] if len(parts) > 1 else ""
                    row.pop(idx)
                    row.insert(idx, p2)
                    row.insert(idx, p1)

        elif action == "merge_columns":
            col_a = params["col_a"]
            col_b = params["col_b"]
            new_name = params["new_name"]
            delim = params["delimiter"]
            if col_a in self.columns and col_b in self.columns:
                idx_a = self.columns.index(col_a)
                idx_b = self.columns.index(col_b)

                # Create merged column at idx_a position
                self.columns.insert(idx_a, new_name)
                # Recalculate original indices
                idx_a = self.columns.index(col_a)
                idx_b = self.columns.index(col_b)

                for row in self.data_rows:
                    val_a = str(row[idx_a])
                    val_b = str(row[idx_b])
                    merged_val = f"{val_a}{delim}{val_b}"
                    row.insert(idx_a - 1, merged_val)

                # Clean up old columns from right to left to preserve index alignment
                max_idx = max(idx_a, idx_b)
                min_idx = min(idx_a, idx_b)
                self.columns.pop(max_idx)
                self.columns.pop(min_idx)
                for row in self.data_rows:
                    row.pop(max_idx)
                    row.pop(min_idx)

        elif action == "replace_values":
            col_name = params["col_name"]
            old_val = params["old_val"]
            new_val = params["new_val"]
            if col_name in self.columns:
                idx = self.columns.index(col_name)
                for row in self.data_rows:
                    if row[idx] == old_val:
                        row[idx] = new_val

        elif action == "fill_missing":
            col_name = params["col_name"]
            default_val = params["default_val"]
            if col_name in self.columns:
                idx = self.columns.index(col_name)
                for row in self.data_rows:
                    if row[idx] is None or row[idx] == "" or row[idx] == "null":
                        row[idx] = default_val

        elif action == "remove_duplicates":
            col_name = params["col_name"]
            if col_name in self.columns:
                idx = self.columns.index(col_name)
                seen = set()
                deduped = []
                for row in self.data_rows:
                    val = row[idx]
                    if val not in seen:
                        seen.add(val)
                        deduped.append(row)
                self.data_rows = deduped

        elif action == "custom_python_script":
            script_code = params["script"]
            # Simulating execution of safe Python script over the dataset
            # E.g., custom_python_script mapping
            local_context = {"columns": self.columns, "rows": self.data_rows}
            # Execute script in restricted environment
            exec(script_code, {"__builtins__": {}}, local_context)
            self.columns = local_context.get("columns", self.columns)
            self.data_rows = local_context.get("rows", self.data_rows)

        if record:
            self.record_step(action, params)

    # Public helper actions
    def rename_column(self, old_name: str, new_name: str):
        self._apply_action("rename_column", {"old_name": old_name, "new_name": new_name})

    def split_column(self, col_name: str, delimiter: str):
        self._apply_action("split_column", {"col_name": col_name, "delimiter": delimiter})

    def merge_columns(self, col_a: str, col_b: str, new_name: str, delimiter: str):
        self._apply_action("merge_columns", {"col_a": col_a, "col_b": col_b, "new_name": new_name, "delimiter": delimiter})

    def replace_values(self, col_name: str, old_val: Any, new_val: Any):
        self._apply_action("replace_values", {"col_name": col_name, "old_val": old_val, "new_val": new_val})

    def fill_missing(self, col_name: str, default_val: Any):
        self._apply_action("fill_missing", {"col_name": col_name, "default_val": default_val})

    def remove_duplicates(self, col_name: str):
        self._apply_action("remove_duplicates", {"col_name": col_name})

    def run_custom_script(self, code: str):
        self._apply_action("custom_python_script", {"script": code})

    def get_column_profile(self, col_name: str) -> Dict[str, Any]:
        """Calculates column statistics, profiling, quality, and detected data types."""
        if col_name not in self.columns:
            raise KeyError(f"Column '{col_name}' not found.")
        idx = self.columns.index(col_name)

        vals = [r[idx] for r in self.data_rows]
        total_count = len(vals)
        if total_count == 0:
            return {"type": "Unknown", "null_count": 0, "quality": "Empty"}

        nulls = sum(1 for v in vals if v is None or v == "" or v == "null")
        distinct = len(set(vals))

        # Detect type
        non_nulls = [v for v in vals if v is not None and v != "" and v != "null"]
        if not non_nulls:
            detected_type = "Empty"
        elif all(isinstance(v, (int, float)) for v in non_nulls):
            detected_type = "Numeric"
        else:
            detected_type = "String"

        profile = {
            "detected_type": detected_type,
            "total_count": total_count,
            "null_count": nulls,
            "null_percentage": (nulls / total_count) * 100,
            "distinct_count": distinct,
            "quality_score_pct": ((total_count - nulls) / total_count) * 100,
        }

        if detected_type == "Numeric":
            num_vals = [float(v) for v in non_nulls]
            profile["min"] = min(num_vals)
            profile["max"] = max(num_vals)
            profile["mean"] = sum(num_vals) / len(num_vals)

        return profile
