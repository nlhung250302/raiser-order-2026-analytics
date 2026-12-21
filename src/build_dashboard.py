"""Nhúng dữ liệu đã ẩn danh vào template -> dashboard/index.html.  Chạy: python src/build_dashboard.py"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
df = pd.read_csv(ROOT / "data/processed/order_lines.csv", parse_dates=["order_date"])
cols = ["order_month", "business", "market", "source", "category", "customer_id", "revenue_vnd", "profit_vnd", "goods_vnd", "service_fee_vnd", "ship_vnd", "order_date"]
out = df[cols].copy()
out["order_date"] = out.order_date.dt.strftime("%Y-%m-%d")
html = (ROOT / "dashboard/template.html").read_text(encoding="utf-8")
html = (html.replace("__DATA__", json.dumps(out.astype(object).where(out.notna(), None).values.tolist(), ensure_ascii=False, separators=(",", ":")))
        .replace("__FROM__", df.order_date.min().strftime("%d/%m/%Y"))
        .replace("__TO__", df.order_date.max().strftime("%d/%m/%Y")))
(ROOT / "dashboard/index.html").write_text(html, encoding="utf-8")
print("OK dashboard/index.html")
