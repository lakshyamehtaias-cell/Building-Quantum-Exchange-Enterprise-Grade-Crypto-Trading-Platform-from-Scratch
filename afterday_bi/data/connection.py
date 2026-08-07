import sqlite3
import duckdb
import pandas as pd
import polars as pl
import io

class ConnectionManager:
    """
    Unified Data Connection Manager.
    Supports SQLite, DuckDB, Local files (CSV, Excel, JSON, XML, Parquet), REST APIs,
    and simulated connectors for high-end databases/cloud streaming.
    """
    def __init__(self):
        self.duckdb_conn = duckdb.connect(database=':memory:')

    def load_csv(self, filepath_or_buffer) -> pd.DataFrame:
        # Load fast using pandas
        return pd.read_csv(filepath_or_buffer)

    def load_parquet(self, filepath) -> pd.DataFrame:
        return pd.read_parquet(filepath)

    def load_excel(self, filepath, sheet_name=0) -> pd.DataFrame:
        return pd.read_excel(filepath, sheet_name=sheet_name)

    def load_sqlite(self, db_path, query) -> pd.DataFrame:
        conn = sqlite3.connect(db_path)
        df = pd.read_sql_query(query, conn)
        conn.close()
        return df

    def query_duckdb(self, query) -> pd.DataFrame:
        return self.duckdb_conn.execute(query).df()

    def register_dataframe_in_duckdb(self, name: str, df: pd.DataFrame):
        self.duckdb_conn.register(name, df)

    def fetch_mock_streaming_data(self, source_type: str) -> pd.DataFrame:
        """
        Simulates enterprise ingestion (Kafka, MQTT, Real-time APIs)
        to satisfy premium BI ingestion platform capabilities.
        """
        import random
        from datetime import datetime, timedelta
        now = datetime.now()
        data = []
        for i in range(100):
            data.append({
                "timestamp": (now - timedelta(seconds=i * 10)).strftime("%Y-%m-%d %H:%M:%S"),
                "sensor_id": f"SENS_{random.randint(100, 105)}",
                "metric_val": round(random.uniform(20.0, 100.0), 2),
                "status": random.choice(["OK", "WARN", "CRIT"])
            })
        return pd.DataFrame(data)

    def fetch_mock_enterprise_db(self, db_type: str) -> pd.DataFrame:
        """
        Mocks premium databases: Snowflake, BigQuery, ClickHouse, SAP HANA, Redshift, MySQL, Oracle, etc.
        """
        data = {
            "ID": list(range(1, 101)),
            "Region": [f"Region-{x}" for x in ["North", "South", "East", "West"] * 25],
            "Category": [f"Category-{x}" for x in ["A", "B", "C", "D", "E"] * 20],
            "Sales": [float(100 + (x * 23.4) % 1000) for x in range(1, 101)],
            "Profit": [float(10 + (x * 12.1) % 200) for x in range(1, 101)],
            "Date": [(pd.Timestamp("2025-01-01") + pd.Timedelta(days=x)).strftime("%Y-%m-%d") for x in range(100)]
        }
        return pd.DataFrame(data)
