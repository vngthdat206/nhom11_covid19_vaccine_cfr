# Đăng ký đề tài và thiết kế dữ liệu — Nhóm 11

**Học phần:** MTH10605 — Python cho Khoa học Dữ liệu 
**Đề tài:** Phân tích mối liên hệ giữa tiêm chủng vaccine và tỷ lệ tử vong do COVID-19 toàn cầu giai đoạn 2020–2022.

**Thành viên Nhóm 11 — 24KDL:**
- `24280058` — Vương Thành Đạt (Trưởng nhóm)
- `24280048` — Trần Nguyên Hưng (Thành viên)
- `24280106` — Phạm Phương Thảo (Thành viên)

---

## 1. Câu hỏi nghiên cứu (Q1–Q3)

**Câu hỏi trọng tâm:** Giai đoạn 2020–2022, tỷ lệ tử vong trên ca nhiễm COVID-19 toàn cầu biến động ra sao khi chưa có vaccine (2020), sau đó khi vaccine được triển khai thì tỷ lệ này chênh lệch bao nhiêu lần giữa nhóm quốc gia tiêm đủ liều cao (≥ 70%) và thấp (< 40%) giai đoạn 2021–2022, và Việt Nam xếp ở vị trí nào trong khu vực Đông Nam Á?

- **Q1 (Biến động CFR năm 2020):** Trong năm 2020, khi dịch COVID-19 bùng phát và vaccine chưa được triển khai rộng rãi, tỷ lệ tử vong trên số ca nhiễm COVID-19 (`CFR`) trung bình của các quốc gia trên thế giới biến động như thế nào qua từng tháng?
- **Q2 (So sánh CFR theo mức độ tiêm chủng 2021–2022):** Trong giai đoạn 2021–2022, `CFR` trung bình chênh lệch bao nhiêu lần giữa nhóm quốc gia có tỷ lệ dân số tiêm đủ liều cao (≥ 70%) và nhóm thấp (< 40%) tại mốc thống kê gần nhất trước hoặc tại đầu mỗi tháng?  
- **Q3 (Vị thế của Việt Nam tại Đông Nam Á 2020–2022):** Trong giai đoạn 2020–2022, Việt Nam đứng thứ mấy về `CFR` trong 11 quốc gia Đông Nam Á, và tỷ lệ này chênh lệch như thế nào so với các quốc gia còn lại trong khu vực?

---

## 2. Nguồn dữ liệu, đường dẫn, giấy phép, khóa ghép và phạm vi ngày

### 2.1. Đường dẫn và giấy phép
| Nguồn | Tệp cục bộ (`data/raw/`) | Đường dẫn chính thức | Giấy phép |
|---|---|---|---|
| **JHU CSSE — Confirmed Cases** | `RAW_global_confirmed_cases.csv` (1.819.904 byte) | https://github.com/CSSEGISandData/COVID-19/blob/master/csse_covid_19_data/csse_covid_19_time_series/time_series_covid19_confirmed_global.csv | CC BY 4.0 |
| **JHU CSSE — Deaths** | `RAW_global_deaths.csv` (1.255.258 byte) | https://github.com/CSSEGISandData/COVID-19/blob/master/csse_covid_19_data/csse_covid_19_time_series/time_series_covid19_deaths_global.csv | CC BY 4.0 |
| **Our World in Data (OWID) — Vaccinations** | `vaccinations.csv` (14.383.688 byte) | https://github.com/owid/covid-19-data/blob/master/public/data/vaccinations/vaccinations.csv | CC BY (ghi nhận các nguồn gốc bên thứ ba nếu có) |

- Bản sao lưu dùng trong đồ án: Google Drive của nhóm (được khai báo trong `cau_hinh.yaml` và `data/raw/NGUON.md`, kiểm tra toàn vẹn bằng SHA-256 ở Notebook 01).

### 2.2. Khóa ghép và phạm vi ngày
- **Khóa ghép:** `(iso_code, date)` duy nhất (`one_to_one`), với `iso_code` là mã quốc gia chuẩn ISO 3166-1 alpha-3 sau ánh xạ và `date` ở kiểu `datetime` (`YYYY-MM-DD`).
- **Chiến lược ghép:** Ghép `cases` và `deaths` (JHU) theo `(iso_code, date)`, sau đó `left merge` với `vaccinations` (OWID) theo `(iso_code, date)` để giữ đầy đủ chuỗi ngày năm 2020 khi chưa có dữ liệu tiêm chủng.
- **Phạm vi ngày nghiên cứu:** `2020-01-01` đến `2022-12-31` (dữ liệu JHU thực tế bắt đầu từ `2020-01-22` đến `2022-12-31`; dữ liệu OWID bắt đầu từ `2020-12-02`; Q1 xét năm 2020, Q2 xét `2021-01-01`–`2022-12-31`, Q3 xét toàn kỳ 2020–2022).

---