"""Xuất script thuyết trình ra file Word (.docx)."""
from __future__ import annotations

from docx import Document
from docx.shared import Pt, RGBColor, Inches, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import copy

OUTPUT_PATH = "Script_TT_HCM_Weather_Nhom10.docx"

# ─── Màu sắc ──────────────────────────────────────────────────────────────────
CLR_BLUE       = RGBColor(0x1A, 0x56, 0xB0)   # tiêu đề chính
CLR_TEAL       = RGBColor(0x09, 0x7A, 0x6E)   # phần / mục
CLR_RED        = RGBColor(0xC0, 0x39, 0x2B)   # cảnh báo / nhấn
CLR_GRAY_DARK  = RGBColor(0x2C, 0x3E, 0x50)   # văn bản thường
CLR_GRAY_LIGHT = RGBColor(0xF5, 0xF6, 0xFA)   # nền bảng xen kẽ
CLR_GOLD       = RGBColor(0xD4, 0xAC, 0x0D)   # highlight từ khoá
CLR_GREEN      = RGBColor(0x1E, 0x8B, 0x4C)   # kết quả tốt


def set_cell_bg(cell, hex_color: str) -> None:
    """Đặt màu nền cho ô bảng."""
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


def set_col_width(table, col_idx: int, width_cm: float) -> None:
    for row in table.rows:
        row.cells[col_idx].width = Cm(width_cm)


def add_heading(doc: Document, text: str, level: int = 1,
                color: RGBColor = CLR_BLUE, size: int = 14,
                bold: bool = True, space_before: int = 12,
                space_after: int = 6) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after  = Pt(space_after)
    run = p.add_run(text)
    run.bold      = bold
    run.font.size = Pt(size)
    run.font.color.rgb = color


def add_body(doc: Document, text: str, italic: bool = False,
             color: RGBColor = CLR_GRAY_DARK, size: int = 11,
             indent: float = 0, space_after: int = 4) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_after  = Pt(space_after)
    p.paragraph_format.left_indent  = Cm(indent)
    run = p.add_run(text)
    run.italic         = italic
    run.font.size      = Pt(size)
    run.font.color.rgb = color


def add_quote(doc: Document, text: str) -> None:
    """Đoạn lời nói (dấu ngoặc kép, nền xám nhạt)."""
    p = doc.add_paragraph()
    p.paragraph_format.left_indent   = Cm(1.2)
    p.paragraph_format.right_indent  = Cm(1.2)
    p.paragraph_format.space_before  = Pt(4)
    p.paragraph_format.space_after   = Pt(8)
    # đường kẻ trái
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    left = OxmlElement("w:left")
    left.set(qn("w:val"),   "single")
    left.set(qn("w:sz"),    "18")
    left.set(qn("w:space"), "12")
    left.set(qn("w:color"), "1A56B0")
    pBdr.append(left)
    pPr.append(pBdr)
    run = p.add_run(text)
    run.italic         = True
    run.font.size      = Pt(11)
    run.font.color.rgb = CLR_GRAY_DARK


def add_bullet(doc: Document, text: str, bold_prefix: str = "",
               color: RGBColor = CLR_GRAY_DARK) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(3)
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.bold = True
        rb.font.size = Pt(11)
        rb.font.color.rgb = CLR_TEAL
    run = p.add_run(text)
    run.font.size      = Pt(11)
    run.font.color.rgb = color


def add_note(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.5)
    p.paragraph_format.space_after = Pt(4)
    run = p.add_run(f"📌  {text}")
    run.font.size      = Pt(10)
    run.font.color.rgb = RGBColor(0x88, 0x77, 0x00)
    run.italic         = True


def add_metrics_table(doc: Document) -> None:
    headers = ["Mô hình", "RMSE (°C)", "MAE (°C)", "Cải thiện RMSE", "Cải thiện MAE"]
    rows = [
        ["ARIMA(5,1,0) — Baseline", "0.8655", "0.5665", "—", "—"],
        ["CNN-BiLSTM-Attention (nhóm)", "0.6387", "0.4017", "↓ 26.2%", "↓ 29.1%"],
    ]
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"

    # Header row
    hdr = table.rows[0]
    for i, h in enumerate(headers):
        cell = hdr.cells[i]
        set_cell_bg(cell, "1A56B0")
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(h)
        run.bold = True
        run.font.size = Pt(10)
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for r_idx, row_data in enumerate(rows):
        row = table.rows[r_idx + 1]
        bg = "EAF2FB" if r_idx % 2 == 0 else "FFFFFF"
        for c_idx, val in enumerate(row_data):
            cell = row.cells[c_idx]
            set_cell_bg(cell, bg)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(val)
            run.font.size = Pt(10)
            if "↓" in val:
                run.bold = True
                run.font.color.rgb = CLR_GREEN
            elif r_idx == 1 and c_idx == 0:
                run.bold = True
                run.font.color.rgb = CLR_BLUE

    doc.add_paragraph()


def add_keyword_table(doc: Document, headers: list[str],
                      rows: list[list[str]]) -> None:
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"

    # Header
    hdr = table.rows[0]
    for i, h in enumerate(headers):
        cell = hdr.cells[i]
        set_cell_bg(cell, "097A6E")
        p = cell.paragraphs[0]
        run = p.add_run(h)
        run.bold = True
        run.font.size = Pt(10)
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for r_idx, row_data in enumerate(rows):
        row = table.rows[r_idx + 1]
        bg = "F0FBF9" if r_idx % 2 == 0 else "FFFFFF"
        for c_idx, val in enumerate(row_data):
            cell = row.cells[c_idx]
            set_cell_bg(cell, bg)
            p = cell.paragraphs[0]
            run = p.add_run(val)
            run.font.size = Pt(10)
            if c_idx == 0:
                run.bold = True
                run.font.color.rgb = CLR_TEAL

    doc.add_paragraph()


# ═══════════════════════════════════════════════════════════════════════════════
def build_document() -> Document:
    doc = Document()

    # ── Lề trang ────────────────────────────────────────────────────────────
    for section in doc.sections:
        section.top_margin    = Cm(2.0)
        section.bottom_margin = Cm(2.0)
        section.left_margin   = Cm(2.5)
        section.right_margin  = Cm(2.0)

    # ══════════════════════════════════════════════════════════════════════════
    # TRANG BÌA
    # ══════════════════════════════════════════════════════════════════════════
    doc.add_paragraph()
    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = title_p.add_run("🌦️  SCRIPT THUYẾT TRÌNH — CODE DEMO")
    r.bold = True
    r.font.size = Pt(20)
    r.font.color.rgb = CLR_BLUE

    sub_p = doc.add_paragraph()
    sub_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r2 = sub_p.add_run("Dự báo thời tiết TP. Hồ Chí Minh bằng CNN-BiLSTM-Attention")
    r2.bold = True
    r2.font.size = Pt(14)
    r2.font.color.rgb = CLR_TEAL

    doc.add_paragraph()
    info_lines = [
        "Nhóm 10  —  Trường ĐH Công Thương TP.HCM",
        "Học phần: Các vấn đề hiện đại trong Trí tuệ nhân tạo",
        "Dữ liệu: 96,432 bản ghi theo giờ (2015–2025)  |  Framework: PyTorch",
    ]
    for line in info_lines:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(line)
        r.font.size = Pt(11)
        r.font.color.rgb = CLR_GRAY_DARK

    doc.add_page_break()

    # ══════════════════════════════════════════════════════════════════════════
    # PHẦN 0 — BỐI CẢNH
    # ══════════════════════════════════════════════════════════════════════════
    add_heading(doc, "PHẦN 0 — Bối cảnh bài toán & Động lực nghiên cứu", 1,
                CLR_BLUE, 14, space_before=6)
    add_note(doc, "Thời gian: ~1 phút | Người nói mở IDE, chiếu cấu trúc thư mục")
    add_quote(doc,
        "Thưa thầy/cô và các bạn, nhóm mình chọn bài toán dự báo thời tiết TP.HCM vì đây là "
        "bài toán ứng dụng thực tiễn cao — đặc biệt trong bối cảnh TP.HCM có khí hậu nhiệt đới "
        "gió mùa rất đặc thù: nắng nóng cực đoan, mưa lớn đột ngột gây ngập úng.\n\n"
        "Vấn đề của các phương pháp truyền thống: Các mô hình thống kê như ARIMA chỉ xét "
        "chuỗi thời gian một chiều, không tận dụng được các biến khí tượng đa chiều và không "
        "học được chu kỳ ngày/mùa trong dữ liệu.\n\n"
        "Câu hỏi nghiên cứu: Liệu kiến trúc CNN-BiLSTM-Attention có thể vượt trội hơn ARIMA "
        "trong bài toán dự báo nhiệt độ và lượng mưa theo giờ? — Câu trả lời sẽ được chứng "
        "minh bằng số liệu cụ thể trong phần demo hôm nay.")

    # ══════════════════════════════════════════════════════════════════════════
    # PHẦN 1 — TÍNH MỚI
    # ══════════════════════════════════════════════════════════════════════════
    add_heading(doc, "PHẦN 1 — Tính mới của đề tài  ★ RẤT QUAN TRỌNG ★", 1,
                CLR_RED, 14, space_before=10)
    add_note(doc, "Thời gian: ~2 phút | Nhấn mạnh 3 điểm phân biệt với các bài thông thường")

    add_heading(doc, "✅ Tính mới 1: Kiến trúc 3 tầng tích hợp (CNN + BiLSTM + Attention)",
                2, CLR_TEAL, 12, space_before=8)
    add_quote(doc,
        "Hầu hết các bài sinh viên dừng lại ở LSTM đơn hoặc CNN-LSTM. Nhóm mình cộng thêm "
        "cơ chế Attention — cho phép mô hình tự học xem trong 48 giờ đầu vào, giờ nào quan "
        "trọng nhất để dự báo 24 giờ tiếp theo. Đây là kỹ thuật lấy cảm hứng từ Transformer "
        "nhưng nhẹ hơn và phù hợp với tài nguyên hạn chế.")

    add_heading(doc, "✅ Tính mới 2: Multi-step forecasting — Dự báo đồng thời 24 giờ",
                2, CLR_TEAL, 12, space_before=6)
    add_quote(doc,
        "Các bài toán thông thường dự báo 1 bước tới (one-step). Nhóm mình xây dựng mô hình "
        "multi-output — dự báo đồng thời 24 giờ tiếp theo cho cả nhiệt độ lẫn lượng mưa "
        "trong 1 lần forward pass. Đây là bài toán khó hơn đáng kể vì lỗi có thể tích lũy "
        "theo horizon.")

    add_heading(doc, "✅ Tính mới 3: Cyclical temporal encoding",
                2, CLR_TEAL, 12, space_before=6)
    add_quote(doc,
        "Thay vì dùng hour=23 như một số nguyên thô, nhóm mình encode thời gian theo sin/cos — "
        "giải quyết tính tuần hoàn tự nhiên của dữ liệu khí hậu (24h/ngày, 365 ngày/năm). "
        "Kỹ thuật này thường thấy trong NLP và Transformer nhưng ít được áp dụng trong các "
        "bài dự báo thời tiết địa phương.")

    # ══════════════════════════════════════════════════════════════════════════
    # PHẦN 2 — TỔNG QUAN
    # ══════════════════════════════════════════════════════════════════════════
    add_heading(doc, "PHẦN 2 — Tổng quan pipeline & Dữ liệu", 1, CLR_BLUE, 14, space_before=10)
    add_note(doc, "Thời gian: ~1 phút | Mở config.json")
    add_quote(doc,
        "Pipeline của dự án chạy theo 4 bước tuyến tính:\n"
        "Fetch → Preprocess → Train → Predict + Dashboard\n\n"
        "Dữ liệu: 96,432 bản ghi theo giờ, từ 2015 đến 2025, lấy từ Open-Meteo — API khí tượng "
        "mở miễn phí, không cần key.\n\n"
        "5 biến đầu vào: nhiệt độ 2m, độ ẩm, lượng mưa, áp suất bề mặt, tốc độ gió 10m.\n\n"
        "Cấu hình mô hình: lookback = 48 giờ đầu vào, horizon = 24 giờ đầu ra — dùng "
        "2 ngày quá khứ để dự báo 1 ngày tới.")

    # ══════════════════════════════════════════════════════════════════════════
    # PHẦN 3 — THU THẬP DỮ LIỆU
    # ══════════════════════════════════════════════════════════════════════════
    add_heading(doc, "PHẦN 3 — Thu thập dữ liệu: src/data/fetch.py", 1, CLR_BLUE, 14, space_before=10)
    add_note(doc, "Thời gian: ~2 phút | Mở file src/data/fetch.py")
    add_quote(doc,
        "Dữ liệu được thu thập hoàn toàn tự động qua API. Có 2 chế độ:\n\n"
        "fetch_historical_weather() — Lấy toàn bộ lịch sử 2010–2025 từ archive-api.open-meteo.com. "
        "Kết quả là file CSV 96,432 dòng, 0 missing values như ta thấy trong notebook Colab.\n\n"
        "fetch_recent_weather(hours=54) — Lấy dữ liệu thực tế 54 giờ gần nhất cho inference "
        "realtime. Đây là điểm tạo nên khả năng dự báo trực tuyến của hệ thống.\n\n"
        "Lưu ý quan trọng: scaler.fit() chỉ được gọi trên tập train — không bao giờ fit lại "
        "trên dữ liệu mới khi inference, để tránh data leakage.")

    # ══════════════════════════════════════════════════════════════════════════
    # PHẦN 4 — TIỀN XỬ LÝ
    # ══════════════════════════════════════════════════════════════════════════
    add_heading(doc, "PHẦN 4 — Tiền xử lý: src/data/preprocess.py", 1, CLR_BLUE, 14, space_before=10)
    add_note(doc, "Thời gian: ~3 phút | Mở file src/data/preprocess.py, highlight add_cyclical_features")
    add_quote(doc,
        "Đây là bước quan trọng nhất về mặt feature engineering.\n\n"
        "[Highlight dòng 25–28 — Cyclical encoding]\n"
        "Tại sao không dùng số nguyên? Vì nếu dùng hour=23 và hour=0, mô hình sẽ hiểu chúng "
        "cách nhau 23 đơn vị — nhưng thực tế 23h và 0h chỉ cách nhau 1 giờ. Sin/cos biến đây "
        "thành các điểm liên tục trên đường tròn đơn vị, giải quyết hoàn toàn vấn đề này.\n\n"
        "[Highlight hàm build_sequences]\n"
        "Sliding window với np.lib.stride_tricks.sliding_window_view — kỹ thuật tạo sequences "
        "cực kỳ hiệu quả về bộ nhớ. Không dùng vòng lặp Python mà tận dụng memory views "
        "của NumPy, nên nhanh hơn ~10 lần so với cách thông thường.\n\n"
        "time_series_split — Chia 70/15/15 theo thứ tự thời gian tuyệt đối: train 2015–2022, "
        "val 2022–2024, test 2024–2025. Không xáo trộn ngẫu nhiên — yêu cầu bắt buộc với "
        "dữ liệu chuỗi thời gian để tránh data leakage.")

    # ══════════════════════════════════════════════════════════════════════════
    # PHẦN 5 — KIẾN TRÚC MÔ HÌNH
    # ══════════════════════════════════════════════════════════════════════════
    add_heading(doc, "PHẦN 5 — Kiến trúc mô hình: src/models/attention_cnn_bilstm.py",
                1, CLR_BLUE, 14, space_before=10)
    add_note(doc, "Thời gian: ~4 phút — TRỌNG TÂM | Mở file, chiếu slide kiến trúc song song")

    add_quote(doc,
        "Input shape: (batch, 48, 9) — 48 bước thời gian, 9 features (5 biến khí tượng + 4 cyclical)\n\n"
        "[Highlight self.conv — dòng 31–36]\n"
        "Tầng CNN: 2 lớp Conv1D. Lớp đầu 64 filters trích xuất đặc trưng cục bộ — ví dụ xu "
        "hướng tăng nhiệt trong 3 giờ liên tiếp. Lớp hai giảm xuống 32 filters để nén thông "
        "tin. kernel_size=3, padding=1 giữ nguyên chiều dài sequence 48.\n\n"
        "[Highlight self.lstm — dòng 37–42]\n"
        "BiLSTM với bidirectional=True: LSTM chạy 2 chiều — forward từ giờ 1→48, backward từ "
        "giờ 48→1. Output kích thước lstm_hidden * 2 = 128. Tại sao BiLSTM? Vì chu kỳ nhiệt "
        "ngày/đêm có tính đối xứng — học 2 chiều giúp mô hình hiểu điều này tốt hơn.\n\n"
        "[Highlight class AttentionLayer — dòng 7–14]\n"
        "Attention — đây là phần tính mới nhất. Chỉ 2 dòng logic: một Linear layer tính điểm "
        "quan trọng cho mỗi bước thời gian, softmax chuẩn hóa thành trọng số tổng bằng 1, "
        "rồi weighted sum. Kết quả là vector 128 chiều tập trung vào những giờ quan trọng nhất.\n\n"
        "[Highlight self.head và forward — dòng 45–60]\n"
        "Output head: Linear(128→64) → ReLU → Dropout → Linear(64→48). "
        "view(-1, 24, 2) → tensor (batch, 24 giờ, 2 targets): nhiệt độ và lượng mưa cùng lúc.")

    # ══════════════════════════════════════════════════════════════════════════
    # PHẦN 6 — HUẤN LUYỆN
    # ══════════════════════════════════════════════════════════════════════════
    add_heading(doc, "PHẦN 6 — Huấn luyện: src/training/train.py", 1, CLR_BLUE, 14, space_before=10)
    add_note(doc, "Thời gian: ~3 phút | Mở file src/training/train.py")
    add_quote(doc,
        "Pipeline huấn luyện chuẩn PyTorch với một số điểm đáng chú ý:\n\n"
        "[Highlight early stopping — dòng 70–114]\n"
        "Early stopping thủ công: Biến patience_counter đếm số epoch val_loss không giảm. "
        "Nếu vượt patience=5, dừng ngay. best_state lưu lại state_dict của epoch tốt nhất "
        "bằng detach().cpu().clone() — cách đúng để tách state dict ra khỏi computation graph.\n\n"
        "Kết quả training thực tế (file models/cnn_bilstm_attention.metrics.json):\n"
        "  • Train loss epoch 1: 0.007025 → epoch cuối: 0.001388 — giảm 80%\n"
        "  • Val loss ổn định từ epoch 8 trở đi ở mức ~0.00193 — không overfit\n\n"
        "[Highlight phần lưu checkpoint — dòng 129–142]\n"
        "Checkpoint đầy đủ: không chỉ lưu state_dict mà còn lưu feature_columns, "
        "target_columns, model_config — đảm bảo tái tạo đúng kiến trúc khi inference.")

    # ══════════════════════════════════════════════════════════════════════════
    # PHẦN 7 — KẾT QUẢ CẢI TIẾN
    # ══════════════════════════════════════════════════════════════════════════
    add_heading(doc, "PHẦN 7 — Kết quả & Chứng minh cải tiến  ★ QUAN TRỌNG NHẤT ★",
                1, CLR_RED, 14, space_before=10)
    add_note(doc, "Thời gian: ~3 phút | Chiếu bảng so sánh / output notebook Colab")
    add_quote(doc,
        "Nhóm mình đã thực nghiệm so sánh với baseline ARIMA(5,1,0) trên cùng tập test, "
        "cùng dữ liệu nhiệt độ thực tế TP.HCM (2024–2025).")

    add_heading(doc, "Kết quả thực nghiệm trên tập test:", 2, CLR_TEAL, 11, space_before=4)
    add_metrics_table(doc)

    add_quote(doc,
        "CNN-BiLSTM-Attention giảm RMSE 26.2% và MAE 29.1% so với ARIMA.\n\n"
        "Tại sao CNN-BiLSTM tốt hơn ARIMA? Vì ARIMA chỉ dùng chuỗi nhiệt độ 1 chiều, "
        "không biết gì về độ ẩm, lượng mưa, áp suất hay chu kỳ ngày/đêm. Trong khi "
        "CNN-BiLSTM-Attention học đồng thời từ 9 features đa chiều và hiểu được pattern "
        "chu kỳ thông qua cyclical encoding.\n\n"
        "MAE = 0.40°C — trung bình dự báo sai chỉ 0.4 độ C, chấp nhận được cho dự báo "
        "24h trong điều kiện khí hậu nhiệt đới biến động như TP.HCM.\n\n"
        "MAPE = 1.46% — tỉ lệ sai số phần trăm rất thấp, không bị lệch hệ thống.")

    add_note(doc,
        "Nếu bị hỏi MAPE = 264,977 trong metrics.json: giải thích do lượng mưa = 0 nhiều giờ "
        "(mùa khô), phép chia ≈ 0 làm MAPE vô nghĩa — RMSE và MAE mới là metrics đáng tin cậy.")

    # ══════════════════════════════════════════════════════════════════════════
    # PHẦN 8 — INFERENCE & DASHBOARD
    # ══════════════════════════════════════════════════════════════════════════
    add_heading(doc, "PHẦN 8 — Inference & Dashboard Streamlit", 1, CLR_BLUE, 14, space_before=10)
    add_note(doc, "Thời gian: ~3 phút | Chạy: python -m streamlit run app/streamlit_app.py")
    add_quote(doc,
        "Luồng inference 5 bước:\n"
        "  1. fetch_recent_weather(54) — lấy 54 giờ thực tế mới nhất từ API\n"
        "  2. prepare_inference_window() — thêm cyclical features, transform bằng scaler cũ\n"
        "  3. model.forward() với torch.no_grad() — inference nhanh, không tính gradient\n"
        "  4. inverse_transform_targets() — đưa kết quả về đơn vị thực (°C, mm)\n"
        "  5. Hiển thị 24 giờ dự báo kèm timestamp\n\n"
        "Dashboard có Demo Mode (sidebar): chọn kịch bản nắng nóng / ngập úng / cả hai "
        "để kích hoạt cảnh báo ngay lập tức mà không cần chờ thời tiết thật.\n\n"
        "Hệ thống cảnh báo:\n"
        "  • Heat Index ≥ 38°C → Cảnh báo nắng nóng\n"
        "  • Mưa ≥ 20mm/24h → Cảnh báo ngập úng\n"
        "  • Heat Index tính theo công thức Steadman (chuẩn NOAA)")

    # ══════════════════════════════════════════════════════════════════════════
    # PHẦN 9 — TỔNG KẾT
    # ══════════════════════════════════════════════════════════════════════════
    add_heading(doc, "PHẦN 9 — Tổng kết & Hướng phát triển", 1, CLR_BLUE, 14, space_before=10)
    add_note(doc, "Thời gian: ~1 phút")
    add_quote(doc,
        "Nhóm mình đã xây dựng hoàn chỉnh hệ thống dự báo thời tiết đa bước với 3 đóng góp:\n\n"
        "1. Kiến trúc CNN-BiLSTM-Attention — cải thiện 26–29% so với ARIMA trên dữ liệu "
        "thực tế TP.HCM\n"
        "2. Cyclical temporal encoding — giải quyết tính tuần hoàn của dữ liệu khí hậu\n"
        "3. End-to-end pipeline — từ thu thập dữ liệu đến dashboard realtime với hệ thống "
        "cảnh báo\n\n"
        "Hướng phát triển: Tích hợp thêm biến bức xạ mặt trời (shortwave_radiation); "
        "thử nghiệm Transformer encoder thuần; fine-tune theo mùa mưa/khô.\n\n"
        "Nhóm mình xin dừng phần demo tại đây. Xin cảm ơn thầy/cô và các bạn đã lắng nghe!")

    # ══════════════════════════════════════════════════════════════════════════
    # TỪ KHÓA KỸ THUẬT
    # ══════════════════════════════════════════════════════════════════════════
    doc.add_page_break()
    add_heading(doc, "🔑 TỪ KHÓA KỸ THUẬT ĐẦY ĐỦ", 1, CLR_BLUE, 15, space_before=4)

    # — Dữ liệu —
    add_heading(doc, "Module 1: Thu thập dữ liệu", 2, CLR_TEAL, 12, space_before=8)
    add_keyword_table(doc,
        ["Từ khóa", "Giải thích"],
        [
            ["Open-Meteo API",           "API khí tượng mở, miễn phí, không cần key, chuẩn quốc tế"],
            ["Archive API",              "archive-api.open-meteo.com — lấy dữ liệu lịch sử"],
            ["Forecast API",             "api.open-meteo.com — lấy dữ liệu thực tế gần nhất"],
            ["96,432 bản ghi",           "Dữ liệu theo giờ từ 01/01/2015 đến 31/12/2025"],
            ["past_hours",               "Tham số API lấy N giờ gần nhất"],
            ["requests.Session",         "HTTP session tái sử dụng, trust_env=False tắt proxy"],
            ["raise_for_status()",       "Tự động throw exception nếu HTTP status ≥ 400"],
            ["timezone: Asia/Ho_Chi_Minh","Chuẩn hóa múi giờ Việt Nam (UTC+7)"],
        ]
    )

    # — Tiền xử lý —
    add_heading(doc, "Module 2: Tiền xử lý", 2, CLR_TEAL, 12, space_before=6)
    add_keyword_table(doc,
        ["Từ khóa", "Giải thích"],
        [
            ["Cyclical encoding",        "Encode giờ/ngày bằng sin/cos để giữ tính tuần hoàn"],
            ["sin(2π·hour/24)",          "Công thức encode giờ trong ngày"],
            ["sin(2π·doy/365.25)",       "Công thức encode ngày trong năm"],
            ["MinMaxScaler",             "Scale features về [0,1], fit ONLY trên tập train"],
            ["interpolate(linear)",      "Nội suy tuyến tính cho missing values"],
            ["ffill / bfill",            "Fill missing ở đầu/cuối chuỗi"],
            ["Sliding window",           "Tạo cặp (X, y) bằng cửa sổ trượt"],
            ["stride_tricks",            "NumPy API tạo view hiệu quả, không copy memory"],
            ["sequence_stride=3",        "Lấy mẫu mỗi 3 bước để giảm số samples"],
            ["Time-series split",        "Chia theo thứ tự thời gian, không shuffle"],
            ["Data leakage",             "Rò rỉ thông tin tương lai vào training"],
            ["joblib.dump",              "Serialize scaler để dùng lại khi inference"],
        ]
    )

    # — Mô hình —
    add_heading(doc, "Module 3: Kiến trúc mô hình", 2, CLR_TEAL, 12, space_before=6)
    add_keyword_table(doc,
        ["Từ khóa", "Giải thích"],
        [
            ["CNN-BiLSTM-Attention",     "Tên kiến trúc kết hợp 3 thành phần"],
            ["Conv1D",                   "Tích chập 1 chiều theo trục thời gian"],
            ["kernel_size=3, padding=1", "Giữ nguyên sequence length, receptive field 3 bước"],
            ["BiLSTM",                   "LSTM 2 chiều: forward + backward, output × 2"],
            ["bidirectional=True",       "Tham số PyTorch bật chế độ BiLSTM"],
            ["Attention mechanism",      "Gán trọng số khác nhau cho từng bước thời gian"],
            ["Softmax weights",          "Đảm bảo tổng trọng số = 1"],
            ["Weighted sum",             "Aggregate sequence → 1 vector bằng trọng số attention"],
            ["nn.Dropout(0.2)",          "Regularization: tắt ngẫu nhiên 20% neuron khi train"],
            ["Multi-step forecasting",   "Dự báo nhiều bước thời gian đồng thời"],
            ["Multi-output",             "Dự báo nhiệt độ + lượng mưa cùng lúc"],
            ["view(-1, 24, 2)",          "Reshape output thành (batch, 24 giờ, 2 targets)"],
        ]
    )

    # — Huấn luyện —
    add_heading(doc, "Module 4: Huấn luyện", 2, CLR_TEAL, 12, space_before=6)
    add_keyword_table(doc,
        ["Từ khóa", "Giải thích"],
        [
            ["Adam optimizer",           "Adaptive Moment Estimation, learning_rate=0.001"],
            ["MSELoss",                  "Mean Squared Error — loss function cho regression"],
            ["Early stopping",           "Dừng khi val_loss không cải thiện sau patience epoch"],
            ["patience=5",               "Số epoch chờ trước khi dừng training"],
            ["best_state",               "Lưu state_dict epoch tốt nhất, không phải epoch cuối"],
            ["model.train()",            "Bật training mode — Dropout hoạt động"],
            ["model.eval()",             "Bật eval mode — Dropout tắt"],
            ["torch.no_grad()",          "Tắt gradient khi eval, tiết kiệm VRAM"],
            ["zero_grad()",              "Reset gradient trước mỗi backward pass"],
            ["loss.backward()",          "Backpropagation — tính gradient"],
            ["optimizer.step()",         "Cập nhật trọng số theo gradient"],
            ["TensorDataset / DataLoader","Đóng gói dữ liệu, tạo mini-batches"],
            ["Checkpoint",               "File lưu: state_dict + feature_columns + model_config"],
            ["detach().cpu().clone()",   "Tách state_dict ra khỏi computation graph"],
        ]
    )

    # — Metrics —
    add_heading(doc, "Module 5: Metrics & Kết quả thực nghiệm", 2, CLR_TEAL, 12, space_before=6)
    add_keyword_table(doc,
        ["Từ khóa", "Số liệu thực tế", "Ý nghĩa"],
        [
            ["RMSE (CNN-BiLSTM)",  "0.6387 °C",  "Sai số bình phương trung bình"],
            ["MAE  (CNN-BiLSTM)",  "0.4017 °C",  "Sai lệch tuyệt đối trung bình"],
            ["MAPE (CNN-BiLSTM)",  "1.46 %",     "Sai số phần trăm tuyệt đối trung bình"],
            ["RMSE (ARIMA)",       "0.8655 °C",  "Baseline so sánh"],
            ["MAE  (ARIMA)",       "0.5665 °C",  "Baseline so sánh"],
            ["Cải thiện RMSE",     "↓ 26.2%",    "So với ARIMA(5,1,0) trên cùng tập test"],
            ["Cải thiện MAE",      "↓ 29.1%",    "So với ARIMA(5,1,0) trên cùng tập test"],
        ]
    )

    # — Inference & Dashboard —
    add_heading(doc, "Module 6: Inference & Dashboard", 2, CLR_TEAL, 12, space_before=6)
    add_keyword_table(doc,
        ["Từ khóa", "Giải thích"],
        [
            ["torch.load(weights_only=False)", "Load checkpoint bao gồm non-tensor objects"],
            ["map_location",                   "Chỉ định device khi load model (cpu/cuda)"],
            ["model.load_state_dict()",        "Khôi phục trọng số từ checkpoint"],
            ["inverse_transform",              "Đưa giá trị đã scale về đơn vị thực (°C, mm)"],
            ["np.expand_dims",                 "Thêm batch dim: (48,9) → (1,48,9)"],
            ["np.maximum(x, 0.0)",             "Clamp lượng mưa không âm"],
            ["pd.date_range",                  "Tạo chuỗi timestamps cho kết quả dự báo"],
            ["Streamlit",                      "Framework Python cho data web app"],
            ["@st.cache_data(ttl=3600)",       "Cache kết quả hàm trong 3600 giây"],
            ["Heat Index",                     "Nhiệt độ cảm nhận, công thức Steadman (NOAA)"],
            ["Flood threshold",                "Ngưỡng cảnh báo ngập: 20mm/24h"],
            ["Demo Mode",                      "Sidebar giả lập giá trị để test cảnh báo realtime"],
        ]
    )

    # ══════════════════════════════════════════════════════════════════════════
    # GHI CHÚ DEMO
    # ══════════════════════════════════════════════════════════════════════════
    doc.add_page_break()
    add_heading(doc, "💡 Ghi chú Demo — Checklist trước khi lên thuyết trình", 1,
                CLR_RED, 14, space_before=4)

    checks = [
        ("Mở sẵn IDE",          "Cấu trúc thư mục, các file .py đã mở sẵn tab"),
        ("Chạy Streamlit",      "python -m streamlit run app/streamlit_app.py → localhost:8501"),
        ("Mở notebook Colab",   "Cuộn đến Cell 14 — bảng so sánh RMSE/MAE"),
        ("Mở metrics.json",     "models/cnn_bilstm_attention.metrics.json — loss history"),
        ("Chuẩn bị Demo Mode",  "Sidebar → bật Demo Mode → chọn kịch bản trước"),
        ("Câu hỏi MAPE cao",    "MAPE=264977 trong .json: do mưa=0, chia epsilon ≈ 0"),
        ("Nhấn mạnh 3 số",      "26.2% RMSE, 29.1% MAE, 1.46% MAPE — đọc to khi chiếu bảng"),
    ]
    for label, detail in checks:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.5)
        p.paragraph_format.space_after = Pt(4)
        r1 = p.add_run(f"☐  {label}: ")
        r1.bold = True
        r1.font.size = Pt(11)
        r1.font.color.rgb = CLR_TEAL
        r2 = p.add_run(detail)
        r2.font.size = Pt(11)
        r2.font.color.rgb = CLR_GRAY_DARK

    return doc


# ═══════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    doc = build_document()
    doc.save(OUTPUT_PATH)
    print(f"✅ Đã xuất file Word: {OUTPUT_PATH}")
