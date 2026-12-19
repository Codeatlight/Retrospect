"""Step 1a: turn the 11.7 GB of CSVs in the dataset zip into compact Parquet files.

Each CSV is unpacked on its own, converted with DuckDB and deleted, so the disk never
holds more than one CSV at a time. Run: python -m src.load
"""

from __future__ import annotations

import hashlib
import shutil
import json
import time
import zipfile
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed" / "logs"
ZIP = RAW / "open_bandit_dataset.zip"
POLICIES = ("random", "bts")
CAMPAIGNS = ("all", "men", "women")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def convert(zf: zipfile.ZipFile, policy: str, campaign: str, con) -> dict:
    member = f"open_bandit_dataset/{policy}/{campaign}/{campaign}.csv"
    target = OUT / f"policy={policy}" / f"campaign={campaign}.parquet"
    if target.exists():  # already converted: just count it
        rows = con.execute(f"SELECT count(*) FROM '{target.as_posix()}'").fetchone()[0]
        return {"policy": policy, "campaign": campaign, "rows": int(rows),
                "parquet_mb": round(target.stat().st_size / 1e6, 1)}
    tmp = RAW / "_tmp"
    tmp.mkdir(exist_ok=True)
    csv = Path(zf.extract(member, tmp))
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        # The first, unnamed column is a pandas row index: dropped. Hashed user features stay as text.
        con.execute(
            f"""
            COPY (
                SELECT * EXCLUDE (column00)
                     REPLACE (CAST(timestamp AS TIMESTAMPTZ) AS timestamp,
                              CAST(click AS TINYINT) AS click,
                              CAST(position AS TINYINT) AS position,
                              CAST(item_id AS SMALLINT) AS item_id)
                FROM read_csv('{csv.as_posix()}', header = true, sample_size = 100000)
            ) TO '{target.as_posix()}' (FORMAT parquet, COMPRESSION zstd)
            """
        )
        rows = con.execute(f"SELECT count(*) FROM '{target.as_posix()}'").fetchone()[0]
    finally:
        csv.unlink(missing_ok=True)
    item = OUT.parent / "items" / f"{campaign}.csv"
    item.parent.mkdir(parents=True, exist_ok=True)
    if not item.exists():
        item.write_bytes(zf.read(f"open_bandit_dataset/{policy}/{campaign}/item_context.csv"))
    return {"policy": policy, "campaign": campaign, "rows": int(rows),
            "parquet_mb": round(target.stat().st_size / 1e6, 1)}


def main() -> None:
    if not ZIP.exists():
        raise SystemExit(f"Download the dataset zip to {ZIP} first (see README).")
    con = duckdb.connect()
    con.execute("SET preserve_insertion_order = false")
    files = []
    with zipfile.ZipFile(ZIP) as zf:
        for policy in POLICIES:
            for campaign in CAMPAIGNS:
                t = time.time()
                info = convert(zf, policy, campaign, con)
                info["seconds"] = round(time.time() - t, 1)
                print(info, flush=True)
                files.append(info)
    shutil.rmtree(RAW / "_tmp", ignore_errors=True)
    manifest = {
        "source": "https://research.zozo.com/data_release/open_bandit_dataset.zip",
        "license": "CC BY 4.0",
        "zip_sha256": sha256(ZIP),
        "converted": time.strftime("%Y-%m-%d"),
        "files": files,
    }
    (RAW / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print("total rows:", sum(f["rows"] for f in files))


if __name__ == "__main__":
    main()
