"""
Power Query style data transformation engine.
"""

from typing import List, Dict, Any


class PowerQueryTransformer:
    """Power Query style data transformation engine."""

    def __init__(self, data: List[Dict[str, Any]]):
        self.data = data.copy()

    # ... rest of the file remains the same

    def remove_columns(self, columns: List[str]) -> 'PowerQueryTransformer':
        """Remove specified columns from the dataset."""
        for col in columns:
            if col in self.data[0].keys() if self.data else []:
                for row in self.data:
                    if col in row:
                        del row[col]
        return self

    def rename_column(self, old_name: str, new_name: str) -> 'PowerQueryTransformer':
        """Rename a column in the dataset."""
        if old_name != new_name:
            for row in self.data:
                if old_name in row:
                    row[new_name] = row.pop(old_name)
        return self

    def filter_rows(self, column: str, operator: str, value: Any) -> 'PowerQueryTransformer':
        """Filter rows based on a condition."""
        ops = {
            'eq': lambda x, v: str(x) == str(v),
            'neq': lambda x, v: str(x) != str(v),
            'gt': lambda x, v: float(x) > float(v),
            'lt': lambda x, v: float(x) < float(v),
            'contains': lambda x, v: v.lower() in str(x).lower(),
            'startswith': lambda x, v: str(x).lower().startswith(v.lower()),
            'endswith': lambda x, v: str(x).lower().endswith(v.lower()),
        }

        op_func = ops.get(operator, ops['eq'])
        self.data = [r for r in self.data if op_func(r.get(column, ''), value)]
        return self

    def group_by(self, group_col: str, agg_col: str, func: str = 'sum') -> 'PowerQueryTransformer':
        """Group data by a column and aggregate another column."""
        groups = {}
        for r in self.data:
            key = str(r.get(group_col, ''))
            try:
                val = float(r.get(agg_col, 0))
            except (ValueError, TypeError):
                val = 0

            if key not in groups:
                groups[key] = []
            groups[key].append(val)

        result = []
        for key, vals in groups.items():
            if func == 'sum':
                agg_val = sum(vals)
            elif func == 'avg':
                agg_val = sum(vals) / len(vals) if vals else 0
            elif func == 'count':
                agg_val = len(vals)
            elif func == 'min':
                agg_val = min(vals) if vals else 0
            elif func == 'max':
                agg_val = max(vals) if vals else 0
            else:
                agg_val = sum(vals)

            result.append({group_col: key, f'{agg_col}_{func}': agg_val})

        self.data = result
        return self

    def sort(self, column: str, descending: bool = True) -> 'PowerQueryTransformer':
        """Sort data by a column."""
        try:
            self.data.sort(key=lambda r: float(r.get(column, 0)), reverse=descending)
        except (ValueError, TypeError):
            self.data.sort(key=lambda r: str(r.get(column, '')), reverse=descending)
        return self

    def get_data(self) -> List[Dict[str, Any]]:
        """Get the transformed data."""
        return self.data