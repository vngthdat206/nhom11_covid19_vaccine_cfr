import pandas as pd
import pytest

from covid19.cau_hinh import CauHinh
from covid19.phan_tich import PhanTichCOVID
from covid19.q1 import tra_loi_q1


@pytest.fixture
def mau():
    return pd.read_csv(
        "tests/du_lieu_mau/processed.csv",
        parse_dates=["date"],
    )


def test_trung_binh_ba_nuoc(mau):
    dieu_kien = (
        (mau["iso_code"] == "THA")
        & (mau["date"].dt.year == 2020)
    )
    mau.loc[dieu_kien, "new_cases"] = 50

    pt = PhanTichCOVID.from_dataframe(mau, CauHinh())
    dong = tra_loi_q1(pt).iloc[0]

    assert dong["countries_valid"] == 3
    assert dong["mean_cfr"] == pytest.approx(11 / 3)
    assert dong["median_cfr"] == pytest.approx(2)
    assert dong["pooled_cfr"] == pytest.approx(2.8)
    assert dong["max_cfr"] == pytest.approx(8)


def test_mau_so_khong(mau):
    mau.loc[mau["iso_code"] == "VNM", "new_cases"] = 0

    pt = PhanTichCOVID.from_dataframe(mau, CauHinh())
    dong = tra_loi_q1(pt).iloc[0]

    assert dong["countries_valid"] == 2
    assert dong["countries_invalid"] == 1
    assert dong["mean_cfr"] == pytest.approx(3)
    assert dong["pooled_cfr"] == pytest.approx(3)