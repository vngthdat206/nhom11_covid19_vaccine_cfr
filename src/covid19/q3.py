import pandas as pd
import numpy as np
from covid19.phan_tich import PhanTichCOVID


def tra_loi_q3(pt: PhanTichCOVID) -> pd.DataFrame:
    """Xếp hạng CFR Đông Nam Á trong toàn kỳ và so sánh chênh lệch với Việt Nam."""
    p = pt.cau_hinh['phan_tich']
    bang = pt.dong_nam_a.xep_hang_cfr(p['bat_dau'], p['ket_thuc'])
    vn = bang.loc[bang['iso_code'].eq(p['iso_viet_nam']), 'cfr']
    cfr_vn = vn.iloc[0] if len(vn) else np.nan
    bang['difference_vs_vn_pp'] = bang['cfr'] - cfr_vn
    bang['ratio_vs_vn'] = bang['cfr'] / cfr_vn if cfr_vn > 0 else np.nan
    return bang

def theo_nam_q3(pt: PhanTichCOVID) -> pd.DataFrame:
    bang = [q.cfr_theo_nam() for q in pt.dong_nam_a.danh_sach]
    return pd.concat(bang, ignore_index=True) if bang else pd.DataFrame(
        columns=['period', 'cases', 'deaths', 'observed_days',
                 'cfr', 'iso_code', 'country'])