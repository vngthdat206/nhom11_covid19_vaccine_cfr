"""Đọc trực tiếp ba tệp CSV của JHU và OWID trong kho Git."""

from pathlib import Path

import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import DuLieuCOVIDError, NapDuLieu, ThieuCotError, kiem_tra_bang


def chuan_bi_nguon(cau_hinh: CauHinh) -> dict[str, Path]:
    """Kiểm tra ba tệp nguồn trước khi đọc, không ghi vào data/raw/.

    Tham so:
        cau_hinh: Cấu hình đường dẫn của dự án.

    Tra ve:
        Đường dẫn của bảng ca mắc, tử vong và tiêm chủng.

    Ngoai le:
        DuLieuCOVIDError: thiếu một hoặc nhiều tệp CSV.
    """
    p = cau_hinh["duong_dan"]
    nguon = {ten: Path(p[ten]) for ten in ("cases", "deaths", "vaccinations")}
    thieu = [tep.as_posix() for tep in nguon.values() if not tep.is_file()]
    if thieu:
        raise DuLieuCOVIDError("Thiếu tệp dữ liệu trong kho Git: " + ", ".join(thieu))
    return nguon


class NapDuLieuJHU(NapDuLieu):
    """Đọc bảng JHU với hình thức wide, xác minh các tên cột ngày.

    Tham so:
        duong_dan: Tệp JHU.
        cot_bat_buoc: Các cột địa lý.

    Tra ve:
        Bộ nạp dữ liệu ca mắc hoặc tử vong tích lũy.

    Ngoai le:
        DuLieuCOVIDError: tệp hoặc ngày trong tiêu đề không hợp lệ.
    """

    def nap(self) -> pd.DataFrame:
        """Trả về bảng JHU gốc, giữ nguyên các ô thiếu và kiểu ngày.

        Tham so:
            Không có tham số ngoài self.

        Tra ve:
            DataFrame gốc, giữ nguyên các giá trị thiếu.

        Ngoai le:
            DuLieuCOVIDError: tệp, cột hoặc ngày không hợp lệ.
        """
        df = self._doc_csv()
        cot = self.cot_bat_buoc or CauHinh()["luoc_do"]["jhu"]
        kiem_tra_bang(df, cot, ["Country/Region"], str(self.duong_dan))
        ngay = [c for c in df.columns if c not in cot]
        if not ngay:
            raise ThieuCotError(f"{self.duong_dan}: không có cột ngày.")
        dates = pd.to_datetime(ngay, format="%m/%d/%y", errors="coerce")
        if dates.isna().any():
            cot_sai = ngay[dates.isna().argmax()]
            raise DuLieuCOVIDError(f"{self.duong_dan}: cột ngày không hợp lệ {cot_sai}.")
        return df


class NapDuLieuOWID(NapDuLieu):
    """Đọc bảng vaccine OWID với hình thức long, kiểm tra khóa và chỉ số cần có.

    Tham so:
        duong_dan: Tệp OWID.
        cot_bat_buoc: Các cột tiêm chủng.

    Tra ve:
        Bộ nạp dữ liệu tiêm chủng theo ngày.

    Ngoai le:
        DuLieuCOVIDError: tệp, cột hoặc ngày không hợp lệ.
    """

    def nap(self) -> pd.DataFrame:
        """Trả về bảng OWID gốc, giữ nguyên các ô thiếu và kiểu ngày.

        Tham so:
            Không có tham số ngoài self.

        Tra ve:
            DataFrame gốc, giữ nguyên các giá trị thiếu.

        Ngoai le:
            DuLieuCOVIDError: tệp, cột hoặc ngày không hợp lệ.
        """
        df = self._doc_csv()
        cot = self.cot_bat_buoc or CauHinh()["luoc_do"]["owid"]
        kiem_tra_bang(df, cot, ["location", "iso_code", "date"], str(self.duong_dan))
        if pd.to_datetime(df["date"], format="%Y-%m-%d", errors="coerce").isna().any():
            raise DuLieuCOVIDError(f"{self.duong_dan}: cột date không hợp lệ.")
        return df


class ChonNguon:
    """Nhận diện lược đồ CSV và chọn bộ nạp tương ứng, không dựa vào tên tệp.

    Tham so:
        Không yêu cầu tham số khởi tạo.

    Tra ve:
        Đối tượng chọn bộ nạp dựa trên các cột.

    Ngoai le:
        DuLieuCOVIDError: không nhận diện được tệp.
    """

    def nap(self, duong_dan: str | Path) -> pd.DataFrame:
        """Trả về DataFrame từ CSV JHU hoặc OWID, giữ nguyên các ô thiếu và kiểu ngày.

        Tham so:
            duong_dan: Đường dẫn CSV.

        Tra ve:
            DataFrame gốc, giữ nguyên các giá trị thiếu.

        Ngoai le:
            DuLieuCOVIDError: tệp, cột hoặc ngày không hợp lệ.
        """
        try:
            cot = pd.read_csv(duong_dan, nrows=0).columns
        except (OSError, ValueError) as loi:
            raise DuLieuCOVIDError(f"Không đọc được {duong_dan}: {loi}") from loi
        if "Country/Region" in cot or "Province/State" in cot:
            return NapDuLieuJHU(duong_dan).nap()
        return NapDuLieuOWID(duong_dan).nap()


def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    """Đọc CSV theo lược đồ.

    Tham so:
        duong_dan: Tệp JHU hoặc OWID.

    Tra ve:
        DataFrame thô.

    Ngoai le:
        DuLieuCOVIDError: Tệp thiếu, bảng rỗng hoặc lược đồ không hợp lệ.
    """
    return ChonNguon().nap(duong_dan)
