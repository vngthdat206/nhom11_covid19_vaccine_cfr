"""Các lớp phân tích dữ liệu COVID-19 và tiêm chủng."""

import numpy as np
import pandas as pd

from .lop_co_so import (
    DuLieuCOVIDError,
    GiaTriThieuError,
    KhoaKhongHopLeError,
    kiem_tra_bang,
)


COT_PHAN_TICH = [
    "iso_code",
    "country",
    "date",
    "new_cases",
    "new_deaths",
    "confirmed_cases",
    "deaths",
    "vaccination_rate",
]

class QuocGia:
    """Đại diện dữ liệu COVID-19 và tiêm chủng của một quốc gia."""

    def __init__(self, du_lieu: pd.DataFrame) -> None:
        """Khởi tạo đối tượng từ bảng dữ liệu của một quốc gia.

        Tham so:
            du_lieu: DataFrame chứa dữ liệu quốc gia theo ngày.

        Tra ve:
            Không trả giá trị.

        Ngoai le:
            DuLieuCOVIDError: Bảng rỗng, thiếu cột, thiếu giá trị,
                ngày không hợp lệ hoặc khóa không duy nhất.
        """
        kiem_tra_bang(
            du_lieu,
            COT_PHAN_TICH,
            COT_PHAN_TICH[:-1],
        )

        self._du_lieu = du_lieu.copy()

        try:
            self._du_lieu["date"] = pd.to_datetime(
                self._du_lieu["date"],
                format="%Y-%m-%d",
                errors="raise",
            )
        except (ValueError, TypeError) as loi:
            raise DuLieuCOVIDError("Ngày báo cáo không hợp lệ.") from loi

        if self._du_lieu["date"].isna().any():
            raise GiaTriThieuError("Cột date có ngày bị thiếu.")

        self._du_lieu = (
            self._du_lieu
            .sort_values("date")
            .reset_index(drop=True)
        )

        if self._du_lieu["iso_code"].nunique() != 1:
            raise KhoaKhongHopLeError(
                "QuocGia chỉ được chứa một mã quốc gia."
            )

        if self._du_lieu["date"].duplicated().any():
            raise KhoaKhongHopLeError(
                "Mỗi ngày chỉ được có một bản ghi."
            )

        dau = self._du_lieu.iloc[0]

        self.ten = str(dau["country"])
        self.iso_code = str(dau["iso_code"])
        self.khu_vuc = str(dau.get("region", "Other"))
        self.vi_do = dau.get("Lat", np.nan)
        self.kinh_do = dau.get("Long", np.nan)

    def __repr__(self) -> str:
        """Biểu diễn thông tin nhận diện của quốc gia.

        Tham so:
            Không có tham số ngoài self.

        Tra ve:
            Chuỗi chứa tên, mã quốc gia và số ngày quan sát.

        Ngoai le:
            Không chủ động phát sinh ngoại lệ.
        """
        return f"QuocGia({self.ten!r}, {self.iso_code!r}, {len(self)} ngay)"

    def __len__(self) -> int:
        """Trả về số bản ghi theo ngày của quốc gia.

        Tham so:
            Không có tham số ngoài self.

        Tra ve:
            Số nguyên biểu thị số ngày có bản ghi.

        Ngoai le:
            Không chủ động phát sinh ngoại lệ.
        """
        return len(self._du_lieu)

    @property
    def so_ngay_quan_sat(self) -> int:
        """Số ngày có bản ghi trong dữ liệu của quốc gia.

        Tham so:
            Không có tham số ngoài self.

        Tra ve:
            Số nguyên biểu thị số ngày quan sát.

        Ngoai le:
            Không chủ động phát sinh ngoại lệ.
        """
        return len(self)

    @staticmethod
    def tinh_ty_le(tu_vong: float, ca_mac: float) -> float:
        """Tính tỷ lệ tử vong trên số ca mắc theo phần trăm.

        Tham so:
            tu_vong: Số ca tử vong.
            ca_mac: Số ca mắc.

        Tra ve:
            Tỷ lệ tử vong theo phần trăm hoặc NaN nếu
            dữ liệu thiếu, mẫu số không dương hoặc
            số ca tử vong âm.

        Ngoai le:
            Không chủ động phát sinh ngoại lệ.
        """
        if pd.isna(tu_vong) or pd.isna(ca_mac):
            return np.nan

        if ca_mac <= 0 or tu_vong < 0:
            return np.nan

        return float(tu_vong / ca_mac * 100)

    def lay_du_lieu(
        self,
        bat_dau: str | pd.Timestamp | None = None,
        ket_thuc: str | pd.Timestamp | None = None,
    ) -> pd.DataFrame:
        """Lấy dữ liệu quốc gia trong khoảng ngày được chọn.

        Tham so:
            bat_dau: Ngày bắt đầu, lấy cả ngày này.
            ket_thuc: Ngày kết thúc, lấy cả ngày này.

        Tra ve:
            Bản sao DataFrame trong khoảng ngày.
            Nếu không có bản ghi, trả về DataFrame rỗng.

        Ngoai le:
            DuLieuCOVIDError: Mốc ngày không hợp lệ hoặc
                ngày bắt đầu lớn hơn ngày kết thúc.
        """
        try:
            if bat_dau is not None:
                bat_dau = pd.Timestamp(bat_dau)

            if ket_thuc is not None:
                ket_thuc = pd.Timestamp(ket_thuc)

        except (ValueError, TypeError) as loi:
            raise DuLieuCOVIDError(
                "Mốc ngày phân tích không hợp lệ."
            ) from loi

        if (
            bat_dau is not None and pd.isna(bat_dau)
        ) or (
            ket_thuc is not None and pd.isna(ket_thuc)
        ):
            raise DuLieuCOVIDError(
                "Mốc ngày phân tích không được thiếu."
            )

        if bat_dau is not None and ket_thuc is not None:
            if bat_dau > ket_thuc:
                raise DuLieuCOVIDError(
                    "Ngày bắt đầu phải không lớn hơn ngày kết thúc."
                )

        bang = self._du_lieu

        if bat_dau is not None:
            bang = bang.loc[bang["date"] >= bat_dau]

        if ket_thuc is not None:
            bang = bang.loc[bang["date"] <= ket_thuc]

        return bang.copy()

    def tong_ca_mac(
        self,
        bat_dau: str | pd.Timestamp | None = None,
        ket_thuc: str | pd.Timestamp | None = None,
    ) -> float:
        """Tính tổng số ca mắc mới trong khoảng ngày.

        Tham so:
            bat_dau: Ngày bắt đầu của khoảng phân tích.
            ket_thuc: Ngày kết thúc của khoảng phân tích.

        Tra ve:
            Tổng số ca mắc mới hoặc NaN nếu không có dữ liệu.

        Ngoai le:
            DuLieuCOVIDError: Khoảng ngày không hợp lệ.
        """
        bang = self.lay_du_lieu(bat_dau, ket_thuc)

        return float(bang["new_cases"].sum(min_count=1))

    def tong_tu_vong(
        self,
        bat_dau: str | pd.Timestamp | None = None,
        ket_thuc: str | pd.Timestamp | None = None,
    ) -> float:
        """Tính tổng số ca tử vong mới trong khoảng ngày.

        Tham so:
            bat_dau: Ngày bắt đầu của khoảng phân tích.
            ket_thuc: Ngày kết thúc của khoảng phân tích.

        Tra ve:
            Tổng số ca tử vong mới hoặc NaN nếu không có dữ liệu.

        Ngoai le:
            DuLieuCOVIDError: Khoảng ngày không hợp lệ.
        """
        bang = self.lay_du_lieu(bat_dau, ket_thuc)

        return float(bang["new_deaths"].sum(min_count=1))

    def tinh_cfr(
        self,
        bat_dau: str | pd.Timestamp | None = None,
        ket_thuc: str | pd.Timestamp | None = None,
    ) -> float:
        """Tính CFR theo tổng ca mắc và tử vong trong kỳ.

        Tham so:
            bat_dau: Ngày bắt đầu của khoảng phân tích.
            ket_thuc: Ngày kết thúc của khoảng phân tích.

        Tra ve:
            CFR theo phần trăm hoặc NaN nếu không xác định.

        Ngoai le:
            DuLieuCOVIDError: Khoảng ngày không hợp lệ.
        """
        ca_mac = self.tong_ca_mac(bat_dau, ket_thuc)
        tu_vong = self.tong_tu_vong(bat_dau, ket_thuc)

        return self.tinh_ty_le(tu_vong, ca_mac)

    @property
    def cfr_tich_luy_cuoi_ky(self) -> float:
        """Tính CFR tích lũy tại ngày quan sát cuối cùng.

        Tham so:
            Không có tham số ngoài self.

        Tra ve:
            CFR tích lũy theo phần trăm hoặc NaN nếu
            không đủ điều kiện tính tỷ lệ.

        Ngoai le:
            Không chủ động phát sinh ngoại lệ.
        """
        cuoi = self._du_lieu.iloc[-1]

        return self.tinh_ty_le(
            cuoi["deaths"],
            cuoi["confirmed_cases"],
        )

    def _cfr_theo_ky(self, tan_suat: str) -> pd.DataFrame:
        """Tổng hợp số ca, tử vong và CFR theo kỳ thời gian.

        Tham so:
            tan_suat: Tần suất tổng hợp, M theo tháng
                hoặc Y theo năm.

        Tra ve:
            DataFrame chứa kỳ thời gian, tổng ca mắc,
            tổng tử vong, số ngày quan sát, CFR và
            thông tin nhận diện quốc gia.

        Ngoai le:
            DuLieuCOVIDError: Tần suất không được hỗ trợ.
        """
        if tan_suat not in ("M", "Y"):
            raise DuLieuCOVIDError(
                "Tần suất phải là M (tháng) hoặc Y (năm)."
            )

        bang = self._du_lieu.copy()

        bang["period"] = (
            bang["date"]
            .dt.to_period(tan_suat)
            .dt.start_time
        )

        kq = bang.groupby("period", as_index=False).agg(
            cases=("new_cases", "sum"),
            deaths=("new_deaths", "sum"),
            observed_days=("date", "size"),
        )

        kq["cfr"] = [
            self.tinh_ty_le(d, c)
            for d, c in zip(kq["deaths"], kq["cases"])
        ]

        kq["iso_code"] = self.iso_code
        kq["country"] = self.ten

        return kq

    def cfr_theo_thang(
        self,
        nam: int | None = None,
    ) -> pd.DataFrame:
        """Tổng hợp CFR theo từng tháng của quốc gia.

        Tham so:
            nam: Năm cần phân tích. Nếu là None,
                lấy tất cả các năm có trong dữ liệu.

        Tra ve:
            DataFrame chứa tổng ca mắc, tử vong,
            số ngày quan sát và CFR của từng tháng.

        Ngoai le:
            Không chủ động phát sinh ngoại lệ riêng.
        """
        bang = self._cfr_theo_ky("M")

        if nam is None:
            return bang

        return bang.loc[
            bang["period"].dt.year == nam
        ].copy()

    def cfr_theo_nam(self) -> pd.DataFrame:
        """Tổng hợp CFR theo từng năm của quốc gia.

        Tham so:
            Không có tham số ngoài self.

        Tra ve:
            DataFrame chứa tổng ca mắc, tử vong,
            số ngày quan sát và CFR của từng năm.

        Ngoai le:
            Không chủ động phát sinh ngoại lệ riêng.
        """
        return self._cfr_theo_ky("Y")