"""Đối chiếu bảng đầu ra với file Excel gốc và kiểm tra tính nhất quán.  Chạy: python src/validate.py"""
import sqlite3
import sys
from pathlib import Path

import openpyxl
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
d = pd.read_csv(ROOT / "data/processed/order_lines.csv")
wb = openpyxl.load_workbook(ROOT / "data/raw/raiser_order_2026.xlsx", data_only=True)
fails = []


def check(ok, msg):
    print(("OK   " if ok else "LỖI ") + msg)
    if not ok:
        fails.append(msg)


for s in ["JP", "CN", "KR"]:  # sheet đơn riêng: mỗi dòng có tên hàng phải xuất hiện đúng 1 lần
    ws = wb[s]
    rows = [r for r in range(2, ws.max_row + 1) if ws.cell(r, 7).value]
    rev = sum(ws.cell(r, 14).value for r in rows)
    x = d[d.sheet == s]
    check(len(x) == len(rows), f"{s}: số dòng {len(x)}/{len(rows)}")
    check(abs(x.revenue_vnd.sum() - rev) < 1, f"{s}: doanh thu khớp ({rev:,.0f})")

# Sheet gom đợt: tính lại độc lập từ cột VNĐ. Loại: không có người mua, giá vốn 0, đơn chủ shop (nếu có file quy tắc riêng)
rules = ROOT / "data/private/identity_rules.csv"
owners = set()
if rules.exists():
    rl = pd.read_csv(rules, encoding="utf-8-sig").fillna("")
    owners = {v.strip().lower() for v in rl[rl.rule == "owner"].value}
for s in ["Delpi", "G-Rework", "GunPrimer"]:
    ws = wb[s]
    merged = {}
    for rg in ws.merged_cells.ranges:
        for r in range(rg.min_row, rg.max_row + 1):
            for c in range(rg.min_col, rg.max_col + 1):
                merged[(r, c)] = (rg.min_row, rg.min_col)
    val = lambda r, c: ws.cell(*merged.get((r, c), (r, c))).value
    col, n, rev = None, 0, 0.0
    for r in range(1, ws.max_row + 1):
        if ws.cell(r, 1).value == "STT":
            col = {str(ws.cell(r, c).value).replace("\n", " "): c for c in range(1, 17) if ws.cell(r, c).value}
            continue
        name = ws.cell(r, 4).value
        if not col or not name or name == "Tên hàng":
            continue
        cost, price = ws.cell(r, col["Thành tiền sale (VNĐ)"]).value, ws.cell(r, col["Giá báo bán (VNĐ)"]).value
        who = str(val(r, col["Tên"]) or "").strip().lower()
        if not isinstance(cost, (int, float)) or not isinstance(price, (int, float)):
            continue
        if not (val(r, col["Link FB"]) or val(r, col["Tên"])) or cost == 0 or who in owners:
            continue
        n += 1
        rev += price
    x = d[d.sheet == s]
    check(len(x) == n, f"{s}: số dòng {len(x)}/{n} (sau khi loại dòng không hợp lệ)")
    check(abs(x.revenue_vnd.sum() - rev) < 1, f"{s}: doanh thu khớp ({rev:,.0f})")

check(((d.revenue_vnd - d.cost_vnd - d.profit_vnd).abs() <= 1).all(), "lợi nhuận = doanh thu - giá vốn")
check(not d.duplicated(["order_date", "customer_id", "product_name", "revenue_vnd", "cost_vnd", "sheet"]).any(), "không có dòng trùng")
check(d[["order_date", "customer_id", "category", "revenue_vnd", "cost_vnd"]].notna().all().all(), "không có ô trống ở cột chính")
check(((d.revenue_vnd > 0) & (d.cost_vnd > 0)).all(), "doanh thu và giá vốn đều > 0")
check((d.category != "Chờ phân loại").all(), "mọi dòng đã có loại sản phẩm")
with sqlite3.connect(ROOT / "data/processed/raiser.db") as con:
    n, r = con.execute("select count(*), sum(revenue_vnd) from order_lines").fetchone()
check(n == len(d) and abs(r - d.revenue_vnd.sum()) < 1, "SQLite khớp CSV")
g = d[d.goods_vnd.notna()]
check(((g.goods_vnd * g.fee_multiplier + g.ship_vnd.fillna(0) - g.cost_vnd).abs() <= 1).all(),
      f"giá vốn = hàng x phí + ship ở {len(g)} dòng (công thức đã tách đúng)")
check(d.fx_rate.dropna().between(15, 5000).all(), "tỷ giá trong khoảng hợp lý")
print(f"\nTổng: {len(d)} dòng, doanh thu {d.revenue_vnd.sum():,.0f}, lãi gộp {d.profit_vnd.sum():,.0f}")
sys.exit(1 if fails else 0)
