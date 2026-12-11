"""Kiểm thử các lớp phân tích dữ liệu COVID-19."""

from pathlib import Path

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
