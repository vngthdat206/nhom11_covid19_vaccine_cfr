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
