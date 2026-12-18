"""Biểu đồ Q1–Q3. Các hàm vẽ trả Figure để dùng cả trong notebook và khi xuất PNG."""

from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.patches import Patch

from .cau_hinh import CauHinh
from .lop_co_so import DuLieuCOVIDError
from .phan_tich import PhanTichCOVID

XANH = "#13776F"
CAM = "#C65D27"
DAM = "#163953"
NHAT = "#82B4C2"


def _khung(tieu_de: str, truc_x: str, truc_y: str, luoi: str = "y") -> tuple[Figure, Axes]:
    fig = Figure(figsize=(10.8, 5.3), layout="constrained")
    ax = fig.subplots()
    ax.set_title(tieu_de, loc="left", pad=16, weight="bold", fontsize=15, color=DAM)
    ax.set_xlabel(truc_x, labelpad=8)
    ax.set_ylabel(truc_y, labelpad=8)
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color("#ABC1CB")
    ax.tick_params(length=0, pad=6, colors=DAM)
    ax.set_axisbelow(True)
    ax.grid(axis=luoi, color="#DBE5EA", linewidth=0.7)
    return fig, ax


def _thieu(ax: Axes) -> None:
    ax.text(
        0.5,
        0.5,
        "Không có dữ liệu hợp lệ trong kỳ đã chọn.",
        transform=ax.transAxes,
        ha="center",
        va="center",
        color=DAM,
    )
    ax.set_axis_off()


def ve_q1(thang: pd.DataFrame) -> Figure:
    """So sánh trung bình CFR các nước với tỷ lệ gộp theo tháng.

    Tham so:
        thang: Bảng trả về bởi tra_loi_q1.

    Tra ve:
        Hình cột và điểm của Q1.

    Ngoai le:
        Không phát sinh ngoại lệ riêng.
    """
    nam = thang.period.iloc[0].year if len(thang) else ""
    fig, ax = _khung(f"CFR trung bình và CFR gộp theo tháng  •  {nam}", "Tháng", "CFR (%)")
    if thang.empty or not thang.mean_cfr.notna().any():
        _thieu(ax)
        return fig
    x = np.arange(len(thang))
    cot = ax.bar(x, thang.mean_cfr, width=0.64, color=NHAT, label="Trung bình các nước")
    cot[thang.mean_cfr.argmax()].set_color(DAM)
    ax.bar_label(cot, fmt="%.2f", padding=4, fontsize=9, color=DAM)
    ax.scatter(x + 0.34, thang.pooled_cfr, marker="D", color=CAM, s=32, label="CFR gộp")
    ax.set_xticks(x, thang.period.dt.strftime("%m"))
    ax.set_ylim(0, max(thang.mean_cfr.max(), thang.pooled_cfr.max(), 0.1) * 1.18)
    ax.legend(frameon=False, loc="upper right")
    return fig


def ve_nhom_q2(thang: pd.DataFrame, cau_hinh: CauHinh | None = None) -> Figure:
    """Vẽ CFR từng nhóm tiêm chủng và đánh dấu tháng thiếu dữ liệu.

    Tham so:
        thang: Bảng so sánh theo tháng của Q2.
        cau_hinh: Cấu hình dùng để ghi ngưỡng vào chú giải.

    Tra ve:
        Hình cột ghép theo tháng.

    Ngoai le:
        CauHinhError: không đọc được cấu hình.
    """
    t = (cau_hinh or CauHinh())["tiem_chung"]
    fig, ax = _khung("CFR theo mức độ tiêm đủ liều đầu tháng", "Tháng / năm", "CFR (%)")
    if thang.empty or thang[["high_mean_cfr", "low_mean_cfr"]].isna().all().all():
        _thieu(ax)
        return fig
    x = np.arange(len(thang))
    nhan_thieu = "Thiếu dữ liệu"
    for cot, lech, mau, nhan in [
        ("high_mean_cfr", -0.2, XANH, f"Tiêm cao (≥ {t['nguong_cao']}%)"),
        ("low_mean_cfr", 0.2, CAM, f"Tiêm thấp (< {t['nguong_thap']}%)"),
    ]:
        ax.bar(x + lech, thang[cot], width=0.38, color=mau, label=nhan)
        thieu = thang[cot].isna()
        if thieu.any():
            ax.scatter(
                x[thieu] + lech,
                np.zeros(thieu.sum()),
                marker="x",
                s=23,
                color=DAM,
                label=nhan_thieu,
                clip_on=False,
                zorder=3,
            )
            nhan_thieu = "_nolegend_"
    ax.set_xticks(x, thang.period.dt.strftime("%m/%y"), rotation=60)
    ax.set_ylim(bottom=0, top=max(0.1, ax.get_ylim()[1]) * 1.20)
    ax.legend(frameon=False, ncol=3, loc="upper left", fontsize=9)
    return fig


def ve_ty_so_q2(thang: pd.DataFrame) -> Figure:
    """So sánh tỷ số thấp trên cao theo tháng với mốc bằng nhau.

    Tham so:
        thang: Bảng so sánh theo tháng của Q2.

    Tra ve:
        Hình đường, để trống kỳ không so sánh được.

    Ngoai le:
        Không phát sinh ngoại lệ riêng.
    """
    fig, ax = _khung("Tỷ số CFR giữa hai nhóm tiêm chủng", "Tháng / năm", "Tỷ số (lần)")
    if thang.empty or thang.ratio_low_high.isna().all():
        _thieu(ax)
        return fig
    hop_le = thang.ratio_low_high.notna()
    bang = thang.loc[hop_le.idxmax() : hop_le[::-1].idxmax()]
    x = np.arange(len(bang))
    ax.plot(x, bang.ratio_low_high, marker="o", color=XANH, lw=2.2, label="Tiêm thấp / tiêm cao")
    ax.axhline(1, ls="--", color=CAM, label="Hai nhóm bằng nhau (1 lần)")
    ax.set_xticks(x, bang.period.dt.strftime("%m/%y"), rotation=45)
    ax.set_ylim(bottom=0, top=max(1, bang.ratio_low_high.max()) * 1.22)
    ax.legend(frameon=False, loc="upper right", ncol=2, fontsize=9)
    return fig


def ve_hang_q3(hang: pd.DataFrame, iso_vn: str) -> Figure:
    """Xếp giảm dần CFR toàn kỳ ở Đông Nam Á.

    Tham so:
        hang: Bảng xếp hạng Q3.
        iso_vn: Mã Việt Nam lấy từ cấu hình.

    Tra ve:
        Hình thanh ngang có nhãn số.

    Ngoai le:
        Không phát sinh ngoại lệ riêng.
    """
    bang = hang.dropna(subset=["rank"]).sort_values("rank")
    fig, ax = _khung("CFR toàn kỳ tại Đông Nam Á", "CFR toàn kỳ (%)", "Quốc gia", "x")
    if bang.empty:
        _thieu(ax)
        return fig
    mau = [CAM if ma == iso_vn else XANH for ma in bang.iso_code]
    thanh = ax.barh(bang.country, bang.cfr, color=mau, height=0.63)
    ax.bar_label(thanh, fmt="%.3f", padding=5, color=DAM, fontsize=9)
    ax.invert_yaxis()
    ax.set_xlim(0, max(0.1, bang.cfr.max()) * 1.16)
    ax.legend(
        handles=[Patch(color=CAM, label="Việt Nam"), Patch(color=XANH, label="Các nước khác")],
        frameon=False,
        loc="lower right",
    )
    return fig


def ve_nam_q3(nam: pd.DataFrame) -> Figure:
    """So sánh CFR theo quốc gia và năm trên một thang màu chung.

    Tham so:
        nam: Bảng quốc gia theo năm.

    Tra ve:
        Bản đồ nhiệt với đơn vị phần trăm.

    Ngoai le:
        Không phát sinh ngoại lệ riêng.
    """
    fig, ax = _khung("CFR từng năm tại Đông Nam Á", "Năm", "Quốc gia")
    if nam.empty or nam.cfr.isna().all():
        _thieu(ax)
        return fig
    luoi = nam.assign(year=nam.period.dt.year).pivot(
        index="country", columns="year", values="cfr"
    )
    ax.grid(False)
    im = ax.imshow(luoi, aspect="auto", cmap="YlGnBu", vmin=0)
    ax.set_xticks(range(len(luoi.columns)), luoi.columns)
    ax.set_yticks(range(len(luoi)), luoi.index)
    for (i, j), ty_le in np.ndenumerate(luoi.to_numpy()):
        nhan = f"{ty_le:.3f}" if pd.notna(ty_le) else "–"
        mau = "white" if im.norm(ty_le) > 0.57 else DAM
        ax.text(j, i, nhan, ha="center", va="center", color=mau, fontsize=9)
    fig.colorbar(im, ax=ax, label="CFR (%)")
    return fig


class BieuDoCOVID:
    """Xuất năm biểu đồ từ cùng một đối tượng phân tích.

    Tham so:
        phan_tich: Đối tượng cung cấp dữ liệu Q1–Q3 và cấu hình.
        thu_muc_ra: Thư mục đích dùng chung.

    Tra ve:
        Bộ vẽ biểu đồ của nhóm.

    Ngoai le:
        DuLieuCOVIDError: không ghi được hình.
    """

    def __init__(self, phan_tich: PhanTichCOVID, thu_muc_ra: str | Path) -> None:
        """Gắn bộ phân tích và thư mục đích với bộ vẽ.

        Tham so:
            phan_tich: Đối tượng điều phối Q1–Q3.
            thu_muc_ra: Thư mục nhận hình.

        Tra ve:
            Không trả giá trị.

        Ngoai le:
            Không phát sinh ngoại lệ riêng.
        """
        self.pt = phan_tich
        self.out = Path(thu_muc_ra)

    def _luu(self, fig: Figure, ten: str) -> Path:
        tep = self.out / ten
        try:
            self.out.mkdir(parents=True, exist_ok=True)
            fig.savefig(tep, dpi=self.pt.cau_hinh["bieu_do"]["dpi"], bbox_inches="tight")
        except OSError as loi:
            raise DuLieuCOVIDError(f"Không ghi được hình {tep}: {loi}") from loi
        return tep

    def ve_tat_ca(self) -> list[Path]:
        """Ghi các hình Q1, Q2 và Q3 theo thứ tự trong YAML.

        Tham so:
            Không có tham số ngoài self.

        Tra ve:
            Danh sách đường dẫn đến các PNG đã ghi.

        Ngoai le:
            DuLieuCOVIDError: thư mục không ghi được hoặc dữ liệu không hợp lệ.
        """
        cfg = self.pt.cau_hinh
        ten = cfg["bieu_do"]["ten_tep"]
        _, thang, _ = self.pt.tra_loi_q2()
        nam = cfg["phan_tich"]["nam_q1"]
        ma = cfg["phan_tich"]["iso_viet_nam"]
        return [
            self._luu(ve_q1(self.pt.tra_loi_q1()), ten[0].format(nam=nam)),
            self._luu(ve_nhom_q2(thang, cfg), ten[1]),
            self._luu(ve_ty_so_q2(thang), ten[2]),
            self._luu(ve_hang_q3(self.pt.tra_loi_q3(), ma), ten[3]),
            self._luu(ve_nam_q3(self.pt.theo_nam_q3()), ten[4]),
        ]


def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
    """Xuất hình thống kê cho bảng đã ghép.

    Tham so:
        df: Bảng quốc gia theo ngày.
        thu_muc_ra: Thư mục duy nhất dùng để ghi hình.

    Tra ve:
        Danh sách đường dẫn các hình PNG theo thứ tự Q1–Q3.

    Ngoai le:
        DuLieuCOVIDError: dữ liệu sai lược đồ hoặc không thể ghi hình.
    """
    pt = PhanTichCOVID.from_dataframe(df, CauHinh())
    return BieuDoCOVID(pt, thu_muc_ra).ve_tat_ca()
