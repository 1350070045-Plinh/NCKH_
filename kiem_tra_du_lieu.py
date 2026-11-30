
from pathlib import Path

import rasterio
import numpy as np
import pandas as pd


# ==========================================
# 1. XÁC ĐỊNH THƯ MỤC DỮ LIỆU
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

FOLDERS = [
    DATA_DIR / "NDVI_LST",
    DATA_DIR / "TVDI"
]

results = []


# ==========================================
# 2. KIỂM TRA CÁC THƯ MỤC
# ==========================================

print("=" * 60)
print("BẮT ĐẦU KIỂM TRA DỮ LIỆU VIỄN THÁM")
print("=" * 60)

for folder in FOLDERS:

    if not folder.exists():
        print(f"\nKHÔNG TÌM THẤY THƯ MỤC: {folder}")
        continue

    print(f"\nĐANG KIỂM TRA THƯ MỤC: {folder.name}")

    tif_files = sorted(folder.glob("*.tif"))

    if not tif_files:
        print("Không tìm thấy file TIFF.")
        continue


    # ==========================================
    # 3. ĐỌC TỪNG FILE TIFF
    # ==========================================

    for file_path in tif_files:

        print("\n" + "-" * 60)
        print(f"FILE: {file_path.name}")

        try:
            with rasterio.open(file_path) as src:

                print("Số band:", src.count)
                print("Tên band:", src.descriptions)
                print("Đơn vị band:", src.units)
                print("Hệ tọa độ:", src.crs)
                print("Kích thước ảnh:", src.width, "x", src.height)
                print("NoData:", src.nodata)
                print("Thông tin bổ sung:", src.tags())


                # ==========================================
                # 4. KIỂM TRA TỪNG BAND
                # ==========================================

                for band_index in range(1, src.count + 1):

                    data = src.read(
                        band_index,
                        masked=True
                    )

                    valid = data.compressed()
                    valid = valid[np.isfinite(valid)]

                    if valid.size == 0:

                        print(
                            f"Band {band_index}: "
                            "Không có dữ liệu hợp lệ."
                        )
                        continue

                    min_value = float(np.min(valid))
                    max_value = float(np.max(valid))
                    mean_value = float(np.mean(valid))
                    std_value = float(np.std(valid))

                    band_name = src.descriptions[band_index - 1]
                    band_unit = src.units[band_index - 1]

                    print(f"\nBand {band_index}")
                    print("Tên:", band_name)
                    print("Đơn vị:", band_unit)
                    print("Số pixel hợp lệ:", valid.size)
                    print(f"Giá trị nhỏ nhất: {min_value:.6f}")
                    print(f"Giá trị lớn nhất: {max_value:.6f}")
                    print(f"Giá trị trung bình: {mean_value:.6f}")
                    print(f"Độ lệch chuẩn: {std_value:.6f}")


                    # ==========================================
                    # 5. LƯU KẾT QUẢ THỐNG KÊ
                    # ==========================================

                    results.append({
                        "file": file_path.name,
                        "folder": folder.name,
                        "band": band_index,
                        "band_name": band_name,
                        "band_unit": band_unit,
                        "pixels": valid.size,
                        "min": min_value,
                        "max": max_value,
                        "mean": mean_value,
                        "std": std_value,
                        "crs": str(src.crs),
                        "width": src.width,
                        "height": src.height,
                        "nodata": src.nodata
                    })

        except Exception as e:

            print(f"LỖI ĐỌC FILE {file_path.name}: {e}")


# ==========================================
# 6. XUẤT KẾT QUẢ RA CSV
# ==========================================

if results:

    df = pd.DataFrame(results)

    output_path = BASE_DIR / "ket_qua_kiem_tra_du_lieu.csv"

    df.to_csv(
        output_path,
        index=False,
        encoding="utf-8-sig"
    )

    print("\n" + "=" * 60)
    print("ĐÃ KIỂM TRA DỮ LIỆU THÀNH CÔNG!")
    print("=" * 60)

    print("Tổng số dòng thống kê:", len(df))
    print("Tổng số file TIFF:", df["file"].nunique())
    print("File kết quả:", output_path)

else:

    print("\nKHÔNG TÌM THẤY DỮ LIỆU TIFF HỢP LỆ.")

print("\nHOÀN TẤT CHƯƠNG TRÌNH.")
