"""Kiểm thử các lớp phân tích dữ liệu COVID-19."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from covid19 import tong_hop, tra_loi_cau_hoi
from covid19.cau_hinh import CauHinh
from covid19.lop_co_so import (
    DuLieuCOVIDError,
    DuLieuRongError,
    GiaTriThieuError,
    KhoaKhongHopLeError,
    ThieuCotError,
)
from covid19.phan_tich import NhomQuocGia, PhanTichCOVID, QuocGia


@pytest.fixture
def mau_sach() -> pd.DataFrame:
    """Đọc bảng dữ liệu mẫu phục vụ kiểm thử."""
    duong_dan = Path(__file__).parent / "du_lieu_mau" / "processed.csv"

    return pd.read_csv(
        duong_dan,
        parse_dates=["date"],
    )


@pytest.fixture
def mau_viet_nam(mau_sach) -> pd.DataFrame:
    """Lấy các bản ghi Việt Nam từ bảng dữ liệu mẫu."""
    return mau_sach.loc[mau_sach["iso_code"] == "VNM"].copy()


# H1. Khởi tạo quốc gia
def test_quoc_gia_hop_le(mau_viet_nam):
    q = QuocGia(mau_viet_nam.sort_values("date", ascending=False))

    assert q.ten == "Vietnam"
    assert q.iso_code == "VNM"
    assert len(q) == q.so_ngay_quan_sat == 4
    assert q.lay_du_lieu()["date"].is_monotonic_increasing


def test_quoc_gia_bang_khong_hop_le(mau_viet_nam):
    with pytest.raises(DuLieuRongError):
        QuocGia(mau_viet_nam.iloc[:0])

    with pytest.raises(ThieuCotError):
        QuocGia(mau_viet_nam.drop(columns=["new_cases"]))


def test_quoc_gia_khoa_khong_hop_le(mau_viet_nam):
    nhieu_ma = mau_viet_nam.copy()
    nhieu_ma.loc[nhieu_ma.index[0], "iso_code"] = "THA"
    with pytest.raises(KhoaKhongHopLeError):
        QuocGia(nhieu_ma)

    trung_ngay = pd.concat([mau_viet_nam, mau_viet_nam.iloc[:1]], ignore_index=True)
    with pytest.raises(KhoaKhongHopLeError):
        QuocGia(trung_ngay)


# H2. CFR theo khoảng ngày
def test_lay_du_lieu_theo_khoang(mau_viet_nam):
    q = QuocGia(mau_viet_nam)
    bat_dau = "2021-01-01"
    ket_thuc = "2021-01-02"

    assert len(q.lay_du_lieu(bat_dau, ket_thuc)) == 2
    assert q.tong_ca_mac(bat_dau, ket_thuc) == 200
    assert q.tong_tu_vong(bat_dau, ket_thuc) == 2

    with pytest.raises(DuLieuCOVIDError):
        q.lay_du_lieu(ket_thuc, bat_dau)


def test_tinh_cfr_khong_xac_dinh(mau_viet_nam):
    q = QuocGia(mau_viet_nam)
    assert pd.isna(q.tinh_cfr("2022-01-01", "2022-12-31"))
    assert pd.isna(QuocGia.tinh_ty_le(5, 0))
    assert QuocGia.tinh_ty_le(0, 100) == 0


def test_tinh_cfr_va_cfr_tich_luy(mau_viet_nam):
    # Hai ngày có số ca mắc khác nhau để phát hiện lỗi lấy trung bình CFR ngày.
    bang = mau_viet_nam.iloc[1:3].copy()
    bang["new_cases"] = [10, 990]
    bang["new_deaths"] = [1, 9]
    bang["confirmed_cases"] = [1010, 2000]
    bang["deaths"] = [51, 60]

    q = QuocGia(bang)
    assert q.tinh_cfr() == pytest.approx(1.0)
    assert q.cfr_tich_luy_cuoi_ky == pytest.approx(3.0)


# H3. Tổng hợp theo tháng và năm
def test_cfr_theo_thang_loc_nam(mau_viet_nam):
    q = QuocGia(mau_viet_nam)
    thang = q.cfr_theo_thang(2021)

    assert thang["period"].tolist() == [pd.Timestamp("2021-01-01"), pd.Timestamp("2021-02-01")]
    assert thang["cases"].tolist() == [200, 100]
    assert thang["deaths"].tolist() == [2, 1]
    assert thang["observed_days"].tolist() == [2, 1]
    assert q.cfr_theo_thang(2022).empty


def test_cfr_theo_nam_tinh_tu_tong(mau_viet_nam):
    bang = mau_viet_nam.copy()
    bang["new_cases"] = [100, 50, 50, 900]
    bang["new_deaths"] = [1, 5, 5, 9]
    q = QuocGia(bang)

    # Năm 2021 có 19 ca tử vong trên 1.000 ca mắc.
    assert q.cfr_theo_thang(2021)["cfr"].tolist() == pytest.approx([10.0, 1.0])
    nam = q.cfr_theo_nam()
    assert nam["period"].dt.year.tolist() == [2020, 2021]
    assert nam["cfr"].tolist() == pytest.approx([1.0, 1.9])


def test_cfr_theo_thang_khong_co_ca_mac(mau_viet_nam):
    bang = mau_viet_nam.copy()
    thang_mot = bang["date"].between("2021-01-01", "2021-01-31")
    bang.loc[thang_mot, "new_cases"] = 0

    thang = QuocGia(bang).cfr_theo_thang(2021)
    assert pd.isna(thang.iloc[0]["cfr"])
    assert thang.iloc[1]["cfr"] == pytest.approx(1.0)


# H4. Tra cứu và phân loại tiêm chủng
def test_ty_le_tiem_chung_bao_cao_gan_nhat(mau_viet_nam):
    q = QuocGia(mau_viet_nam)
    kq = q.ty_le_tiem_chung("2021-01-16", 14)

    assert kq["report_date"] == pd.Timestamp("2021-01-02")
    assert kq["rate"] == 99.0
    assert kq["age_days"] == 14
    assert kq["status"] == "valid"


def test_ty_le_tiem_chung_thieu_hoac_qua_cu(mau_viet_nam):
    q = QuocGia(mau_viet_nam)
    chua_co = q.phan_loai_tiem_chung("2020-12-31", 70, 40, 14)
    qua_cu = q.phan_loai_tiem_chung("2021-01-17", 70, 40, 14)

    assert chua_co["status"] == "no_report"
    assert pd.isna(chua_co["rate"])
    assert qua_cu["status"] == "stale"
    assert chua_co["group"] == qua_cu["group"] == "unknown"


def test_ty_le_tiem_chung_ty_le_ngoai_pham_vi(mau_viet_nam):
    for ty_le in [-5, 105]:
        bang = mau_viet_nam.copy()
        bang.loc[bang["date"] == "2021-01-01", "vaccination_rate"] = ty_le
        kq = QuocGia(bang).phan_loai_tiem_chung("2021-01-01", 70, 40, 14)

        assert kq["status"] == "out_of_range"
        assert kq["group"] == "unknown"


def test_ty_le_tiem_chung_phan_loai_theo_nguong(mau_sach, mau_viet_nam):
    # Ngày 01/01/2021, VNM đạt 70%, THA đạt 39,9% và SGP đạt 40% trong bảng mẫu.
    cac_nhom = {"VNM": "high", "THA": "low", "SGP": "middle"}
    for ma, nhom in cac_nhom.items():
        q = QuocGia(mau_sach[mau_sach["iso_code"] == ma])
        kq = q.phan_loai_tiem_chung("2021-01-01", 70, 40, 14)
        assert kq["group"] == nhom

    viet_nam = QuocGia(mau_viet_nam)
    assert viet_nam.phan_loai_tiem_chung("2021-01-01", 80, 60, 14)["group"] == "middle"
    with pytest.raises(DuLieuCOVIDError):
        viet_nam.phan_loai_tiem_chung("2021-01-01", 40, 70, 14)


def test_from_dataframe_tao_nhom(mau_sach):
    n = NhomQuocGia.from_dataframe("mau", mau_sach)
    assert len(n) == 3
    assert n["VNM"].ten == "Vietnam"


def test_chon_nhom_dung_chung_quoc_gia(mau_sach):
    n = NhomQuocGia.from_dataframe("mau", mau_sach)
    assert len(n) == 3
    assert n.chon_nhom("chon", ["VNM"])["VNM"] is n["VNM"]


def test_cfr_gop_nhom(mau_sach):
    n = NhomQuocGia.from_dataframe("mau", mau_sach)
    assert n.cfr_gop("2021-01-01", "2021-01-31") == pytest.approx(7 / 3)


def test_phan_nhom_tiem_chung_nguong(mau_sach):
    n = NhomQuocGia.from_dataframe("mau", mau_sach)
    kq = n.phan_nhom_tiem_chung("2021-01-01", 70, 40, 14)
    assert len(kq["high"]) == len(kq["low"]) == len(kq["middle"]) == 1
    assert kq["high"]["VNM"].ten == "Vietnam"


# Test PhanTichCOVID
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


# Kiểm tra trực tiếp hàm công khai trả lời ba câu hỏi.
def test_tra_loi_cau_hoi_du_ba_cau(mau_sach):
    kq = tra_loi_cau_hoi(mau_sach)
    assert kq["q1_cfr_cao_nhat"] == pytest.approx(7 / 3)
    assert kq["q2_ratio_low_high"] == pytest.approx(4)
    assert kq["q3_viet_nam_rank"] == 3


def test_tra_loi_cau_hoi_chi_co_mot_nhom(mau_sach):
    kq = tra_loi_cau_hoi(mau_sach[mau_sach.iso_code.eq("VNM")])
    assert kq["q2_common_months"] == 0
    assert kq["q2_ratio_low_high"] is None
    assert kq["q3_chenh_lech_vn_vs_con_lai_pp"] is None


def test_tra_loi_q1_trung_binh_ba_nuoc(mau_sach):
    dieu_kien = (mau_sach["iso_code"] == "THA") & (mau_sach["date"].dt.year == 2020)
    mau_sach.loc[dieu_kien, "new_cases"] = 50

    pt = PhanTichCOVID.from_dataframe(mau_sach, CauHinh())
    dong = pt.tra_loi_q1().iloc[0]

    assert dong["countries_valid"] == 3
    assert dong["mean_cfr"] == pytest.approx(11 / 3)
    assert dong["median_cfr"] == pytest.approx(2)
    assert dong["pooled_cfr"] == pytest.approx(2.8)
    assert dong["max_cfr"] == pytest.approx(8)


def test_tra_loi_q1_mau_so_khong(mau_sach):
    mau_sach.loc[mau_sach["iso_code"] == "VNM", "new_cases"] = 0

    pt = PhanTichCOVID.from_dataframe(mau_sach, CauHinh())
    dong = pt.tra_loi_q1().iloc[0]

    assert dong["countries_valid"] == 2
    assert dong["countries_invalid"] == 1
    assert dong["mean_cfr"] == pytest.approx(3)
    assert dong["pooled_cfr"] == pytest.approx(3)


def test_tra_loi_q2_nguong_va_moc(mau_sach):
    ct, thang, kq = PhanTichCOVID.from_dataframe(mau_sach, CauHinh()).tra_loi_q2()
    jan = ct[ct.period.eq("2021-01-01")].set_index("iso_code")

    assert jan.loc["VNM", "rate"] == 70
    assert jan.loc["THA", "group"] == "low"
    assert jan.loc["SGP", "group"] == "middle"
    assert kq["common_months"] == 1
    assert kq["ratio_low_high"] == pytest.approx(4)


def test_tra_loi_q2_thieu_nhom(mau_sach):
    _, _, kq = PhanTichCOVID.from_dataframe(
        mau_sach[mau_sach.iso_code.eq("VNM")], CauHinh()
    ).tra_loi_q2()

    assert kq["common_months"] == 0
    assert pd.isna(kq["ratio_low_high"])


def test_tra_loi_q3_viet_nam(mau_sach):
    bang = PhanTichCOVID.from_dataframe(mau_sach, CauHinh()).tra_loi_q3().set_index("iso_code")
    assert bang.loc["VNM", "rank"] == 3
    assert bang.loc["THA", "difference_vs_vn_pp"] == pytest.approx(3)


def test_tra_loi_q3_dong_hang_va_thieu_vnm(mau_sach):
    hai_nuoc = mau_sach[~mau_sach.iso_code.eq("VNM")].copy()
    hai_nuoc["new_deaths"] = 1
    bang = PhanTichCOVID.from_dataframe(hai_nuoc, CauHinh()).tra_loi_q3()
    assert bang["rank"].eq(1).all()
    assert bang.difference_vs_vn_pp.isna().all()


def test_tra_loi_cau_hoi_khong_co_dong_nam_a(mau_sach):
    bang = mau_sach.assign(iso_code="X" + mau_sach.iso_code)
    kq = tra_loi_cau_hoi(bang)
    assert kq["q3_viet_nam_rank"] is None
    assert kq["q3_so_nuoc_co_cfr"] == 0
    assert kq["q3_cfr_tb_cac_nuoc_con_lai"] is None


def test_tra_loi_cau_hoi_thieu_ky(mau_sach):
    kq = tra_loi_cau_hoi(mau_sach[mau_sach.date.dt.year == 2020])
    assert kq["q2_common_months"] == 0
    assert kq["q2_ratio_low_high"] is None
    assert kq["q3_so_nuoc_con_lai"] == 2
    assert kq["q3_cfr_tb_cac_nuoc_con_lai"] == pytest.approx(3)
