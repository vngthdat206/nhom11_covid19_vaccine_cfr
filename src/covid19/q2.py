"""Các hàm phân tích câu hỏi Q2."""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

from covid19.phan_tich import PhanTichCOVID


def chi_tiet_q2(
    pt: PhanTichCOVID,
    toi_da_ngay: int | None = None,
) -> pd.DataFrame:
    """Lấy nhóm tại đầu tháng cho từng quốc gia-tháng.

    Lưu cả ngày báo cáo vaccine và độ cũ của báo cáo.

    Tham số:
        pt: Đối tượng chứa dữ liệu và cấu hình phân tích.
        toi_da_ngay: Số ngày tối đa chấp nhận báo cáo cũ.
            Nếu là None, sử dụng giá trị trong cấu hình.

    Trả về:
        DataFrame chứa CFR theo quốc gia-tháng và thông tin
        phân nhóm tiêm chủng, không ghi tệp.
    """
    p = pt.cau_hinh["phan_tich"]
    t = pt.cau_hinh["tiem_chung"]

    age = (
        t["so_ngay_du_lieu_toi_da"]
        if toi_da_ngay is None
        else toi_da_ngay
    )

    thang = pt.toan_cau.cfr_theo_thang()
    bang = thang[
        thang["period"].between(
            pd.Timestamp(p["bat_dau_q2"]),
            pd.Timestamp(p["ket_thuc_q2"]),
        )
    ].copy()

    nhom = []

    for dong in bang.itertuples(index=False):
        q = pt.toan_cau[dong.iso_code]

        kq = q.phan_loai_tiem_chung(
            dong.period,
            t["nguong_cao"],
            t["nguong_thap"],
            age,
        )

        if q.iso_code in t["loai_q2_khong_chac_pham_vi"]:
            kq["group"] = "unknown"
            kq["status"] = "scope_uncertain"

        nhom.append(kq)

    phan_nhom = pd.DataFrame(
        nhom,
        columns=["rate", "report_date", "age_days", "status", "group"],
    )

    return pd.concat(
        [bang.reset_index(drop=True), phan_nhom],
        axis=1,
    )

def tra_loi_q2(pt: PhanTichCOVID, toi_da_ngay: int | None = None) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """So sánh từng tháng và toàn kỳ trên những tháng có cả hai nhóm hợp lệ.

    Tham so:
        toi_da_ngay: Số ngày lịch tối đa được dùng báo cáo cũ; None dùng cấu hình nếu hỗ trợ.

    Tra ve:
        Bảng chi tiết, bảng theo tháng và từ điển toàn kỳ.

    Ngoai le:
        Không chủ động phát sinh ngoại lệ riêng; lỗi đầu vào/IO được xử lý ở tầng gọi.
    """
    chi_tiet = chi_tiet_q2(pt, toi_da_ngay)
    rows = []

    for period, bang in chi_tiet.groupby('period'):
        high = bang[bang['group'].eq('high')].dropna(subset=['cfr'])
        low = bang[bang['group'].eq('low')].dropna(subset=['cfr'])
        cao, thap = high.cfr.mean(), low.cfr.mean()

        rows.append({
            'period': period,
            'high_assigned': int(bang['group'].eq('high').sum()),
            'low_assigned': int(bang['group'].eq('low').sum()),
            'high_valid': len(high),
            'low_valid': len(low),
            'middle': int(bang['group'].eq('middle').sum()),
            'unknown': int(bang['group'].eq('unknown').sum()),
            'high_mean_cfr': cao,
            'low_mean_cfr': thap,
            'ratio_low_high': (
                thap / cao if pd.notna(cao) and cao > 0 else np.nan
            ),
            'comparable': len(high) > 0 and len(low) > 0
        })

    thang = pd.DataFrame(rows, columns=[
        'period', 'high_assigned', 'low_assigned',
        'high_valid', 'low_valid', 'middle', 'unknown',
        'high_mean_cfr', 'low_mean_cfr', 'ratio_low_high', 'comparable'
    ])

    chung = thang.loc[thang['comparable'].eq(True), 'period']
    mau = chi_tiet[chi_tiet['period'].isin(chung)].dropna(subset=['cfr'])
    cao = mau[mau['group'].eq('high')]
    thap = mau[mau['group'].eq('low')]
    hc, lc = cao.cfr.mean(), thap.cfr.mean()

    kq = {
        'common_months': int(len(chung)),
        'high_country_months': int(len(cao)),
        'low_country_months': int(len(thap)),
        'high_countries': int(cao.iso_code.nunique()),
        'low_countries': int(thap.iso_code.nunique()),
        'high_mean_cfr': float(hc),
        'low_mean_cfr': float(lc),
        'ratio_low_high': float(lc / hc) if hc > 0 else np.nan
    }

    return chi_tiet, thang, kq

def ve_nhom_q2(thang):
    fig, ax = plt.subplots(figsize=(11, 4))
    x = np.arange(len(thang))

    for col, offset, ten in [
        ('high_mean_cfr', -0.2, 'Tiêm cao'),
        ('low_mean_cfr', 0.2, 'Tiêm thấp')
    ]:
        y = thang[col]
        ax.bar(x + offset, y, width=0.38, label=ten)

        thieu = y.isna()
        ax.scatter(
            x[thieu] + offset,
            np.zeros(thieu.sum()),
            marker='x',
            color='gray'
        )

    ax.set_xticks(x, thang.period.dt.strftime('%m/%y'), rotation=60)
    ax.set(ylabel='CFR (%)', title='CFR từng nhóm (×: thiếu dữ liệu)')
    ax.legend()
    fig.tight_layout()

    return fig


def ve_ty_so_q2(thang):
    fig, ax = plt.subplots(figsize=(9, 4))

    ax.plot(thang.period, thang.ratio_low_high, marker='o')
    ax.axhline(1, linestyle='--', color='gray')
    ax.set(
        xlabel='Tháng',
        ylabel='Tỷ số thấp/cao (lần)',
        title='So sánh CFR giữa hai nhóm tiêm chủng'
    )

    fig.autofmt_xdate()
    fig.tight_layout()

    return fig