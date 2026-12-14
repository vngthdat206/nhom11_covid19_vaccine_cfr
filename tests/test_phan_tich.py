"""Kiểm thử các lớp phân tích dữ liệu COVID-19."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from covid19.lop_co_so import (
    DuLieuCOVIDError,
    DuLieuRongError,
    GiaTriThieuError,
    KhoaKhongHopLeError,
    ThieuCotError,
)

from covid19 import tong_hop
from covid19.cau_hinh import CauHinh
from covid19.phan_tich import NhomQuocGia, PhanTichCOVID, QuocGia

@pytest.fixture
def mau_sach() -> pd.DataFrame:
    """Đọc bảng dữ liệu mẫu phục vụ kiểm thử."""
    duong_dan = (
        Path(__file__).parent
        / "du_lieu_mau"
        / "processed.csv"
    )

    return pd.read_csv(
        duong_dan,
        parse_dates=["date"],
    )


@pytest.fixture
def mau_viet_nam(mau_sach) -> pd.DataFrame:
    """Lấy các bản ghi Việt Nam từ bảng dữ liệu mẫu."""
    return mau_sach.loc[
        mau_sach["iso_code"] == "VNM"
    ].copy()

def test_quoc_gia_hop_le(mau_viet_nam):
    """Kiểm tra thông tin khi khởi tạo quốc gia hợp lệ."""
    q = QuocGia(mau_viet_nam)

    assert q.ten == "Vietnam"
    assert q.iso_code == "VNM"
    assert q.khu_vuc == "Other"
    assert pd.isna(q.vi_do)
    assert pd.isna(q.kinh_do)


def test_phuong_thuc_dac_biet(mau_viet_nam):
    """Kiểm tra repr, len và property của quốc gia."""
    q = QuocGia(mau_viet_nam)

    assert repr(q) == "QuocGia('Vietnam', 'VNM', 4 ngay)"
    assert len(q) == 4
    assert q.so_ngay_quan_sat == 4

def test_quoc_gia_bang_rong(mau_sach):
    """Không cho phép khởi tạo từ bảng rỗng."""
    with pytest.raises(DuLieuRongError):
        QuocGia(mau_sach.iloc[:0])


def test_quoc_gia_thieu_cot(mau_viet_nam):
    """Không cho phép thiếu cột bắt buộc."""
    bang_loi = mau_viet_nam.drop(columns=["new_cases"])

    with pytest.raises(ThieuCotError):
        QuocGia(bang_loi)


def test_quoc_gia_nhieu_ma(mau_sach):
    """Một đối tượng không được chứa nhiều mã quốc gia."""
    with pytest.raises(KhoaKhongHopLeError):
        QuocGia(mau_sach)


def test_quoc_gia_trung_ngay(mau_viet_nam):
    """Không cho phép hai bản ghi của cùng một ngày."""
    bang_loi = pd.concat(
        [mau_viet_nam, mau_viet_nam.iloc[:1]],
        ignore_index=True,
    )

    with pytest.raises(KhoaKhongHopLeError):
        QuocGia(bang_loi)


def test_quoc_gia_thieu_gia_tri(mau_viet_nam):
    """Không cho phép thiếu giá trị trong cột bắt buộc."""
    bang_loi = mau_viet_nam.copy()
    bang_loi.loc[bang_loi.index[0], "iso_code"] = None

    with pytest.raises(GiaTriThieuError):
        QuocGia(bang_loi)


def test_quoc_gia_ngay_khong_hop_le(mau_viet_nam):
    """Không cho phép ngày báo cáo không hợp lệ."""
    bang_loi = mau_viet_nam.copy()
    bang_loi["date"] = bang_loi["date"].astype(str)
    bang_loi.loc[bang_loi.index[0], "date"] = "khong-phai-ngay"

    with pytest.raises(DuLieuCOVIDError):
        QuocGia(bang_loi)

def test_quoc_gia_sap_xep_ngay(mau_viet_nam):
    """Dữ liệu nội bộ phải được sắp xếp theo ngày tăng dần."""
    bang_dao_nguoc = mau_viet_nam.sort_values(
        "date",
        ascending=False,
    )

    q = QuocGia(bang_dao_nguoc)

    assert q._du_lieu["date"].is_monotonic_increasing
    assert q._du_lieu.index.tolist() == [0, 1, 2, 3]


def test_quoc_gia_khong_sua_du_lieu_goc(mau_viet_nam):
    """Khởi tạo quốc gia không được thay đổi DataFrame gốc."""
    bang_goc = mau_viet_nam.sort_values(
        "date",
        ascending=False,
    )
    ban_sao = bang_goc.copy()

    q = QuocGia(bang_goc)

    pd.testing.assert_frame_equal(bang_goc, ban_sao)

    bang_goc.loc[:, "new_cases"] = 999

    assert q._du_lieu["new_cases"].tolist() == [
        100, 100, 100, 100
    ]

def test_tinh_ty_le_hop_le():
    """Kiểm tra công thức CFR với dữ liệu hợp lệ."""
    assert QuocGia.tinh_ty_le(20, 1000) == 2.0
    assert QuocGia.tinh_ty_le(0, 100) == 0.0
    assert QuocGia.tinh_ty_le(1, 3) == pytest.approx(100 / 3)


def test_tinh_ty_le_khong_xac_dinh():
    """Trả về NaN khi không đủ điều kiện tính CFR."""
    cac_truong_hop = [
        (0, 0),
        (5, 0),
        (-5, 100),
        (5, -100),
        (np.nan, 100),
        (5, np.nan),
    ]

    for tu_vong, ca_mac in cac_truong_hop:
        assert pd.isna(
            QuocGia.tinh_ty_le(tu_vong, ca_mac)
        )

def test_lay_du_lieu_theo_khoang(mau_viet_nam):
    """Kiểm tra các cách lọc và hai mốc ngày bao gồm."""
    q = QuocGia(mau_viet_nam)

    assert len(q.lay_du_lieu()) == 4
    assert len(q.lay_du_lieu("2021-01-01")) == 3
    assert len(q.lay_du_lieu(ket_thuc="2021-01-01")) == 2

    bang = q.lay_du_lieu("2021-01-01", "2021-01-02")

    assert bang["date"].tolist() == [
        pd.Timestamp("2021-01-01"),
        pd.Timestamp("2021-01-02"),
    ]

    assert len(
        q.lay_du_lieu("2021-01-02", "2021-01-02")
    ) == 1

    assert q.lay_du_lieu(
        "2022-01-01", "2022-12-31"
    ).empty


def test_lay_du_lieu_khoang_dao_nguoc(mau_viet_nam):
    """Không chấp nhận ngày bắt đầu sau ngày kết thúc."""
    q = QuocGia(mau_viet_nam)

    with pytest.raises(DuLieuCOVIDError):
        q.lay_du_lieu("2021-02-01", "2021-01-01")


def test_lay_du_lieu_moc_ngay_khong_hop_le(mau_viet_nam):
    """Không chấp nhận mốc ngày sai định dạng hoặc NaT."""
    q = QuocGia(mau_viet_nam)

    with pytest.raises(DuLieuCOVIDError):
        q.lay_du_lieu("khong-phai-ngay")

    with pytest.raises(DuLieuCOVIDError):
        q.lay_du_lieu(ket_thuc="khong-phai-ngay")

    with pytest.raises(DuLieuCOVIDError):
        q.lay_du_lieu(pd.NaT)

    with pytest.raises(DuLieuCOVIDError):
        q.lay_du_lieu(ket_thuc=pd.NaT)


def test_lay_du_lieu_tra_ve_ban_sao(mau_viet_nam):
    """Thay đổi bảng trả về không làm đổi dữ liệu nội bộ."""
    q = QuocGia(mau_viet_nam)

    bang = q.lay_du_lieu()
    bang.loc[:, "new_cases"] = 999

    assert q.lay_du_lieu()["new_cases"].tolist() == [
        100, 100, 100, 100
    ]

def test_tong_ca_mac_va_tu_vong(mau_viet_nam):
    """Kiểm tra tổng ca mắc và tử vong theo khoảng ngày."""
    q = QuocGia(mau_viet_nam)

    assert q.tong_ca_mac() == 400
    assert q.tong_tu_vong() == 4

    assert q.tong_ca_mac(
        "2021-01-01", "2021-01-31"
    ) == 200

    assert q.tong_tu_vong(
        "2021-01-01", "2021-01-31"
    ) == 2


def test_tinh_cfr_theo_khoang(mau_sach):
    """Kiểm tra CFR theo kỳ của ba quốc gia."""
    ket_qua_mong_doi = {
        "VNM": 1.0,
        "THA": 4.0,
        "SGP": 2.0,
    }

    for ma, cfr in ket_qua_mong_doi.items():
        q = QuocGia(
            mau_sach.loc[mau_sach["iso_code"] == ma]
        )

        assert q.tinh_cfr(
            "2021-01-01", "2021-01-31"
        ) == pytest.approx(cfr)


def test_khoang_khong_co_du_lieu(mau_viet_nam):
    """Không có bản ghi phải trả về NaN thay vì 0."""
    q = QuocGia(mau_viet_nam)

    bat_dau = "2022-01-01"
    ket_thuc = "2022-12-31"

    assert pd.isna(q.tong_ca_mac(bat_dau, ket_thuc))
    assert pd.isna(q.tong_tu_vong(bat_dau, ket_thuc))
    assert pd.isna(q.tinh_cfr(bat_dau, ket_thuc))


def test_cfr_mau_so_bang_khong(mau_viet_nam):
    """CFR không xác định khi tổng ca mắc bằng 0."""
    bang = mau_viet_nam.copy()
    bang.loc[:, "new_cases"] = 0

    q = QuocGia(bang)

    assert q.tong_ca_mac() == 0
    assert q.tong_tu_vong() == 4
    assert pd.isna(q.tinh_cfr())

def test_cfr_tich_luy_cuoi_ky(mau_viet_nam):
    """CFR tích lũy phải lấy số liệu tại dòng cuối."""
    bang = mau_viet_nam.copy()

    bang.loc[:, "confirmed_cases"] = [
        1000, 1100, 1200, 1300
    ]

    bang.loc[:, "deaths"] = [
        50, 51, 52, 53
    ]

    q = QuocGia(bang)

    assert q.tinh_cfr() == pytest.approx(1.0)

    assert q.cfr_tich_luy_cuoi_ky == pytest.approx(
        53 / 1300 * 100
    )

    assert q.cfr_tich_luy_cuoi_ky != pytest.approx(
        q.tinh_cfr()
    )

def test_cfr_khong_lay_trung_binh_theo_ngay(mau_viet_nam):
    """CFR theo kỳ phải bằng tỷ lệ giữa hai tổng."""
    bang = mau_viet_nam.iloc[:2].copy()

    bang.loc[:, "new_cases"] = [10, 990]
    bang.loc[:, "new_deaths"] = [1, 9]

    q = QuocGia(bang)

    assert q.tong_ca_mac() == 1000
    assert q.tong_tu_vong() == 10

    assert q.tinh_cfr() == pytest.approx(1.0)

def test_cfr_theo_thang(mau_viet_nam):
    """Kiểm tra bảng tổng hợp CFR theo từng tháng."""
    q = QuocGia(mau_viet_nam)
    bang = q.cfr_theo_thang()

    assert bang.columns.tolist() == [
        "period",
        "cases",
        "deaths",
        "observed_days",
        "cfr",
        "iso_code",
        "country",
    ]

    assert bang["period"].tolist() == [
        pd.Timestamp("2020-01-01"),
        pd.Timestamp("2021-01-01"),
        pd.Timestamp("2021-02-01"),
    ]

    assert bang["cases"].tolist() == [100, 200, 100]
    assert bang["deaths"].tolist() == [1, 2, 1]
    assert bang["observed_days"].tolist() == [1, 2, 1]

    assert bang["cfr"].tolist() == pytest.approx([
        1.0, 1.0, 1.0
    ])

    assert bang["iso_code"].tolist() == ["VNM"] * 3
    assert bang["country"].tolist() == ["Vietnam"] * 3


def test_cfr_theo_thang_loc_nam(mau_viet_nam):
    """Kiểm tra chỉ lấy các tháng thuộc năm được chọn."""
    q = QuocGia(mau_viet_nam)

    bang_2020 = q.cfr_theo_thang(2020)
    bang_2021 = q.cfr_theo_thang(2021)

    assert len(bang_2020) == 1
    assert len(bang_2021) == 2

    assert bang_2020["period"].dt.year.tolist() == [2020]

    assert bang_2021["period"].tolist() == [
        pd.Timestamp("2021-01-01"),
        pd.Timestamp("2021-02-01"),
    ]

    assert bang_2021["cases"].tolist() == [200, 100]
    assert bang_2021["deaths"].tolist() == [2, 1]


def test_cfr_theo_thang_nam_khong_co_du_lieu(mau_viet_nam):
    """Năm không có bản ghi phải trả về bảng rỗng."""
    q = QuocGia(mau_viet_nam)

    bang = q.cfr_theo_thang(2022)

    assert bang.empty

    assert bang.columns.tolist() == (
        q.cfr_theo_thang().columns.tolist()
    )

def test_cfr_theo_nam(mau_viet_nam):
    """Kiểm tra bảng tổng hợp CFR theo từng năm."""
    q = QuocGia(mau_viet_nam)
    bang = q.cfr_theo_nam()

    assert bang["period"].tolist() == [
        pd.Timestamp("2020-01-01"),
        pd.Timestamp("2021-01-01"),
    ]

    assert bang["cases"].tolist() == [100, 300]
    assert bang["deaths"].tolist() == [1, 3]
    assert bang["observed_days"].tolist() == [1, 3]
    assert bang["cfr"].tolist() == pytest.approx([1.0, 1.0])

    assert bang["iso_code"].tolist() == ["VNM", "VNM"]
    assert bang["country"].tolist() == ["Vietnam", "Vietnam"]


def test_cfr_theo_ky_bao_toan_du_lieu(mau_sach):
    """Tổng hợp tháng và năm phải bảo toàn số liệu gốc."""
    for ma in ["VNM", "THA", "SGP"]:
        q = QuocGia(
            mau_sach.loc[mau_sach["iso_code"] == ma]
        )

        thang = q.cfr_theo_thang()
        nam = q.cfr_theo_nam()

        assert thang["cases"].sum() == q.tong_ca_mac()
        assert nam["cases"].sum() == q.tong_ca_mac()

        assert thang["deaths"].sum() == q.tong_tu_vong()
        assert nam["deaths"].sum() == q.tong_tu_vong()

        assert thang["observed_days"].sum() == len(q)
        assert nam["observed_days"].sum() == len(q)


def test_cfr_theo_ky_nhat_quan(mau_viet_nam):
    """Tổng các tháng phải khớp với kết quả của năm."""
    q = QuocGia(mau_viet_nam)

    thang = q.cfr_theo_thang(2021)

    nam = q.cfr_theo_nam().set_index("period")

    dong = nam.loc[pd.Timestamp("2021-01-01")]

    assert thang["cases"].sum() == dong["cases"]
    assert thang["deaths"].sum() == dong["deaths"]

    assert thang["observed_days"].sum() == dong[
        "observed_days"
    ]

    assert dong["cfr"] == pytest.approx(
        q.tinh_cfr("2021-01-01", "2021-12-31")
    )

def test_cfr_theo_ky_mau_so_bang_khong(mau_viet_nam):
    """CFR phải là NaN khi tổng ca mắc của kỳ bằng 0."""
    bang = mau_viet_nam.copy()

    dieu_kien = (
        bang["date"].dt.to_period("M")
        == pd.Period("2021-01", freq="M")
    )

    bang.loc[dieu_kien, "new_cases"] = 0

    q = QuocGia(bang)

    thang = q.cfr_theo_thang().set_index("period")

    dong = thang.loc[pd.Timestamp("2021-01-01")]

    assert dong["cases"] == 0
    assert dong["deaths"] == 2
    assert dong["observed_days"] == 2
    assert pd.isna(dong["cfr"])

    assert thang.loc[
        pd.Timestamp("2021-02-01"), "cfr"
    ] == pytest.approx(1.0)

def test_cfr_theo_nam_khong_lay_trung_binh_thang(
    mau_viet_nam,
):
    """CFR năm phải tính từ tổng ca mắc và tử vong."""
    bang = mau_viet_nam.loc[
        mau_viet_nam["date"].dt.year == 2021
    ].copy()

    bang.loc[:, "new_cases"] = [50, 50, 900]
    bang.loc[:, "new_deaths"] = [5, 5, 9]

    q = QuocGia(bang)

    thang = q.cfr_theo_thang(2021)
    nam = q.cfr_theo_nam()

    assert thang["cfr"].tolist() == pytest.approx([
        10.0, 1.0
    ])

    assert nam.iloc[0]["cases"] == 1000
    assert nam.iloc[0]["deaths"] == 19

    assert nam.iloc[0]["cfr"] == pytest.approx(1.9)

    assert nam.iloc[0]["cfr"] != pytest.approx(
        thang["cfr"].mean()
    )

def test_cfr_theo_ky_khong_sua_du_lieu(mau_viet_nam):
    """Tổng hợp không được làm thay đổi dữ liệu nội bộ."""
    q = QuocGia(mau_viet_nam)

    ban_dau = q.lay_du_lieu()

    thang = q.cfr_theo_thang()
    nam = q.cfr_theo_nam()

    thang.loc[:, "cases"] = 999
    nam.loc[:, "deaths"] = 999

    pd.testing.assert_frame_equal(
        q.lay_du_lieu(),
        ban_dau,
    )

    assert "period" not in q.lay_du_lieu().columns

    assert q.cfr_theo_thang()["cases"].tolist() == [
        100, 200, 100
    ]

    assert q.cfr_theo_nam()["deaths"].tolist() == [
        1, 3
    ]


def test_cfr_theo_ky_tan_suat_khong_hop_le(mau_viet_nam):
    """Không chấp nhận tần suất ngoài phạm vi thiết kế."""
    q = QuocGia(mau_viet_nam)

    with pytest.raises(DuLieuCOVIDError):
        q._cfr_theo_ky("ABC")


def test_vaccine_dung_ngay_bao_cao(mau_viet_nam):
    """Kiểm tra tra cứu đúng ngày có báo cáo vaccine."""
    q = QuocGia(mau_viet_nam)

    kq = q.ty_le_tiem_chung("2021-01-01", 14)

    assert kq["rate"] == pytest.approx(70.0)
    assert kq["report_date"] == pd.Timestamp("2021-01-01")
    assert kq["age_days"] == 0
    assert kq["status"] == "valid"

def test_vaccine_bao_cao_gan_nhat(mau_viet_nam):
    """Phải lấy báo cáo gần nhất trước ngày tra cứu."""
    q = QuocGia(mau_viet_nam)

    kq = q.ty_le_tiem_chung("2021-01-10", 14)

    assert kq["rate"] == pytest.approx(99.0)
    assert kq["report_date"] == pd.Timestamp("2021-01-02")
    assert kq["age_days"] == 8
    assert kq["status"] == "valid"

def test_vaccine_khong_dung_tuong_lai(mau_viet_nam):
    """Không được sử dụng báo cáo sau ngày tra cứu."""
    q = QuocGia(mau_viet_nam)

    kq = q.ty_le_tiem_chung("2020-12-31", 14)

    assert pd.isna(kq["rate"])
    assert pd.isna(kq["report_date"])
    assert pd.isna(kq["age_days"])
    assert kq["status"] == "no_report"

def test_vaccine_bo_qua_ngay_thieu_bao_cao(mau_viet_nam):
    """Ngày thiếu vaccine không được thay thế báo cáo cũ."""
    q = QuocGia(mau_viet_nam)

    kq = q.ty_le_tiem_chung("2021-02-01", 30)

    assert kq["rate"] == pytest.approx(99.0)
    assert kq["report_date"] == pd.Timestamp("2021-01-02")
    assert kq["age_days"] == 30
    assert kq["status"] == "valid"

def test_vaccine_gioi_han_bang_khong(mau_viet_nam):
    """Giới hạn bằng 0 chỉ chấp nhận báo cáo đúng ngày."""
    q = QuocGia(mau_viet_nam)

    kq_dung_ngay = q.ty_le_tiem_chung(
        "2021-01-02", 0
    )

    kq_khac_ngay = q.ty_le_tiem_chung(
        "2021-01-03", 0
    )

    assert kq_dung_ngay["rate"] == pytest.approx(99.0)
    assert kq_dung_ngay["age_days"] == 0
    assert kq_dung_ngay["status"] == "valid"

    assert kq_khac_ngay["rate"] == pytest.approx(99.0)
    assert kq_khac_ngay["age_days"] == 1
    assert kq_khac_ngay["status"] == "stale"


def test_vaccine_khong_co_bat_ky_bao_cao(mau_viet_nam):
    """Quốc gia không có báo cáo vaccine phải trả no_report."""
    bang = mau_viet_nam.copy()
    bang["vaccination_rate"] = np.nan

    q = QuocGia(bang)

    kq = q.ty_le_tiem_chung("2021-02-01", 14)

    assert pd.isna(kq["rate"])
    assert pd.isna(kq["report_date"])
    assert pd.isna(kq["age_days"])
    assert kq["status"] == "no_report"

def test_vaccine_ranh_gioi_do_cu(mau_viet_nam):
    """Báo cáo đúng giới hạn còn hợp lệ, vượt giới hạn là stale."""
    q = QuocGia(mau_viet_nam)

    kq_14 = q.ty_le_tiem_chung("2021-01-16", 14)
    kq_15 = q.ty_le_tiem_chung("2021-01-17", 14)

    assert kq_14["rate"] == pytest.approx(99.0)
    assert kq_14["report_date"] == pd.Timestamp("2021-01-02")
    assert kq_14["age_days"] == 14
    assert kq_14["status"] == "valid"

    assert kq_15["rate"] == pytest.approx(99.0)
    assert kq_15["report_date"] == pd.Timestamp("2021-01-02")
    assert kq_15["age_days"] == 15
    assert kq_15["status"] == "stale"


def test_vaccine_ty_le_am(mau_viet_nam):
    """Tỷ lệ vaccine âm phải có trạng thái out_of_range."""
    bang = mau_viet_nam.copy()

    dieu_kien = bang["date"] == pd.Timestamp("2021-01-01")

    bang.loc[dieu_kien, "vaccination_rate"] = -5.0

    q = QuocGia(bang)

    kq = q.ty_le_tiem_chung("2021-01-01", 14)

    assert kq["rate"] == pytest.approx(-5.0)
    assert kq["report_date"] == pd.Timestamp("2021-01-01")
    assert kq["age_days"] == 0
    assert kq["status"] == "out_of_range"

def test_vaccine_ty_le_vuot_100(mau_viet_nam):
    """Tỷ lệ vượt 100 phần trăm phải là out_of_range."""
    bang = mau_viet_nam.copy()

    dieu_kien = bang["date"] == pd.Timestamp("2021-01-01")

    bang.loc[dieu_kien, "vaccination_rate"] = 105.0

    q = QuocGia(bang)

    kq = q.ty_le_tiem_chung("2021-01-01", 14)

    assert kq["rate"] == pytest.approx(105.0)
    assert kq["report_date"] == pd.Timestamp("2021-01-01")
    assert kq["age_days"] == 0
    assert kq["status"] == "out_of_range"

def test_vaccine_ranh_gioi_ty_le(mau_viet_nam):
    """Hai tỷ lệ biên 0 và 100 đều là giá trị hợp lệ."""
    bang = mau_viet_nam.copy()

    bang.loc[
        bang["date"] == pd.Timestamp("2021-01-01"),
        "vaccination_rate",
    ] = 0.0

    bang.loc[
        bang["date"] == pd.Timestamp("2021-01-02"),
        "vaccination_rate",
    ] = 100.0

    q = QuocGia(bang)

    kq_0 = q.ty_le_tiem_chung("2021-01-01", 14)
    kq_100 = q.ty_le_tiem_chung("2021-01-02", 14)

    assert kq_0["rate"] == pytest.approx(0.0)
    assert kq_0["age_days"] == 0
    assert kq_0["status"] == "valid"

    assert kq_100["rate"] == pytest.approx(100.0)
    assert kq_100["age_days"] == 0
    assert kq_100["status"] == "valid"


def test_vaccine_uu_tien_ty_le_khong_hop_le(mau_viet_nam):
    """Tỷ lệ sai được ưu tiên trước trạng thái báo cáo quá cũ."""
    bang = mau_viet_nam.copy()

    dieu_kien = bang["date"] == pd.Timestamp("2021-01-02")

    bang.loc[dieu_kien, "vaccination_rate"] = 105.0

    q = QuocGia(bang)

    kq = q.ty_le_tiem_chung("2021-02-01", 14)

    assert kq["rate"] == pytest.approx(105.0)
    assert kq["report_date"] == pd.Timestamp("2021-01-02")
    assert kq["age_days"] == 30
    assert kq["status"] == "out_of_range"

def test_vaccine_phan_loai_ba_nhom(mau_sach):
    """Kiểm tra ba nhóm tiêm chủng tại các giá trị biên."""
    ket_qua_mong_doi = {
        "VNM": "high",
        "THA": "low",
        "SGP": "middle",
    }

    for ma, nhom in ket_qua_mong_doi.items():
        q = QuocGia(
            mau_sach.loc[mau_sach["iso_code"] == ma]
        )

        kq = q.phan_loai_tiem_chung(
            "2021-01-01", 70, 40, 14
        )

        assert kq["status"] == "valid"
        assert kq["group"] == nhom

def test_vaccine_phan_loai_unknown(mau_viet_nam):
    """Báo cáo không hợp lệ phải thuộc nhóm unknown."""
    q = QuocGia(mau_viet_nam)

    kq_thieu = q.phan_loai_tiem_chung(
        "2020-12-31", 70, 40, 14
    )

    kq_cu = q.phan_loai_tiem_chung(
        "2021-02-01", 70, 40, 14
    )

    assert kq_thieu["status"] == "no_report"
    assert kq_thieu["group"] == "unknown"

    assert kq_cu["status"] == "stale"
    assert kq_cu["group"] == "unknown"

    bang = mau_viet_nam.copy()

    bang.loc[
        bang["date"] == pd.Timestamp("2021-01-01"),
        "vaccination_rate",
    ] = 105.0

    q_loi = QuocGia(bang)

    kq_loi = q_loi.phan_loai_tiem_chung(
        "2021-01-01", 70, 40, 14
    )

    assert kq_loi["status"] == "out_of_range"
    assert kq_loi["group"] == "unknown"

def test_vaccine_phan_loai_thay_doi_nguong(mau_viet_nam):
    """Cùng một tỷ lệ có thể thuộc các nhóm khác nhau."""
    q = QuocGia(mau_viet_nam)

    cac_truong_hop = [
        (70, 40, "high"),
        (80, 60, "middle"),
        (90, 80, "low"),
    ]

    for cao, thap, nhom in cac_truong_hop:
        kq = q.phan_loai_tiem_chung(
            "2021-01-01", cao, thap, 14
        )

        assert kq["rate"] == pytest.approx(70.0)
        assert kq["status"] == "valid"
        assert kq["group"] == nhom

def test_vaccine_tham_so_khong_hop_le(mau_viet_nam):
    """Không chấp nhận ngày hoặc giới hạn độ cũ không hợp lệ."""
    q = QuocGia(mau_viet_nam)

    for ngay in ["khong-phai-ngay", pd.NaT, None]:
        with pytest.raises(DuLieuCOVIDError):
            q.ty_le_tiem_chung(ngay, 14)

    for gioi_han in [-1, 1.5, True, "14"]:
        with pytest.raises(DuLieuCOVIDError):
            q.ty_le_tiem_chung("2021-01-01", gioi_han)

def test_vaccine_nguong_khong_hop_le(mau_viet_nam):
    """Các ngưỡng phân loại phải đúng miền và thứ tự."""
    q = QuocGia(mau_viet_nam)

    cac_truong_hop = [
        (40, 70),
        (40, 40),
        (70, -1),
        (101, 40),
        (np.nan, 40),
    ]

    for cao, thap in cac_truong_hop:
        with pytest.raises(DuLieuCOVIDError):
            q.phan_loai_tiem_chung(
                "2021-01-01", cao, thap, 14
            )

def test_vaccine_cau_truc_ket_qua(mau_viet_nam):
    """Phân loại phải giữ nguyên thông tin báo cáo vaccine."""
    q = QuocGia(mau_viet_nam)

    bao_cao = q.ty_le_tiem_chung("2021-01-10", 14)

    phan_loai = q.phan_loai_tiem_chung(
        "2021-01-10", 70, 40, 14
    )

    assert set(bao_cao.keys()) == {
        "rate",
        "report_date",
        "age_days",
        "status",
    }

    assert set(phan_loai.keys()) == {
        "rate",
        "report_date",
        "age_days",
        "status",
        "group",
    }

    for khoa, gia_tri in bao_cao.items():
        assert phan_loai[khoa] == gia_tri

    assert phan_loai["group"] == "high"

def test_tao_nhom(mau_sach):
    n = NhomQuocGia.from_dataframe('mau', mau_sach)
    assert len(n) == 3
    assert n['VNM'].ten == 'Vietnam'

def test_nhom_chua_quoc_gia(mau_sach):
    n = NhomQuocGia.from_dataframe('mau', mau_sach)
    assert len(n) == 3
    assert n.chon_nhom('chon',['VNM'])['VNM'] is n['VNM']

def test_nhom_cfr(mau_sach):
    n = NhomQuocGia.from_dataframe('mau',mau_sach)
    assert n.cfr_gop('2021-01-01','2021-01-31') == pytest.approx(7/3)

def test_nhom_nguong(mau_sach):
    n = NhomQuocGia.from_dataframe('mau', mau_sach)
    kq = n.phan_nhom_tiem_chung('2021-01-01',70,40,14)
    assert len(kq['high']) == len(kq['low']) == len(kq['middle']) == 1
    assert kq['high']['VNM'].ten == 'Vietnam'

#Test PhanTichCOVID
def test_from_dataframe_dung_chung_quoc_gia(mau_sach):
    """Kiểm tra hai nhóm dùng chung đối tượng quốc gia và giữ nguyên cấu hình."""
    cfg = CauHinh()
    pt = PhanTichCOVID.from_dataframe(mau_sach, cfg)
    assert pt.cau_hinh is cfg
    assert pt.dong_nam_a["VNM"] is pt.toan_cau["VNM"]


def test_from_dataframe_loc_dung_khu_vuc(mau_sach):
    """Kiểm tra nhóm Đông Nam Á chỉ chứa các quốc gia thuộc khu vực."""
    ngoai_nhom = mau_sach.iloc[[0]].assign(iso_code="FRA", country="France")
    df = pd.concat([mau_sach, ngoai_nhom], ignore_index=True)
    pt = PhanTichCOVID.from_dataframe(df, CauHinh())
    assert len(pt.toan_cau) == 4
    assert {q.iso_code for q in pt.dong_nam_a.danh_sach} == {"VNM", "THA", "SGP"}


def test_from_dataframe_bang_thang(mau_sach):
    """Kiểm tra bảng tháng đủ số dòng, không trùng khóa và đúng tổng ngày quan sát."""
    pt = PhanTichCOVID.from_dataframe(mau_sach, CauHinh())
    assert len(pt._thang) == 9
    assert not pt._thang.duplicated(["iso_code", "period"]).any()
    assert pt._thang["observed_days"].sum() == len(mau_sach)

def test_tong_hop_nhieu_cot(mau_sach):
    """Kiểm tra tổng hợp theo nhiều cột cho đúng số nhóm và số liệu."""
    pt = PhanTichCOVID.from_dataframe(mau_sach, CauHinh())
    df = mau_sach.assign(nam=mau_sach["date"].dt.year)
    bang = pt.tong_hop(df, ["iso_code", "nam"])
    assert len(bang) == 6
    assert bang["records"].sum() == len(df)
    vn = bang.set_index(["iso_code", "nam"]).loc[("VNM", 2021)]
    assert vn["cases"] == 300
    assert vn["deaths"] == 3


def test_tong_hop_cfr_gop(mau_sach):
    """Kiểm tra CFR được tính từ tổng ca mắc và tổng tử vong."""
    pt = PhanTichCOVID.from_dataframe(mau_sach, CauHinh())
    df = mau_sach.iloc[:2].assign(new_cases=[100, 900], new_deaths=[5, 9])
    bang = pt.tong_hop(df, ["iso_code"])
    assert bang.loc[0, "cfr"] == pytest.approx(1.4)


def test_tong_hop_khong_co_ca(mau_sach):
    """Kiểm tra CFR là giá trị thiếu khi không có ca mắc."""
    pt = PhanTichCOVID.from_dataframe(mau_sach, CauHinh())
    df = mau_sach.assign(new_cases=0, new_deaths=0)
    assert pt.tong_hop(df, ["iso_code"])["cfr"].isna().all()


@pytest.mark.parametrize("theo", [[], ["iso_code", "iso_code"], ["deaths"]])
def test_tong_hop_khoa_khong_hop_le(mau_sach, theo):
    """Kiểm tra khóa nhóm không hợp lệ phát sinh DuLieuCOVIDError."""
    pt = PhanTichCOVID.from_dataframe(mau_sach, CauHinh())
    with pytest.raises(DuLieuCOVIDError):
        pt.tong_hop(mau_sach, theo)

def test_tong_hop_theo_quoc_gia(mau_sach):
    """Kiểm tra tổng hợp theo quốc gia đúng số liệu và giữ nguyên bảng gốc."""
    goc = mau_sach.copy(deep=True)
    bang = tong_hop(mau_sach, ["iso_code"]).set_index("iso_code")
    assert len(bang) == 3
    assert bang.loc["VNM", "cases"] == 400
    assert bang.loc["VNM", "deaths"] == 4
    assert bang.loc["VNM", "records"] == 4
    assert bang.loc["VNM", "cfr"] == pytest.approx(1.0)
    pd.testing.assert_frame_equal(mau_sach, goc)


def test_tong_hop_thieu_cot_nhom(mau_sach):
    """Kiểm tra thiếu cột nhóm phát sinh ThieuCotError."""
    with pytest.raises(ThieuCotError, match="khong_co"):
        tong_hop(mau_sach, ["khong_co"])


def test_tong_hop_bang_rong(mau_sach):
    """Kiểm tra bảng rỗng phát sinh DuLieuRongError."""
    with pytest.raises(DuLieuRongError):
        tong_hop(mau_sach.iloc[:0], ["iso_code"])


def test_tong_hop_cot_toan_thieu(mau_sach):
    """Kiểm tra cột new_cases toàn giá trị thiếu phát sinh GiaTriThieuError."""
    with pytest.raises(GiaTriThieuError, match="new_cases"):
        tong_hop(mau_sach.assign(new_cases=np.nan), ["iso_code"])