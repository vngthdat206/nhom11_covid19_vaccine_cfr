# Phân tích mối liên hệ giữa tiêm chủng vaccine và tỷ lệ tử vong do COVID-19 toàn cầu giai đoạn 2020–2022

Đồ án cuối kỳ học phần  **MTH10605 — Python cho Khoa học Dữ liệu** , Nhóm 11 — 24KDL. Dự án sử dụng dữ liệu ca mắc, tử vong và tiêm chủng để khảo sát diễn biến tỷ lệ tử vong trên ca nhiễm (CFR), so sánh giữa các nhóm quốc gia và đặt Việt Nam trong bối cảnh Đông Nam Á.

**Học phần:** MTH10605 — Python cho Khoa học Dữ liệu.

**Lớp:** 24KDL1 **- Nhóm:** 11

**Thành viên nhóm:**

| MSSV     | Họ và tên         | Vai trò       |
| -------- | -------------------- | -------------- |
| 24280058 | Vương Thành Đạt | Trưởng nhóm |
| 24280048 | Trần Nguyên Hưng  | Thành viên   |
| 24280106 | Phạm Phương Thảo | Thành viên   |

## 1. Câu hỏi phân tích

**CFR trung bình của các quốc gia biến động thế nào theo tháng trong năm 2020, nhóm tiêm đủ liều thấp (<40%) có CFR trung bình gấp bao nhiêu lần nhóm cao (≥70%) trong các tháng so sánh được của 2021–2022 và Việt Nam xếp thứ mấy ở Đông Nam Á theo CFR giảm dần của cả kỳ 2020–2022?**

Nhóm tính CFR trong mỗi kỳ bằng tổng số tử vong ghi nhận trong kỳ chia cho tổng số ca mắc ghi nhận trong cùng kỳ, nhân 100. Nếu tổng ca mắc không dương hoặc tổng tử vong âm, CFR không xác định.

- **Q1** · Mỗi quốc gia có CFR hợp lệ đóng góp một giá trị cho trung bình tháng. Nhóm báo cáo thêm trung vị và CFR gộp để thấy ảnh hưởng của quy mô ca mắc.
- **Q2** · Dùng tỷ lệ tiêm đủ liều gần nhất có giá trị tính đến đầu tháng, tối đa 14 ngày lịch. Nhóm cao từ 70%, nhóm thấp dưới 40%. Mỗi quan sát quốc gia–tháng có cùng trọng số. Chỉ lấy các tháng có cả hai nhóm hợp lệ, sau đó chia trung bình nhóm thấp cho trung bình nhóm cao.
- **Q3** · Cộng ca mắc và tử vong trong cả kỳ cho từng nước Đông Nam Á. Xếp hạng theo CFR giảm dần, hạng 1 là cao nhất. Các nước bằng nhau cùng lấy hạng nhỏ nhất.

## 2. Nguồn dữ liệu

| Tệp                               | Nguồn công bố                                                                                                                                                                           | Nội dung                                                        |
| ---------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------- |
| `RAW_global_confirmed_cases.csv` | [Johns Hopkins University — Confirmed Cases](https://github.com/CSSEGISandData/COVID-19/blob/master/csse_covid_19_data/csse_covid_19_time_series/time_series_covid19_confirmed_global.csv) | Số ca mắc tích lũy theo ngày và đơn vị địa lý        |
| `RAW_global_deaths.csv`          | [Johns Hopkins University — Deaths](https://github.com/CSSEGISandData/COVID-19/blob/master/csse_covid_19_data/csse_covid_19_time_series/time_series_covid19_deaths_global.csv)             | Số ca tử vong tích lũy theo ngày và đơn vị địa lý    |
| `vaccinations.csv`               | [Our World in Data — Vaccinations](https://github.com/owid/covid-19-data/blob/master/public/data/vaccinations/vaccinations.csv)                                                            | Số liều, số người tiêm và tỷ lệ tiêm chủng theo ngày |

**Bản dữ liệu dùng trong đồ án** nằm trong [data/raw/](data/raw/) và được lưu cùng mã nguồn trên Git. Cả ba tệp đều chỉ dùng để đọc.

Theo hồ sơ nguồn của nhóm, JHU CSSE công bố dữ liệu theo [CC BY 4.0](https://github.com/CSSEGISandData/COVID-19#license). Với dữ liệu tiêm chủng, nhóm ghi công [Our World in Data và các nguồn báo cáo gốc](https://github.com/owid/covid-19-data/tree/master/public/data/vaccinations) theo thông tin CC BY và điều kiện áp dụng của từng bên cung cấp.

| Bảng        | Dòng × cột gốc |   Kích thước | Thời gian quan sát gốc |
| ------------ | -----------------: | --------------: | ------------------------- |
| Ca mắc      |       289 × 1.147 |  1.819.904 byte | 22/01/2020 – 09/03/2023  |
| Tử vong     |       289 × 1.147 |  1.255.258 byte | 22/01/2020 – 09/03/2023  |
| Tiêm chủng |      196.246 × 16 | 14.383.688 byte | 02/12/2020 – 14/08/2024  |

Q2 cần số liệu mắc và tử vong của JHU để tính CFR, cùng số liệu tiêm của OWID để xác định nhóm. Sau chuẩn hóa, khóa `(iso_code, date)` biểu diễn cùng thực thể báo cáo trong cùng ngày. Hai bảng JHU phải khớp một–một. Phép ghép trái OWID giữ các ngày trước khi có báo cáo vaccine cho Q1 và Q3.

## 3. Cách chạy

Dùng **Python 3.12**. Sau khi clone kho Git, mở terminal ở thư mục chứa `chay.py`. Ba tệp CSV đã có trong `data/raw/`. Chương trình đọc đường dẫn từ `cau_hinh.yaml` và kiểm tra cột, ngày cùng các trường bắt buộc khi nạp. Nếu thiếu tệp, thông báo lỗi sẽ liệt kê đường dẫn cần kiểm tra.

### Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
```

### Linux hoặc macOS

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
pytest -q
python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
```

Sau khi cài thư viện, có thể chạy ngoại tuyến bằng `python chay.py` trong môi trường ảo. Lệnh này mặc định chạy `tat-ca` với `cau_hinh.yaml`. Khi thành công, màn hình lần lượt hiện `[xong] nap`, `[xong] lam-sach`, `[xong] phan-tich` và `[xong] bieu-do`. Kiểm tra `ket_qua/tom_tat.json` và `ket_qua/nhat_ky.log`. Khi thay cấu hình, chạy lại `tat-ca` để đồng bộ bảng và hình.

### Các giai đoạn và notebook

| Giá trị của `--giai-doan` | Đầu vào và kết quả                                                                 |
| ------------------------------ | ---------------------------------------------------------------------------------------- |
| `nap`                        | Đọc và kiểm tra ba tệp nguồn.                                                      |
| `lam-sach`                   | Nạp lại nguồn, làm sạch và tạo hai thư mục `interim`, `processed`.          |
| `phan-tich`                  | Đọc bảng đã ghép và `kiem_toan.json` của bước làm sạch, xuất 8 bảng CSV. |
| `bieu-do`                    | Dùng cùng bảng sạch và kiểm toán để xuất 5 hình.                              |
| `tat-ca`                     | Tạo lại toàn bộ từ ba CSV, không cần mở notebook.                                |

Mở notebook trong VS Code với tiện ích Python và Jupyter, chọn kernel từ `.venv` rồi chọn **Run All**. Mỗi notebook tự đọc ba CSV và xử lý trong bộ nhớ, có thể chạy riêng ngay sau khi clone và cài thư viện. Các ô đã lưu sẵn kết quả để tiện đối chiếu.

| Thứ tự | Notebook                                                          | Nội dung                                                                                                                               |
| -------- | ----------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| 1        | [Intro_EDA_Processing.ipynb](notebooks/Intro_EDA_Processing.ipynb) | A. Nguồn dữ liệu · **B. EDA trước khi tiền xử lý** · C. Làm sạch, ghép và đối chiếu theo mã quốc gia và ngày |
| 2        | [OOP.ipynb](notebooks/OOP.ipynb)                                   | D. Sơ đồ lớp, cách nạp hai loại bảng, quan hệ giữa nhóm và quốc gia, ví dụ Việt Nam                                     |
| 3        | [Q1_Q2_Q3.ipynb](notebooks/Q1_Q2_Q3.ipynb)                         | E. Phương pháp, biểu đồ và nhận xét cho từng câu hỏi Q1–Q3                                                                 |

## 4. Cấu trúc repo

```text
MTH10605_Nhom11_COVID19_Vaccine_and_CFR/
├── README.md
├── PHAN_CONG.md
├── DUONG_DAN_KHO.txt
├── .gitattributes
├── .gitignore
├── requirements.txt
├── cau_hinh.yaml
├── chay.py
├── pytest.ini
├── data/
│   ├── raw/
│   │   ├── RAW_global_confirmed_cases.csv
│   │   ├── RAW_global_deaths.csv
│   │   └── vaccinations.csv
│   ├── external/              (tùy chọn, không cần dữ liệu bổ sung)
│   ├── interim/
│   └── processed/
├── src/covid19/
│   ├── __init__.py
│   ├── cau_hinh.py
│   ├── lop_co_so.py
│   ├── nap.py
│   ├── lam_sach.py
│   ├── phan_tich.py
│   └── bieu_do.py
├── tests/
│   ├── du_lieu_mau/
│   ├── test_nap.py
│   ├── test_lam_sach.py
│   ├── test_phan_tich.py
│   └── test_bieu_do.py
├── notebooks/
│   ├── Intro_EDA_Processing.ipynb
│   ├── OOP.ipynb
│   └── Q1_Q2_Q3.ipynb
├── ket_qua/
│   ├── bang/
│   ├── hinh/
│   ├── tom_tat.json
│   └── nhat_ky.log
└── tai_lieu/
    ├── tu_dien_du_lieu.md
    ├── BAO_CAO.pdf             (bổ sung khi nộp)
    └── SLIDE.pdf               (bổ sung khi nộp)
```

Trong `data/`, Git chỉ theo dõi ba CSV gốc. `.gitattributes` giữ nguyên ký tự xuống dòng của các tệp này trên Windows. Lệnh `python chay.py` tạo lại `data/interim/`, `data/processed/` và `ket_qua/`. Khi nộp, đặt bản báo cáo và trình chiếu tại `tai_lieu/BAO_CAO.pdf` và `tai_lieu/SLIDE.pdf`. `pytest.ini` đưa `src` vào đường dẫn tìm gói khi chạy kiểm thử tại thư mục gốc. Khi chạy trực tiếp, `chay.py` tự tìm `src/` theo vị trí của tệp, nên không cần đặt `PYTHONPATH`.

## 5. Danh sách lớp

| Tên lớp               | Tệp             | Trách nhiệm                                                                           |
| ----------------------- | ---------------- | --------------------------------------------------------------------------------------- |
| `CauHinh`             | `cau_hinh.py`  | Đọc và kiểm tra các nhóm tham số YAML.                                           |
| `NapDuLieu`           | `lop_co_so.py` | Định nghĩa giao diện nạp trừu tượng và cách đọc CSV chung.                  |
| `NapDuLieuJHU`        | `nap.py`       | Đọc lược đồ rộng và kiểm tra cột ngày JHU.                                   |
| `NapDuLieuOWID`       | `nap.py`       | Đọc dữ liệu tiêm chủng và kiểm tra cột ngày OWID.                             |
| `ChonNguon`           | `nap.py`       | Chọn lớp nạp theo tiêu đề của tệp.                                              |
| `LamSachDuLieu`       | `lam_sach.py`  | Chuẩn hóa từng bảng và ghi nhận số thao tác.                                    |
| `HopNhatDuLieu`       | `lam_sach.py`  | Đối chiếu khóa, tính biến động theo ngày và ghép hai nguồn.                 |
| `QuocGia`             | `phan_tich.py` | Tính CFR từng kỳ và tra tỷ lệ tiêm tại ngày mốc cho một nước.              |
| `NhomQuocGia`         | `phan_tich.py` | Quản lý tập đối tượng quốc gia, phân nhóm và xếp hạng.                     |
| `PhanTichCOVID`       | `phan_tich.py` | Tổng hợp số liệu của hai nhóm toàn cầu và Đông Nam Á để trả lời Q1–Q3. |
| `BieuDoCOVID`         | `bieu_do.py`   | Dùng đối tượng phân tích để xuất các biểu đồ PNG.                         |
| `DuLieuCOVIDError`    | `lop_co_so.py` | Ngoại lệ gốc của dự án.                                                           |
| `DuLieuRongError`     | `lop_co_so.py` | Báo bảng rỗng.                                                                       |
| `ThieuCotError`       | `lop_co_so.py` | Báo cột bắt buộc bị thiếu.                                                        |
| `GiaTriThieuError`    | `lop_co_so.py` | Báo giá trị thiết yếu bị khuyết.                                                 |
| `KhoaKhongHopLeError` | `lop_co_so.py` | Báo khóa trùng, lệch hoặc không ánh xạ được.                                 |
| `CauHinhError`        | `lop_co_so.py` | Báo cấu hình sai.                                                                    |

Gói `covid19` xuất đúng sáu hàm qua `__init__.py`. Các hàm `nap_du_lieu`, `lam_sach`, `thong_ke_lam_sach` làm việc với một nguồn. Các hàm `tong_hop`, `tra_loi_cau_hoi`, `ve_bieu_do` nhận bảng đã ghép. Chỉ `ve_bieu_do` ghi hình vào thư mục do người gọi truyền vào.

## 6. Xử lý dữ liệu

| Khuyết tật gặp phải                                | Cách xử lý                                                                                                                 | Lý do                                                                                           |
| ------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| 198 dòng thiếu tỉnh ở mỗi tệp JHU                | Điền 396 nhãn `Not specified`. Giữ tọa độ thiếu.                                                                    | Xóa dòng trống tên tỉnh sẽ loại cả báo cáo quốc gia.                                  |
| 60,22% dòng OWID thiếu tỷ lệ tiêm đủ liều      | Giữ thiếu. Q2 chỉ dùng báo cáo gần nhất không sau đầu tháng, tối đa 14 ngày.                                   | Điền 0 có thể đưa nhầm nước vào nhóm thấp.                                           |
| Trùng lặp                                            | Loại dòng trùng hệt, dừng nếu khóa sau chuẩn hóa vẫn trùng. Dữ liệu gốc có 0 dòng trùng.                     | Tránh cộng lặp và nhân dòng khi ghép.                                                     |
| Ngày là chuỗi, số đếm đọc thành số thực     | Chuyển ngày và 5 cột đếm, giữ thiếu bằng `Int64`. Tổng 567.713 thao tác chuẩn hóa kiểu.                       | Tính khoảng cách theo ngày lịch và giữ ý nghĩa số đếm nguyên.                       |
| Khác tên và phạm vi                                | Chuẩn hóa 9 tên trong mỗi bảng JHU, tổng 18 ô. Loại các sự kiện và tránh cộng chồng vùng.                     | Một mã phải đại diện cùng phạm vi. Để FRA và PSE ở nhóm chưa xác định trong Q2. |
| Số tích lũy giảm                                   | Giữ chênh lệch âm và đặt cờ hiệu chỉnh.                                                                             | Cắt về 0 làm sai tổng cuối kỳ.                                                             |
| 231 dòng OWID có tỷ lệ tiêm đủ liều trên 100% | Đánh dấu các dòng ngoài miền được giữ sau ghép. Q2 không dùng báo cáo ngoài miền để gán nhóm cao/thấp. | Cắt về 100% có thể làm sai phân nhóm.                                                     |
| Khóa hai nguồn không khớp                          | Đối chiếu bằng ghép ngoài rồi ghép trái một–một trên JHU.                                                        | Giữ chuỗi năm 2020 và lưu được số khóa lệch của cả hai bên.                        |

Số ô thiếu thô của ba tệp là **1.109.799**. Thống kê `gia_tri_thieu` đếm số ô được điền. Số lần chuyển kiểu gồm 2.286 tiêu đề ngày JHU, 196.246 ngày OWID và 369.181 ô đếm có giá trị. Xem `data/interim/kiem_toan.json` để đối chiếu từng nguồn.

## 7. Kết quả

Sau khi chuyển dạng và lọc giai đoạn, bảng có **210.700 dòng × 34 cột** cho 196 mã và 1.075 ngày. Có 123.866 khóa khớp, 86.834 khóa chỉ có JHU và 15.636 khóa chỉ có OWID. Ghép trái giữ đúng 210.700 dòng, trong đó 47.159 có tỷ lệ tiêm đủ liều.

| Câu hỏi | Kết quả làm tròn từ `ket_qua/tom_tat.json`                                                                                                          | Bảng đối chiếu trong `ket_qua/bang/` |
| --------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------ |
| Q1        | CFR trung bình cao nhất tháng 04/2020 (5,375%), thấp nhất tháng 10/2020 (1,662%).                                                                    | `q1_theo_thang.csv`                      |
| Q2        | Trong 17 tháng từ 08/2021 đến 12/2022, nhóm thấp (2,233%) gấp 4,24 lần nhóm cao (0,527%). Mẫu gồm 1.057 và 578 quốc gia–tháng tương ứng. | `q2_toan_ky.csv`                         |
| Q3        | Việt Nam đứng thứ 8/11 từ cao xuống thấp, CFR 0,375% so với trung bình 1,182% ở 10 nước còn lại, thấp hơn 0,808 điểm phần trăm.        | `q3_xep_hang.csv`                        |

## 8. Môi trường

Dự án sử dụng Python 3.12 và được kiểm thử trên môi trường Linux
với Python 3.12.16. Các thư viện và phiên bản tương ứng được khai báo
trong [requirements.txt](requirements.txt).

| Thư viện | Phiên bản | Mục đích sử dụng                            |
| ---------- | ----------- | ------------------------------------------------ |
| NumPy      | 2.3.5       | Tính toán số học và xử lý mảng           |
| pandas     | 2.2.3       | Làm sạch, hợp nhất và phân tích dữ liệu |
| Matplotlib | 3.10.8      | Trực quan hóa dữ liệu                        |
| PyYAML     | 6.0.3       | Đọc cấu hình dự án                         |
| pytest     | 9.0.2       | Kiểm thử mã nguồn                            |
| ipykernel  | 7.2.0       | Thực thi Jupyter Notebook                       |

Dự án sử dụng môi trường ảo `.venv` và giá trị seed cố định `20262` để hỗ trợ tính tái lập. Sau khi cài đặt đầy đủ thư viện, chương trình có thể chạy ngoại tuyến với dữ liệu có sẵn trong `data/raw/`.
