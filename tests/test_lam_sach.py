"""Kiểm tra đầu vào, kết quả và số đếm tính tay của bảng JHU nhỏ."""

from pathlib import Path

import pandas as pd
import pytest

from covid19 import lam_sach, thong_ke_lam_sach
from covid19.cau_hinh import CauHinh
from covid19.lam_sach import HopNhatDuLieu
from covid19.lop_co_so import (
    DuLieuCOVIDError,
    DuLieuRongError,
    GiaTriThieuError,
    KhoaKhongHopLeError,
    ThieuCotError,
)

MAU = Path(__file__).parent / "du_lieu_mau" / "jhu_nho.csv"


def test_lam_sach_khong_sua_dau_vao():
    truoc = pd.read_csv(MAU)
    goc = truoc.copy(deep=True)
    sau = lam_sach(truoc)
    pd.testing.assert_frame_equal(sau, lam_sach(truoc))
    pd.testing.assert_frame_equal(truoc, goc)
    assert len(sau) == 4
    assert not sau.duplicated(["iso_code", "date"]).any()
    assert sau.loc[sau.iso_code.eq("VNM"), "cumulative"].tolist() == [0, 2]


def test_lam_sach_bang_rong():
    with pytest.raises(DuLieuRongError):
        lam_sach(pd.read_csv(MAU).iloc[:0])


def test_lam_sach_thieu_cot():
    with pytest.raises(ThieuCotError, match="Lat"):
        lam_sach(pd.read_csv(MAU).drop(columns="Lat"))


def test_lam_sach_cot_toan_thieu():
    bang = pd.read_csv(MAU)
    bang["1/23/20"] = float("nan")
    with pytest.raises(GiaTriThieuError):
        lam_sach(bang)


def test_thong_ke_lam_sach_doi_chieu_tinh_tay():
    # Bỏ một dòng trùng trước khi điền hai ô tỉnh. Hai tiêu đề ngày được
    # chuyển kiểu theo quy ước hiện hành. US đổi thành United States một lần.
    truoc = pd.read_csv(MAU)
    tinh_tay = {
        "gia_tri_thieu": 2,
        "ban_ghi_trung": 1,
        "kieu_sai": 2,
        "danh_muc_chuan_hoa": 1,
    }
    ket_qua = thong_ke_lam_sach(truoc, lam_sach(truoc))
    assert ket_qua == tinh_tay
    assert all(type(v) is int for v in ket_qua.values())


def test_thong_ke_lam_sach_mat_metadata():
    truoc = pd.read_csv(MAU).iloc[:1].copy()
    sau = lam_sach(truoc)
    sau.attrs.clear()
    assert thong_ke_lam_sach(truoc, sau) == {
        "gia_tri_thieu": 1,
        "ban_ghi_trung": 0,
        "kieu_sai": 2,
        "danh_muc_chuan_hoa": 0,
    }


def test_lam_sach_dem_ten_co_khoang_trang():
    truoc = pd.read_csv(MAU).iloc[:1].copy()
    truoc.loc[0, "Country/Region"] = "  Vietnam "
    sau = lam_sach(truoc)
    assert thong_ke_lam_sach(truoc, sau)["danh_muc_chuan_hoa"] == 1


def test_thong_ke_lam_sach_bang_sau_bi_sua():
    truoc = pd.read_csv(MAU)
    sau = lam_sach(truoc)
    sau.loc[0, "cumulative"] += 1
    with pytest.raises(DuLieuCOVIDError, match="không khớp"):
        thong_ke_lam_sach(truoc, sau)


def test_lam_sach_ma_trong():
    bang = pd.read_csv(MAU.with_name("owid_nho.csv"))
    bang.loc[0, "iso_code"] = "   "
    with pytest.raises(KhoaKhongHopLeError, match="iso_code"):
        lam_sach(bang)


def test_lam_sach_khong_thay_thieu_bang_khong():
    bang = lam_sach(pd.read_csv(MAU.with_name("owid_nho.csv")))
    cot = "people_fully_vaccinated_per_hundred"
    vn = bang[bang.iso_code.eq("VNM")]
    assert vn[cot].iloc[0] == 0 and pd.isna(vn[cot].iloc[1])
    assert bang.loc[bang.coverage_out_of_range, "iso_code"].tolist() == ["THA"]


def test_ghep_doi_chieu_khoa():
    jhu = lam_sach(pd.read_csv(MAU))
    owid = lam_sach(pd.read_csv(MAU.with_name("owid_nho.csv")))
    ghep = HopNhatDuLieu(CauHinh())
    df = ghep.ghep(jhu, jhu.assign(cumulative=0), owid)
    assert len(df) == 4 and not df.duplicated(["iso_code", "date"]).any()
    assert ghep.bao_cao["both"] == 2
    assert ghep.bao_cao["left_only"] == 2
    assert ghep.bao_cao["right_only"] == 1
    assert df.vaccination_observed.sum() == 1
    assert df.vaccination_row_present.sum() == 2


def test_ghep_khoa_bi_trung_hoac_lech():
    jhu = lam_sach(pd.read_csv(MAU))
    owid = lam_sach(pd.read_csv(MAU.with_name("owid_nho.csv")))
    ghep = HopNhatDuLieu(CauHinh())
    with pytest.raises(KhoaKhongHopLeError):
        ghep.ghep(jhu, jhu.iloc[1:], owid)
    with pytest.raises(KhoaKhongHopLeError):
        ghep.ghep(jhu, jhu, pd.concat([owid, owid.iloc[:1]]))
