
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from pathlib import Path
from io import BytesIO


def render_timeseries_chart():

    st.subheader("📈 BIỂU ĐỒ DIỄN BIẾN NDVI, LST VÀ TVDI")

    # ==========================================
    # 1. ĐƯỜNG DẪN FILE DỮ LIỆU
    # ==========================================

    BASE_DIR = Path(__file__).resolve().parent.parent

    CSV_FILE = BASE_DIR / "du_lieu_bieudo_2016_2026.csv"

    if not CSV_FILE.exists():
        st.error("Không tìm thấy file dữ liệu biểu đồ.")
        st.info("Hãy chạy tao_du_lieu_bieudo.py trước.")
        return

    try:

        # ==========================================
        # 2. ĐỌC DỮ LIỆU
        # ==========================================

        df = pd.read_csv(CSV_FILE)

        required_columns = ["year", "NDVI", "LST", "TVDI"]

        for column in required_columns:
            if column not in df.columns:
                st.error(f"File CSV thiếu cột: {column}")
                return

        # Chuyển dữ liệu sang dạng số
        for column in required_columns:
            df[column] = pd.to_numeric(
                df[column],
                errors="coerce"
            )

        df = df.dropna(
            subset=required_columns
        ).sort_values("year")

        if df.empty:
            st.warning("Chưa có dữ liệu hợp lệ.")
            return

        # Định dạng năm thành số nguyên
        df["year"] = df["year"].astype(int)

        # ==========================================
        # 3. CHỨC NĂNG XUẤT DỮ LIỆU
        # ==========================================

        st.markdown("### 📥 TẢI DỮ LIỆU THỐNG KÊ")

        col_excel, col_csv = st.columns(2)

        # Tạo file Excel trong bộ nhớ
        excel_buffer = BytesIO()

        with pd.ExcelWriter(
            excel_buffer,
            engine="openpyxl"
        ) as writer:

            df[required_columns].to_excel(
                writer,
                index=False,
                sheet_name="Du lieu thong ke"
            )

        excel_buffer.seek(0)

        # Tạo file CSV
        csv_data = df[required_columns].to_csv(
            index=False
        ).encode("utf-8-sig")

        with col_excel:
            st.download_button(
                label="📊 Tải dữ liệu Excel (.xlsx)",
                data=excel_buffer.getvalue(),
                file_name="Thong_ke_NDVI_LST_TVDI_2016_2026.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True
            )

        with col_csv:
            st.download_button(
                label="📄 Tải dữ liệu CSV (.csv)",
                data=csv_data,
                file_name="Thong_ke_NDVI_LST_TVDI_2016_2026.csv",
                mime="text/csv",
                use_container_width=True
            )

        st.caption(
            "Dữ liệu xuất bao gồm năm, NDVI, LST và TVDI "
            "giai đoạn 2016–2026."
        )

        st.divider()

        # ==========================================
        # 4. CHỌN CHỈ SỐ
        # ==========================================

        indicator = st.selectbox(
            "Chọn chỉ số cần xem",
            ["NDVI", "LST", "TVDI"],
            key="timeseries_indicator"
        )

        # Tên và đơn vị
        units = {
            "NDVI": "Giá trị chỉ số NDVI",
            "LST": "Nhiệt độ bề mặt (°C)",
            "TVDI": "Giá trị chỉ số TVDI"
        }

        # ==========================================
        # 5. SO SÁNH DỮ LIỆU THỰC TẾ VÀ DỰ BÁO AI
        # ==========================================

        forecast_file = BASE_DIR / "data" / "du_bao_ai_2027_2030.csv"

        fig = go.Figure()

        # Đường dữ liệu thực tế 2016–2026
        fig.add_trace(
            go.Scatter(
                x=df["year"],
                y=df[indicator],
                mode="lines+markers",
                name="Dữ liệu thực tế (2016–2026)",
                line=dict(width=3),
                marker=dict(size=8)
            )
        )

        if forecast_file.exists():

            forecast_df = pd.read_csv(forecast_file)

            forecast_df["year"] = pd.to_numeric(
                forecast_df["year"], errors="coerce"
            )

            forecast_df["predicted_value"] = pd.to_numeric(
                forecast_df["predicted_value"], errors="coerce"
            )

            forecast_selected = forecast_df[
                forecast_df["indicator"] == indicator
            ].dropna(subset=["year", "predicted_value"])

            # Tính trung bình dự báo của các phường có dữ liệu
            forecast_trend = (
                forecast_selected.groupby("year")["predicted_value"]
                .mean()
                .reset_index()
                .sort_values("year")
            )

            if not forecast_trend.empty:

                fig.add_trace(
                    go.Scatter(
                        x=forecast_trend["year"],
                        y=forecast_trend["predicted_value"],
                        mode="lines+markers",
                        name="Dự báo AI (2027–2030)",
                        line=dict(width=3, dash="dash"),
                        marker=dict(size=9)
                    )
                )

            else:
                st.warning(
                    f"Chưa có dữ liệu dự báo cho chỉ số {indicator}."
                )

        else:
            st.warning("Không tìm thấy file dữ liệu dự báo AI.")

        # Đánh dấu mốc chuyển tiếp giữa thực tế và dự báo
        fig.add_vline(
            x=2026,
            line_dash="dot",
            annotation_text="Bắt đầu dự báo AI",
            annotation_position="top"
        )

        fig.update_layout(
            title=f"So sánh diễn biến và dự báo {indicator} (2016–2030)",
            xaxis_title="Năm",
            yaxis_title=units[indicator],
            template="plotly_white",
            hovermode="x unified",
            height=500,
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="center",
                x=0.5
            )
        )

        fig.update_xaxes(
            tickmode="linear",
            dtick=1
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

        # ==========================================
        # 6. HIỂN THỊ BẢNG DỮ LIỆU
        # ==========================================

        with st.expander("📋 Xem bảng số liệu"):

            st.dataframe(
                df[required_columns],
                width="stretch",
                hide_index=True
            )

        # ==========================================
        # 7. THÔNG TIN NGUỒN DỮ LIỆU
        # ==========================================

        st.caption(
            "Nguồn: Dữ liệu thống kê ảnh raster "
            "giai đoạn 2016–2026."
        )

    except Exception as e:

        st.error(f"Lỗi khi hiển thị biểu đồ: {e}")

        st.info(
            "Hãy kiểm tra file CSV và các thư viện cần thiết."
        )
