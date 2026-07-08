from __future__ import annotations

import datetime
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import pydeck as pdk
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import load_config, resolve_path
from src.data.fetch import fetch_recent_weather, fetch_current_aqi
from src.inference.predict import run_forecast
from src.utils.metrics import heat_index_celsius


st.set_page_config(
    page_title="HCM Weather Forecast",
    layout="wide",
)

# ── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("Cài đặt")

    st.divider()

    # Demo mode toggle
    st.subheader("Chế độ Demo")
    demo_mode = st.toggle("Bật Demo Mode", value=False, help="Dùng giá trị giả lập để demo hệ thống cảnh báo")

    if demo_mode:
        st.info("Demo Mode đang bật — dữ liệu bên dưới là giả lập")

        demo_scenario = st.radio(
            "Kịch bản cảnh báo:",
            options=[
                "Bình thường (không cảnh báo)",
                "Nắng nóng cực đoan",
                "Mưa lớn — nguy cơ ngập úng",
                "Cả hai cảnh báo cùng lúc",
            ],
            index=0,
        )

        st.divider()
        st.caption("Chỉnh tay nếu muốn:")
        demo_temp     = st.slider("Nhiệt độ (°C)",      min_value=20.0, max_value=45.0, value=33.0, step=0.5)
        demo_humidity = st.slider("Độ ẩm (%)",          min_value=30,   max_value=100,  value=75,   step=1)
        demo_rain     = st.slider("Mưa max 24h (mm)",   min_value=0.0,  max_value=80.0, value=5.0,  step=0.5)

        # Override bằng kịch bản
        if demo_scenario == "Nắng nóng cực đoan":
            demo_temp, demo_humidity, demo_rain = 39.5, 65, 2.0
        elif demo_scenario == "Mưa lớn — nguy cơ ngập úng":
            demo_temp, demo_humidity, demo_rain = 30.0, 92, 45.0
        elif demo_scenario == "Cả hai cảnh báo cùng lúc":
            demo_temp, demo_humidity, demo_rain = 40.0, 88, 35.0

    st.divider()
    st.subheader("Ngưỡng cảnh báo")
    heat_threshold = st.number_input(
        "Ngưỡng nắng nóng — Heat Index (°C)",
        min_value=30.0, max_value=50.0, value=38.0, step=0.5,
        help="Mặc định: 38°C theo tiêu chuẩn NOAA"
    )
    rain_threshold = st.number_input(
        "Ngưỡng ngập úng — Mưa tích lũy (mm/24h)",
        min_value=5.0, max_value=100.0, value=20.0, step=1.0,
        help="Mặc định: 20mm theo tiêu chuẩn Đài KTTV Nam Bộ"
    )

# ── Header ────────────────────────────────────────────────────────────────────
st.title("Dự báo thời tiết TP. Hồ Chí Minh")
st.caption("CNN-BiLSTM-Attention | Open-Meteo API | Dự báo 1–24 giờ tới")

if demo_mode:
    st.warning("DEMO MODE — Đang dùng dữ liệu giả lập để minh hoạ hệ thống cảnh báo")

# ── Load data ─────────────────────────────────────────────────────────────────
config = load_config()
model_path = resolve_path(config["model"]["model_path"])


@st.cache_data(ttl=300)
def load_recent_data(hours: int) -> tuple[pd.DataFrame, float, str]:
    df = fetch_recent_weather(hours=hours)
    aqi = fetch_current_aqi()
    fetch_time = datetime.datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    return df, aqi, fetch_time


if not model_path.exists():
    st.warning(
        "Chưa có mô hình huấn luyện. Chạy lần lượt: "
        "`python scripts/fetch_data.py`, `python scripts/preprocess_data.py`, "
        "`python scripts/train_model.py`."
    )
    st.stop()

try:
    recent, aqi, fetch_time = load_recent_data(config["model"]["lookback_hours"] + 6)
    forecast = run_forecast(recent)
except Exception as error:
    st.error(f"Không thể tạo dự báo: {error}")
    st.stop()

# ── Tính giá trị hiển thị ─────────────────────────────────────────────────────
latest = recent.iloc[-1]

if demo_mode:
    current_temp     = demo_temp
    current_humidity = float(demo_humidity)
    max_rain         = demo_rain
    current_uv       = 8.5
    current_aqi      = 75.0
else:
    current_temp     = float(latest["temperature_2m"])
    current_humidity = float(latest["relative_humidity_2m"])
    max_rain         = float(forecast["precipitation"].max())
    current_uv       = float(latest["uv_index"]) if "uv_index" in latest else 0.0
    current_aqi      = float(aqi)

heat_index = heat_index_celsius(current_temp, current_humidity)

max_temp_24h = forecast["temperature_2m"].max()
min_temp_24h = forecast["temperature_2m"].min()

# ── 6 Metric cards ────────────────────────────────────────────────────────────
col1, col2, col3 = st.columns(3)
col1.metric("Nhiệt độ hiện tại", f"{current_temp:.1f} °C")
col2.metric("Độ ẩm", f"{current_humidity:.0f} %")
col3.metric(
    "Chỉ số nóng bức (Heat Index)",
    f"{heat_index:.1f} °C",
    delta=f"+{heat_index - current_temp:.1f} °C so với nhiệt kế",
    delta_color="inverse",
)

col4, col5, col6 = st.columns(3)
col4.metric("Mưa dự báo max (24h)", f"{max_rain:.1f} mm")
col5.metric("Tia cực tím (UV Index)", f"{current_uv:.1f}")
col6.metric("Chất lượng không khí (AQI)", f"{current_aqi:.0f}")

st.divider()

# ── Thanh Nhiệt độ & Gợi ý AI ─────────────────────────────────────────────────
ai_col, bar_col = st.columns([1, 1])

with ai_col:
    st.subheader("Gợi ý sinh hoạt")
    suggestions = []
    if max_rain > 2.0:
        rain_forecasts = forecast[forecast["precipitation"] > 2.0]
        if not rain_forecasts.empty:
            rain_time = rain_forecasts.iloc[0]["datetime"].strftime("%H:%M")
            suggestions.append(f"- Dự báo có mưa lúc {rain_time}, bạn nhớ mang theo ô/áo mưa nhé.")
        else:
            suggestions.append("- Dự báo có mưa lớn, bạn nhớ mang theo ô/áo mưa nhé.")
    if heat_index >= 35.0:
        suggestions.append("- Trời khá oi bức, hãy bổ sung nhiều nước.")
    if current_uv >= 6.0:
        suggestions.append("- Chỉ số UV cao, hãy bôi kem chống nắng khi ra ngoài.")
    if current_aqi >= 100:
        suggestions.append("- Không khí ô nhiễm, nên đeo khẩu trang.")
        
    if not suggestions:
        st.info("Thời tiết lý tưởng cho các hoạt động ngoài trời.")
    else:
        st.info("\n".join(suggestions))

with bar_col:
    st.subheader("Biên độ nhiệt 24h tới")
    st.write(f"**Thấp nhất:** {min_temp_24h:.1f}°C --- **Cao nhất:** {max_temp_24h:.1f}°C")
    
    # Progress bar calculation
    # Clamp value between 0.0 and 1.0 and cast to native float to avoid Streamlit errors
    progress_val = (current_temp - min_temp_24h) / max(0.1, max_temp_24h - min_temp_24h)
    progress_val = float(max(0.0, min(1.0, progress_val)))
    st.progress(progress_val)
    
    st.caption("Thanh tiến trình hiển thị vị trí nhiệt độ hiện tại trong dải nhiệt độ 24h")


# ── Hệ thống cảnh báo ─────────────────────────────────────────────────────────
st.divider()
st.subheader("Hệ thống cảnh báo thời tiết")

alerts: list[tuple[str, str]] = []

if heat_index >= heat_threshold:
    alerts.append((
        "CẢNH BÁO NẮNG NÓNG",
        f"Chỉ số nóng bức **{heat_index:.1f} °C** ≥ ngưỡng **{heat_threshold:.0f} °C** — "
        "Hạn chế hoạt động ngoài trời từ 10h–16h. Uống đủ nước, tránh tiếp xúc trực tiếp ánh nắng.",
    ))

if max_rain >= rain_threshold:
    alerts.append((
        "CẢNH BÁO NGẬP ÚNG",
        f"Lượng mưa dự báo **{max_rain:.1f} mm** trong 24h ≥ ngưỡng **{rain_threshold:.0f} mm** — "
        "Nguy cơ ngập úng tại các tuyến đường thấp trũng. Hạn chế di chuyển khi mưa lớn.",
    ))

if alerts:
    for label, msg in alerts:
        st.error(f"**{label}**\n\n{msg}")
    if demo_mode:
        with st.expander("Giải thích logic cảnh báo (cho demo)"):
            st.code(
                f"heat_index = heat_index_celsius({current_temp}, {current_humidity:.0f})\n"
                f"# → {heat_index:.2f} °C\n\n"
                f"# Điều kiện kích hoạt:\n"
                f"heat_index ({heat_index:.1f}) >= heat_threshold ({heat_threshold}) → {'TRUE' if heat_index >= heat_threshold else 'FALSE'}\n"
                f"max_rain   ({max_rain:.1f})  >= rain_threshold  ({rain_threshold}) → {'TRUE' if max_rain >= rain_threshold else 'FALSE'}",
                language="python",
            )
else:
    st.success("Không có cảnh báo thời tiết cực đoan trong 24 giờ tới.")

# ── Bản đồ khu vực ────────────────────────────────────────────────────────────
st.divider()
st.subheader("Bản đồ phân bố nhiệt độ các khu vực (Giả lập minh họa)")
st.caption("Mô hình dự báo cho điểm Tân Sơn Nhất. Dữ liệu các quận/huyện được nội suy dựa trên đặc điểm địa lý để minh họa.")

districts = [
    {"name": "Quận 1", "lat": 10.7756, "lon": 106.7019, "offset": 0.8},
    {"name": "Quận 3", "lat": 10.7843, "lon": 106.6816, "offset": 0.6},
    {"name": "Quận 5", "lat": 10.7540, "lon": 106.6635, "offset": 0.5},
    {"name": "Quận 7", "lat": 10.7339, "lon": 106.7262, "offset": 0.2},
    {"name": "TP Thủ Đức", "lat": 10.8428, "lon": 106.8286, "offset": -0.2},
    {"name": "Củ Chi", "lat": 11.0067, "lon": 106.5052, "offset": -1.5},
    {"name": "Cần Giờ", "lat": 10.4022, "lon": 106.8831, "offset": -2.0},
    {"name": "Tân Bình (Trạm chính)", "lat": 10.8015, "lon": 106.6526, "offset": 0.0},
    {"name": "Bình Chánh", "lat": 10.6865, "lon": 106.5916, "offset": -0.5},
]

map_data = pd.DataFrame(districts)
# Tính nhiệt độ với một chút nhiễu ngẫu nhiên
map_data["temperature"] = current_temp + map_data["offset"] + np.random.normal(0, 0.2, len(map_data))
map_data["temperature"] = map_data["temperature"].round(1)

# Hàm tạo màu (Xanh dương -> Xanh lá -> Đỏ)
def get_color(t):
    norm = max(0, min(1, (t - 25) / 15)) # 25°C -> 40°C
    r = int(255 * norm)
    b = int(255 * (1 - norm))
    g = int(255 * (1 - abs(norm - 0.5) * 2))
    return [r, g, b, 160]

map_data["color"] = map_data["temperature"].apply(get_color)

scatter_layer = pdk.Layer(
    "ScatterplotLayer",
    data=map_data,
    get_position=["lon", "lat"],
    get_fill_color="color",
    get_radius=4000,
    pickable=True,
)

text_layer = pdk.Layer(
    "TextLayer",
    data=map_data,
    get_position=["lon", "lat"],
    get_text="name",
    get_size=14,
    get_color=[255, 255, 255, 200],
    get_alignment_baseline="'bottom'",
)

view_state = pdk.ViewState(
    latitude=10.7769,
    longitude=106.7009,
    zoom=9.5,
    pitch=30,
)

st.pydeck_chart(pdk.Deck(
    layers=[scatter_layer, text_layer],
    initial_view_state=view_state,
    tooltip={"html": "<b>{name}</b><br/>Nhiệt độ: {temperature} °C"}
))

# ── Biểu đồ ──────────────────────────────────────────────────────────────────
st.divider()
temp_chart = pd.DataFrame(
    {
        "Thực tế": recent.set_index("datetime")["temperature_2m"],
        "Dự báo":  forecast.set_index("datetime")["temperature_2m"],
    }
)
rain_chart = forecast.set_index("datetime")[["precipitation"]].rename(
    columns={"precipitation": "Lượng mưa dự báo (mm)"}
)

left, right = st.columns(2)
with left:
    st.subheader("Nhiệt độ theo giờ (°C)")
    st.line_chart(temp_chart, color=["#378ADD", "#E24B4A"])
with right:
    st.subheader("Lượng mưa dự báo (mm/giờ)")
    st.bar_chart(rain_chart, color="#378ADD")

# ── Bảng dự báo ───────────────────────────────────────────────────────────────
st.subheader("Bảng dự báo 24 giờ tới")
display = forecast.copy()
display["datetime"]       = display["datetime"].dt.strftime("%Y-%m-%d %H:%M")
display["temperature_2m"] = display["temperature_2m"].round(1)
display["precipitation"]  = display["precipitation"].round(2)
display = display.rename(columns={
    "datetime":       "Thời gian",
    "temperature_2m": "Nhiệt độ (°C)",
    "precipitation":  "Lượng mưa (mm)",
})
st.dataframe(display, use_container_width=True, hide_index=True)

# ── Footer ────────────────────────────────────────────────────────────────────
st.divider()
btn_col1, btn_col2 = st.columns([1, 5])
with btn_col1:
    if st.button("Làm mới dữ liệu", use_container_width=True):
        load_recent_data.clear()
        st.rerun()
with btn_col2:
    st.caption(
        f"Cập nhật lần cuối: **{fetch_time}** · "
        "Nguồn: Open-Meteo · "
        "Mô hình: CNN-BiLSTM-Attention"
    )
