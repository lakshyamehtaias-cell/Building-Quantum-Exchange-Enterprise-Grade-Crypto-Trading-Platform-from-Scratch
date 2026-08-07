import pandas as pd
import numpy as np
import math

class DataProfiler:
    """
    Computes professional data profiling metrics (exactly like Power BI's Data Profiling).
    Includes completeness (missing values), distinct values, errors, duplicates, and column distribution.
    """
    @staticmethod
    def profile_dataframe(df: pd.DataFrame) -> dict:
        profile = {}
        for col in df.columns:
            series = df[col]
            total_count = len(series)
            if total_count == 0:
                profile[col] = {
                    "type": str(series.dtype),
                    "total": 0,
                    "empty": 0,
                    "distinct": 0,
                    "duplicates": 0,
                    "min": None,
                    "max": None,
                    "mean": None
                }
                continue

            null_count = int(series.isnull().sum())
            try:
                distinct_count = int(series.nunique())
            except Exception:
                distinct_count = len(set(str(x) for x in series))

            duplicates_count = int(total_count - distinct_count)

            p_metrics = {
                "type": str(series.dtype),
                "total": total_count,
                "empty": null_count,
                "empty_percentage": round((null_count / total_count) * 100, 2),
                "distinct": distinct_count,
                "duplicates": duplicates_count,
            }

            # Numeric calculations
            if pd.api.types.is_numeric_dtype(series):
                p_metrics["min"] = float(series.min()) if not pd.isnull(series.min()) else None
                p_metrics["max"] = float(series.max()) if not pd.isnull(series.max()) else None
                p_metrics["mean"] = float(series.mean()) if not pd.isnull(series.mean()) else None
            else:
                p_metrics["min"] = str(series.min()) if total_count > 0 else ""
                p_metrics["max"] = str(series.max()) if total_count > 0 else ""
                p_metrics["mean"] = None

            # Column distribution (top 5 values with counts)
            try:
                dist = series.value_counts().head(5).to_dict()
                # convert keys to string
                p_metrics["distribution"] = {str(k): int(v) for k, v in dist.items()}
            except Exception:
                p_metrics["distribution"] = {}

            profile[col] = p_metrics
        return profile


class QueryTransformer:
    """
    Implements standard Power Query-like applied steps & transformations on dataframes.
    Supports operations such as Rename, Split, Merge, Pivot, Unpivot, Group By, Filter, and Fuzzy Matching.
    """
    @staticmethod
    def rename_column(df: pd.DataFrame, old_name: str, new_name: str) -> pd.DataFrame:
        return df.rename(columns={old_name: new_name})

    @staticmethod
    def split_column(df: pd.DataFrame, col_name: str, delimiter: str) -> pd.DataFrame:
        if col_name not in df.columns:
            return df
        # Split into new columns
        split_df = df[col_name].astype(str).str.split(delimiter, expand=True)
        # Rename new split columns
        split_df.columns = [f"{col_name}_{i+1}" for i in range(split_df.shape[1])]
        # Join back
        res = df.drop(columns=[col_name]).join(split_df)
        return res

    @staticmethod
    def merge_columns(df: pd.DataFrame, cols: list, new_name: str, delimiter: str = " ") -> pd.DataFrame:
        df = df.copy()
        df[new_name] = df[cols].astype(str).agg(delimiter.join, axis=1)
        return df

    @staticmethod
    def pivot(df: pd.DataFrame, index_col: str, columns_col: str, values_col: str, aggfunc: str = "mean") -> pd.DataFrame:
        return df.pivot_table(index=index_col, columns=columns_col, values=values_col, aggfunc=aggfunc).reset_index()

    @staticmethod
    def unpivot(df: pd.DataFrame, id_vars: list, value_vars: list, var_name: str = "Attribute", value_name: str = "Value") -> pd.DataFrame:
        return df.melt(id_vars=id_vars, value_vars=value_vars, var_name=var_name, value_name=value_name)

    @staticmethod
    def group_by(df: pd.DataFrame, group_cols: list, aggregations: dict) -> pd.DataFrame:
        # aggregations: { "target_col": "sum"/"mean"/"count"/"min"/"max" }
        return df.groupby(group_cols).agg(aggregations).reset_index()

    @staticmethod
    def sort(df: pd.DataFrame, col: str, ascending: bool = True) -> pd.DataFrame:
        return df.sort_values(by=col, ascending=ascending).reset_index(drop=True)

    @staticmethod
    def filter_query(df: pd.DataFrame, col: str, operator: str, value) -> pd.DataFrame:
        # Simple logical string evaluation safely or direct pandas subset
        if operator == "==":
            return df[df[col] == value]
        elif operator == "!=":
            return df[df[col] != value]
        elif operator == ">":
            return df[df[col] > float(value)]
        elif operator == "<":
            return df[df[col] < float(value)]
        elif operator == "contains":
            return df[df[col].astype(str).str.contains(str(value), case=False, na=False)]
        return df

    @staticmethod
    def replace_values(df: pd.DataFrame, col: str, to_replace, value) -> pd.DataFrame:
        df = df.copy()
        df[col] = df[col].replace(to_replace, value)
        return df

    @staticmethod
    def remove_errors(df: pd.DataFrame, col: str) -> pd.DataFrame:
        # In Pandas errors represent inf or NaN
        df = df.copy()
        df[col] = pd.to_numeric(df[col], errors='coerce')
        return df.dropna(subset=[col])

    @staticmethod
    def fill_down(df: pd.DataFrame, col: str) -> pd.DataFrame:
        df = df.copy()
        df[col] = df[col].ffill()
        return df

    @staticmethod
    def fill_up(df: pd.DataFrame, col: str) -> pd.DataFrame:
        df = df.copy()
        df[col] = df[col].bfill()
        return df

    @staticmethod
    def fuzzy_match_merge(df_left: pd.DataFrame, df_right: pd.DataFrame, left_on: str, right_on: str, threshold: float = 0.8) -> pd.DataFrame:
        """
        Implements fuzzy matching merge (Leverages SequenceMatcher).
        """
        from difflib import SequenceMatcher

        def similarity(s1, s2):
            return SequenceMatcher(None, str(s1), str(s2)).ratio()

        df_left = df_left.copy()
        match_indices = []
        for l_val in df_left[left_on]:
            best_match_idx = -1
            best_score = 0.0
            for idx, r_val in enumerate(df_right[right_on]):
                score = similarity(l_val, r_val)
                if score > best_score and score >= threshold:
                    best_score = score
                    best_match_idx = idx
            match_indices.append(best_match_idx)

        right_aligned = []
        for idx in match_indices:
            if idx != -1:
                right_aligned.append(df_right.iloc[idx].to_dict())
            else:
                right_aligned.append({c: None for c in df_right.columns})

        df_right_aligned = pd.DataFrame(right_aligned)
        return pd.concat([df_left, df_right_aligned], axis=1)
