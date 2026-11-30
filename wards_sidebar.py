
import streamlit as st
import json
from pathlib import Path

# Đường dẫn GeoJSON
BASE_DIR = Path(__file__).resolve().parent.parent
GEOJSON_PATH = BASE_DIR / "data" / "phuong_167.geojson"


def load_wards():
    """Đọc dữ liệu 167 phường từ GeoJSON."""
    try:
        with open(GEOJSON_PATH, "r", encoding="utf-8") as file:
            geojson = json.load(file)

        return geojson["features"]

    except Exception as e:
        st.sidebar.error(f"Lỗi đọc dữ liệu phường: {e}")
        return []


def get_center(geometry):
    """Tính tâm gần đúng của phường."""

    coords = []

    def collect(obj):
        if isinstance(obj, list):
            if (
                len(obj) >= 2
                and isinstance(obj[0], (int, float))
                and isinstance(obj[1], (int, float))
            ):
                coords.append(obj)
            else:
                for item in obj:
                    collect(item)

    collect(geometry["coordinates"])

    if not coords:
        return None

    min_lon = min(p[0] for p in coords)
    max_lon = max(p[0] for p in coords)
    min_lat = min(p[1] for p in coords)
    max_lat = max(p[1] for p in coords)

    return [
        (min_lat + max_lat) / 2,
        (min_lon + max_lon) / 2
    ]


def render_wards_sidebar():

    st.sidebar.header("🏙️ DANH SÁCH 167 PHƯỜNG")

    features = load_wards()

    if not features:
        st.sidebar.warning("Chưa có dữ liệu phường.")
        return None

    st.sidebar.success(f"Đã tải {len(features)} phường")

    # Chọn chỉ số xếp hạng
    indicator = st.sidebar.selectbox(
        "Xếp hạng theo chỉ số",
        ["NDVI", "LST", "TVDI"]
    )

    field_map = {
        "NDVI": "ndvi_mean",
        "LST": "lst_mean",
        "TVDI": "tvdi_mean"
    }

    field = field_map[indicator]

    # Xếp hạng từ cao xuống thấp
    ranked = sorted(
        features,
        key=lambda f: (
            f["properties"].get(field) is not None,
            f["properties"].get(field) or 0
        ),
        reverse=True
    )

    st.sidebar.caption(f"TOP 10 phường theo {indicator}")

    for i, feature in enumerate(ranked[:10], start=1):

        props = feature["properties"]

        ward_label = (
            f"{props['ten_phuong']} (ID: {props['id']})"
        )

        if st.sidebar.button(
            f"{i}. {props['ten_phuong']}",
            key=f"ward_top_{props['id']}",
            use_container_width=True
        ):
            st.session_state["selected_ward_name"] = ward_label
            st.session_state["ward_search"] = ""
            st.rerun()

        value = props.get(field)

        if value is not None:
            st.sidebar.caption(f"Giá trị: {value:.4f}")
        else:
            st.sidebar.caption("Chưa có dữ liệu")

    st.sidebar.divider()

    # Tìm kiếm phường
    keyword = st.sidebar.text_input(
        "🔎 Tìm tên phường",
        key="ward_search"
    ).strip().lower()

    filtered = [
        f for f in features
        if keyword in f["properties"]["ten_phuong"].lower()
    ]

    if not filtered:
        st.sidebar.warning("Không tìm thấy phường.")
        return None

    # Chọn phường
    options = {
        f"{f['properties']['ten_phuong']} (ID: {f['properties']['id']})": f
        for f in filtered
    }

    option_names = list(options.keys())

    current_selection = st.session_state.get("selected_ward_name")

    if current_selection not in option_names:
        current_selection = option_names[0]

    selected_name = st.sidebar.selectbox(
        "Chọn phường để xem thông tin",
        option_names,
        index=option_names.index(current_selection),
        key="selected_ward_name"
    )

    selected = options[selected_name]

    # Lưu phường đã chọn
    st.session_state["selected_ward"] = selected

    props = selected["properties"]

    # =====================================
    # THÔNG TIN CHI TIẾT PHƯỜNG
    # =====================================

    st.sidebar.divider()
    st.sidebar.subheader("📊 THÔNG TIN CHI TIẾT")

    st.sidebar.info(
        f"**Tên phường:** {props['ten_phuong']}\n\n"
        f"**Mã phường:** {props['id']}"
    )

    def show_value(label, value):
        if value is not None:
            st.sidebar.metric(label, f"{float(value):.4f}")
        else:
            st.sidebar.metric(label, "Chưa có dữ liệu")

    show_value("🌿 NDVI - Chỉ số thực vật", props.get("ndvi_mean"))
    show_value("🌡️ LST - Nhiệt độ bề mặt", props.get("lst_mean"))
    show_value("💧 TVDI - Chỉ số khô hạn", props.get("tvdi_mean"))

    # Tính tâm phường
    center = get_center(selected["geometry"])

    return {
        "feature": selected,
        "center": center,
        "name": props["ten_phuong"],
        "id": props["id"]
    }
