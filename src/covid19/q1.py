import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.figure import Figure

from covid19.phan_tich import PhanTichCOVID, QuocGia


def chi_tiet_q1(pt: PhanTichCOVID) -> pd.DataFrame:
    """Lap bang CFR quoc gia theo thang trong nam Q1.

    Tham so:
        pt: doi tuong phan tich COVID-19.

    Tra ve:
        Bang CFR cua tung quoc gia theo thang trong nam Q1.

    Ngoai le:
        Khong chu dong phat sinh.
    """
    nam = pt.cau_hinh["phan_tich"]["nam_q1"]
    thang = pt.toan_cau.cfr_theo_thang()
    return thang[thang["period"].dt.year == nam].copy()


def tra_loi_q1(pt: PhanTichCOVID) -> pd.DataFrame:
    """Tong hop cac chi so CFR theo tung thang.

    Tham so:
        pt: doi tuong phan tich COVID-19.

    Tra ve:
        Bang thong ke CFR trung binh, trung vi va gop theo thang.

    Ngoai le:
        Khong chu dong phat sinh.
    """
    ket_qua = []

    for period, bang in chi_tiet_q1(pt).groupby("period"):
        hop_le = bang.dropna(subset=["cfr"])

        ket_qua.append({
            "period": period,
            "countries_total": len(bang),
            "countries_valid": len(hop_le),
            "countries_invalid": len(bang) - len(hop_le),
            "mean_cfr": hop_le["cfr"].mean(),
            "median_cfr": hop_le["cfr"].median(),
            "pooled_cfr": QuocGia.tinh_ty_le(
                hop_le["deaths"].sum(),
                hop_le["cases"].sum(),
            ),
            "max_cfr": hop_le["cfr"].max(),
        })

    return pd.DataFrame(ket_qua, columns=[
        "period", "countries_total", "countries_valid",
        "countries_invalid", "mean_cfr", "median_cfr",
        "pooled_cfr", "max_cfr",
    ])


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