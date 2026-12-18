# Từ điển dữ liệu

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
| iso_code                            | object    | Mã ISO alpha-3 hoặc mã riêng `OWID_`             | Chuỗi, không thiếu                      |
| date                                | object    | Ngày báo cáo thống kê                             | YYYY-MM-DD, không thiếu                  |
| total_vaccinations                  | float64   | Số liều tích lũy                                   | Liều ≥0, NaN                             |
| people_vaccinated                   | float64   | Người tiêm ít nhất một liều                     | Người ≥0, NaN                           |
| people_fully_vaccinated             | float64   | Người hoàn thành phác đồ ban đầu              | Người ≥0, NaN                           |
| total_boosters                      | float64   | Liều ngoài phác đồ ban đầu                      | Liều ≥0, NaN                             |
| daily_vaccinations_raw              | float64   | Mức tăng liều giữa hai ngày báo cáo liên tiếp | Liều/ngày ≥0 trong tệp, NaN            |
| daily_vaccinations                  | float64   | Số liều/ngày làm mượt 7 ngày                    | Liều/ngày ≥0, NaN                       |
| total_vaccinations_per_hundred      | float64   | Tổng liều/100 dân                                   | Liều/100 dân ≥0, có thể >100, NaN     |
| people_vaccinated_per_hundred       | float64   | Người đã tiêm ≥1 liều/100 dân                  | % kỳ vọng [0,100], NaN; có ngoài miền |
| people_fully_vaccinated_per_hundred | float64   | Người tiêm đủ phác đồ ban đầu/100 dân       | % kỳ vọng [0,100], NaN; có ngoài miền |
| total_boosters_per_hundred          | float64   | Liều nhắc lại/100 dân                              | Liều/100 dân ≥0, có thể >100, NaN     |
| daily_vaccinations_per_million      | float64   | Số liều/ngày làm mượt/1 triệu dân              | Liều/ngày/triệu dân ≥0, NaN           |
| daily_people_vaccinated             | float64   | Người mới tiêm liều đầu/ngày làm mượt       | Người/ngày ≥0, NaN                     |
| daily_people_vaccinated_per_hundred | float64   | Người mới tiêm liều đầu/ngày/100 dân          | Người/ngày/100 dân ≥0, NaN            |

## 3. Bảng hợp nhất · data/processed/covid19_2020_2022.csv

**Kích thước** — 210.700 dòng, 34 cột, 196 mã và 1.075 ngày từ 22/01/2020 đến 31/12/2022. Các miền dưới đây mô tả điều kiện nghiệp vụ. Giá trị được giữ để kiểm tra dù ngoài miền được nêu rõ.

| Cột                                    | Kiểu          | Ý nghĩa hoặc cách tạo                                  | Đơn vị, miền và giá trị thiếu                                         |
| --------------------------------------- | -------------- | ----------------------------------------------------------- | ----------------------------------------------------------------------------- |
| `iso_code`                            | str            | Mã báo cáo sau khi ánh xạ địa lý JHU                | Mã ba chữ cái hoặc mã ngoại lệ như OWID_KOS, bắt buộc               |
| `country`                             | str            | Tên thực thể chuẩn hóa theo YAML                       | Tên quốc gia hoặc thực thể, bắt buộc                                   |
| `reporting_units`                     | int64          | Số đơn vị JHU được cộng cho một mã                | Số nguyên ≥ 1, quan sát từ 1 đến 32                                    |
| `Lat`                                 | float64        | Vĩ độ nếu chỉ có một đơn vị                       | Độ từ −90 đến 90, trống nếu thiếu hoặc đã gộp nhiều đơn vị   |
| `Long`                                | float64        | Kinh độ nếu chỉ có một đơn vị                      | Độ từ −180 đến 180, trống nếu thiếu hoặc đã gộp nhiều đơn vị |
| `date`                                | datetime64[ns] | Ngày báo cáo của JHU sau chuyển dạng                  | Ngày lịch trong kỳ, bắt buộc                                             |
| `confirmed_cases`                     | int64          | Ca mắc tích lũy đến ngày hiện tại                   | Số ca ≥ 0                                                                   |
| `deaths`                              | int64          | Tử vong tích lũy đến ngày hiện tại                  | Số người ≥ 0                                                              |
| `new_cases`                           | int64          | Chênh lệch ca mắc theo ngày trong cùng mã             | Ca, có thể âm khi hiệu chỉnh, ngày đầu dùng tồn đầu kỳ           |
| `new_deaths`                          | int64          | Chênh lệch tử vong theo ngày trong cùng mã            | Người, có thể âm khi hiệu chỉnh, ngày đầu dùng tồn đầu kỳ      |
| `initial_stock_flag`                  | bool           | Đánh dấu dòng đầu chuỗi gốc trước lọc thời gian | True nếu dùng tồn đầu kỳ, ngược lại False                            |
| `case_revision_flag`                  | bool           | Đánh dấu số ca tích lũy giảm                         | True khi new_cases < 0, ngược lại False                                    |
| `death_revision_flag`                 | bool           | Đánh dấu số tử vong tích lũy giảm                   | True khi new_deaths < 0, ngược lại False                                   |
| `location`                            | str            | Tên đơn vị do OWID công bố                            | Chuỗi hoặc trống khi không có dòng OWID                                 |
| `total_vaccinations`                  | Int64          | Số liều tích lũy                                        | Liều ≥0, NaN                                                                |
| `people_vaccinated`                   | Int64          | Người tiêm ít nhất một liều                          | Người ≥0, NaN                                                              |
| `people_fully_vaccinated`             | Int64          | Người hoàn thành phác đồ ban đầu                   | Người ≥0, NaN                                                              |
| `total_boosters`                      | Int64          | Liều ngoài phác đồ ban đầu                           | Liều ≥0, NaN                                                                |
| `daily_vaccinations_raw`              | Int64          | Mức tăng liều giữa hai ngày báo cáo liên tiếp      | Liều/ngày ≥0 trong tệp, NaN                                               |
| `daily_vaccinations`                  | float64        | Số liều/ngày làm mượt 7 ngày                         | Liều/ngày ≥0, NaN                                                          |
| `total_vaccinations_per_hundred`      | float64        | Tổng liều/100 dân                                        | Liều/100 dân ≥0, có thể >100, NaN                                        |
| `people_vaccinated_per_hundred`       | float64        | Người đã tiêm ≥1 liều/100 dân                       | % kỳ vọng [0,100], NaN; có ngoài miền                                    |
| `people_fully_vaccinated_per_hundred` | float64        | Người tiêm đủ phác đồ ban đầu/100 dân            | % kỳ vọng [0,100], NaN; có ngoài miền                                    |
| `total_boosters_per_hundred`          | float64        | Liều nhắc lại/100 dân                                   | Liều/100 dân ≥0, có thể >100, NaN                                        |
| `daily_vaccinations_per_million`      | float64        | Số liều/ngày làm mượt/1 triệu dân                   | Liều/ngày/triệu dân ≥0, NaN                                              |
| `daily_people_vaccinated`             | float64        | Người mới tiêm liều đầu/ngày làm mượt            | Người/ngày ≥0, NaN                                                        |
| `daily_people_vaccinated_per_hundred` | float64        | Người mới tiêm liều đầu/ngày/100 dân               | Người/ngày/100 dân ≥0, NaN                                               |
| `vaccination_row_present`             | bool           | Có bản ghi OWID trùng mã và ngày                      | True hoặc False, kể cả khi tỷ lệ tiêm bị thiếu                        |
| `coverage_out_of_range`               | bool           | Cờ bất thường của tỷ lệ tiêm đủ liều             | True nếu có số liệu ngoài [0, 100], ngược lại False                   |
| `vaccination_rate`                    | float64        | Bản sao people_fully_vaccinated_per_hundred dùng trong Q2 | %, kỳ vọng [0, 100], giữ thiếu và giá trị ngoài miền                 |
| `vaccination_observed`                | bool           | Có giá trị vaccination_rate                              | True nếu tỷ lệ có số, kể cả ngoài miền, ngược lại False           |
| `year`                                | int32          | Năm trích từ date                                        | Năm 2020–2022                                                               |
| `month`                               | int32          | Tháng trích từ date                                      | Số nguyên 1–12                                                             |
| `region`                              | str            | Phân vùng theo danh sách mã trong YAML                  | Southeast Asia hoặc Other                                                    |

## 4. Đọc thống kê làm sạch và ghép

| Tệp trung gian                             | Cột bổ sung hoặc nội dung                                                                                           |
| ------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| `cases_dia_ly.csv`, `deaths_dia_ly.csv` | `decision` là lý do giữ hoặc loại đơn vị. Mã rỗng đánh dấu dòng bị loại trước khi tổng hợp.       |
| `cases_clean.csv`, `deaths_clean.csv`   | `cumulative` là số nguyên tích lũy theo mỗi mã và ngày, đơn vị là ca mắc hoặc người tử vong.        |
| `vaccinations_clean.csv`                  | Các cột OWID sau chuyển kiểu, loại đơn vị tổng hợp và bổ sung hai cờ có báo cáo và ngoài miền.       |
| `khoa_khong_khop.csv`                     | `_merge` nhận `left_only` hoặc `right_only`. `so_khoa` đếm ngày chỉ xuất hiện ở một nguồn theo mã.  |
| `kiem_toan.json`                          | Số dòng thô, số dòng sau ghép, bốn số đếm làm sạch, phân rã theo nguồn và kết quả đối chiếu khóa. |

`gia_tri_thieu` đếm ô đã điền nhãn. `ban_ghi_trung` đếm dòng trùng hệt bỏ trước khi chuẩn hóa. `kieu_sai` đếm các thao tác chuyển kiểu, bao gồm mỗi tiêu đề ngày JHU một lần. `danh_muc_chuan_hoa` đếm các ô đổi tên hoặc mã. Đếm thao tác theo từng nguồn, không so trực tiếp tổng dòng thô với số quốc gia–ngày sau chuyển dạng.

## 5. Bảng kết quả trong ket_qua/bang/

### Đại lượng chung

| Cột                      | Diễn giải                                                                                                                                        |
| ------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| `period`                | Ngày đầu tháng hoặc đầu năm dùng làm nhãn kỳ, kể cả khi chuỗi bắt đầu giữa kỳ.                                                 |
| `cases`, `deaths`     | Tổng biến động ca mắc và tử vong trong kỳ. Khác với `deaths` tích lũy trong bảng theo ngày.                                        |
| `observed_days`         | Số ngày quan sát của nước trong kỳ, số nguyên dương.                                                                                    |
| `cfr`                   | 100 × deaths / cases trong kỳ, đơn vị %. Trống nếu mẫu số không dương hoặc tử vong âm. Có thể vượt 100% do ghi nhận khác kỳ. |
| `iso_code`, `country` | Mã và tên thực thể tương ứng với bảng sau ghép.                                                                                         |

### Q1 · q1_quoc_gia_thang.csv và q1_theo_thang.csv

- `countries_total`, `countries_valid` và `countries_invalid` đếm tổng số nước, số nước có CFR và số nước thiếu CFR hợp lệ theo tháng.
- `mean_cfr`, `median_cfr` và `max_cfr` là trung bình, trung vị và giá trị lớn nhất trong tập nước hợp lệ, đơn vị %.
- `pooled_cfr` là 100 lần tổng tử vong chia tổng ca mắc của cùng tập nước hợp lệ, đơn vị %.

### Q2 · q2_quoc_gia_thang.csv, q2_theo_thang.csv, q2_toan_ky.csv và q2_do_nhay.csv

| Cột                                                         | Diễn giải                                                                                                                                                          |
| ------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `rate`, `report_date`, `age_days`                      | Tỷ lệ tiêm đủ liều (%), ngày báo cáo có tỷ lệ gần nhất không sau đầu tháng, độ cũ tính bằng ngày lịch. Trống nếu chưa có báo cáo.     |
| `status`                                                   | `valid` hợp lệ, `no_report` chưa có báo cáo, `stale` quá cũ, `out_of_range` ngoài miền hoặc `scope_uncertain` chưa chắc cùng phạm vi.       |
| `group`                                                    | `high`, `low`, `middle` hoặc `unknown`. Mốc 40% thuộc nhóm giữa, 70% thuộc nhóm cao ở cấu hình mặc định.                                        |
| `high_assigned`, `low_assigned`, `middle`, `unknown` | Số quốc gia trong từng nhóm trước khi xét CFR hợp lệ.                                                                                                       |
| `high_valid`, `low_valid`                                | Số nước có CFR xác định của từng nhóm trong tháng.                                                                                                        |
| `comparable`                                               | True khi cả hai nhóm có ít nhất một CFR hợp lệ.                                                                                                              |
| `common_months`                                            | Số tháng thỏa điều kiện so sánh.                                                                                                                              |
| `high_country_months`, `low_country_months`              | Số quan sát quốc gia–tháng đưa vào từng trung bình toàn kỳ.                                                                                              |
| `high_countries`, `low_countries`                        | Số mã phân biệt trong từng nhóm. Một nước có thể đổi nhóm.                                                                                             |
| `high_mean_cfr`, `low_mean_cfr`                          | CFR trung bình từng nhóm trong tháng hoặc trên toàn bộ quốc gia–tháng so sánh được, đơn vị %.                                                      |
| `ratio_low_high`                                           | Trung bình thấp chia trung bình cao, đơn vị lần. Trống nếu thiếu nhóm hoặc mẫu số bằng 0.                                                             |
| `max_age_days`                                             | Giới hạn độ cũ cho từng lần kiểm tra độ nhạy, đơn vị ngày.                                                                                            |
| `ratio_without_observation`                                | Tỷ số sau khi bỏ riêng quan sát trong `tiem_chung.thu_loai`. Trống nếu quan sát vốn không thuộc mẫu nhóm thấp hoặc không còn tỷ số xác định. |

### Q3 · q3_xep_hang.csv và q3_theo_nam.csv

`rank` là thứ hạng giảm dần theo CFR, đồng hạng lấy hạng nhỏ nhất. `difference_vs_vn_pp` bằng CFR nước đang xét trừ CFR Việt Nam, đơn vị điểm phần trăm. `ratio_vs_vn` là số lần so với Việt Nam, trống khi CFR Việt Nam bằng 0 hoặc không xác định.

Trong `tom_tat.json`, `q3_chenh_lech_vn_vs_con_lai_pp` dùng chiều Việt Nam trừ trung bình các nước còn lại. Giá trị âm nghĩa là CFR Việt Nam thấp hơn trung bình này. Nơi tỷ lệ không xác định, JSON dùng `null`.
