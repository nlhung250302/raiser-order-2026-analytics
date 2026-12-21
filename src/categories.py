"""Phân loại sản phẩm theo quy tắc do chủ shop quy định và xác nhận.

Nguyên tắc: chỉ gán loại khi tên khớp quy tắc đã xác nhận; còn lại là "Chờ phân loại".
Ngoại lệ cho từng món: data/category_overrides.csv (product_name,category)."""
import re
import unicodedata

MODEL, TOOL, BOOK, WEAR = "Model kit", "Dụng cụ lắp ráp (Tools)", "Sách", "Quần áo"
DECAL, PART, PLUSH = "Decal", "Phụ kiện nâng cấp 3rd party", "Plushie/thú bông"
FIG, TOKU, BOX, OTHER = "Figure ráp sẵn", "Đồ chơi Toku", "Blindbox", "Khác"
PENDING = "Chờ phân loại"
CATEGORIES = [MODEL, FIG, TOKU, TOOL, DECAL, PART, BOOK, WEAR, PLUSH, BOX, OTHER]

# Món cần hỏi lại, xét trước mọi quy tắc: (mã, câu hỏi, mẫu)
QUESTIONS = []

# Quy tắc đã xác nhận, xét theo thứ tự (quy tắc cụ thể đứng trước)
RULES = [
    (DECAL, r"decal|metal (sticker|symbol)"),
    (TOKU, r"^dx "),
    (BOX, r"blind ?box|skull ?panda"),
    (PLUSH, r"plushie"),
    (BOOK, r"manga|novel|^manual |moon gundam vol"),
    (WEAR, r"outfit|cosplay|quần áo|\bwig\b|jersey"),
    (OTHER, r"^card |móc khóa|tarmac|ichiban"),
    # Option set của figure ráp sẵn đi cùng dòng figure đó (xét trước quy tắc "option" của kit)
    (FIG, r"(metal build|robot damashii).*option|option.*(metal build|robot damashii)"),
    (MODEL, r"long rifle|bonus.*parts"),
    # Kit và bộ mở rộng chính hãng (Bandai, Kotobukiya), tàu 1/700
    (MODEL, r"1/700|effect set|expansion|\boption\b|connecting parts|robo trái cây|knight of dark sky|chitorium|figure[- ]rise"),
    (PART, r"khớp mô hình|part dư|etching|upgrade parts|bộ nâng cấp|\bled\b|frame kim loại|\bresin\b|^base "),
    (TOOL, r"godhand|gunprimer|airbrush|rút súng nhanh|\bsơn\b|chisel|\btools?\b|^dao |khoan|vert file|scraper|nhám|drain filter|^đèn |topcoat|quạt thổi"),
    (FIG, r"metal build|s\.?h\.? ?figuarts|\bshf\b|\bfigure\b|nendoroid|robot (damashii|spirits)|metal composite|joytoy|1/7 |pajama|converge|artifact|samg|miniforce|action toys"),
    (MODEL, r"^(combo (\d )?)?(pg|mg|mgex|mgsd|rg|hg|hgbc|hgbd|sd)\b|^re/100|^megasize|^lmhg|^legend bb|^1/144|"
            r"moderoid|kotobukiya|megami device|plamatea|frame arms|mechanical bust|\blbx\b"),
]


def classify(sheet, name, overrides=None):
    """Trả về (loại, mã câu hỏi hoặc '')."""
    n = unicodedata.normalize("NFC", name).strip().lower()
    if overrides and n in overrides:
        return overrides[n], ""
    if sheet == "GunPrimer":
        return TOOL, ""
    if sheet in ("Delpi", "G-Rework"):
        return DECAL, ""
    for code, _, pattern in QUESTIONS:
        if re.search(pattern, n):
            return PENDING, code
    for category, pattern in RULES:
        if re.search(pattern, n):
            return category, ""
    return PENDING, "khac"
