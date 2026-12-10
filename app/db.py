"""Lakebase Postgres helper.

    from db import query, execute
    rows = query("SELECT * FROM lseg_demo.sync_price WHERE ticker = %s LIMIT 5", ("AAPL",))
    execute("INSERT INTO public.prediction_feedback (ticker, trade_date, verdict) VALUES (%s, %s, %s)",
            ("AAPL", "2026-12-01", "good"))

Connection details come from the env vars that Databricks Apps injects for the
'lakebase' app resource (PGHOST, PGPORT, PGDATABASE, PGUSER, LAKEBASE_ENDPOINT).
The password is a short-lived OAuth token for the app's service principal; it is
cached and refreshed automatically before it expires (tokens last 1 hour).
"""
import os
import threading
import time

import psycopg
from psycopg.rows import dict_row

_lock = threading.Lock()
_token = None
_token_expires = 0.0  # epoch seconds
_REFRESH_MARGIN = 300  # refresh 5 minutes before expiry
_TOKEN_TTL_FALLBACK = 45 * 60  # if the API doesn't return an expiry


def _password() -> str:
    global _token, _token_expires
    with _lock:
        if _token is None or time.time() > _token_expires - _REFRESH_MARGIN:
            from databricks.sdk import WorkspaceClient

            cred = WorkspaceClient().postgres.generate_database_credential(
                endpoint=os.environ["LAKEBASE_ENDPOINT"]
            )
            _token = cred.token
            expires = getattr(cred, "expire_time", None)
            try:
                _token_expires = expires.timestamp() if hasattr(expires, "timestamp") else float(expires)
            except (TypeError, ValueError):
                _token_expires = time.time() + _TOKEN_TTL_FALLBACK
            if not _token_expires or _token_expires < time.time():
                _token_expires = time.time() + _TOKEN_TTL_FALLBACK
        return _token


def connect() -> psycopg.Connection:
    return psycopg.connect(
        host=os.environ["PGHOST"],
        port=int(os.environ.get("PGPORT", "5432")),
        dbname=os.environ.get("PGDATABASE", "databricks_postgres"),
        user=os.environ["PGUSER"],
        password=_password(),
        sslmode=os.environ.get("PGSSLMODE", "require"),
        connect_timeout=15,
    )


def query(sql: str, params=None) -> list[dict]:
    """Run a SELECT and return the rows as a list of dicts."""
    with connect() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def execute(sql: str, params=None) -> int:
    """Run an INSERT/UPDATE/DELETE, commit, and return the number of affected rows."""
    with connect() as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        conn.commit()
        return cur.rowcount
