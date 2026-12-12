# Phân tích mối liên hệ giữa tiêm chủng vaccine và tỷ lệ tử vong do COVID-19 toàn cầu giai đoạn 2020–2022

Đồ án cuối kỳ học phần **MTH10605 — Python cho Khoa học Dữ liệu**, Nhóm 11 — 24KDL. Dự án sử dụng dữ liệu ca mắc, tử vong và tiêm chủng để khảo sát diễn biến tỷ lệ tử vong trên ca nhiễm (CFR), so sánh giữa các nhóm quốc gia và đặt Việt Nam trong bối cảnh Đông Nam Á.

Quy trình gồm khảo sát dữ liệu, làm sạch và hợp nhất nguồn, xây dựng mô hình hướng đối tượng, phân tích và trực quan hóa. Các notebook trình bày quá trình thực hiện; mã nguồn dùng chung được tổ chức trong `src/covid19/`.

## Thành viên

| MSSV | Họ và tên | Vai trò |
| --- | --- | --- |
| 24280058 | Vương Thành Đạt | Trưởng nhóm |
| 24280048 | Trần Nguyên Hưng | Thành viên |
| 24280106 | Phạm Phương Thảo | Thành viên |

Chi tiết phân công được cập nhật tại [PHAN_CONG.md](PHAN_CONG.md).

## Câu hỏi phân tích

**Câu hỏi trọng tâm:** Trong giai đoạn 2020–2022, CFR toàn cầu biến động như thế nào trước khi vaccine được triển khai rộng rãi, chênh lệch ra sao giữa các nhóm quốc gia có độ phủ vaccine khác nhau, và Việt Nam đứng ở đâu trong khu vực Đông Nam Á?

- **Q1:** CFR trung bình của các quốc gia biến động như thế nào theo từng tháng trong năm 2020?
- **Q2:** Trong giai đoạn 2021–2022, CFR trung bình của nhóm tiêm đủ liều cao (≥ 70%) và thấp (< 40%) chênh lệch bao nhiêu lần? Việc phân nhóm sử dụng báo cáo vaccine gần nhất trước hoặc tại đầu mỗi tháng.
- **Q3:** CFR toàn giai đoạn 2020–2022 của Việt Nam xếp thứ mấy trong 11 quốc gia Đông Nam Á và chênh lệch như thế nào so với các nước còn lại? Thứ hạng được tính từ CFR cao xuống thấp.

Đơn vị phân tích là **thực thể báo cáo cấp quốc gia × ngày**, sau đó tổng hợp theo quốc gia và kỳ phân tích. CFR trong kỳ được xác định bằng tổng biến động tử vong chia cho tổng biến động ca mắc, nhân 100; không lấy trung bình các tỷ lệ theo ngày. Phân tích tập trung vào mối liên hệ mô tả, không suy ra quan hệ nhân quả.

## Nguồn dữ liệu

| Tệp | Nguồn công bố | Nội dung |
| --- | --- | --- |
| `RAW_global_confirmed_cases.csv` | [Johns Hopkins University — Confirmed Cases](https://github.com/CSSEGISandData/COVID-19/blob/master/csse_covid_19_data/csse_covid_19_time_series/time_series_covid19_confirmed_global.csv) | Số ca mắc tích lũy theo ngày và đơn vị địa lý |
| `RAW_global_deaths.csv` | [Johns Hopkins University — Deaths](https://github.com/CSSEGISandData/COVID-19/blob/master/csse_covid_19_data/csse_covid_19_time_series/time_series_covid19_deaths_global.csv) | Số ca tử vong tích lũy theo ngày và đơn vị địa lý |
| `vaccinations.csv` | [Our World in Data — Vaccinations](https://github.com/owid/covid-19-data/blob/master/public/data/vaccinations/vaccinations.csv) | Số liều, số người tiêm và tỷ lệ tiêm chủng theo ngày |

**Bản dữ liệu dùng trong đồ án:** [Google Drive của nhóm](https://drive.google.com/drive/folders/13RXztIZERFhjdSSkkLFPuS8Kz45k3AnK?usp=sharing). Đây là nơi chia sẻ bản sao; nguồn công bố là JHU và OWID.

Ba tệp CSV được lưu trong `data/raw/`. Notebook 01 hỗ trợ tải tệp còn thiếu và kiểm tra SHA-256 theo [cau_hinh.yaml](cau_hinh.yaml). Việc tải cần Internet và quyền xem thư mục Drive; khi có đủ dữ liệu, các bước đọc và xử lý thực hiện trên tệp cục bộ. Dữ liệu RAW được giữ nguyên trong quá trình xử lý.

Mô tả thuộc tính, kiểu dữ liệu và đơn vị đo nằm trong [từ điển dữ liệu](tai_lieu/tu_dien_du_lieu.md).

## Cách chạy

### 1. Chuẩn bị môi trường

Sử dụng **Python 3.12**. Với VS Code, cài các extension **Python** và **Jupyter** của Microsoft, sau đó mở thư mục gốc của repository.

Trong terminal **Windows PowerShell**, tại thư mục chứa `requirements.txt`, chạy lần lượt:

```powershell
py -3.12 --version
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

Nếu lệnh đầu báo `No suitable Python runtime found`, cần cài Python 3.12 và mở lại terminal trước khi tiếp tục. Kết quả kiểm tra phụ thuộc mong đợi là `No broken requirements found.`.

Chỉ tạo `.venv` ở lần thiết lập đầu tiên. Nếu đã có môi trường phù hợp, sử dụng lại và cài cập nhật khi `requirements.txt` thay đổi. Các lệnh trên gọi trực tiếp Python trong môi trường nên không cần kích hoạt `Activate.ps1`. Thư mục `.venv/` đã được loại khỏi Git bằng `.gitignore`.

### 2. Chọn kernel trong VS Code

1. Mở **Command Palette** bằng `Ctrl + Shift + P`, chọn **Python: Select Interpreter** và chọn `.venv\Scripts\python.exe` của repository.
2. Mở notebook, bấm **Select Kernel → Python Environments**; nếu cần, chọn **Select Another Kernel** trước.
3. Chọn môi trường `.venv (3.12.x)` có đường dẫn `.venv\Scripts\python.exe`.
4. Chọn **Restart Kernel → Run All** để chạy các cell theo thứ tự.

Có thể kiểm tra môi trường đang được notebook sử dụng bằng:

```python
import sys
print(sys.executable)
```

Đường dẫn phải trỏ đến `.venv\Scripts\python.exe` trong repository. VS Code có thể chọn trực tiếp môi trường này, không bắt buộc đăng ký thêm kernel có tên riêng.

Nếu sử dụng JupyterLab, khởi động từ thư mục gốc bằng:

```powershell
.\.venv\Scripts\python.exe -m jupyterlab
```

### 3. Chuẩn bị dữ liệu và chạy notebook

Chạy các notebook theo thứ tự:

| Notebook | Nội dung |
| --- | --- |
| [01_Introduction.ipynb](notebooks/01_Introduction.ipynb) | Giới thiệu đề tài, tải và kiểm tra ba tệp CSV nguồn |
| [02_EDA.ipynb](notebooks/02_EDA.ipynb) | Khảo sát dữ liệu thiếu, trùng lặp, kiểu dữ liệu và khác biệt giữa các nguồn |
| [03_Preprocessing_Merge.ipynb](notebooks/03_Preprocessing_Merge.ipynb) | Làm sạch, chuẩn hóa địa lý, hợp nhất và đối chiếu dữ liệu |
| [04_OOP.ipynb](notebooks/04_OOP.ipynb) | Minh họa các lớp `QuocGia`, `NhomQuocGia`, `PhanTichCOVID` và tổng hợp CFR |

NB02 và NB03 cần đủ ba tệp CSV trong `data/raw/`. Các cell đầu notebook thiết lập thư mục làm việc và đường dẫn `src/`; cần chạy trước các cell xử lý.

Phần đối chiếu cuối NB03 cần `data/interim/kiem_toan.json`; NB04 đọc bảng sạch `data/processed/covid19_2020_2022.csv`. Sau khi có đủ dữ liệu nguồn, chạy lệnh sau tại thư mục gốc để làm sạch, hợp nhất và tạo các tệp này:

```powershell
.\.venv\Scripts\python.exe chay.py --giai-doan lam-sach
```

Nếu notebook còn ghi `--giai-doan tat-ca`, sử dụng `--giai-doan lam-sach` như trên; đây là giai đoạn hiện được hỗ trợ trong `chay.py`.

### 4. Kiểm tra giao diện package

Tại thư mục gốc, chạy:

```powershell
$env:PYTHONPATH = "$PWD\src"
.\.venv\Scripts\python.exe -c "from covid19 import nap_du_lieu, lam_sach, thong_ke_lam_sach, tong_hop; print('OK')"
```

Kết quả `OK` xác nhận bốn hàm công khai import được. `PYTHONPATH` chỉ áp dụng cho phiên terminal hiện tại; NB02–NB04 đã thiết lập đường dẫn tương ứng trong các cell đầu.

## Cấu trúc thư mục

```text
MTH10605_Nhom11_COVID19_Vaccine_and_CFR/
├── README.md
├── PHAN_CONG.md
├── requirements.txt
├── cau_hinh.yaml              # Đường dẫn, lược đồ và quy tắc xử lý
├── chay.py                    # Nạp, làm sạch và tái tạo bảng hợp nhất
├── data/
│   ├── raw/                  # Dữ liệu nguồn
│   ├── external/             # Dữ liệu bổ trợ
│   ├── interim/              # Dữ liệu trung gian và kiểm toán
│   └── processed/            # Bảng hợp nhất phục vụ phân tích
├── src/covid19/
│   ├── __init__.py           # Giao diện package
│   ├── cau_hinh.py           # Đọc và kiểm tra cấu hình
│   ├── lop_co_so.py          # Lớp nạp trừu tượng và ngoại lệ
│   ├── nap.py                # Nạp dữ liệu JHU, OWID
│   ├── lam_sach.py           # Làm sạch và hợp nhất
│   └── phan_tich.py          # Các lớp phân tích và hàm tổng hợp
├── notebooks/                # Notebook 01–04
├── tests/                    # Kiểm thử phân tích và dữ liệu mẫu
├── ket_qua/                  # Bảng và hình kết quả
└── tai_lieu/                 # Đề bài, đăng ký và từ điển dữ liệu
```

CSV nguồn, dữ liệu sinh ra và kết quả xử lý không được đưa lên Git. Mỗi thành viên tải dữ liệu và tạo môi trường riêng trên máy của mình.

## Các lớp và giao diện hiện có

| Lớp | Tệp | Trách nhiệm |
| --- | --- | --- |
| `NapDuLieu` | `lop_co_so.py` | Định nghĩa giao diện trừu tượng cho các bộ nạp |
| `NapDuLieuJHU` | `nap.py` | Đọc dữ liệu JHU dạng rộng và kiểm tra cột ngày |
| `NapDuLieuOWID` | `nap.py` | Đọc dữ liệu vaccine OWID và kiểm tra lược đồ |
| `ChonNguon` | `nap.py` | Chọn bộ nạp theo tên cột của CSV |
| `CauHinh` | `cau_hinh.py` | Đọc và kiểm tra cấu hình YAML |
| `LamSachDuLieu` | `lam_sach.py` | Làm sạch từng nguồn và thống kê thao tác xử lý |
| `HopNhatDuLieu` | `lam_sach.py` | Ghép bảng theo mã thực thể và ngày, tạo biến chênh lệch ngày |
| `QuocGia` | `phan_tich.py` | Quản lý dữ liệu một quốc gia, tính CFR và tra cứu tỷ lệ tiêm chủng |
| `NhomQuocGia` | `phan_tich.py` | Quản lý nhóm quốc gia, xếp hạng CFR và phân nhóm tiêm chủng |
| `PhanTichCOVID` | `phan_tich.py` | Điều phối nhóm toàn cầu, Đông Nam Á và cấu hình; tổng hợp dữ liệu theo các cột nhóm |

Hai lớp nạp JHU và OWID kế thừa `NapDuLieu`. Các lỗi dữ liệu được biểu diễn bằng `DuLieuCOVIDError` và các lớp ngoại lệ chuyên biệt trong `lop_co_so.py`.

Package hiện cung cấp bốn hàm: `nap_du_lieu`, `lam_sach`, `thong_ke_lam_sach` và `tong_hop`. Hàm nạp đọc dữ liệu từ tệp; các hàm còn lại xử lý bảng trong bộ nhớ. Các hàm không tự ghi tệp; hàm làm sạch tạo bảng mới và giữ nguyên đầu vào.

## Quyết định làm sạch dữ liệu

| Vấn đề | Cách xử lý | Mục đích |
| --- | --- | --- |
| Thiếu tên tỉnh/bang | Điền nhãn `Not specified` | Giữ bản ghi mà không suy đoán địa danh |
| Thiếu tọa độ hoặc chỉ số vaccine | Giữ `NaN` | Phân biệt dữ liệu thiếu với giá trị 0 |
| Bản ghi trùng | Bỏ dòng trùng hệt, kiểm tra khóa sau chuẩn hóa | Tránh cộng lặp và phát hiện khóa xung đột |
| JHU có ngày nằm ở tên cột | Chuyển từ dạng rộng sang dạng dài, chuẩn hóa ngày | Tạo bảng quốc gia–ngày |
| Kiểu số đếm OWID | Chuyển các cột đếm phù hợp sang `Int64` cho phép thiếu | Giữ đúng kiểu dữ liệu và giá trị thiếu |
| Khác tên và phạm vi địa lý | Ánh xạ theo YAML, loại thực thể ngoài phạm vi | Ghép đúng quốc gia và tránh đếm chồng |
| Số tích lũy giảm | Giữ chênh lệch âm, gắn cờ hiệu chỉnh | Bảo toàn thông tin báo cáo |
| Tỷ lệ tiêm chủng ngoài [0, 100] | Giữ giá trị gốc, gắn cờ bất thường | Không tự cắt dữ liệu về ngưỡng |
| Khóa giữa các nguồn không khớp | Kiểm tra JHU một-một, đối chiếu khóa và ghép trái với OWID | Giữ các ngày chưa có dữ liệu vaccine |

Quy tắc nằm trong [cau_hinh.yaml](cau_hinh.yaml) và [lam_sach.py](src/covid19/lam_sach.py). Các thống kê làm sạch phản ánh số thao tác xử lý, không đồng nghĩa với tổng số ô thiếu hoặc bất thường trong dữ liệu gốc.

## Phạm vi triển khai

Repository hiện có notebook 01–04, các mô-đun cấu hình, nạp, làm sạch, hợp nhất và phân tích dữ liệu. Chương trình `chay.py` hỗ trợ tái tạo bảng sạch và báo cáo kiểm toán. Ba lớp `QuocGia`, `NhomQuocGia`, `PhanTichCOVID` cùng hàm công khai `tong_hop` đã được triển khai, có kiểm thử trong `tests/test_phan_tich.py` và minh họa trong NB04.

Các phần tiếp theo gồm phân tích Q1–Q3, trực quan hóa và kiểm chứng kết quả trên dữ liệu đầy đủ.

Kết quả phân tích sẽ được bổ sung cùng notebook và đầu ra tương ứng sau khi hoàn tất triển khai, kiểm chứng.
