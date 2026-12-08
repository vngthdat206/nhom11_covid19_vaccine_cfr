# Từ điển dữ liệu

Từ điển nhóm soạn mô tả chi tiết:

- Kiểu dữ kiệu (có được khi dùng .dtype())
- Ý nghĩa: nội dung của thuộc tính
- Đơn vị: độ do của thuộc tính và miền giá trị của thuộc tính được nhắc đến

## 1. JHU – hai bảng RAW

| Cột (hoặc nhóm cột)                | Kiểu khi đọc | Ý nghĩa                                                                                        | Đơn vị, miền                              |
| -------------------------------------- | --------------- | ------------------------------------------------------------------------------------------------ | --------------------------------------------- |
| Country/Region                         | object          | Tên đơn vị báo cáo cấp quốc gia/khu vực, có cả tàu/sự kiện                         | Chuỗi không thiếu                          |
| Province/State                         | object          | Đơn vị địa lý chi tiết hoặc nhóm báo cáo                                              | Chuỗi/NaN                                    |
| Lat                                    | float64         | Vĩ độ đơn vị báo cáo                                                                     | Độ [-90,90], NaN; (0,0) có thể giữ chỗ  |
| Long                                   | float64         | Kinh độ đơn vị báo cáo                                                                    | Độ [-180,180], NaN                          |
| 1/22/20…3/9/23 (toàn bộ 1.143 cột) | int64           | Số ca nhiễm tích lũy (Cases), hoặc tử vong tích lũy (Deaths) tại ngày trong tiêu đề | Ca/người, số nguyên ≥0; tên cột M/D/YY |

## 2. OWID – vaccinations.csv

| Cột                                | Kiểu RAW | Ý nghĩa                                              | Đơn vị / miền                          |
| ----------------------------------- | --------- | ------------------------------------------------------ | ------------------------------------------ |
| location                            | object    | Tên thực thể báo cáo, có nhóm tổng hợp        | Chuỗi, không thiếu                      |
| iso_code                            | object    | Mã ISO alpha-3 hoặc mã riêng OWID_                 | Chuỗi, không thiếu                      |
| date                                | object    | Ngày báo cáo thống kê                             | YYYY-MM-DD, không thiếu                  |
| total_vaccinations                  | float64   | Số liều tích lũy                                   | Liều ≥0, NaN                             |
| people_vaccinated                   | float64   | Người tiêm ít nhất một liều                     | Người ≥0, NaN                           |
| people_fully_vaccinated             | float64   | Người hoàn thành phác đồ ban đầu              | Người ≥0, NaN                           |
| total_boosters                      | float64   | Liều ngoài phác đồ ban đầu                      | Liều ≥0, NaN                             |
| daily_vaccinations_raw              | float64   | Mức tăng liều giữa hai ngày báo cáo liên tiếp | Liều/ngày ≥0 trong file, NaN            |
| daily_vaccinations                  | float64   | Số liều/ngày làm mượt 7 ngày                    | Liều/ngày ≥0, NaN                       |
| total_vaccinations_per_hundred      | float64   | Tổng liều/100 dân                                   | Liều/100 dân ≥0, có thể >100, NaN     |
| people_vaccinated_per_hundred       | float64   | Người đã tiêm ≥1 liều/100 dân                  | % kỳ vọng [0,100], NaN; có ngoài miền |
| people_fully_vaccinated_per_hundred | float64   | Người tiêm đủ phác đồ ban đầu/100 dân       | % kỳ vọng [0,100], NaN; có ngoài miền |
| total_boosters_per_hundred          | float64   | Liều nhắc lại/100 dân                              | Liều/100 dân ≥0, có thể >100, NaN     |
| daily_vaccinations_per_million      | float64   | Số liều/ngày làm mượt/1 triệu dân              | Liều/ngày/triệu dân ≥0, NaN           |
| daily_people_vaccinated             | float64   | Người mới tiêm liều đầu/ngày làm mượt       | Người/ngày ≥0, NaN                     |
| daily_people_vaccinated_per_hundred | float64   | Người mới tiêm liều đầu/ngày/100 dân          | Người/ngày/100 dân ≥0, NaN            |

## 3. Bảng trung gian

- `cases_clean.csv`, `deaths_clean.csv`: `iso_code`, `country`, `reporting_units`, `Lat`, `Long`, `date`, `cumulative`. `cumulative` là số ca tích lũy tương ứng nguồn, số nguyên ≥0; `reporting_units` số đơn vị nguồn được cộng, nguyên ≥1. Tọa độ để NaN khi tổng hợp nhiều dòng.
- `vaccinations_clean.csv`: 16 cột OWID cùng `vaccination_row_present` (True) và `coverage_out_of_range` (bool). Loại nhóm tổng hợp/subnational không dùng.
- `cases_dia_ly.csv`, `deaths_dia_ly.csv`: metadata 4 cột JHU gốc (Province/State trống thay `Not specified`), `country`, `iso_code`, `decision` (lý do chọn/loại; mã trống nếu loại). Không là dữ liệu mới từ nguồn ngoài.
- `khoa_khong_khop.csv`: `iso_code`, `_merge` (left_only/right_only), `so_khoa` (số cặp mã-ngày không khớp, nguyên ≥1). `kiem_toan.json` ghi số dòng vào/ra và thao tác.

## 4. Bảng processed – covid19_2020_2022.csv (34 cột)

Khóa: (`iso_code`, `date`) duy nhất. Mỗi bản ghi là một đơn vị báo cáo cấp quốc gia–ngày trong phạm vi địa lý đã chọn. Từ 22/01/2020 đến 31/12/2022 với cấu hình mặc định.

| Cột | Ý nghĩa | Kiểu logic / miền |
|---|---|---|
| iso_code | Mã đã ánh xạ | str, không thiếu |
| country | Tên chuẩn | str, không thiếu |
| reporting_units | Số đơn vị JHU nội địa được cộng | int ≥1 |
| Lat | Vĩ độ đại diện nếu chỉ một đơn vị | float [-90,90]/NaN |
| Long | Kinh độ đại diện nếu chỉ một đơn vị | float [-180,180]/NaN |
| date | Ngày quan sát | datetime, không thiếu |
| confirmed_cases | Số ca nhiễm tích lũy | int ≥0 |
| deaths | Số tử vong tích lũy | int ≥0 |
| new_cases | Chênh lệch ca nhiễm tích lũy theo ngày; có hiệu chỉnh âm | int có dấu, ca; ngày đầu là tồn |
| new_deaths | Chênh lệch tử vong tích lũy theo ngày; có hiệu chỉnh âm | int có dấu, người; ngày đầu là tồn |
| initial_stock_flag | Đánh dấu ngày đầu chuỗi dữ liệu JHU | bool |
| case_revision_flag | new_cases <0 | bool |
| death_revision_flag | new_deaths <0 | bool |
| location | Tên gốc OWID cùng ngày (nếu khớp) | str/NaN |
| total_vaccinations | Tổng liều cùng ngày | nullable int ≥0/NaN |
| people_vaccinated | Người tiêm ≥1 liều | nullable int ≥0/NaN |
| people_fully_vaccinated | Người tiêm đủ phác đồ | nullable int ≥0/NaN |
| total_boosters | Liều nhắc lại | nullable int ≥0/NaN |
| daily_vaccinations_raw | Mức tăng liều báo cáo liên tiếp | nullable int ≥0/NaN |
| daily_vaccinations | Liều/ngày làm mượt | float ≥0/NaN |
| total_vaccinations_per_hundred | Tổng liều/100 dân | float ≥0/NaN, có thể >100 |
| people_vaccinated_per_hundred | Người tiêm ≥1 liều/100 dân | float %, kỳ vọng [0,100]/NaN |
| people_fully_vaccinated_per_hundred | Người tiêm đủ liều/100 dân | float %, kỳ vọng [0,100]/NaN |
| total_boosters_per_hundred | Liều nhắc lại/100 dân | float ≥0/NaN |
| daily_vaccinations_per_million | Liều/ngày làm mượt/triệu dân | float ≥0/NaN |
| daily_people_vaccinated | Người mới tiêm liều đầu/ngày làm mượt | float ≥0/NaN |
| daily_people_vaccinated_per_hundred | Người mới tiêm liều đầu/ngày/100 dân | float ≥0/NaN |
| vaccination_row_present | Có bản ghi OWID cùng ngày | bool |
| coverage_out_of_range | Coverage quan sát ngoài [0,100] | bool |
| vaccination_rate | Bản sao tỷ lệ đủ phác đồ trên 100 dân cùng ngày, không điền | float %/NaN; có ngoài miền |
| vaccination_observed | Coverage có giá trị cùng ngày | bool |
| year | Năm | int |
| month | Tháng | int [1,12] |
| region | Southeast Asia hoặc Other, phục vụ Q3 | str |