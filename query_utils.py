import pandas as pd
import pyodbc

def list_tables(conn):
    sql = "SELECT TABLE_SCHEMA, TABLE_NAME, TABLE_TYPE FROM INFORMATION_SCHEMA.TABLES ORDER BY TABLE_SCHEMA, TABLE_NAME"
    return pd.read_sql(sql, conn)

def fetch_table(conn, schema, table, limit=1000):
    full = f"[{schema}].[{table}]"
    sql = f"SELECT TOP {int(limit)} * FROM {full}"
    return pd.read_sql(sql, conn)
