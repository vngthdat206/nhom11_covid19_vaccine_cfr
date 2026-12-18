"""Các lớp phân tích dữ liệu COVID-19 và tiêm chủng."""

import numpy as np
import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import (
    DuLieuCOVIDError,
    GiaTriThieuError,
    KhoaKhongHopLeError,
    kiem_tra_bang,
)


class QuocGia:
    """Đại diện dữ liệu COVID-19 và tiêm chủng của một quốc gia.

    Tham so:
        du_lieu: Bảng chứa một mã duy nhất.
        cot: Lược đồ phân tích tùy chọn.

    Tra ve:
        Đối tượng chứa chuỗi thời gian của một nước.

    Ngoai le:
        DuLieuCOVIDError: khóa hoặc dữ liệu phân tích không hợp lệ.
    """

    def __init__(self, du_lieu: pd.DataFrame, cot: list[str] | None = None) -> None:
        """Khởi tạo đối tượng từ bảng dữ liệu của một quốc gia.

        Tham so:
            du_lieu: DataFrame chứa dữ liệu quốc gia theo ngày.

        Tra ve:
            Không trả giá trị.

        Ngoai le:
            DuLieuCOVIDError: Bảng rỗng, thiếu cột, thiếu giá trị,
                ngày không hợp lệ hoặc khóa không duy nhất.
        """
        cot = cot or CauHinh()["luoc_do"]["phan_tich"]
        kiem_tra_bang(du_lieu, cot, [c for c in cot if c != "vaccination_rate"])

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

        self._du_lieu = self._du_lieu.sort_values("date").reset_index(drop=True)

        if self._du_lieu["country"].nunique() != 1:
            raise KhoaKhongHopLeError("Một mã không thể ứng với nhiều tên quốc gia.")
        if self._du_lieu["iso_code"].nunique() != 1:
            raise KhoaKhongHopLeError("QuocGia chỉ được chứa một mã quốc gia.")

        if self._du_lieu["date"].duplicated().any():
            raise KhoaKhongHopLeError("Mỗi ngày chỉ được có một bản ghi.")

        dau = self._du_lieu.iloc[0]

        self.ten = str(dau["country"])
        self.iso_code = str(dau["iso_code"])
        self.khu_vuc = str(dau.get("region", "Other"))
        self.vi_do = dau.get("Lat", np.nan)
        self.kinh_do = dau.get("Long", np.nan)

        self._bao_cao_vaccine = (
            self._du_lieu[["date", "vaccination_rate"]]
            .dropna(subset=["vaccination_rate"])
            .reset_index(drop=True)
            .copy()
        )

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
            raise DuLieuCOVIDError("Mốc ngày phân tích không hợp lệ.") from loi

        if (bat_dau is not None and pd.isna(bat_dau)) or (
            ket_thuc is not None and pd.isna(ket_thuc)
        ):
            raise DuLieuCOVIDError("Mốc ngày phân tích không được thiếu.")

        if bat_dau is not None and ket_thuc is not None:
            if bat_dau > ket_thuc:
                raise DuLieuCOVIDError("Ngày bắt đầu phải không lớn hơn ngày kết thúc.")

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
            raise DuLieuCOVIDError("Tần suất phải là M (tháng) hoặc Y (năm).")

        bang = self._du_lieu.copy()

        bang["period"] = bang["date"].dt.to_period(tan_suat).dt.start_time

        kq = bang.groupby("period", as_index=False).agg(
            cases=("new_cases", "sum"),
            deaths=("new_deaths", "sum"),
            observed_days=("date", "size"),
        )

        kq["cfr"] = [self.tinh_ty_le(d, c) for d, c in zip(kq["deaths"], kq["cases"])]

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

        return bang.loc[bang["period"].dt.year == nam].copy()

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

    def ty_le_tiem_chung(
        self,
        tai_ngay: str | pd.Timestamp,
        toi_da_ngay: int,
    ) -> dict:
        """Tra cứu báo cáo vaccine gần nhất tại một ngày.

        Tham so:
            tai_ngay: Ngày cần tra cứu. Không sử dụng
                báo cáo sau ngày này.
            toi_da_ngay: Độ cũ tối đa của báo cáo,
                tính theo số ngày lịch.

        Tra ve:
            Dictionary chứa tỷ lệ tiêm chủng, ngày
            báo cáo, độ cũ và trạng thái báo cáo.

        Ngoai le:
            DuLieuCOVIDError: Mốc ngày hoặc giới hạn
                độ cũ không hợp lệ.
        """
        try:
            moc = pd.Timestamp(tai_ngay)
        except (ValueError, TypeError) as loi:
            raise DuLieuCOVIDError("Mốc ngày tra cứu vaccine không hợp lệ.") from loi

        if pd.isna(moc) or tai_ngay is None:
            raise DuLieuCOVIDError("Mốc ngày tra cứu vaccine không được thiếu.")

        if (
            isinstance(toi_da_ngay, bool)
            or not isinstance(toi_da_ngay, (int, np.integer))
            or toi_da_ngay < 0
        ):
            raise DuLieuCOVIDError("Độ cũ tối đa phải là số nguyên không âm.")

        bang = self._bao_cao_vaccine

        vi_tri = (
            bang["date"].searchsorted(
                moc,
                side="right",
            )
            - 1
        )

        if vi_tri < 0:
            return {
                "rate": np.nan,
                "report_date": pd.NaT,
                "age_days": np.nan,
                "status": "no_report",
            }

        dong = bang.iloc[vi_tri]

        rate = float(dong["vaccination_rate"])
        ngay_bao_cao = dong["date"]
        age = (moc - ngay_bao_cao).days

        status = "valid"

        if not 0 <= rate <= 100:
            status = "out_of_range"
        elif age > toi_da_ngay:
            status = "stale"

        return {
            "rate": rate,
            "report_date": ngay_bao_cao,
            "age_days": age,
            "status": status,
        }

    def phan_loai_tiem_chung(
        self,
        tai_ngay: str | pd.Timestamp,
        nguong_cao: float,
        nguong_thap: float,
        toi_da_ngay: int,
    ) -> dict:
        """Phân loại quốc gia theo tỷ lệ tiêm chủng tại một ngày.

        Tham so:
            tai_ngay: Ngày cần phân loại.
            nguong_cao: Ngưỡng tối thiểu của nhóm tiêm chủng cao (%).
            nguong_thap: Ngưỡng trên loại trừ của nhóm thấp (%).
            toi_da_ngay: Số ngày tối đa chấp nhận báo cáo cũ.

        Tra ve:
            Dictionary chứa rate, report_date, age_days, status và group.

        Ngoai le:
            DuLieuCOVIDError: Nếu các ngưỡng phân loại
                không hợp lệ.
        """
        if not (0 <= nguong_thap < nguong_cao <= 100):
            raise DuLieuCOVIDError("Cần thỏa mãn 0 <= nguong_thap < nguong_cao <= 100.")

        kq = self.ty_le_tiem_chung(tai_ngay, toi_da_ngay)

        if kq["status"] != "valid":
            nhom = "unknown"
        elif kq["rate"] >= nguong_cao:
            nhom = "high"
        elif kq["rate"] < nguong_thap:
            nhom = "low"
        else:
            nhom = "middle"

        return {**kq, "group": nhom}


class NhomQuocGia:
    """Chứa các đối tượng quốc gia và thực hiện thống kê so sánh chung.

    Tham so:
        ten_nhom: Tên hiển thị.
        danh_sach_quoc_gia: Các đối tượng QuocGia.

    Tra ve:
        Nhóm tra cứu bằng mã báo cáo.

    Ngoai le:
        KhoaKhongHopLeError: mã quốc gia không duy nhất.
    """

    def __init__(self, ten_nhom: str, danh_sach_quoc_gia: list[QuocGia]) -> None:
        """Khởi tạo đối tượng và lưu các thuộc tính cần thiết.

        Tham so:
            ten_nhom: Tên hiển thị của tập quốc gia.
            danh_sach_quoc_gia: Các đối tượng QuocGia khác mã.

        Tra ve:
            Không trả giá trị.

        Ngoai le:
            KhoaKhongHopLeError: hai quốc gia có cùng mã.
        """
        self.ten_nhom = ten_nhom
        self._quoc_gia = {q.iso_code: q for q in danh_sach_quoc_gia}
        if len(self._quoc_gia) != len(danh_sach_quoc_gia):
            raise KhoaKhongHopLeError("Nhóm có mã quốc gia trùng.")

    @classmethod
    def from_dataframe(
        cls, ten_nhom: str, df: pd.DataFrame, cot: list[str] | None = None
    ) -> "NhomQuocGia":
        """Tạo một đối tượng QuocGia cho mỗi mã trong bảng hợp nhất.

        Tham so:
            ten_nhom: Tên hiển thị của tập quốc gia.
            cot: Danh sách cột phân tích bắt buộc trong cấu hình.
            df: Bảng dữ liệu đầu vào; không thay đổi đối tượng được truyền.

        Tra ve:
            Nhóm gồm các đối tượng QuocGia có mã khác nhau.

        Ngoai le:
            DuLieuCOVIDError: bảng rỗng hoặc thiếu cột/khóa bắt buộc.
        """
        cot = cot or CauHinh()["luoc_do"]["phan_tich"]
        kiem_tra_bang(df, cot, [c for c in cot if c != "vaccination_rate"])
        return cls(ten_nhom, [QuocGia(nhom, cot) for _, nhom in df.groupby("iso_code")])

    def __len__(self) -> int:
        """Số quốc gia trong nhóm.

        Tham so:
            Không có tham số ngoài self.

        Tra ve:
            Số nguyên.

        Ngoai le:
            Không phát sinh ngoại lệ riêng.
        """
        return len(self._quoc_gia)

    def __getitem__(self, iso_code: str) -> QuocGia:
        """Truy xuất quốc gia qua mã ISO hoặc mã báo cáo tương đương.

        Tham so:
            iso_code: Mã quốc gia hoặc thực thể báo cáo đã chuẩn hóa.

        Tra ve:
            QuocGia có mã cần tra cứu.

        Ngoai le:
            KhoaKhongHopLeError: không có mã yêu cầu trong nhóm (nếu là NhomQuocGia).
        """
        if iso_code not in self._quoc_gia:
            raise KhoaKhongHopLeError(f"Không có mã {iso_code} trong {self.ten_nhom}.")
        return self._quoc_gia[iso_code]

    @property
    def danh_sach(self) -> list[QuocGia]:
        """Danh sách các đối tượng hiện tại; không trả dict nội bộ.

        Tham so:
            Không có tham số ngoài self.

        Tra ve:
            Danh sách quốc gia trong nhóm.

        Ngoai le:
            Không phát sinh ngoại lệ riêng.
        """
        return list(self._quoc_gia.values())

    def chon_nhom(self, ten: str, cac_ma: list[str]) -> "NhomQuocGia":
        """Tạo nhóm từ các mã có trong dữ liệu, tái sử dụng cùng đối tượng.

        Tham so:
            ten: Tên nhóm mới.
            cac_ma: Danh sách mã thực thể cần chọn.

        Tra ve:
            Nhóm con gồm các mã có mặt trong nhóm hiện tại.

        Ngoai le:
            Không phát sinh ngoại lệ riêng.
        """
        return NhomQuocGia(ten, [q for q in self.danh_sach if q.iso_code in cac_ma])

    def xep_hang_cfr(
        self, bat_dau: str | pd.Timestamp, ket_thuc: str | pd.Timestamp
    ) -> pd.DataFrame:
        """Xếp giảm dần theo CFR; đồng hạng dùng hạng nhỏ nhất.

        Tham so:
            bat_dau: Ngày bắt đầu kỳ, tính cả mốc này.
            ket_thuc: Ngày kết thúc kỳ, tính cả mốc này.

        Tra ve:
            DataFrame kết quả, không ghi tệp.

        Ngoai le:
            Không phát sinh ngoại lệ riêng.
        """
        rows = []
        for q in self.danh_sach:
            c, d = q.tong_ca_mac(bat_dau, ket_thuc), q.tong_tu_vong(bat_dau, ket_thuc)
            rows.append(
                {
                    "iso_code": q.iso_code,
                    "country": q.ten,
                    "cases": c,
                    "deaths": d,
                    "cfr": q.tinh_ty_le(d, c),
                }
            )
        bang = pd.DataFrame(rows, columns=["iso_code", "country", "cases", "deaths", "cfr"])
        bang["rank"] = bang["cfr"].rank(method="min", ascending=False).astype("Int64")
        return bang.sort_values(["rank", "country"]).reset_index(drop=True)

    def cfr_trung_binh(self, bat_dau: str | pd.Timestamp, ket_thuc: str | pd.Timestamp) -> float:
        """Trung bình cộng CFR của quốc gia hợp lệ; mỗi nước một trọng số.

        Tham so:
            bat_dau: Ngày bắt đầu kỳ, tính cả mốc này.
            ket_thuc: Ngày kết thúc kỳ, tính cả mốc này.

        Tra ve:
            Số thực hoặc NaN nếu tỷ lệ không xác định.

        Ngoai le:
            Không phát sinh ngoại lệ riêng.
        """
        return float(self.xep_hang_cfr(bat_dau, ket_thuc)["cfr"].mean())

    def cfr_gop(self, bat_dau: str | pd.Timestamp, ket_thuc: str | pd.Timestamp) -> float:
        """CFR từ tổng ca và tử vong của cùng tập quốc gia hợp lệ.

        Tham so:
            bat_dau: Ngày bắt đầu kỳ, tính cả mốc này.
            ket_thuc: Ngày kết thúc kỳ, tính cả mốc này.

        Tra ve:
            Số thực hoặc NaN nếu tỷ lệ không xác định.

        Ngoai le:
            Không phát sinh ngoại lệ riêng.
        """
        bang = self.xep_hang_cfr(bat_dau, ket_thuc).dropna(subset=["cfr"])
        return QuocGia.tinh_ty_le(bang["deaths"].sum(), bang["cases"].sum())

    def cfr_theo_thang(self, nam: int | None = None) -> pd.DataFrame:
        """Bảng chi tiết quốc gia-tháng, dùng lại phương thức của mỗi quốc gia.

        Tham so:
            nam: Năm cần lọc; None lấy tất cả các năm có trong dữ liệu.

        Tra ve:
            DataFrame kết quả, không ghi tệp.

        Ngoai le:
            Không phát sinh ngoại lệ riêng.
        """
        if not self.danh_sach:
            return pd.DataFrame(
                columns=[
                    "period",
                    "cases",
                    "deaths",
                    "observed_days",
                    "cfr",
                    "iso_code",
                    "country",
                ]
            )
        return pd.concat([q.cfr_theo_thang(nam) for q in self.danh_sach], ignore_index=True)

    def phan_nhom_tiem_chung(
        self,
        tai_ngay: str | pd.Timestamp,
        nguong_cao: float,
        nguong_thap: float,
        toi_da_ngay: int,
    ) -> dict[str, "NhomQuocGia"]:
        """Phân các quốc gia thành bốn nhóm tại một mốc; thành viên có thể thay đổi.

        Tham so:
            tai_ngay: Ngày mốc để truy xuất báo cáo không đến từ tương lai.
            nguong_cao: Ngưỡng tối thiểu (%) để xếp nhóm cao.
            nguong_thap: Ngưỡng trên loại trừ (%) của nhóm thấp.
            toi_da_ngay: Độ cũ tối đa của báo cáo tính theo ngày lịch.

        Tra ve:
            Bốn nhóm high, low, middle và unknown.

        Ngoai le:
            Không phát sinh ngoại lệ riêng.
        """
        ds = {k: [] for k in ("high", "low", "middle", "unknown")}
        for q in self.danh_sach:
            kq = q.phan_loai_tiem_chung(tai_ngay, nguong_cao, nguong_thap, toi_da_ngay)
            ds[kq["group"]].append(q)
        return {k: NhomQuocGia(k, v) for k, v in ds.items()}


class PhanTichCOVID:
    """Điều phối hai nhóm quốc gia và bảng tổng hợp tháng.

    Tham so:
        toan_cau, dong_nam_a: Hai nhóm dùng chung các QuocGia.
        cau_hinh: Cấu hình đã kiểm tra.

    Tra ve:
        Đối tượng PhanTichCOVID.

    Ngoai le:
        DuLieuCOVIDError nếu dữ liệu đầu vào không hợp lệ.
    """

    def __init__(self, toan_cau: NhomQuocGia, dong_nam_a: NhomQuocGia, cau_hinh: CauHinh) -> None:
        """Lưu hai nhóm và tính bảng quốc gia theo tháng một lần.

        Tham so:
            toan_cau: Tất cả mã báo cáo trong bảng sạch.
            dong_nam_a: Các mã thuộc khu vực có trong dữ liệu.
            cau_hinh: Cấu hình dùng cho lần phân tích này.

        Tra ve:
            Không trả giá trị.

        Ngoai le:
            Không chủ động phát sinh ngoại lệ.
        """
        self.toan_cau = toan_cau
        self.dong_nam_a = dong_nam_a
        self.cau_hinh = cau_hinh
        self._thang = toan_cau.cfr_theo_thang()

    @classmethod
    def from_dataframe(cls, df: pd.DataFrame, cau_hinh: CauHinh) -> "PhanTichCOVID":
        """Tạo hai nhóm từ cùng một bảng sạch.

        Tham so:
            df: Bảng có một dòng cho mỗi mã và ngày.
            cau_hinh: Cấu hình chứa danh sách mã Đông Nam Á.

        Tra ve:
            Đối tượng phân tích sẵn sàng để truy vấn.

        Ngoai le:
            DuLieuCOVIDError nếu bảng rỗng, thiếu cột hoặc sai khóa.
        """
        toan_cau = NhomQuocGia.from_dataframe("Toàn cầu", df, cau_hinh["luoc_do"]["phan_tich"])
        cac_ma = cau_hinh["phan_tich"]["dong_nam_a"]
        dong_nam_a = toan_cau.chon_nhom("Đông Nam Á", cac_ma)
        return cls(toan_cau, dong_nam_a, cau_hinh)

    def tong_hop(self, df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
        """Cộng ca mắc và tử vong mới rồi tính CFR của từng nhóm.

        Tham so:
            df: Bảng sạch hoặc tập con cần tổng hợp.
            theo: Các cột tạo thành khóa nhóm.

        Tra ve:
            Bảng theo khóa nhóm với cases, deaths, records và cfr (%).

        Ngoai le:
            ThieuCotError nếu thiếu cột cần dùng.
            DuLieuCOVIDError nếu bảng hoặc khóa nhóm không hợp lệ.
        """
        if not theo:
            raise DuLieuCOVIDError("Cần ít nhất một cột nhóm.")
        so_lieu = ["new_cases", "new_deaths"]
        kiem_tra_bang(df, theo + so_lieu, so_lieu)
        if len(set(theo)) != len(theo):
            raise DuLieuCOVIDError("Cột nhóm bị lặp.")
        if set(theo) & {"cases", "deaths", "records", "cfr"}:
            raise DuLieuCOVIDError("Hãy đổi tên cột nhóm trùng tên kết quả.")
        bang = df.groupby(theo, as_index=False, dropna=False, observed=True).agg(
            cases=("new_cases", "sum"),
            deaths=("new_deaths", "sum"),
            records=("new_cases", "size"),
        )
        bang["cfr"] = [
            QuocGia.tinh_ty_le(tu_vong, ca_mac)
            for tu_vong, ca_mac in zip(bang["deaths"], bang["cases"])
        ]
        return bang

    def chi_tiet_q1(self) -> pd.DataFrame:
        """Lập bảng CFR quốc gia theo tháng trong năm Q1.

        Tham so:
            Không có tham số ngoài self.

        Tra ve:
            Bảng CFR của từng quốc gia theo tháng trong năm Q1.

        Ngoai le:
            Không phát sinh ngoại lệ riêng.
        """
        nam = self.cau_hinh["phan_tich"]["nam_q1"]
        return self._thang[self._thang["period"].dt.year.eq(nam)].copy()

    def tra_loi_q1(self) -> pd.DataFrame:
        """Tổng hợp các chỉ số CFR theo từng tháng.

        Tham so:
            Không có tham số ngoài self.

        Tra ve:
            Bảng thống kê CFR trung bình, trung vị và gộp theo tháng.

        Ngoai le:
            Không phát sinh ngoại lệ riêng.
        """
        ket_qua = []

        for period, bang in self.chi_tiet_q1().groupby("period"):
            hop_le = bang.dropna(subset=["cfr"])

            ket_qua.append(
                {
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
                }
            )

        thang = pd.DataFrame(
            ket_qua,
            columns=[
                "period",
                "countries_total",
                "countries_valid",
                "countries_invalid",
                "mean_cfr",
                "median_cfr",
                "pooled_cfr",
                "max_cfr",
            ],
        )
        thang["period"] = pd.to_datetime(thang["period"])
        return thang

    def chi_tiet_q2(
        self,
        toi_da_ngay: int | None = None,
    ) -> pd.DataFrame:
        """Lấy nhóm tại đầu tháng cho từng quốc gia-tháng.

        Lưu cả ngày báo cáo vaccine và độ cũ của báo cáo.

        Tham so:
            toi_da_ngay: Số ngày tối đa chấp nhận báo cáo cũ.
                Nếu là None, sử dụng giá trị trong cấu hình.

        Tra ve:
            DataFrame chứa CFR theo quốc gia-tháng và thông tin
            phân nhóm tiêm chủng, không ghi tệp.

        Ngoai le:
            DuLieuCOVIDError: ngưỡng hoặc độ cũ không hợp lệ.
        """
        p = self.cau_hinh["phan_tich"]
        t = self.cau_hinh["tiem_chung"]

        age = t["so_ngay_du_lieu_toi_da"] if toi_da_ngay is None else toi_da_ngay

        thang = self._thang
        bang = thang[
            thang["period"].between(
                pd.Timestamp(p["bat_dau_q2"]),
                pd.Timestamp(p["ket_thuc_q2"]),
            )
        ].copy()

        nhom = []

        for dong in bang.itertuples(index=False):
            q = self.toan_cau[dong.iso_code]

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

    def tra_loi_q2(
        self, toi_da_ngay: int | None = None
    ) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
        """So sánh từng tháng và toàn kỳ trên những tháng có cả hai nhóm hợp lệ.

        Tham so:
            toi_da_ngay: Độ cũ tối đa của báo cáo tính theo ngày lịch.

        Tra ve:
            Bảng chi tiết, bảng theo tháng và từ điển toàn kỳ.

        Ngoai le:
            Không phát sinh ngoại lệ riêng.
        """
        chi_tiet = self.chi_tiet_q2(toi_da_ngay)
        rows = []

        for period, bang in chi_tiet.groupby("period"):
            high = bang[bang["group"].eq("high")].dropna(subset=["cfr"])
            low = bang[bang["group"].eq("low")].dropna(subset=["cfr"])
            cao, thap = high.cfr.mean(), low.cfr.mean()

            rows.append(
                {
                    "period": period,
                    "high_assigned": int(bang["group"].eq("high").sum()),
                    "low_assigned": int(bang["group"].eq("low").sum()),
                    "high_valid": len(high),
                    "low_valid": len(low),
                    "middle": int(bang["group"].eq("middle").sum()),
                    "unknown": int(bang["group"].eq("unknown").sum()),
                    "high_mean_cfr": cao,
                    "low_mean_cfr": thap,
                    "ratio_low_high": (thap / cao if pd.notna(cao) and cao > 0 else np.nan),
                    "comparable": len(high) > 0 and len(low) > 0,
                }
            )

        thang = pd.DataFrame(
            rows,
            columns=[
                "period",
                "high_assigned",
                "low_assigned",
                "high_valid",
                "low_valid",
                "middle",
                "unknown",
                "high_mean_cfr",
                "low_mean_cfr",
                "ratio_low_high",
                "comparable",
            ],
        )

        thang["period"] = pd.to_datetime(thang["period"])
        chung = thang.loc[thang["comparable"].eq(True), "period"]
        mau = chi_tiet[chi_tiet["period"].isin(chung)].dropna(subset=["cfr"])
        cao = mau[mau["group"].eq("high")]
        thap = mau[mau["group"].eq("low")]
        hc, lc = cao.cfr.mean(), thap.cfr.mean()

        # Giữ quan sát trong ước lượng chính. Bỏ riêng nó trong phép thử độ nhạy.
        thu = self.cau_hinh["tiem_chung"]["thu_loai"]
        moc = pd.Timestamp(thu["thang"])
        bo = thap.iso_code.eq(thu["iso_code"]) & thap.period.eq(moc)
        ty_so_thu = np.nan
        if bo.any() and hc > 0:
            ty_so_thu = float(thap.loc[~bo, "cfr"].mean() / hc)

        kq = {
            "common_months": int(len(chung)),
            "high_country_months": int(len(cao)),
            "low_country_months": int(len(thap)),
            "high_countries": int(cao.iso_code.nunique()),
            "low_countries": int(thap.iso_code.nunique()),
            "high_mean_cfr": float(hc),
            "low_mean_cfr": float(lc),
            "ratio_low_high": float(lc / hc) if hc > 0 else np.nan,
            "ratio_without_observation": ty_so_thu,
        }

        return chi_tiet, thang, kq

    def tra_loi_q3(self) -> pd.DataFrame:
        """Xếp hạng CFR Đông Nam Á trong toàn kỳ và đối chiếu với Việt Nam.

        Tham so:
            Không có tham số ngoài self.

        Tra ve:
            Hạng giảm dần, chênh lệch điểm phần trăm và tỷ số so với Việt Nam.

        Ngoai le:
            DuLieuCOVIDError: khoảng thời gian không hợp lệ.
        """
        p = self.cau_hinh["phan_tich"]
        bang = self.dong_nam_a.xep_hang_cfr(p["bat_dau"], p["ket_thuc"])
        vn = bang.loc[bang["iso_code"].eq(p["iso_viet_nam"]), "cfr"]
        cfr_vn = vn.iloc[0] if len(vn) else np.nan
        bang["difference_vs_vn_pp"] = bang["cfr"] - cfr_vn
        bang["ratio_vs_vn"] = bang["cfr"] / cfr_vn if cfr_vn > 0 else np.nan
        return bang

    def theo_nam_q3(self) -> pd.DataFrame:
        """Tổng hợp số ca, số tử vong và CFR theo từng quốc gia và năm.

        Tham so:
            Không có tham số ngoài self.

        Tra ve:
            Bảng quốc gia–năm của các thành viên Đông Nam Á.

        Ngoai le:
            Không phát sinh ngoại lệ riêng.
        """
        bang = [q.cfr_theo_nam() for q in self.dong_nam_a.danh_sach]
        return (
            pd.concat(bang, ignore_index=True)
            if bang
            else pd.DataFrame(
                columns=[
                    "period",
                    "cases",
                    "deaths",
                    "observed_days",
                    "cfr",
                    "iso_code",
                    "country",
                ]
            )
        )

    def tra_loi_tat_ca(self) -> dict[str, object]:
        """Trả kết quả số cốt lõi; None thay cho tỷ lệ không xác định trong JSON.

        Tham so:
            Không có tham số ngoài self.

        Tra ve:
            Từ điển kết quả số và chuỗi, None nếu không xác định.

        Ngoai le:
            Không phát sinh ngoại lệ riêng.
        """
        q1 = self.tra_loi_q1().dropna(subset=["mean_cfr"])
        _, _, q2 = self.tra_loi_q2()
        q3 = self.tra_loi_q3()
        vn = q3[q3.iso_code.eq(self.cau_hinh["phan_tich"]["iso_viet_nam"])]
        khac = q3[~q3.iso_code.eq(self.cau_hinh["phan_tich"]["iso_viet_nam"])]
        peak = q1.loc[q1.mean_cfr.idxmax()] if len(q1) else None
        low = q1.loc[q1.mean_cfr.idxmin()] if len(q1) else None
        kq = {
            "q1_thang_cao_nhat": peak.period.strftime("%Y-%m") if peak is not None else None,
            "q1_cfr_cao_nhat": peak.mean_cfr if peak is not None else None,
            "q1_thang_thap_nhat": low.period.strftime("%Y-%m") if low is not None else None,
            "q1_cfr_thap_nhat": low.mean_cfr if low is not None else None,
            **{f"q2_{k}": v for k, v in q2.items()},
            "q3_viet_nam_rank": vn["rank"].iloc[0] if len(vn) else None,
            "q3_viet_nam_cfr": vn["cfr"].iloc[0] if len(vn) else None,
            "q3_so_nuoc_co_cfr": int(q3.cfr.notna().sum()),
            "q3_so_nuoc_con_lai": int(khac.cfr.notna().sum()),
            "q3_cfr_tb_cac_nuoc_con_lai": khac.cfr.mean(),
            "q3_chenh_lech_vn_vs_con_lai_pp": (
                vn["cfr"].iloc[0] - khac.cfr.mean() if len(vn) else None
            ),
        }
        return {
            k: (None if pd.isna(v) else v.item() if isinstance(v, np.generic) else v)
            for k, v in kq.items()
        }


# Giao diện công khai của gói
def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
    """Tổng hợp bảng sạch theo các cột được chỉ định.

    Tham so:
        df: Bảng sạch theo lược đồ phân tích trong YAML.
        theo: Danh sách tên cột nhóm, khác tên các cột kết quả.

    Tra ve:
        Mỗi nhóm một dòng với cases, deaths, records và cfr (%).

    Ngoai le:
        ThieuCotError nếu thiếu cột bắt buộc hoặc cột nhóm.
        DuLieuCOVIDError nếu dữ liệu, khóa nhóm hoặc cấu hình sai.
    """
    pt = PhanTichCOVID.from_dataframe(df, CauHinh())
    return pt.tong_hop(df, theo)


def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]:
    """Trả kết quả Q1–Q3 từ bảng sạch, không ghi tệp.

    Tham so:
        df: Bảng dữ liệu đầu vào; không thay đổi đối tượng được truyền.

    Tra ve:
        Từ điển kết quả số và chuỗi, None nếu không xác định.

    Ngoai le:
        DuLieuCOVIDError: bảng không đạt lược đồ đầu vào.
    """
    return PhanTichCOVID.from_dataframe(df, CauHinh()).tra_loi_tat_ca()
