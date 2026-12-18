"""Kiểm tra biểu đồ chỉ ghi vào thư mục tạm do người gọi chỉ định."""

from pathlib import Path

import pandas as pd
import pytest

from covid19 import ve_bieu_do
from covid19.lop_co_so import DuLieuRongError

MAU = Path(__file__).parent / "du_lieu_mau" / "processed.csv"


def test_ve_bieu_do_tao_png(tmp_path):
    bang = pd.read_csv(MAU, parse_dates=["date"])
    noi_luu = tmp_path / "hinh"
    cac_tep = ve_bieu_do(bang, noi_luu)
    assert len(cac_tep) == len(set(cac_tep)) == 5
    assert set(cac_tep) == set(noi_luu.glob("*.png"))
    for tep in cac_tep:
        assert tep.parent == noi_luu
        assert tep.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")


def test_ve_bieu_do_bang_rong(tmp_path):
    bang = pd.read_csv(MAU, nrows=0)
    with pytest.raises(DuLieuRongError):
        ve_bieu_do(bang, tmp_path)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("nam", [2020, 2021])
def test_ve_bieu_do_thieu_ky(nam, tmp_path):
    bang = pd.read_csv(MAU, parse_dates=["date"])
    tep = ve_bieu_do(bang[bang.date.dt.year.eq(nam)], tmp_path)
    assert len(tep) == 5
    assert all(p.parent == tmp_path and p.stat().st_size > 0 for p in tep)
