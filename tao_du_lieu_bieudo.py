
import pandas as pd
from pathlib import Path

# ==========================================
# 1. ĐƯỜNG DẪN DỮ LIỆU
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

INPUT_FILE = BASE_DIR / "ket_qua_kiem_tra_du_lieu.csv"
OUTPUT_FILE = BASE_DIR / "du_lieu_bieudo_2016_2026.csv"

# ==========================================
# 2. ĐỌC DỮ LIỆU CSV
# ==========================================

if not INPUT_FILE.exists():
    raise FileNotFoundError(
        f"Không tìm thấy file: {INPUT_FILE}"
    )

df = pd.read_csv(INPUT_FILE, encoding="utf-8-sig")

# Kiểm tra các cột cần thiết
required_columns = ["file", "band_name", "mean"]

for column in required_columns:
    if column not in df.columns:
        raise ValueError(
            f"CSV thiếu cột: {column}"
        )

# ==========================================
# 3. TÁCH NĂM TỪ TÊN FILE
# ==========================================

df["year"] = df["file"].astype(str).str.extract(
    r"(20\d{2})"
)

df["year"] = pd.to_numeric(
    df["year"],
    errors="coerce"
)

df["mean"] = pd.to_numeric(
    df["mean"],
    errors="coerce"
)

# ==========================================
# 4. PHÂN LOẠI 3 CHỈ SỐ
# ==========================================

def identify_indicator(value):
    name = str(value).strip().upper()

    if "NDVI" in name:
        return "NDVI"

    if "LST" in name:
        return "LST"

    if "TVDI" in name:
        return "TVDI"

    return None


df["indicator"] = df["band_name"].apply(
    identify_indicator
)

# Loại bỏ dòng không hợp lệ
df = df.dropna(
    subset=["year", "mean", "indicator"]
)

df = df[
    df["year"].between(2016, 2026)
]

# ==========================================
# 5. TỔNG HỢP GIÁ TRỊ TRUNG BÌNH THEO NĂM
# ==========================================

summary = (
    df.groupby(["year", "indicator"])["mean"]
    .mean()
    .unstack()
)

# Đảm bảo đủ 3 cột chỉ số
for indicator in ["NDVI", "LST", "TVDI"]:
    if indicator not in summary.columns:
        summary[indicator] = float("nan")

summary = summary[
    ["NDVI", "LST", "TVDI"]
]

summary = summary.sort_index()

summary.index.name = "year"

# ==========================================
# 6. XUẤT FILE DỮ LIỆU BIỂU ĐỒ
# ==========================================

summary.to_csv(
    OUTPUT_FILE,
    encoding="utf-8-sig",
    float_format="%.6f"
)

# ==========================================
# 7. HIỂN THỊ KẾT QUẢ
# ==========================================

print("\n===================================")
print("TỔNG HỢP DỮ LIỆU BIỂU ĐỒ THÀNH CÔNG")
print("===================================")

print(summary)

print("\nSố năm có dữ liệu:", len(summary))
print("Các chỉ số:", list(summary.columns))
print("File kết quả:", OUTPUT_FILE)

print("\nHOÀN TẤT!")
