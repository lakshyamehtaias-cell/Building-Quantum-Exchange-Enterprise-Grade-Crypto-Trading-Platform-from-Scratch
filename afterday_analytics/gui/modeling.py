from typing import List, Dict, Any, Optional
import datetime

class RelationshipMetadata:
    """Models detailed database schema relationships."""
    def __init__(self, parent_table: str, parent_col: str, child_table: str, child_col: str, rel_type: str = "One-to-Many"):
        self.parent_table = parent_table
        self.parent_col = parent_col
        self.child_table = child_table
        self.child_col = child_col
        self.rel_type = rel_type  # One-to-One, One-to-Many, Many-to-Many


class DataModelingManager:
    """
    Coordinates relational definitions, fact/dimension structures,
    hierarchies, and calendar/date tables.
    """
    def __init__(self):
        self.relationships: List[RelationshipMetadata] = []
        self.tables_roles: Dict[str, str] = {}  # table_name -> Fact / Dimension
        self.hierarchies: Dict[str, List[str]] = {}  # hierarchy_name -> list of columns
        self.calculated_tables: Dict[str, str] = {}  # table_name -> formula

    def add_relationship(self, parent: str, parent_col: str, child: str, child_col: str, rel_type: str = "One-to-Many"):
        rel = RelationshipMetadata(parent, parent_col, child, child_col, rel_type)
        self.relationships.append(rel)

    def set_table_role(self, table_name: str, role: str):
        """Roles: Fact, Dimension."""
        self.tables_roles[table_name] = role

    def create_hierarchy(self, name: str, columns: List[str]):
        """Creates an analytical drill hierarchy (e.g. Calendar Hierarchy: Year -> Quarter -> Month -> Day)."""
        self.hierarchies[name] = columns

    def generate_date_table(self, start_year: int, end_year: int) -> Dict[str, List[Any]]:
        """
        Generates a standard calendar dimension table with columns:
        Date, Year, Quarter, Month, MonthName, DayOfWeek.
        Mimics professional BI automatic calendar tables.
        """
        start_date = datetime.date(start_year, 1, 1)
        end_date = datetime.date(end_year, 12, 31)
        delta = end_date - start_date

        calendar = {
            "columns": ["Date", "Year", "Quarter", "Month", "MonthName", "DayOfWeek"],
            "rows": []
        }

        for i in range(delta.days + 1):
            curr = start_date + datetime.timedelta(days=i)
            row = [
                curr.strftime("%Y-%m-%d"),
                curr.year,
                f"Q{(curr.month - 1) // 3 + 1}",
                curr.month,
                curr.strftime("%B"),
                curr.strftime("%A")
            ]
            calendar["rows"].append(row)

        return calendar

    def get_schema_type(self) -> str:
        """Analyzes active join paths and classifies them into Star or Snowflake styles."""
        facts = [t for t, role in self.tables_roles.items() if role == "Fact"]
        dims = [t for t, role in self.tables_roles.items() if role == "Dimension"]

        if not facts or not dims:
            return "Flat Schema / Unclassified"

        # Check if dimensions are joined directly to facts (Star) or chained to other dimensions (Snowflake)
        snowflake_detected = False
        for rel in self.relationships:
            # Join from dimension to dimension is Snowflake
            if self.tables_roles.get(rel.parent_table) == "Dimension" and self.tables_roles.get(rel.child_table) == "Dimension":
                snowflake_detected = True
                break

        return "Snowflake Schema" if snowflake_detected else "Star Schema"
