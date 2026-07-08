# HCM Weather Forecast

Đồ án dự báo nhiệt độ và lượng mưa tại TP. Hồ Chí Minh bằng mô hình **CNN-BiLSTM-Attention**.

## Cấu trúc

```
hcm-weather-forecast/
├── app/streamlit_app.py      # Dashboard dự báo realtime
├── config.json               # Cấu hình dự án
├── scripts/
│   ├── fetch_data.py         # Thu thập dữ liệu Open-Meteo
│   ├── preprocess_data.py    # Tiền xử lý & chuẩn hóa
│   └── train_model.py        # Huấn luyện mô hình
└── src/
    ├── data/                 # Fetch & preprocess
    ├── models/               # Kiến trúc CNN-BiLSTM-Attention
    ├── training/             # Pipeline huấn luyện
    ├── inference/            # Dự báo
    └── utils/                # Metrics & heat index
```

## Cài đặt

```bash
cd C:\Users\LE BAO\Projects\hcm-weather-forecast
pip install -r requirements.txt
```

## Chạy pipeline

```bash
python scripts/fetch_data.py
python scripts/preprocess_data.py
python scripts/train_model.py
streamlit run app/streamlit_app.py
```

## Mô hình

- **Input:** 48 giờ dữ liệu quá khứ (nhiệt độ, độ ẩm, mưa, áp suất, gió + cyclical features)
- **Output:** Dự báo 24 giờ tới (nhiệt độ + lượng mưa)
- **Kiến trúc:** Conv1D → BiLSTM → Attention → Dense (PyTorch)
- **Metrics:** RMSE, MAE, MAPE

## Nhóm 10

Trường ĐH Công Thương TP.HCM — Học phần Các vấn đề hiện đại trong Trí tuệ nhân tạo
