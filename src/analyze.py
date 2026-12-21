"""Chạy toàn bộ truy vấn trong sql/analysis.sql và xuất kết quả.  Chạy: python src/analyze.py"""
import json
import re
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def run():
    sql = (ROOT / "sql/analysis.sql").read_text(encoding="utf-8")
    parts = re.split(r"^-- name: (\w+)\s*$", sql, flags=re.M)[1:]
    with sqlite3.connect(ROOT / "data/processed/raiser.db") as con:
        return {name: pd.read_sql(q, con) for name, q in zip(parts[::2], parts[1::2])}


if __name__ == "__main__":
    res = run()
    for name, df in res.items():
        print(f"\n== {name}\n{df.to_string(index=False)}")
