"""Shared DuckDB connection with one `logs` view over every Parquet file."""

from __future__ import annotations

import json
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
LOGS = ROOT / "data" / "processed" / "logs"
ITEMS = ROOT / "data" / "processed" / "items"
USER_TYPE_MAP = ROOT / "data" / "processed" / "user_type_map.json"
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"
POLICIES = ("random", "bts")
CAMPAIGNS = ("all", "men", "women")

# The paper's Table 1, used as a cross-check.
PAPER = {
    ("all", "random"): (1_374_327, 0.0035), ("all", "bts"): (12_168_084, 0.0050),
    ("men", "random"): (452_949, 0.0051), ("men", "bts"): (4_077_727, 0.0067),
    ("women", "random"): (864_585, 0.0048), ("women", "bts"): (7_765_497, 0.0064),
}

# Days 1-4 are for building and tuning; days 5-7 are scored once at the end.
SPLIT_DAY = "2019-11-28"


def connect(threads: int | None = None) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute("SET TimeZone = 'UTC'")  # the experiment ran on UTC days
    con.execute("SET enable_progress_bar = false")
    if threads:
        con.execute(f"SET threads = {threads}")
    parts = []
    for p in POLICIES:
        for c in CAMPAIGNS:
            f = LOGS / f"policy={p}" / f"campaign={c}.parquet"
            if f.exists():
                parts.append(
                    f"SELECT '{p}' AS policy, '{c}' AS campaign, * FROM read_parquet('{f.as_posix()}', hive_partitioning = false)"
                )
    if not parts:
        raise SystemExit("No Parquet logs found: run python -m src.load first.")
    # Union by name: campaigns have different numbers of item-affinity columns.
    con.execute("CREATE VIEW logs_raw AS " + " UNION ALL BY NAME ".join(parts))

    # One large group of users is hashed differently in each arm (see reports/data_checks.md).
    # user_type gives both spellings one label, 'unknown'; every other type keeps a short hash.
    raw_key = "concat_ws('|', user_feature_0, user_feature_1, user_feature_2, user_feature_3)"
    pairs = json.loads(USER_TYPE_MAP.read_text()) if USER_TYPE_MAP.exists() else {}
    keys = [k for c in pairs.values() for k in c.values()]
    unknown = ("CASE WHEN " + raw_key + " IN (" + ", ".join(f"'{k}'" for k in keys) + ") THEN 'unknown' ELSE "
               if keys else "(")
    con.execute(f"""
        CREATE VIEW logs AS
        SELECT *, {unknown} left(md5({raw_key}), 10) {'END' if keys else ')'} AS user_type FROM logs_raw
    """)
    return con


def find_unknown_types(con) -> dict:
    """In each campaign, the biggest user type seen only by Random and the biggest seen only by BTS."""
    raw_key = "concat_ws('|', user_feature_0, user_feature_1, user_feature_2, user_feature_3)"
    df = con.execute(f"""
        WITH t AS (SELECT campaign, {raw_key} AS k,
                          count(*) FILTER (WHERE policy = 'bts') AS b,
                          count(*) FILTER (WHERE policy = 'random') AS r
                   FROM logs_raw GROUP BY ALL)
        SELECT campaign,
               arg_max(k, r) FILTER (WHERE b = 0) AS random_key, max(r) FILTER (WHERE b = 0) AS random_rows,
               arg_max(k, b) FILTER (WHERE r = 0) AS bts_key, max(b) FILTER (WHERE r = 0) AS bts_rows
        FROM t GROUP BY campaign
    """).df()
    return {r.campaign: {"random": r.random_key, "bts": r.bts_key} for r in df.itertuples()}


def table(df, floatfmt: str = "{:,.4f}") -> str:
    """A pandas DataFrame as a markdown table, without needing the tabulate package."""
    def fmt(v):
        if isinstance(v, float):
            return floatfmt.format(v)
        if isinstance(v, int):
            return f"{v:,}"
        return str(v)
    head = "| " + " | ".join(map(str, df.columns)) + " |"
    sep = "| " + " | ".join("---" for _ in df.columns) + " |"
    rows = ["| " + " | ".join(fmt(v) for v in r) + " |" for r in df.itertuples(index=False)]
    return "\n".join([head, sep, *rows])
