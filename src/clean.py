"""Làm sạch và chuẩn hoá bảng kê Excel thành 1 bảng đơn hàng (đã ẩn danh).

Chạy:  python src/clean.py
Vào :  data/raw/raiser_order_2026.xlsx   (KHÔNG đưa lên GitHub: chứa thông tin khách)
Ra  :  data/processed/order_lines.csv, data_quality_log.csv, raiser.db
"""
import re
import sqlite3
import unicodedata
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import openpyxl
import pandas as pd

from categories import classify

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/raiser_order_2026.xlsx"
OUT = ROOT / "data/processed"

FIGURE_SHEETS = {"JP": ("Nhật Bản", "JPY"), "CN": ("Trung Quốc", "CNY"), "KR": ("Hàn Quốc", "KRW")}
ACCESSORY_SHEETS = {"Delpi": "Decal Delpi", "G-Rework": "Decal G-Rework", "GunPrimer": "Dụng cụ GunPrimer"}

quality = []


def log(sheet, row, issue, action):
    quality.append(dict(sheet=sheet, excel_row=row, issue=issue, action=action))


def clean_name(name):
    """Tên hàng: bỏ đường dẫn hoặc tên miền trang bán nếu có ghi lẫn trong tên."""
    t = re.sub(r"https?://\S+|www\.\S+", "", str(name))
    t = re.sub(r"\s*(mua )?(tại|ở|từ)?\s*\b[\w-]+(\.[\w-]+)*\.(com|jp|cn|vn|kr|net)\b", "", t, flags=re.I)
    return t.strip()


def fb_key(link):
    """Khoá khách hàng lấy từ link Facebook. Trả về None nếu ô không phải link Facebook."""
    u = urlsplit(str(link or "").strip().lower())
    if not u.netloc.endswith("facebook.com"):
        return None
    path = u.path.strip("/")
    if path == "profile.php":
        uid = parse_qs(u.query).get("id", [""])[0]
        return f"fb:id:{uid}" if uid.isdigit() else None
    # Bỏ tham số theo dõi (?mibextid=...); username Facebook không phân biệt dấu chấm
    return f"fb:{path.replace('.', '')}" if path else None


def parse_cost_formula(formula):
    """Tách công thức giá vốn dạng  Đơn giá ngoại tệ * phí dịch vụ * tỷ giá  -> (phí, tỷ giá).
    Phí là hệ số 1.0x (vd 1.03 = 3% phí dịch vụ vận chuyển); tỷ giá là số >= 15. Thiếu phí thì phí = 1."""
    if not str(formula).startswith("="):  # ô gõ tay một con số, không có công thức
        return 1.0, None
    nums = [float(x) for x in re.findall(r"\d+\.?\d*", re.sub(r"\$?[A-Z]{1,2}\$?\d+", "", str(formula)))]
    fee = next((x for x in nums if 1 <= x < 1.1), 1.0)
    fx = next((x for x in nums if 15 <= x < 10000), None)
    return fee, fx


def num(x):
    return float(x) if isinstance(x, (int, float)) else None


def payment_group(raw):
    s = str(raw or "").strip().lower()
    if not s:
        return "Chưa ghi nhận"
    if "cod" in s and "cọc" not in s:
        return "COD"
    if "bankfull" in s:
        return "Trả đủ"
    if "cọc" in s or "bank" in s:
        return "Đặt cọc"
    return "Khác"


def read_figures(wb_v, wb_f):
    rows = []
    for sheet, (market, currency) in FIGURE_SHEETS.items():
        v, f = wb_v[sheet], wb_f[sheet]
        for r in range(2, v.max_row + 1):
            name = v.cell(r, 7).value
            if not name:
                continue
            cost, revenue = num(v.cell(r, 12).value), num(v.cell(r, 14).value)
            if cost is None or revenue is None:
                log(sheet, r, "Thiếu giá vốn hoặc giá bán", "Loại dòng")
                continue
            price_foreign = num(v.cell(r, 8).value)
            fee, fx = parse_cost_formula(f.cell(r, 9).value)
            ship = (num(v.cell(r, 10).value) or 0) + (num(v.cell(r, 11).value) or 0)
            goods = price_foreign * fx if price_foreign and fx else None
            # Kiểm tra: giá vốn phải bằng  hàng * phí + ship. Lệch thì không tách, chỉ gắn cờ.
            if goods is not None and abs(goods * fee + ship - cost) > 1:
                log(sheet, r, "Giá vốn không khớp công thức (hàng x phí + ship)", "Giữ giá vốn, không tách cấu phần")
                goods = None
            if price_foreign is None:
                log(sheet, r, "Giá mua ghi bằng chữ (ngoại tệ khác)", "Giữ số VND, bỏ giá ngoại tệ")
            elif price_foreign == 0:
                log(sheet, r, "Giá mua ngoại tệ = 0, giá vốn nhập tay", "Giữ, gắn cờ")
            if not isinstance(f.cell(r, 12).value, str):
                log(sheet, r, "Tổng vốn gõ tay thay vì công thức", "Giữ, gắn cờ")
            source = v.cell(r, 5).value or "Không rõ"
            rows.append(dict(
                sheet=sheet, excel_row=r, order_date=v.cell(r, 4).value,
                business="Order theo yêu cầu", market=market, source=source,
                product_name=clean_name(name), 
                quantity=1, currency=currency, price_foreign=price_foreign, fx_rate=fx, fee_multiplier=fee,
                goods_vnd=goods, service_fee_vnd=None if goods is None else goods * (fee - 1),
                ship_vnd=None if goods is None else ship, discount_vnd=None,
                cost_vnd=cost, revenue_vnd=revenue, suggested_price_vnd=num(v.cell(r, 13).value),
                payment_status=payment_group(v.cell(r, 15).value),
                delivery_status=v.cell(r, 16).value,
                _name=v.cell(r, 2).value, _link=v.cell(r, 3).value,
            ))
    return rows


def read_accessories(wb_v, wb_f):
    """Sheet phụ kiện gồm nhiều 'đợt gom', mỗi đợt có tiêu đề (ngày) và header riêng.
    Tên khách bị merge ô khi một khách mua nhiều món."""
    rows = []
    for sheet, label in ACCESSORY_SHEETS.items():
        v, f = wb_v[sheet], wb_f[sheet]
        merged = {}
        for rg in v.merged_cells.ranges:
            for r in range(rg.min_row, rg.max_row + 1):
                for c in range(rg.min_col, rg.max_col + 1):
                    merged[(r, c)] = (rg.min_row, rg.min_col)

        def val(r, c):
            return v.cell(*merged.get((r, c), (r, c))).value

        date, col = None, {}
        for r in range(1, v.max_row + 1):
            first = v.cell(r, 1).value
            if isinstance(first, str) and (m := re.search(r"\((\d{2}/\d{2}/\d{4})\)", first)):
                date = datetime.strptime(m.group(1), "%d/%m/%Y")
                continue
            if first == "STT":
                col = {str(v.cell(r, c).value).replace("\n", " "): c for c in range(1, 17) if v.cell(r, c).value}
                continue
            name = v.cell(r, col.get("Tên hàng", 4)).value
            if not col or not name or name == "Tên hàng":
                continue
            get = lambda h: val(r, col[h]) if h in col else None
            cost, revenue = num(get("Thành tiền sale (VNĐ)")), num(get("Giá báo bán (VNĐ)"))
            link, person = get("Link FB"), get("Tên")
            buyer = link or person
            if cost is None or revenue is None:
                log(sheet, r, "Thiếu giá vốn hoặc giá bán", "Loại dòng")
                continue
            if not buyer:
                log(sheet, r, "Không có người mua (chỉ báo giá)", "Loại dòng")
                continue
            if cost == 0:
                log(sheet, r, "Giá vốn = 0 nhưng có giá bán", "Loại khỏi phân tích (tránh thổi phồng lãi)")
                continue
            formula = str(f.cell(r, col["Thành tiền sale (VNĐ)"]).value)
            fee, fx = parse_cost_formula(formula)
            sale_won, orig_won = num(get("Thành tiền sale (Won)")), num(get("Thành tiền gốc (Won)"))
            discount = (orig_won - sale_won) * fx * fee if None not in (sale_won, orig_won, fx) else None
            rows.append(dict(
                sheet=sheet, excel_row=r, order_date=date,
                business="Gom đợt Hàn (decal, GunPrimer)", market="Hàn Quốc", source=label,
                product_name=clean_name(name), 
                quantity=int(get("Số lượng") or 1), currency="KRW",
                price_foreign=sale_won, fx_rate=fx, fee_multiplier=fee,
                goods_vnd=cost / fee, service_fee_vnd=cost - cost / fee, ship_vnd=None, discount_vnd=discount,
                cost_vnd=cost, revenue_vnd=revenue, suggested_price_vnd=None,
                payment_status=payment_group(get("Thanh toán")), delivery_status=None,
                _name=person, _link=link,
            ))
    return rows


def main():
    wb_v = openpyxl.load_workbook(RAW, data_only=True)
    wb_f = openpyxl.load_workbook(RAW)
    df = pd.DataFrame(read_figures(wb_v, wb_f) + read_accessories(wb_v, wb_f))

    df["order_date"] = pd.to_datetime(df["order_date"])
    df = df.sort_values(["order_date", "sheet", "excel_row"]).reset_index(drop=True)

    # Khoá chính = link Facebook (khách đổi tên vẫn là 1 người).
    # Chỉ khi không có link hợp lệ mới tạm dùng tên, và ghi vào log.
    name = df.pop("_name").fillna("").astype(str).str.strip()
    link = df.pop("_link").fillna("").astype(str).str.strip()
    fb = link.map(fb_key)

    # Quy tắc riêng tư do chủ shop xác nhận (file không công khai):
    #   owner: đơn của chính chủ shop -> không tính là bán hàng
    #   merge: 2 link thuộc cùng 1 người
    rules_file = ROOT / "data/private/identity_rules.csv"
    if rules_file.exists():
        rules = pd.read_csv(rules_file, encoding="utf-8-sig").fillna("")
        fb = fb.replace({fb_key(r.value): fb_key(r.target) for r in rules[rules.rule == "merge"].itertuples()})
        owners = {unicodedata.normalize("NFC", v).lower() for v in rules[rules.rule == "owner"].value}
        own = name.map(lambda n: unicodedata.normalize("NFC", n).lower() in owners)
        for i in df.index[own]:
            log(df.sheet[i], int(df.excel_row[i]), "Đơn của chủ shop (dùng cá nhân/nội bộ)", "Loại khỏi phân tích")
        df, name, link, fb = (x[~own].reset_index(drop=True) for x in (df, name, link, fb))

    key = fb.where(fb.notna(), "name:" + name.str.lower())
    ids = {k: f"C{i:03d}" for i, k in enumerate(dict.fromkeys(key), 1)}
    df.insert(3, "customer_id", key.map(ids))
    df.insert(4, "id_basis", fb.notna().map({True: "Link Facebook", False: "Tên (thiếu link)"}))
    for i in df.index[fb.isna()]:
        log(df.sheet[i], int(df.excel_row[i]), "Thiếu link Facebook hợp lệ", "Tạm định danh bằng tên")

    # Bảng tra cứu RIÊNG TƯ (không đưa lên GitHub)
    who = pd.DataFrame(dict(customer_id=df.customer_id, name=name, link=link,
                            row=df.sheet + "!" + df.excel_row.astype(str), revenue=df.revenue_vnd))
    uniq = lambda x: " | ".join(dict.fromkeys(v for v in x if v))
    cmap = who.groupby("customer_id").agg(
        link_facebook=("link", uniq), cac_ten=("name", uniq), so_ten=("name", "nunique"),
        so_dong=("row", "size"), doanh_thu=("revenue", "sum"), vi_tri=("row", uniq)).reset_index()
    (ROOT / "data/private").mkdir(parents=True, exist_ok=True)
    cmap.to_excel(ROOT / "data/private/customer_map.xlsx", index=False)

    ov_file = ROOT / "data/category_overrides.csv"
    ov = {}
    if ov_file.exists():
        o = pd.read_csv(ov_file, encoding="utf-8-sig").dropna()
        ov = {unicodedata.normalize("NFC", n).strip().lower(): c for n, c in zip(o.product_name, o.category)}
    found = [classify(s_, n, ov) for s_, n in zip(df.sheet, df.product_name)]
    at = df.columns.get_loc("product_name") + 1
    df.insert(at, "category", [c for c, _ in found])
    df.insert(at + 1, "question_group", [q for _, q in found])
    df["order_month"] = df["order_date"].dt.strftime("%Y-%m")
    df["profit_vnd"] = df["revenue_vnd"] - df["cost_vnd"]
    df[["cost_vnd", "profit_vnd"]] = df[["cost_vnd", "profit_vnd"]].round(0)
    for r in df[df.profit_vnd < 0].itertuples():
        log(r.sheet, r.excel_row, "Đơn bán lỗ", "Giữ, đưa vào phân tích")
    df.insert(0, "line_id", range(1, len(df) + 1))

    OUT.mkdir(parents=True, exist_ok=True)
    public = df.drop(columns=["excel_row"])
    public.to_csv(OUT / "order_lines.csv", index=False, encoding="utf-8-sig", date_format="%Y-%m-%d")
    pd.DataFrame(quality).to_csv(OUT / "data_quality_log.csv", index=False, encoding="utf-8-sig")
    with sqlite3.connect(OUT / "raiser.db") as con:
        public.assign(order_date=public.order_date.dt.strftime("%Y-%m-%d")).to_sql(
            "order_lines", con, index=False, if_exists="replace")
    print(f"{len(df)} dòng, {df.customer_id.nunique()} khách, {len(quality)} ghi chú chất lượng dữ liệu")


if __name__ == "__main__":
    main()
