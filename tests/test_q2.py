import pandas as pd
import pytest
from covid19.cau_hinh import CauHinh
from covid19.phan_tich import PhanTichCOVID


@pytest.fixture
def mau():
    return pd.read_csv(
        'tests/du_lieu_mau/processed.csv',
        parse_dates=['date']
    )


def tao_pt(df):
    return PhanTichCOVID.from_dataframe(df, CauHinh())


from covid19.q2 import tra_loi_q2


def test_nguong_va_moc(mau):
    ct, thang, kq = tra_loi_q2(tao_pt(mau))
    jan = ct[ct.period.eq('2021-01-01')].set_index('iso_code')

    assert jan.loc['VNM', 'rate'] == 70
    assert jan.loc['THA', 'group'] == 'low'
    assert jan.loc['SGP', 'group'] == 'middle'
    assert kq['common_months'] == 1
    assert kq['ratio_low_high'] == pytest.approx(4)


def test_thieu_nhom(mau):
    _, _, kq = tra_loi_q2(tao_pt(mau[mau.iso_code.eq('VNM')]))

    assert kq['common_months'] == 0
    assert pd.isna(kq['ratio_low_high'])