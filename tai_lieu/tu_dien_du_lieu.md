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
