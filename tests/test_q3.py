import pandas as pd
import pytest
from covid19.cau_hinh import CauHinh
from covid19.phan_tich import PhanTichCOVID


@pytest.fixture
def mau():
    return pd.read_csv('tests/du_lieu_mau/processed.csv',
                       parse_dates=['date'])


def tao_pt(df):
    return PhanTichCOVID.from_dataframe(df, CauHinh())


from covid19.q3 import tra_loi_q3


def test_viet_nam(mau):
    bang = tra_loi_q3(tao_pt(mau)).set_index('iso_code')
    assert bang.loc['VNM', 'rank'] == 3
    assert bang.loc['THA', 'difference_vs_vn_pp'] == pytest.approx(3)


def test_dong_hang_va_thieu_vnm(mau):
    hai_nuoc = mau[~mau.iso_code.eq('VNM')].copy()
    hai_nuoc['new_deaths'] = 1
    bang = tra_loi_q3(tao_pt(hai_nuoc))
    assert bang['rank'].eq(1).all()
    assert bang.difference_vs_vn_pp.isna().all()