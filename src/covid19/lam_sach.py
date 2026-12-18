"""Làm sạch từng nguồn rồi hợp nhất theo mã thực thể và ngày."""

import numpy as np
import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import (
    DuLieuCOVIDError,
    GiaTriThieuError,
    KhoaKhongHopLeError,
    kiem_tra_bang,
)

KHOA_THONG_KE = ("gia_tri_thieu", "ban_ghi_trung", "kieu_sai", "danh_muc_chuan_hoa")


class LamSachDuLieu:
    """Áp dụng quy tắc đã xác định trong EDA cho một nguồn dữ liệu.

    Tham so:
        cau_hinh: Quy tắc về cột, ngày và địa lý.

    Tra ve:
        Bộ làm sạch lưu thống kê của lần xử lý gần nhất.

    Ngoai le:
        DuLieuCOVIDError: dữ liệu thiếu cột hoặc sai quy tắc.
    """

    def __init__(self, cau_hinh: CauHinh) -> None:
        """Khởi tạo đối tượng và lưu các thuộc tính cần thiết.

        Tham so:
            cau_hinh: Đối tượng cấu hình đã được kiểm tra.

        Tra ve:
            Không trả giá trị.

        Ngoai le:
            Không kiểm tra dữ liệu ở bước khởi tạo.
        """
        self.cau_hinh = cau_hinh
        self.khoa = cau_hinh["luoc_do"]["khoa"]
        self.cot_ty_le = cau_hinh["luoc_do"]["cot_ty_le"]
        self.bang_dia_ly = pd.DataFrame()
        self.thong_ke = dict.fromkeys(KHOA_THONG_KE, 0)

    def lam_sach(self, df: pd.DataFrame) -> pd.DataFrame:
        """Tạo bảng mới: JHU quốc gia-ngày hoặc OWID thực thể-ngày, không sửa df.

        Tham so:
            df: Bảng dữ liệu đầu vào; không thay đổi đối tượng được truyền.

        Tra ve:
            DataFrame kết quả, không ghi tệp.

        Ngoai le:
            DuLieuCOVIDError: bảng rỗng, thiếu cột thiết yếu hoặc khóa/giá trị không hợp lệ.
        """
        self.thong_ke = dict.fromkeys(KHOA_THONG_KE, 0)
        self.bang_dia_ly = pd.DataFrame()
        bang = df.copy(deep=True)
        self.thong_ke["ban_ghi_trung"] = int(bang.duplicated().sum())
        bang = bang.drop_duplicates().reset_index(drop=True)
        if "Country/Region" in bang or "Province/State" in bang:
            ket_qua = self._lam_sach_jhu(bang)
        else:
            ket_qua = self._lam_sach_owid(bang)
        return ket_qua

    def _chuyen_so(self, df: pd.DataFrame, cot: str) -> None:
        cu = df[cot]
        moi = pd.to_numeric(cu, errors="coerce")
        if (cu.notna() & moi.isna()).any():
            raise DuLieuCOVIDError(f"Cột {cot} có giá trị không chuyển được sang số.")
        if not pd.api.types.is_numeric_dtype(cu):
            self.thong_ke["kieu_sai"] += int(cu.notna().sum())
        df[cot] = moi

    def _phan_loai_dia_ly(self, quoc_gia: str, tinh: str) -> tuple[str, str, str]:
        quy_tac = self.cau_hinh["dia_ly"]
        if quoc_gia in quy_tac["loai_thuc_the"]:
            return "", "", "Loai: su kien/tau/khu vuc dac biet"
        if quoc_gia in quy_tac["loai_tinh_co_ten"] and tinh != quy_tac["nhan_thieu_tinh"]:
            return "", "", "Loai: don vi ngoai pham vi quoc gia chon"
        if tinh in quy_tac["loai_tinh_cu_the"].get(quoc_gia, []):
            return "", "", "Loai: don vi bao cao rieng/tau du lich"
        if quoc_gia not in quy_tac["anh_xa"]:
            raise KhoaKhongHopLeError(f"Chưa có ánh xạ địa lý cho {quoc_gia}.")
        muc = quy_tac["anh_xa"][quoc_gia]
        return muc["country"], muc["iso_code"], "Giu: pham vi quoc gia chon"

    def _lam_sach_jhu(self, df: pd.DataFrame) -> pd.DataFrame:
        cot = self.cau_hinh["luoc_do"]["jhu"]
        kiem_tra_bang(df, cot, ["Country/Region"])
        ngay = [c for c in df.columns if c not in cot]
        if not ngay:
            raise DuLieuCOVIDError("JHU không có cột ngày.")
        ngay_dt = pd.to_datetime(ngay, format="%m/%d/%y", errors="coerce")
        if ngay_dt.isna().any() or ngay_dt.duplicated().any():
            raise DuLieuCOVIDError("JHU có tiêu đề ngày sai hoặc trùng.")
        self.thong_ke["kieu_sai"] += len(ngay)
        # NaN tỉnh/bang là thiếu cấu trúc. Gắn nhãn, không bịa tên tỉnh.
        self.thong_ke["gia_tri_thieu"] += int(df["Province/State"].isna().sum())
        df["Province/State"] = df["Province/State"].fillna(
            self.cau_hinh["dia_ly"]["nhan_thieu_tinh"]
        )
        ten_goc = df["Country/Region"].copy()
        for c in ["Country/Region", "Province/State"]:
            cu = df[c].copy()
            df[c] = df[c].astype(str).str.strip()
            if df[c].eq("").any():
                raise KhoaKhongHopLeError(f"JHU có {c} rỗng sau chuẩn hóa.")
            if c == "Province/State":
                self.thong_ke["danh_muc_chuan_hoa"] += int(cu.ne(df[c]).sum())
        if df.duplicated(["Country/Region", "Province/State"]).any():
            raise KhoaKhongHopLeError("JHU trùng khóa địa lý sau chuẩn hóa.")
        for c in ["Lat", "Long"]:
            self._chuyen_so(df, c)
        # Xử lý số theo cả khối; không thay số liệu thiếu bằng 0.
        try:
            so = df[ngay].apply(pd.to_numeric, errors="raise")
        except (TypeError, ValueError) as loi:
            for ten in ngay:
                gia_tri = pd.to_numeric(df[ten], errors="coerce")
                if (gia_tri.isna() & df[ten].notna()).any():
                    raise DuLieuCOVIDError(f"JHU sai kiểu số tại cột {ten}.") from loi
            raise DuLieuCOVIDError(f"JHU có giá trị đếm sai kiểu: {loi}") from loi
        if so.isna().any().any():
            cot_loi = so.columns[so.isna().any()][0]
            raise GiaTriThieuError(f"JHU thiếu số tích lũy ở cột {cot_loi}.")
        if (so.lt(0) | so.mod(1).ne(0)).any().any():
            cot_loi = so.columns[(so.lt(0) | so.mod(1).ne(0)).any()][0]
            raise DuLieuCOVIDError(f"JHU có số âm hoặc không nguyên tại cột {cot_loi}.")
        for c in ngay:
            if not pd.api.types.is_numeric_dtype(df[c]):
                self.thong_ke["kieu_sai"] += int(df[c].notna().sum())
        df = pd.concat([df[cot], so.astype("int64")], axis=1).copy()
        anh_xa = [
            self._phan_loai_dia_ly(q, t)
            for q, t in zip(df["Country/Region"], df["Province/State"])
        ]
        df[["country", "iso_code", "decision"]] = pd.DataFrame(
            anh_xa, index=df.index, columns=["country", "iso_code", "decision"]
        )
        self.bang_dia_ly = df[cot + ["country", "iso_code", "decision"]].copy()
        giu = df[df["iso_code"].ne("")].copy()
        self.thong_ke["danh_muc_chuan_hoa"] += int(
            ten_goc.loc[giu.index].ne(giu["country"]).sum()
        )
        if giu.empty:
            raise GiaTriThieuError("Không còn đơn vị JHU phù hợp phạm vi phân tích.")
        # Cộng các tỉnh nội địa; không lấy trung bình các tọa độ của tỉnh.
        id_cols = ["iso_code", "country"]
        tong = giu.groupby(id_cols, as_index=False)[ngay].sum()
        toa_do = giu.groupby(id_cols, as_index=False).agg(
            reporting_units=("Province/State", "size"),
            Lat=("Lat", "first"),
            Long=("Long", "first"),
        )
        toa_do.loc[toa_do["reporting_units"].ne(1), ["Lat", "Long"]] = np.nan
        tong = tong.merge(toa_do, on=id_cols, validate="one_to_one")
        dai = tong.melt(
            id_vars=id_cols + ["reporting_units", "Lat", "Long"],
            value_vars=ngay,
            var_name="date",
            value_name="cumulative",
        )
        dai["date"] = pd.to_datetime(dai["date"], format="%m/%d/%y")
        return dai.sort_values(self.khoa).reset_index(drop=True)

    def _lam_sach_owid(self, df: pd.DataFrame) -> pd.DataFrame:
        cot = self.cau_hinh["luoc_do"]["owid"]
        kiem_tra_bang(df, cot, ["location", "iso_code", "date"])
        for c in ["location", "iso_code"]:
            cu = df[c].copy()
            df[c] = df[c].astype(str).str.strip()
            if c == "iso_code":
                df[c] = df[c].str.upper()
            if df[c].eq("").any():
                raise KhoaKhongHopLeError(f"OWID có {c} rỗng sau chuẩn hóa.")
            self.thong_ke["danh_muc_chuan_hoa"] += int(cu.ne(df[c]).sum())
        if not pd.api.types.is_datetime64_any_dtype(df["date"]):
            self.thong_ke["kieu_sai"] += int(df["date"].notna().sum())
        df["date"] = pd.to_datetime(df["date"], format="%Y-%m-%d", errors="coerce")
        if df["date"].isna().any():
            raise DuLieuCOVIDError("OWID có date không hợp lệ.")
        for c in cot[3:]:
            self._chuyen_so(df, c)
        for c in self.cau_hinh["luoc_do"]["cot_dem"]:
            if df[c].dropna().mod(1).ne(0).any():
                raise DuLieuCOVIDError(f"Cột đếm {c} có phần thập phân.")
            if not pd.api.types.is_integer_dtype(df[c]):
                self.thong_ke["kieu_sai"] += int(df[c].notna().sum())
            df[c] = df[c].astype("Int64")
        if df[self.cot_ty_le].isna().all():
            raise GiaTriThieuError(f"Cột {self.cot_ty_le} toàn giá trị thiếu.")
        if df.duplicated(self.khoa).any():
            raise KhoaKhongHopLeError("OWID có trùng khóa iso_code + date.")
        if df.groupby("iso_code")["location"].nunique().gt(1).any():
            raise KhoaKhongHopLeError("Một mã OWID tham chiếu nhiều tên.")
        # Chỉ loại nhóm tổng hợp; các vùng khác sẽ được đối chiếu khóa khi merge.
        df = df[~df["location"].isin(self.cau_hinh["dia_ly"]["nhom_tong_hop_owid"])].copy()
        if df.empty:
            raise GiaTriThieuError("Không còn thực thể vaccine phù hợp.")
        df["vaccination_row_present"] = True
        df["coverage_out_of_range"] = df[self.cot_ty_le].notna() & ~df[self.cot_ty_le].between(
            0, 100
        )
        return df.sort_values(self.khoa).reset_index(drop=True)

    def thong_ke_lam_sach(self, truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
        """Tái hiện việc làm sạch để kiểm chứng bảng sau và trả bốn số đếm.

        Tham so:
            truoc: Bảng nguồn trước khi làm sạch.
            sau: Bảng kết quả sau khi làm sạch.

        Tra ve:
            Từ điển đúng bốn nhóm thống kê thao tác.

        Ngoai le:
            DuLieuCOVIDError: bảng sau không phù hợp với quy trình làm sạch.
        """
        tham_chieu = self.lam_sach(truoc)
        if not tham_chieu.equals(sau):
            raise DuLieuCOVIDError("Bảng sau không khớp quy trình làm sạch.")
        return self.thong_ke.copy()


class HopNhatDuLieu:
    """Ghép các bảng sạch, đối chiếu khóa, tạo biến chênh lệch ngày.

    Tham so:
        cau_hinh: Khóa, thời gian và phạm vi địa lý.

    Tra ve:
        Đối tượng ghép lưu thống kê khóa khớp và khóa lệch.

    Ngoai le:
        KhoaKhongHopLeError: khóa trùng hoặc hai bảng JHU lệch khóa.
    """

    def __init__(self, cau_hinh: CauHinh) -> None:
        """Khởi tạo đối tượng và lưu các thuộc tính cần thiết.

        Tham so:
            cau_hinh: Đối tượng cấu hình đã được kiểm tra.

        Tra ve:
            Không trả giá trị.

        Ngoai le:
            Không kiểm tra dữ liệu ở bước khởi tạo.
        """
        self.cau_hinh = cau_hinh
        self.khoa = cau_hinh["luoc_do"]["khoa"]
        self.cot_ty_le = cau_hinh["luoc_do"]["cot_ty_le"]
        self.bao_cao = {}
        self.khoa_khong_khop = pd.DataFrame()

    def ghep(
        self, cases: pd.DataFrame, deaths: pd.DataFrame, vaccine: pd.DataFrame
    ) -> pd.DataFrame:
        """Ghép 1:1 JHU rồi left join OWID; giữ ngày chưa có dữ liệu vaccine.

        Tham so:
            cases: Bảng ca nhiễm đã làm sạch, một dòng trên mã-ngày.
            deaths: Bảng tử vong đã làm sạch, một dòng trên mã-ngày.
            vaccine: Bảng vaccine đã làm sạch theo mã-ngày.

        Tra ve:
            DataFrame kết quả, không ghi tệp.

        Ngoai le:
            KhoaKhongHopLeError: khóa không duy nhất hoặc hai bảng JHU không khớp.
        """
        for df, cot in [
            (cases, ["cumulative", "country"]),
            (deaths, ["cumulative"]),
            (vaccine, [self.cot_ty_le, "vaccination_row_present", "coverage_out_of_range"]),
        ]:
            kiem_tra_bang(df, self.khoa + cot, self.khoa)
            if df.duplicated(self.khoa).any():
                raise KhoaKhongHopLeError("Khóa iso_code + date không duy nhất.")
        bang = cases.rename(columns={"cumulative": "confirmed_cases"}).merge(
            deaths[self.khoa + ["cumulative"]].rename(columns={"cumulative": "deaths"}),
            on=self.khoa,
            how="outer",
            validate="one_to_one",
            indicator=True,
        )
        if not bang["_merge"].eq("both").all():
            raise KhoaKhongHopLeError("Cases và deaths không khớp khóa.")
        bang = bang.drop(columns="_merge").sort_values(self.khoa).reset_index(drop=True)
        # Tính chênh lệch trước khi lọc ngày để không mất số liệu ngày nền.
        for cot, moi in [("confirmed_cases", "new_cases"), ("deaths", "new_deaths")]:
            bang[moi] = bang.groupby("iso_code")[cot].diff()
            # Giá trị đầu là số đã tích lũy đến mốc đầu, không phải ca mới riêng ngày đó.
            dau = ~bang["iso_code"].duplicated()
            bang.loc[dau, moi] = bang.loc[dau, cot]
            bang[moi] = bang[moi].astype("int64")
        bang["initial_stock_flag"] = ~bang["iso_code"].duplicated()
        bang["case_revision_flag"] = bang["new_cases"].lt(0)
        bang["death_revision_flag"] = bang["new_deaths"].lt(0)
        p = self.cau_hinh["phan_tich"]
        start, end = pd.Timestamp(p["bat_dau"]), pd.Timestamp(p["ket_thuc"])
        bang = bang[bang["date"].between(start, end)].copy()
        if bang.empty:
            raise DuLieuCOVIDError("Không có ngày JHU trong khoảng phan_tich đã chọn.")
        v = vaccine[vaccine["date"].between(start, end)].copy()
        doi_chieu = bang[self.khoa].merge(v[self.khoa], on=self.khoa, how="outer", indicator=True)
        self.khoa_khong_khop = (
            doi_chieu[doi_chieu["_merge"].ne("both")]
            .groupby(["iso_code", "_merge"], observed=True)
            .size()
            .rename("so_khoa")
            .reset_index()
        )
        self.bao_cao = {
            k: int(doi_chieu["_merge"].eq(k).sum()) for k in ["both", "left_only", "right_only"]
        }
        self.bao_cao["vaccine_ngoai_giai_doan"] = int(len(vaccine) - len(v))
        self.bao_cao["jhu_country_days_truoc_loc"] = int(len(cases))
        bang = bang.merge(v, on=self.khoa, how="left", validate="one_to_one")
        for c in ["vaccination_row_present", "coverage_out_of_range"]:
            bang[c] = bang[c].eq(True)
        bang["vaccination_rate"] = bang[self.cot_ty_le]
        bang["vaccination_observed"] = bang[self.cot_ty_le].notna()
        bang["year"] = bang["date"].dt.year
        bang["month"] = bang["date"].dt.month
        bang["region"] = np.where(
            bang["iso_code"].isin(p["dong_nam_a"]), "Southeast Asia", "Other"
        )
        self.bao_cao["so_dong_sau_ghep"] = int(len(bang))
        return bang.sort_values(self.khoa).reset_index(drop=True)


def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    """Làm sạch một nguồn, giữ nguyên DataFrame đầu vào.

    Tham so:
        df: Bảng dữ liệu đầu vào; không thay đổi đối tượng được truyền.

    Tra ve:
        DataFrame kết quả, không ghi tệp.

    Ngoai le:
        DuLieuCOVIDError: bảng rỗng, thiếu cột thiết yếu hoặc khóa/giá trị không hợp lệ.
    """
    return LamSachDuLieu(CauHinh()).lam_sach(df)


def thong_ke_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
    """Lấy số thao tác xử lý theo bốn nhóm quy định của đề bài.

    Tham so:
        truoc: Bảng nguồn trước khi làm sạch.
        sau: Bảng kết quả sau khi làm sạch.

    Tra ve:
        Từ điển đúng bốn nhóm thống kê thao tác.

    Ngoai le:
        DuLieuCOVIDError: bảng sau không phù hợp với quy trình làm sạch.
    """
    return LamSachDuLieu(CauHinh()).thong_ke_lam_sach(truoc, sau)
