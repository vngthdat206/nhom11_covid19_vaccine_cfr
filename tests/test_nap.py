"""Kiểm thử trực tiếp giao diện nạp với lược đồ JHU."""

from pathlib import Path

import pytest

from covid19 import nap_du_lieu
from covid19.lop_co_so import DuLieuCOVIDError

MAU = Path(__file__).parent / "du_lieu_mau" / "jhu_nho.csv"


def test_nap_du_lieu_jhu_giu_nguyen_ban_ghi():
    bang = nap_du_lieu(MAU)
    assert bang.shape == (3, 6)
    assert bang.duplicated().sum() == 1
    assert bang["1/23/20"].tolist() == [2, 2, 3]


def test_nap_du_lieu_khong_co_tep(tmp_path):
    with pytest.raises(DuLieuCOVIDError, match="khong_ton_tai"):
        nap_du_lieu(tmp_path / "khong_ton_tai.csv")


def test_nap_du_lieu_owid():
    tep = MAU.with_name("owid_nho.csv")
    goc = tep.read_bytes()
    bang = nap_du_lieu(str(tep))
    assert bang["iso_code"].tolist() == ["VNM", "VNM", "THA"]
    assert tep.read_bytes() == goc


def test_nap_du_lieu_thieu_cot_va_ten_tep(tmp_path):
    from covid19.lop_co_so import ThieuCotError

    tep = tmp_path / "sai.csv"
    tep.write_text("Country/Region,1/22/20\nVietnam,0\n", encoding="utf-8")
    with pytest.raises(ThieuCotError, match="sai.csv.*Province/State"):
        nap_du_lieu(tep)
