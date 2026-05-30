import os
import pyodbc
import warnings


def _find_available_driver(preferred=None):
    """Return the first available driver from preferred list or any installed driver."""
    installed = [d for d in pyodbc.drivers()]
    if not installed:
        return None
    if preferred:
        for p in preferred:
            for inst in installed:
                if p.lower() in inst.lower():
                    return inst
    return installed[0]


def build_conn_str(server, database="master", use_windows_auth=True, username=None, password=None, driver="ODBC Driver 17 for SQL Server"):
    installed = [d for d in pyodbc.drivers()]
    if driver not in installed:
        alt = _find_available_driver(preferred=["ODBC Driver 18 for SQL Server", "ODBC Driver 17 for SQL Server", "SQL Server Native Client", "SQL Server"])
        if alt:
            warnings.warn(f"Requested ODBC driver '{driver}' not found. Falling back to '{alt}'.")
            driver = alt
        else:
            raise RuntimeError("No ODBC drivers found. Install Microsoft ODBC Driver for SQL Server.")

    if use_windows_auth:
        return f"DRIVER={{{driver}}};SERVER={server};DATABASE={database};Trusted_Connection=yes;"
    else:
        return f"DRIVER={{{driver}}};SERVER={server};DATABASE={database};UID={username};PWD={password}"

def connect(server, database="master", use_windows_auth=True, username=None, password=None):
    conn_str = build_conn_str(server, database, use_windows_auth, username, password)
    return pyodbc.connect(conn_str, autocommit=True)


def derive_db_name_from_mdf(mdf_path):
    base = os.path.splitext(os.path.basename(mdf_path))[0]
    normalized = base.lower()
    for suffix in ["_data", "_mdf", "_log", "_ldf"]:
        if normalized.endswith(suffix):
            base = base[: -len(suffix)]
            normalized = base.lower()
            break
    if not base:
        return "AttachedDB"
    return base


def attach_database(server, mdf_path, ldf_path=None, db_name=None, use_windows_auth=True, username=None, password=None):
    """Attempts to attach an MDF (and optional LDF) to the server.

    Returns True on success, raises an exception on failure.
    """
    if not os.path.exists(mdf_path):
        raise FileNotFoundError(f"MDF not found: {mdf_path}")
    if db_name is None:
        db_name = derive_db_name_from_mdf(mdf_path)
    file_clause = f"(FILENAME = N'{mdf_path.replace("'","''")}')"
    if ldf_path:
        if not os.path.exists(ldf_path):
            raise FileNotFoundError(f"LDF not found: {ldf_path}")
        file_clause = f"{file_clause}, (FILENAME = N'{ldf_path.replace("'","''")}')"

    conn = connect(server, database="master", use_windows_auth=use_windows_auth, username=username, password=password)
    try:
        cur = conn.cursor()
        cur.execute("SELECT database_id FROM sys.databases WHERE name = ?", db_name)
        if cur.fetchone():
            cur.close()
            return True

        sql = f"CREATE DATABASE [{db_name}] ON {file_clause} FOR ATTACH;"
        cur.execute(sql)
        cur.close()
    finally:
        conn.close()
    return True
