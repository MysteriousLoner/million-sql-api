import streamlit as st
import pyodbc
import os
from attach_db import attach_database, connect
from query_utils import list_tables, fetch_table

st.set_page_config(page_title="MDF/LDF Viewer")


def derive_db_name_from_mdf(mdf_path):
    if not mdf_path:
        return ""
    base = os.path.splitext(os.path.basename(mdf_path))[0]
    normalized = base.lower()
    for suffix in ["_data", "_mdf", "_log", "_ldf"]:
        if normalized.endswith(suffix):
            base = base[: -len(suffix)]
            break
    return base or ""

st.title("MDF/LDF Viewer")

st.markdown("Provide SQL Server connection details, optionally attach the MDF/LDF, then browse tables.")

server = st.text_input("SQL Server (e.g. .\\SQLEXPRESS or localhost)", value="localhost\\SQLEXPRESS")
use_windows = st.checkbox("Use Windows Authentication (Trusted)", value=True)
username = None
password = None
if not use_windows:
    username = st.text_input("SQL username")
    password = st.text_input("SQL password", type="password")

st.subheader("Attach MDF/LDF (optional)")
mdf = st.text_input("Path to MDF file", value="")
ldf = st.text_input("Path to LDF file (optional)", value="")
dbname = st.text_input("Database name to use when attaching (optional)", value="")

if st.button("Attach database"):
    try:
        actual_name = dbname or derive_db_name_from_mdf(mdf)
        attach_database(server, mdf, ldf if ldf else None, db_name=actual_name, use_windows_auth=use_windows, username=username, password=password)
        st.success(f"Attach command issued for database '{actual_name}'. If it succeeds, the DB will appear in the server.")
    except Exception as e:
        st.error(f"Attach failed: {e}")

st.subheader("Connect and Browse")
if mdf:
    default_db = derive_db_name_from_mdf(mdf)
else:
    default_db = ""
db_to_use = st.text_input("Database to connect (leave blank to use MDF-derived or master)", value=default_db)
if st.button("Connect and list tables"):
    try:
        conn = connect(server, database=db_to_use or 'master', use_windows_auth=use_windows, username=username, password=password)
    except Exception as e:
        st.error(f"Connection failed: {e}")
        conn = None

    if conn is not None:
        try:
            tables = list_tables(conn)
            if tables.empty:
                st.info("No tables found in this database.")
            else:
                tables["full"] = tables["TABLE_SCHEMA"] + "." + tables["TABLE_NAME"]
                sel = st.selectbox("Choose a table", tables["full"].tolist())
                if sel:
                    schema, table = sel.split('.')
                    rows = fetch_table(conn, schema, table, limit=1000)
                    st.dataframe(rows)
                    csv = rows.to_csv(index=False).encode('utf-8')
                    st.download_button("Download CSV", csv, file_name=f"{table}.csv")
        finally:
            conn.close()
