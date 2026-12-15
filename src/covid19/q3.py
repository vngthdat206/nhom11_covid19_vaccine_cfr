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
        
import matplotlib.pyplot as plt


def ve_hang_q3(hang, iso_vn):
    bang = hang.dropna(subset=['rank']).sort_values('rank')
    fig, ax = plt.subplots(figsize=(8, 5))
    mau = ['#bd6f24' if ma == iso_vn else '#549a99'
           for ma in bang.iso_code]
    ax.barh(bang.country, bang.cfr, color=mau)
    ax.invert_yaxis()
    ax.set(xlabel='CFR toàn kỳ (%)', title='CFR tại Đông Nam Á')
    fig.tight_layout()
    return fig


def ve_nam_q3(nam):
    fig, ax = plt.subplots(figsize=(7, 5))
    if not nam.empty:
        grid = nam.assign(year=nam.period.dt.year).pivot(
            index='country', columns='year', values='cfr')
        im = ax.imshow(grid, aspect='auto', cmap='YlGnBu')
        ax.set_xticks(range(len(grid.columns)), grid.columns)
        ax.set_yticks(range(len(grid)), grid.index)
        fig.colorbar(im, ax=ax, label='CFR (%)')
    ax.set_title('CFR từng nước qua các năm')
    fig.tight_layout()
    return fig