from typing import List, Dict, Any, Optional

class LodExpressionEvaluator:
    """
    Evaluates Tableau-style Level of Detail (LOD) expressions.
    Supports FIXED, INCLUDE, and EXCLUDE multi-dimensional aggregations.
    """
    def __init__(self, model: Any):
        self.model = model

    def evaluate_fixed(
        self,
        target_table_name: str,
        fixed_dimensions: List[str],  # e.g., ["Country"]
        metric_col: str,               # e.g., "Revenue"
        agg_func: str = "SUM",
        current_row: Optional[Dict[str, Any]] = None
    ) -> Any:
        """
        FIXED LOD Expression:
        Computes the aggregate value using only the specified dimensions,
        completely independent of other active worksheet filters.
        """
        table = self.model.tables.get(target_table_name)
        if not table:
            raise KeyError(f"Table {target_table_name} not found.")

        # Group all rows in the table by the fixed dimensions
        groupings: Dict[tuple, List[Any]] = {}
        for row in table.rows:
            row_dict = dict(zip(table.columns, row))
            key = tuple(row_dict.get(dim) for dim in fixed_dimensions)
            if key not in groupings:
                groupings[key] = []
            groupings[key].append(row_dict.get(metric_col, 0))

        # Calculate aggregates
        aggregated_groups: Dict[tuple, float] = {}
        for key, vals in groupings.items():
            numeric_vals = [v for v in vals if isinstance(v, (int, float))]
            if agg_func.upper() == "SUM":
                aggregated_groups[key] = sum(numeric_vals)
            elif agg_func.upper() == "AVG":
                aggregated_groups[key] = sum(numeric_vals) / len(numeric_vals) if numeric_vals else 0.0
            elif agg_func.upper() == "COUNT":
                aggregated_groups[key] = len(vals)
            else:
                aggregated_groups[key] = sum(numeric_vals)

        # If evaluating for a specific row, lookup and return its corresponding group value
        if current_row:
            lookup_key = tuple(current_row.get(dim) for dim in fixed_dimensions)
            return aggregated_groups.get(lookup_key, 0.0)

        return aggregated_groups

    def evaluate_include(
        self,
        target_table_name: str,
        include_dimensions: List[str],  # additional dimension grouping
        view_dimensions: List[str],     # current sheet visualization shelf dimensions
        metric_col: str,
        agg_func: str = "SUM",
        active_filters: Optional[Dict[str, Any]] = None
    ) -> Dict[tuple, float]:
        """
        INCLUDE LOD Expression:
        Computes values using the specified dimensions in addition to the dimensions in the view.
        """
        combined_dims = list(set(view_dimensions + include_dimensions))

        # Get matching rows under active filters
        table = self.model.tables.get(target_table_name)
        res = self.model.query(target_table_name, active_filters or {}, [])
        row_indices = res.get("row_indices")

        target_rows = [table.rows[idx] for idx in row_indices] if row_indices is not None else table.rows

        # Group
        groupings: Dict[tuple, List[Any]] = {}
        for row in target_rows:
            row_dict = dict(zip(table.columns, row))
            key = tuple(row_dict.get(dim) for dim in combined_dims)
            if key not in groupings:
                groupings[key] = []
            groupings[key].append(row_dict.get(metric_col, 0))

        # Aggregate
        results = {}
        for key, vals in groupings.items():
            numeric_vals = [v for v in vals if isinstance(v, (int, float))]
            results[key] = sum(numeric_vals) if agg_func.upper() == "SUM" else (sum(numeric_vals) / len(numeric_vals) if numeric_vals else 0.0)
        return results

    def evaluate_exclude(
        self,
        target_table_name: str,
        exclude_dimensions: List[str],  # dimensions to ignore
        view_dimensions: List[str],     # dimensions on view shelf
        metric_col: str,
        agg_func: str = "SUM",
        active_filters: Optional[Dict[str, Any]] = None
    ) -> Dict[tuple, float]:
        """
        EXCLUDE LOD Expression:
        Computes values ignoring specified dimensions, even if they are in the view.
        """
        remaining_dims = [dim for dim in view_dimensions if dim not in exclude_dimensions]

        # Get matching rows
        table = self.model.tables.get(target_table_name)
        res = self.model.query(target_table_name, active_filters or {}, [])
        row_indices = res.get("row_indices")

        target_rows = [table.rows[idx] for idx in row_indices] if row_indices is not None else table.rows

        # Group and aggregate
        groupings: Dict[tuple, List[Any]] = {}
        for row in target_rows:
            row_dict = dict(zip(table.columns, row))
            key = tuple(row_dict.get(dim) for dim in remaining_dims)
            if key not in groupings:
                groupings[key] = []
            groupings[key].append(row_dict.get(metric_col, 0))

        results = {}
        for key, vals in groupings.items():
            numeric_vals = [v for v in vals if isinstance(v, (int, float))]
            results[key] = sum(numeric_vals) if agg_func.upper() == "SUM" else (sum(numeric_vals) / len(numeric_vals) if numeric_vals else 0.0)
        return results
