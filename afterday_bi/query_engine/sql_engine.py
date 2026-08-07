import pandas as pd
import duckdb

class SqlQueryEngine:
    """
    SQL execution engine using DuckDB or SQLite backend.
    Maintains execute query logs, execution plan models, and autocomplete schema tags.
    """
    def __init__(self):
        self.duck_conn = duckdb.connect(database=':memory:')
        self.query_history = []

    def register_table(self, table_name: str, df: pd.DataFrame):
        self.duck_conn.register(table_name, df)

    def execute_query(self, query: str) -> pd.DataFrame:
        self.query_history.append(query)
        # Execute in DuckDB
        return self.duck_conn.execute(query).df()

    def get_execution_plan(self, query: str) -> str:
        """
        Retrieves DuckDB EXPLAIN plan representation.
        """
        try:
            explain_query = f"EXPLAIN {query}"
            res = self.duck_conn.execute(explain_query).fetchall()
            # Combine the explain outputs to format nicely
            plan = "\n".join([row[1] for row in res if len(row) > 1])
            return plan if plan else "Query executed successfully without physical plan output."
        except Exception as e:
            return f"Error building execution plan: {str(e)}"

    def get_schema_metadata(self) -> dict:
        """
        Returns registered table columns for SQL autocomplete options.
        """
        metadata = {}
        tables = self.duck_conn.execute("SHOW TABLES").fetchall()
        for t_tuple in tables:
            t_name = t_tuple[0]
            cols = self.duck_conn.execute(f"DESCRIBE {t_name}").fetchall()
            metadata[t_name] = [c[0] for c in cols]
        return metadata
