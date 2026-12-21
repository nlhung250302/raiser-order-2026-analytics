"""Xuất danh sách món chờ phân loại ra Excel để chủ shop chọn loại.  Chạy: python src/pending.py"""
from pathlib import Path

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

from categories import CATEGORIES, PENDING, QUESTIONS

ROOT = Path(__file__).resolve().parents[1]
d = pd.read_csv(ROOT / "data/processed/order_lines.csv")
p = d[d.category == PENDING]
q = {c: t for c, t, _ in QUESTIONS} | {"khac": "Chưa khớp quy tắc nào"}
out = (p.groupby(["question_group", "product_name"]).agg(so_dong=("line_id", "size"), doanh_thu=("revenue_vnd", "sum"))
       .reset_index())
out.insert(1, "cau_hoi", out.question_group.map(q))
out["loai_ban_chon"] = ""
path = ROOT / "data/private/cho_phan_loai.xlsx"
if out.empty:
    path.unlink(missing_ok=True)
    raise SystemExit("Không còn món nào chờ phân loại")
with pd.ExcelWriter(path, engine="openpyxl") as w:
    out.to_excel(w, index=False, sheet_name="Chờ phân loại")
    ws = w.sheets["Chờ phân loại"]
    dv = DataValidation(type="list", formula1='"' + ",".join(CATEGORIES) + '"', allow_blank=True, showErrorMessage=False)
    ws.add_data_validation(dv)
    dv.add(f"F2:F{len(out) + 1}")
    for col, width in zip("ABCDEF", (8, 60, 70, 9, 14, 28)):
        ws.column_dimensions[col].width = width
    for c in ws[1]:
        c.font = Font(bold=True)
    for r in range(2, len(out) + 2):
        ws[f"B{r}"].alignment = ws[f"C{r}"].alignment = Alignment(wrap_text=True, vertical="top")
        ws[f"E{r}"].number_format = "#,##0"
        ws[f"F{r}"].fill = PatternFill("solid", fgColor="FFF2CC")
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
print(f"{len(out)} tên sản phẩm chờ phân loại -> {path}")
