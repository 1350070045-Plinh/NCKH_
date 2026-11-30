
import json
from pathlib import Path

import pandas as pd
import folium
import streamlit as st
import plotly.graph_objects as go
from streamlit_folium import st_folium
import branca.colormap as cm


def render_ai_forecast_map(indicator, year, selected_ward=None):

    # ==========================================
    # 1. ĐƯỜNG DẪN DỮ LIỆU
    # ==========================================

    base_dir = Path(__file__).resolve().parent.parent
    data_dir = base_dir / "data"

    csv_path = data_dir / "du_bao_ai_2027_2030.csv"
    geojson_path = data_dir / "phuong_167.geojson"

    if not csv_path.exists() or not geojson_path.exists():
        st.error("Không tìm thấy file dữ liệu dự báo hoặc GeoJSON.")
        return

    df = pd.read_csv(csv_path)

    with open(geojson_path, encoding="utf-8") as f:
        geojson = json.load(f)

    # ==========================================
    # 2. LỌC DỮ LIỆU THEO CHỈ SỐ VÀ NĂM
    # ==========================================

    forecast = df[
        (df["indicator"] == indicator) &
        (df["year"] == year)
    ].copy()

    if forecast.empty:
        st.warning("Không có dữ liệu dự báo cho lựa chọn này.")
        return

    forecast["ward_id"] = pd.to_numeric(
        forecast["ward_id"], errors="coerce"
    )

    forecast["predicted_value"] = pd.to_numeric(
        forecast["predicted_value"], errors="coerce"
    )

    forecast = forecast.dropna(
        subset=["ward_id", "predicted_value"]
    )

    value_dict = dict(zip(
        forecast["ward_id"].astype(int),
        forecast["predicted_value"]
    ))

    # ==========================================
    # 3. GẮN GIÁ TRỊ DỰ BÁO VÀO GEOJSON
    # ==========================================

    for feature in geojson["features"]:

        properties = feature["properties"]
        ward_id = int(properties["id"])

        properties["forecast_value"] = value_dict.get(ward_id)
        properties["forecast_indicator"] = indicator
        properties["forecast_year"] = year

    values = forecast["predicted_value"].dropna()

    if values.empty:
        st.warning("Không có giá trị dự báo hợp lệ.")
        return

    vmin = float(values.min())
    vmax = float(values.max())

    if vmin == vmax:
        vmax = vmin + 0.000001

    # ==========================================
    # 4. THANG MÀU BẢN ĐỒ
    # ==========================================

    color_map = cm.LinearColormap(
        colors=[
            "#006837",
            "#a6d96a",
            "#ffffbf",
            "#fdae61",
            "#a50026"
        ],
        vmin=vmin,
        vmax=vmax
    )

    color_map.caption = f"{indicator} dự báo năm {year}"

    def style_function(feature):

        value = feature["properties"].get("forecast_value")

        if value is None:
            return {
                "fillColor": "#bdbdbd",
                "color": "#555555",
                "weight": 0.7,
                "fillOpacity": 0.45
            }

        return {
            "fillColor": color_map(value),
            "color": "#333333",
            "weight": 0.8,
            "fillOpacity": 0.75
        }

    # ==========================================
    # 5. XÁC ĐỊNH TÂM BẢN ĐỒ
    # ==========================================

    bounds = []

    for feature in geojson["features"]:

        geometry = feature["geometry"]

        if geometry["type"] == "Polygon":
            coordinates = geometry["coordinates"][0]

        elif geometry["type"] == "MultiPolygon":
            coordinates = geometry["coordinates"][0][0]

        else:
            continue

        for point in coordinates:
            bounds.append([point[1], point[0]])

    if not bounds:
        st.error("Không xác định được tọa độ bản đồ.")
        return

    center_lat = sum(p[0] for p in bounds) / len(bounds)
    center_lon = sum(p[1] for p in bounds) / len(bounds)

    # ==========================================
    # 6. TẠO BẢN ĐỒ DỰ BÁO AI
    # ==========================================

    map_obj = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=9,
        tiles="OpenStreetMap"
    )

    folium.GeoJson(
        geojson,
        name="Dự báo AI theo phường",
        style_function=style_function,

        tooltip=folium.GeoJsonTooltip(
            fields=["ten_phuong", "forecast_value"],
            aliases=["Phường:", "Giá trị dự báo:"],
            localize=True
        ),

        popup=folium.GeoJsonPopup(
            fields=["id", "ten_phuong", "forecast_value"],
            aliases=[
                "Mã phường:",
                "Tên phường:",
                "Giá trị dự báo:"
            ],
            localize=True
        )

    ).add_to(map_obj)

    color_map.add_to(map_obj)
    folium.LayerControl().add_to(map_obj)

    st.subheader(
        f"Bản đồ dự báo {indicator} — năm {year}"
    )

    st_folium(
        map_obj,
        width=None,
        height=600,
        use_container_width=True
    )

    st.caption(
        f"Có dữ liệu dự báo cho "
        f"{forecast['ward_id'].nunique()} "
        f"phường trên tổng số 167 phường."
    )

    # ==========================================
    # 7. THỐNG KÊ GIÁ TRỊ DỰ BÁO
    # ==========================================

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Giá trị nhỏ nhất",
        f"{vmin:.4f}"
    )

    col2.metric(
        "Giá trị lớn nhất",
        f"{float(values.max()):.4f}"
    )

    col3.metric(
        "Giá trị trung bình",
        f"{values.mean():.4f}"
    )

    # ==========================================
    # 8. BIỂU ĐỒ XU HƯỚNG DỰ BÁO AI 2027-2030
    # ==========================================

    st.divider()

    st.subheader(
        f"📈 Xu hướng dự báo {indicator} giai đoạn 2027–2030"
    )

    trend_data = df[
        (df["indicator"] == indicator) &
        (df["year"].isin([2027, 2028, 2029, 2030]))
    ].copy()

    trend_data["predicted_value"] = pd.to_numeric(
        trend_data["predicted_value"],
        errors="coerce"
    )

    trend = (
        trend_data.groupby("year")["predicted_value"]
        .mean()
        .reset_index()
    )

    # Đảm bảo biểu đồ chỉ có 4 năm dự báo
    years = [2027, 2028, 2029, 2030]

    trend = (
        trend.set_index("year")
        .reindex(years)
        .reset_index()
    )

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=trend["year"],
            y=trend["predicted_value"],
            mode="lines+markers",
            name="Giá trị dự báo",
            line=dict(width=3),
            marker=dict(size=9),
            connectgaps=False
        )
    )

    fig.update_layout(
        title=f"Xu hướng dự báo {indicator} giai đoạn 2027–2030",

        xaxis=dict(
            title="Năm dự báo",
            tickmode="array",
            tickvals=years,
            ticktext=["2027", "2028", "2029", "2030"],
            range=[2026.7, 2030.3],
            showgrid=True
        ),

        yaxis=dict(
            title="Giá trị dự báo",
            showgrid=True,
            rangemode="tozero"
        ),

        template="plotly_white",
        height=450,
        hovermode="x unified",
        showlegend=True
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.caption(
        "Biểu đồ thể hiện giá trị dự báo trung bình "
        "của các phường có dữ liệu cho từng chỉ số."
    )

    # ==========================================
    # 9. BẢNG DỮ LIỆU DỰ BÁO THEO PHƯỜNG
    # ==========================================

    display_df = forecast[
        [
            "ward_id",
            "ward_name",
            "year",
            "indicator",
            "predicted_value"
        ]
    ].sort_values("ward_id").copy()

    display_df = display_df.rename(
        columns={
            "ward_id": "Mã phường",
            "ward_name": "Tên phường",
            "year": "Năm dự báo",
            "indicator": "Chỉ số",
            "predicted_value": "Giá trị dự báo"
        }
    )

    display_df["Chỉ số"] = display_df["Chỉ số"].replace({
        "NDVI": "NDVI - Chỉ số thực vật",
        "LST": "LST - Nhiệt độ bề mặt",
        "TVDI": "TVDI - Chỉ số khô hạn"
    })

    display_df["Giá trị dự báo"] = (
        display_df["Giá trị dự báo"].round(4)
    )

    st.subheader(
        "📋 BẢNG DỮ LIỆU DỰ BÁO THEO PHƯỜNG"
    )

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True
    )
