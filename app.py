import os
import sys

# Tự động cấu hình PROJ của Python trước khi import rasterio (tránh xung đột PostGIS)
try:
    import pyproj
    _proj_dir = pyproj.datadir.get_data_dir()
    os.environ["PROJ_LIB"] = _proj_dir
    os.environ["PROJ_DATA"] = _proj_dir
except Exception:
    pass

import streamlit as st
import rasterio
import numpy as np
import matplotlib.pyplot as plt
from rasterio.warp import transform_bounds
from rasterio.enums import Resampling
from streamlit_folium import st_folium
import folium
from folium.raster_layers import ImageOverlay
from matplotlib.colors import Normalize, LinearSegmentedColormap
import base64
from io import BytesIO
from pathlib import Path

from components.wards_sidebar import render_wards_sidebar
from components.timeseries_chart import render_timeseries_chart
from components.ai_forecast_map import render_ai_forecast_map
from components.auth import (
    render_login,
    is_admin,
    get_accounts,
    add_account,
    delete_account
)


# ==========================================
# 1. CẤU HÌNH WEBGIS & GIAO DIỆN TỔNG THỂ
# ==========================================

st.set_page_config(
    page_title="WebGIS Giám sát Viễn thám TP.HCM",
    page_icon="🌍",
    layout="wide"
)

st.markdown("""
    <style>
    /* Ẩn thanh Deploy và menu thừa của Streamlit cho giao diện gọn đẹp */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header[data-testid="stHeader"] {background: transparent;}
    .block-container {
        padding-top: 1.2rem;
        padding-bottom: 1.5rem;
        max-width: 96%;
    }
    div[data-testid="stMetric"] {
        background-color: #f8fafc;
        border: 1px solid #e2e8f0;
        padding: 10px 14px;
        border-radius: 8px;
        box-shadow: 0 1px 2px rgba(0,0,0,0.04);
    }
    </style>
""", unsafe_allow_html=True)

user_role = render_login()

if user_role == "Admin":
    with st.sidebar.expander("⚙️ QUẢN TRỊ HỆ THỐNG", expanded=False):
        st.success("Đang đăng nhập quyền Admin")
        if st.button("Mở trang quản lý tài khoản", use_container_width=True):
            st.session_state["show_admin"] = True
else:
    st.session_state["show_admin"] = False


# ==========================================
# 2. TRANG QUẢN TRỊ ADMIN
# ==========================================

if st.session_state.get("show_admin", False) and user_role == "Admin":

    st.title("⚙️ QUẢN TRỊ HỆ THỐNG")
    st.caption("Quản lý tài khoản và phân quyền người dùng WebGIS.")

    st.divider()

    accounts = get_accounts()
    accounts_df = __import__("pandas").DataFrame(accounts)

    total_accounts = len(accounts)
    total_admin = sum(1 for account in accounts if account["Vai trò"] == "Admin")
    total_user = sum(1 for account in accounts if account["Vai trò"] == "User")

    st.subheader("📊 Tổng quan hệ thống")
    col1, col2, col3 = st.columns(3)
    col1.metric("Tổng tài khoản", total_accounts)
    col2.metric("Tài khoản Admin", total_admin)
    col3.metric("Tài khoản User", total_user)

    st.divider()

    st.subheader("👥 DANH SÁCH TÀI KHOẢN")
    st.dataframe(accounts_df, use_container_width=True, hide_index=True)

    st.divider()

    st.subheader("➕ THÊM TÀI KHOẢN MỚI")
    with st.form("add_account_form"):
        new_username = st.text_input("Tên đăng nhập mới")
        new_password = st.text_input("Mật khẩu", type="password")
        confirm_password = st.text_input("Nhập lại mật khẩu", type="password")
        new_role = st.selectbox("Phân quyền", ["User", "Admin"])

        submitted = st.form_submit_button("Thêm tài khoản", use_container_width=True)

        if submitted:
            if new_password != confirm_password:
                st.error("Mật khẩu nhập lại không khớp.")
            elif len(new_password) < 6:
                st.error("Mật khẩu phải có ít nhất 6 ký tự.")
            else:
                success, message = add_account(new_username, new_password, new_role)
                if success:
                    st.success(message)
                    st.rerun()
                else:
                    st.error(message)

    st.divider()

    st.subheader("🗑️ XÓA TÀI KHOẢN USER")
    user_accounts = [
        account["Tên đăng nhập"]
        for account in accounts
        if account["Vai trò"] == "User"
    ]

    if user_accounts:
        account_to_delete = st.selectbox(
            "Chọn tài khoản cần xóa",
            user_accounts,
            key="delete_user_select"
        )
        if st.button("Xóa tài khoản đã chọn", type="secondary"):
            success, message = delete_account(account_to_delete)
            if success:
                st.success(message)
                st.rerun()
            else:
                st.error(message)
    else:
        st.info("Hiện chưa có tài khoản User để xóa.")

    st.divider()

    if st.button("⬅️ Quay lại bản đồ"):
        st.session_state["show_admin"] = False
        st.rerun()


# ==========================================
# 3. GIAO DIỆN BẢN ĐỒ WEBGIS
# ==========================================

if not st.session_state.get("show_admin", False):

    if user_role is None:
        st.title("🌍 HỆ THỐNG WEBGIS VIỄN THÁM")
        st.warning("Bạn cần đăng nhập để sử dụng hệ thống WebGIS.")
        st.info("Vui lòng đăng nhập bằng tài khoản Admin hoặc User tại thanh bên trái.")
        st.stop()

    selected_ward = render_wards_sidebar()

    header_col1, header_col2 = st.columns([3.5, 1])
    with header_col1:
        st.markdown("## 🌍 HỆ THỐNG WEBGIS GIÁM SÁT VIỄN THÁM TP.HCM")
        st.caption("Theo dõi & dự báo diễn biến các chỉ số TVDI, NDVI và LST giai đoạn 2016–2030")
    with header_col2:
        st.info(f"👤 **{st.session_state.get('username')}** ({user_role})")

    BASE_DIR = Path(__file__).resolve().parent
    DATA_DIR = BASE_DIR / "data"

    # ==========================================
    # 4. THANH ĐIỀU KHIỂN DỮ LIỆU & BỘ LỌC
    # ==========================================

    data_mode = st.radio(
        "Chế độ hiển thị dữ liệu",
        ["Dữ liệu thực tế (2016–2026)", "Dự báo AI (2027–2030)"],
        horizontal=True
    )

    col1, col2, col3 = st.columns([1.4, 1.0, 1.6])

    with col1:
        indicator = st.selectbox(
            "Chọn chỉ số viễn thám",
            ["TVDI", "NDVI", "LST"],
            format_func=lambda x: {
                "TVDI": "TVDI (Chỉ số khô hạn nhiệt độ - thực vật)",
                "NDVI": "NDVI (Chỉ số thực vật chuẩn hóa)",
                "LST": "LST (Nhiệt độ bề mặt đất °C)"
            }[x]
        )

    with col2:
        if data_mode == "Dự báo AI (2027–2030)":
            year = st.selectbox("Chọn năm dự báo", [2027, 2028, 2029, 2030])
        else:
            years_list = list(range(2016, 2027))
            # Tự động ưu tiên năm mới nhất có sẵn file trong thư mục data
            available_years = [
                y for y in years_list
                if (DATA_DIR / "TVDI" / f"HCMC_TVDI_{y}.tif").exists()
                or (DATA_DIR / "NDVI_LST" / f"HCMC_NDVI_LST_{y}.tif").exists()
            ]
            default_idx = years_list.index(available_years[-1]) if available_years else 0
            year = st.selectbox("Chọn năm quan trắc", years_list, index=default_idx)

    with col3:
        layer_opacity = st.slider(
            "Độ rõ lớp phủ bản đồ (Opacity)",
            min_value=0.2,
            max_value=1.0,
            value=0.80,
            step=0.05
        )

    # ==========================================
    # 4.1 HIỂN THỊ BẢN ĐỒ DỰ BÁO AI
    # ==========================================

    if data_mode == "Dự báo AI (2027–2030)":
        render_ai_forecast_map(indicator, year, selected_ward)
        st.stop()

    # ==========================================
    # 5. XÁC ĐỊNH TỆP DỮ LIỆU
    # ==========================================

    if indicator == "TVDI":
        raster_path = DATA_DIR / "TVDI" / f"HCMC_TVDI_{year}.tif"
    else:
        raster_path = DATA_DIR / "NDVI_LST" / f"HCMC_NDVI_LST_{year}.tif"

    if not raster_path.exists():
        st.error(f"Không tìm thấy tệp dữ liệu: {raster_path}")
        st.info("Hãy kiểm tra tên tệp và thư mục data.")
        st.stop()

    try:
        with rasterio.open(raster_path) as src:
            if src.crs is None:
                st.error("Ảnh TIFF chưa có hệ tọa độ (CRS).")
                st.stop()

            band_index = 2 if indicator == "LST" else 1

            if src.count < band_index:
                st.error(f"Ảnh TIFF không có band số {band_index}.")
                st.stop()

            band = src.read(
                band_index,
                out_shape=(
                    max(1, min(src.height, 1200)),
                    max(1, min(src.width, 1200))
                ),
                resampling=Resampling.average
            ).astype("float32")

            nodata = src.nodata
            if nodata is not None:
                band[band == nodata] = np.nan

            # Lọc nhiễu ngoại lai vật lý
            if indicator == "LST":
                band[(band < 10) | (band > 60)] = np.nan
            elif indicator in ["TVDI", "NDVI"]:
                band[(band < -1.0) | (band > 1.0)] = np.nan

            west, south, east, north = transform_bounds(
                src.crs,
                "EPSG:4326",
                *src.bounds
            )

            raster_crs = str(src.crs)
            raster_count = src.count
            raster_w = src.width
            raster_h = src.height

        # ==========================================
        # 6. THANG MÀU CHUẨN GEE CỦA NHÓM & LỌC NGƯỠNG
        # ==========================================

        valid = band[np.isfinite(band)]

        if valid.size == 0:
            st.error("Ảnh không có giá trị hợp lệ để hiển thị.")
            st.stop()

        gee_viz_config = {
            "LST": {
                "range": (20.0, 45.0),
                "palette": ["#0000FF", "#0066FF", "#00FFFF", "#00FF00", "#FFFF00", "#FFCC00", "#FF6600", "#FF0000"],
                "title": "CHÚ GIẢI LST (°C)",
                "low_label": "20°C (Mát)",
                "mid_label": "32.5°C",
                "high_label": "45°C (Rất nóng)"
            },
            "NDVI": {
                "range": (-0.2, 1.0),
                "palette": ["#FF0000", "#FF7F00", "#FFFF00", "#ADFF2F", "#00FF00", "#00FFFF", "#007FFF", "#0000FF"],
                "title": "CHÚ GIẢI NDVI (THỰC VẬT)",
                "low_label": "-0.2 (Đô thị/Nước)",
                "mid_label": "0.4",
                "high_label": "1.0 (Rừng/Cây dày)"
            },
            "TVDI": {
                "range": (0.0, 1.0),
                "palette": ["#066b00", "#0bc400", "#0ce100", "#00ff00", "#ffff00", "#ffcc00", "#ff6600", "#ff0000"],
                "title": "CHÚ GIẢI TVDI (KHÔ HẠN)",
                "low_label": "0.0 (Ẩm ướt)",
                "mid_label": "0.5",
                "high_label": "1.0 (Khô hạn nặng)"
            }
        }

        cfg = gee_viz_config[indicator]
        vmin, vmax = cfg["range"]
        palette = cfg["palette"]
        legend_gradient = ", ".join(palette)

        filter_col1, filter_col2 = st.columns([1.3, 2.7])
        with filter_col1:
            enable_threshold = st.checkbox("🔍 Bật lọc vùng vượt ngưỡng cảnh báo", value=False)
        with filter_col2:
            if enable_threshold:
                default_thresh = {"TVDI": 0.65, "NDVI": 0.25, "LST": 38.0}[indicator]
                step_val = 0.5 if indicator == "LST" else 0.05
                threshold_val = st.slider(
                    f"Chỉ hiển thị vùng có {indicator} {'≤' if indicator == 'NDVI' else '≥'} ngưỡng:",
                    min_value=float(vmin),
                    max_value=float(vmax),
                    value=float(default_thresh),
                    step=step_val
                )
                if indicator == "NDVI":
                    display_band = np.where(band <= threshold_val, band, np.nan)
                else:
                    display_band = np.where(band >= threshold_val, band, np.nan)
            else:
                display_band = band

        normalized = Normalize(vmin=vmin, vmax=vmax, clip=True)(display_band)
        color_map = LinearSegmentedColormap.from_list(f"gee_{indicator}", palette, N=256)

        rgba = color_map(normalized)
        rgba[~np.isfinite(display_band), 3] = 0

        fig = plt.figure(figsize=(8, 8), dpi=120)
        ax = fig.add_axes([0, 0, 1, 1])
        ax.imshow(rgba, interpolation="nearest")
        ax.axis("off")

        buffer = BytesIO()
        fig.savefig(buffer, format="png", transparent=True, pad_inches=0)
        plt.close(fig)
        buffer.seek(0)

        image_base64 = base64.b64encode(buffer.read()).decode("utf-8")
        image_url = f"data:image/png;base64,{image_base64}"

        # ==========================================
        # 7. TẠO BẢN ĐỒ TƯƠNG TÁC & CHÚ GIẢI CHUẨN GEE
        # ==========================================

        if selected_ward and selected_ward["center"]:
            center_lat, center_lon = selected_ward["center"]
            zoom_level = 13
        else:
            center_lat = (south + north) / 2
            center_lon = (west + east) / 2
            zoom_level = 9

        map_obj = folium.Map(
            location=[center_lat, center_lon],
            zoom_start=zoom_level,
            tiles="CartoDB positron"
        )

        folium.TileLayer("OpenStreetMap", name="Bản đồ đường phố (OSM)").add_to(map_obj)
        folium.TileLayer(
            tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
            attr="Esri",
            name="Ảnh vệ tinh (Esri Satellite)"
        ).add_to(map_obj)

        ImageOverlay(
            image=image_url,
            bounds=[[south, west], [north, east]],
            opacity=layer_opacity,
            name=f"{indicator} - {year}"
        ).add_to(map_obj)

        if selected_ward and selected_ward["center"]:
            folium.CircleMarker(
                location=selected_ward["center"],
                radius=8,
                color="#1d4ed8",
                fill=True,
                fill_color="#3b82f6",
                fill_opacity=0.8,
                popup=f"Khu vực đang xem: {selected_ward.get('name', 'Phường đã chọn')}"
            ).add_to(map_obj)

        legend_html = f"""
        <div style="
            position: fixed;
            bottom: 25px;
            left: 25px;
            width: 260px;
            z-index: 9999;
            background-color: rgba(255, 255, 255, 0.96);
            border: 1px solid #cbd5e1;
            border-radius: 8px;
            padding: 12px;
            font-family: Arial, sans-serif;
            font-size: 13px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.18);
        ">
            <b style="color: #1e293b;">{cfg['title']}</b>
            <div style="
                height: 15px;
                margin-top: 10px;
                margin-bottom: 6px;
                border-radius: 4px;
                border: 1px solid #94a3b8;
                background: linear-gradient(to right, {legend_gradient});
            "></div>
            <div style="
                display: flex;
                justify-content: space-between;
                font-size: 11px;
                font-weight: bold;
                color: #334155;
            ">
                <span>{cfg['low_label']}</span>
                <span>{cfg['mid_label']}</span>
                <span>{cfg['high_label']}</span>
            </div>
            <div style="
                margin-top: 6px;
                color: #64748b;
                font-size: 11px;
            ">
                Thang chuẩn GEE cố định (2016–2030)
            </div>
        </div>
        """

        map_obj.get_root().html.add_child(folium.Element(legend_html))
        folium.LayerControl().add_to(map_obj)

        # ==========================================
        # 8. HIỂN THỊ BẢN ĐỒ & THỐNG KÊ MÔ TẢ ĐẦY ĐỦ
        # ==========================================

        st.subheader(f"🗺️ Bản đồ phân bố không gian {indicator} — Năm {year}")

        st_folium(
            map_obj,
            width=None,
            height=580,
            use_container_width=True
        )

        st.subheader("📊 Thống kê mô tả chỉ số toàn vùng")
        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("Tối thiểu (Min)", f"{np.nanmin(valid):.3f}")
        m2.metric("Trung bình (Mean)", f"{np.nanmean(valid):.3f}")
        m3.metric("Trung vị (Median)", f"{np.nanmedian(valid):.3f}")
        m4.metric("Tối đa (Max)", f"{np.nanmax(valid):.3f}")
        m5.metric("Độ lệch chuẩn (SD)", f"{np.nanstd(valid):.3f}")

        with st.expander("ℹ️ Thông số kỹ thuật ảnh Raster & Ngưỡng phân lớp tham chiếu"):
            info1, info2, info3, info4 = st.columns(4)
            info1.metric("Hệ tọa độ (CRS)", raster_crs)
            info2.metric("Số pixel hợp lệ", f"{valid.size:,}")
            info3.metric("Chiều rộng (px)", raster_w)
            info4.metric("Chiều cao (px)", raster_h)
            st.markdown("""
            **Ngưỡng phân lớp nhiệt độ bề mặt (LST) tham chiếu theo lớp phủ đô thị:**
            - **Mặt nước:** 26–28°C | **Rừng, cây xanh:** 27–30°C | **Khu dân cư:** 33–36°C | **KCN, trung tâm đô thị (Đảo nhiệt):** 38–41°C
            """)

        st.divider()

        render_timeseries_chart()

    except Exception as e:
        st.error(f"Không thể đọc hoặc hiển thị ảnh raster: {e}")
        st.info("Hãy kiểm tra hệ tọa độ, giá trị NoData, đường dẫn và cấu trúc của tệp TIFF.")