"""
DB Data Extractor for RCA Analysis
Safe + resilient version
"""

import logging
import re
import psycopg2
from typing import Dict, List, Any

logger = logging.getLogger(__name__)


# ============================
# DB CONNECTION
# ============================
def _connect_db(conn_cfg: Dict[str, Any]):
    """Safe DB connection with defaults"""
    try:
        conn = psycopg2.connect(
            host=conn_cfg.get("host", "localhost"),
            port=conn_cfg.get("port", 5432),
            dbname=conn_cfg.get("dbname", "postgres"),
            user=conn_cfg.get("user", "postgres"),
            password=conn_cfg.get("password", "postgres"),
        )
        logger.info("✅ Connected to PostgreSQL")
        return conn
    except Exception as e:
        logger.error(f"❌ DB connection failed: {e}")
        return None


# ============================
# QUERY EXECUTION
# ============================
def _execute_query(conn, query: str, params: Dict[str, Any] = None) -> List[Dict[str, Any]]:
    try:
        params = params or {}
        normalized_query = _normalize_query_params(query)

        cursor = conn.cursor()
        cursor.execute(normalized_query, params)

        columns = [desc[0] for desc in cursor.description]
        rows = cursor.fetchall()

        cursor.close()

        results = [dict(zip(columns, row)) for row in rows]

        return results

    except Exception as e:
        logger.error(f"❌ Query execution failed: {e}")
        logger.error(f"Query: {query}")
        logger.error(f"Params: {params}")
        return []


# ============================
# PARAM NORMALIZATION
# ============================
def _normalize_query_params(query: str) -> str:
    pattern = r"(?<!:):([A-Za-z_][A-Za-z0-9_]*)"
    return re.sub(pattern, r"%(\1)s", query)


# ============================
# MAIN FUNCTION
# ============================
def extract_db_data(
    benchmark_id: str,
    target_date: str,
    rca_cfg: Dict[str, Any],
    conn_cfg: Dict[str, Any],
) -> Dict[str, Any]:

    db_queries = rca_cfg.get("db_queries", {})

    if not db_queries:
        logger.warning(f"⚠️ No db_queries configured for {benchmark_id}")
        return {}

    conn = _connect_db(conn_cfg)

    if not conn:
        logger.error("❌ Cannot proceed without DB connection")
        return {}

    db_data = {}

    try:
        for query_key, query_cfg in db_queries.items():

            output_key = query_key.replace("_query", "")

            # Handle dict or string query
            if isinstance(query_cfg, dict):
                query = query_cfg.get("query", "")
                extra_params = query_cfg.get("params", {}) or {}
            else:
                query = query_cfg
                extra_params = {}

            if not query:
                logger.warning(f"⚠️ Empty query for {query_key}")
                db_data[output_key] = []
                continue

            params = {
                "processRunDate": target_date,
                **extra_params
            }

            logger.info(f"➡️ Running query: {query_key}")

            result = _execute_query(conn, query, params=params)

            db_data[output_key] = result

            logger.info(f"✅ {output_key}: {len(result)} rows")

    finally:
        conn.close()
        logger.info("🔌 Database connection closed")

    return db_data


# ============================
# FORMAT FOR LLM
# ============================
def format_db_data_for_prompt(db_data: Dict[str, Any]) -> str:

    sections = []

    for key, rows in db_data.items():
        if not rows:
            continue

        sections.append(f"### DB Dataset: {key}")

        sample_columns = list(rows[0].keys())[:8]

        sections.append(_format_table(rows, sample_columns))
        sections.append("")

    return "\n".join(sections)


def _format_table(data: List[Dict], columns: List[str]) -> str:

    if not data:
        return "(No data)"

    header = " | ".join(columns)
    separator = "-|-".join(["-" * len(col) for col in columns])

    rows = []

    for row in data:
        values = [str(row.get(col, "N/A")) for col in columns]
        rows.append(" | ".join(values))

    return f"{header}\n{separator}\n" + "\n".join(rows)