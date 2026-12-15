from pathlib import Path
from matplotlib.figure import Figure
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from .phan_tich import PhanTichCOVID
from .cau_hinh import CauHinh

def ve_q1(thang: pd.DataFrame) -> Figure:
    """Ve bieu do dien bien CFR theo thang.

    Tham so:
        thang: bang thong ke CFR theo thang.

    Tra ve:
        Doi tuong Figure chua bieu do CFR.

    Ngoai le:
        Khong chu dong phat sinh.
    """
    fig, ax = plt.subplots(figsize=(11, 5))
    x = range(len(thang))

    cot = ax.bar(
        x, thang["mean_cfr"],
        color="steelblue",
        label="CFR trung bình",
    )

    if thang["mean_cfr"].notna().any():
        vi_tri_max = thang["mean_cfr"].argmax()
        cot[vi_tri_max].set_color("midnightblue")

    ax.bar_label(cot, fmt="%.2f", padding=3)

    ax.scatter(
        [i + 0.28 for i in x], thang["pooled_cfr"],
        color="darkorange", marker="D", label="CFR gộp",
    )

    ax.set_xticks(
        x, thang["period"].dt.strftime("%m/%Y"), rotation=45,
    )
    ax.set(
        xlabel="Tháng",
        ylabel="CFR (%)",
        title="Diễn biến CFR theo tháng",
    )
    ax.set_ylim(bottom=0)
    ax.set_axisbelow(True)
    ax.grid(axis="y", linestyle="--", alpha=0.3)
    ax.margins(y=0.12)
    ax.legend()
    fig.tight_layout()

    return fig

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

class BieuDoCOVID:
    def __init__(self, phan_tich, thu_muc_ra):
        self.pt = phan_tich
        self.out = Path(thu_muc_ra)

    def _luu(self, fig, ten):
        self.out.mkdir(parents=True, exist_ok=True)
        path = self.out / ten
        try:
            fig.savefig(path, dpi=self.pt.cau_hinh['bieu_do']['dpi'],
                        bbox_inches='tight')
        finally:
            plt.close(fig)
        return path

    def ve_tat_ca(self):
        pt = self.pt
        _, thang, _ = pt.tra_loi_q2()
        vn = pt.cau_hinh['phan_tich']['iso_viet_nam']
        return [
            self._luu(ve_q1(pt.tra_loi_q1()), 'h1_cfr_2020.png'),
            self._luu(ve_nhom_q2(thang), 'h2_nhom_vaccine.png'),
            self._luu(ve_ty_so_q2(thang), 'h3_ty_so_cfr.png'),
            self._luu(ve_hang_q3(pt.tra_loi_q3(), vn), 'h4_dong_nam_a.png'),
            self._luu(ve_nam_q3(pt.theo_nam_q3()), 'h5_dong_nam_a_theo_nam.png')
        ]

def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
    pt = PhanTichCOVID.from_dataframe(df, CauHinh())
    return BieuDoCOVID(pt, thu_muc_ra).ve_tat_ca()