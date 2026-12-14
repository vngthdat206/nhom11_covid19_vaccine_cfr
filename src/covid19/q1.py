import pandas as pd

from covid19.phan_tich import PhanTichCOVID


def chi_tiet_q1(pt: PhanTichCOVID) -> pd.DataFrame:
    """Lap bang CFR quoc gia theo thang trong nam Q1."""
    nam = pt.cau_hinh["phan_tich"]["nam_q1"]
    thang = pt.toan_cau.cfr_theo_thang()
    return thang[thang["period"].dt.year == nam].copy()