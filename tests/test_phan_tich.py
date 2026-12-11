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
from covid19.phan_tich import QuocGia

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
