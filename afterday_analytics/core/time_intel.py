import datetime
from typing import List, Dict, Any, Optional, Tuple

class TimeIntelligenceEvaluator:
    """
    Implements Power BI and Tableau Time Intelligence calculation models.
    Supports TOTALYTD, TOTALMTD, and SAMEPERIODLASTYEAR.
    """
    def __init__(self, model: Any):
        self.model = model

    def parse_date(self, val: Any) -> Optional[datetime.date]:
        if isinstance(val, datetime.date):
            return val
        if isinstance(val, str):
            try:
                return datetime.datetime.strptime(val.strip(), "%Y-%m-%d").date()
            except ValueError:
                pass
        return None

    def evaluate_totalytd(
        self,
        table_name: str,
        metric_col: str,
        date_col: str,
        as_of_date_str: str
    ) -> float:
        """
        TOTALYTD:
        Aggregates values of metric_col from start of the year of as_of_date
        up to the as_of_date (inclusive).
        """
        table = self.model.tables.get(table_name)
        if not table:
            raise KeyError(f"Table {table_name} not found.")

        target_date = self.parse_date(as_of_date_str)
        if not target_date:
            return 0.0

        start_of_year = datetime.date(target_date.year, 1, 1)

        total = 0.0
        date_idx = table.col_indices[date_col]
        metric_idx = table.col_indices[metric_col]

        for row in table.rows:
            row_date = self.parse_date(row[date_idx])
            if row_date and start_of_year <= row_date <= target_date:
                val = row[metric_idx]
                if isinstance(val, (int, float)):
                    total += val

        return total

    def evaluate_totalmtd(
        self,
        table_name: str,
        metric_col: str,
        date_col: str,
        as_of_date_str: str
    ) -> float:
        """
        TOTALMTD:
        Aggregates values from start of the month of as_of_date
        up to as_of_date (inclusive).
        """
        table = self.model.tables.get(table_name)
        if not table:
            raise KeyError(f"Table {table_name} not found.")

        target_date = self.parse_date(as_of_date_str)
        if not target_date:
            return 0.0

        start_of_month = datetime.date(target_date.year, target_date.month, 1)

        total = 0.0
        date_idx = table.col_indices[date_col]
        metric_idx = table.col_indices[metric_col]

        for row in table.rows:
            row_date = self.parse_date(row[date_idx])
            if row_date and start_of_month <= row_date <= target_date:
                val = row[metric_idx]
                if isinstance(val, (int, float)):
                    total += val

        return total

    def evaluate_sameperiodlastyear(
        self,
        table_name: str,
        date_col: str,
        dates_list: List[str]
    ) -> List[str]:
        """
        SAMEPERIODLASTYEAR:
        Shifts a list of dates exactly one year back.
        """
        shifted = []
        for d_str in dates_list:
            dt = self.parse_date(d_str)
            if dt:
                try:
                    # Shift year by -1
                    shifted_dt = datetime.date(dt.year - 1, dt.month, dt.day)
                    shifted.append(shifted_dt.strftime("%Y-%m-%d"))
                except ValueError:
                    # Handle leap years: Feb 29 shifts to Feb 28
                    shifted_dt = datetime.date(dt.year - 1, 2, 28)
                    shifted.append(shifted_dt.strftime("%Y-%m-%d"))
        return shifted
