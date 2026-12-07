"""File này gồm các hàm giúp nạp hai loại nguồn CSV có lược đồ khác nhau."""
from pathlib import Path
import pandas as pd
from .cau_hinh import CauHinh
from .lop_co_so import NapDuLieu, kiem_tra_bang, ThieuCotError, DuLieuCOVIDError


class NapDuLieuJHU(NapDuLieu):
    """Đọc bảng JHU với hình thức wide, xác minh các tên cột ngày."""

    def nap(self) -> pd.DataFrame:
        """Trả về bảng JHU gốc, giữ nguyên các ô thiếu và kiểu ngày."""
        df = self._doc_csv()
        cot = self.cot_bat_buoc or CauHinh()['luoc_do']['jhu']
        kiem_tra_bang(df, cot, ['Country/Region'])
        ngay = [c for c in df.columns if c not in cot]
        if not ngay:
            raise ThieuCotError(f'{self.duong_dan}: không có cột ngày.')
        if pd.to_datetime(ngay, format='%m/%d/%y', errors='coerce').isna().any():
            raise DuLieuCOVIDError(f'{self.duong_dan}: tên cột ngày không hợp lệ.')
        return df


class NapDuLieuOWID(NapDuLieu):
    """Đọc bảng vaccine OWID với hình thức long, kiểm tra khóa và chỉ số cần có."""

    def nap(self) -> pd.DataFrame:
        """Trả về bảng OWID gốc, giữ nguyên các ô thiếu và kiểu ngày."""
        df = self._doc_csv()
        cot = self.cot_bat_buoc or CauHinh()['luoc_do']['owid']
        kiem_tra_bang(df, cot, ['location', 'iso_code', 'date'])
        if pd.to_datetime(df['date'], format='%Y-%m-%d', errors='coerce').isna().any():
            raise DuLieuCOVIDError(f'{self.duong_dan}: cột date không hợp lệ.')
        return df


class ChonNguon:
    """Nhận diện lược đồ CSV và chọn bộ nạp tương ứng, không dựa vào tên tệp."""

    def nap(self, duong_dan: str | Path) -> pd.DataFrame:
        """Trả về DataFrame từ CSV JHU hoặc OWID, giữ nguyên các ô thiếu và kiểu ngày."""
        try:
            cot = pd.read_csv(duong_dan, nrows=0).columns
        except (OSError, ValueError) as loi:
            raise DuLieuCOVIDError(f'Không đọc được {duong_dan}: {loi}') from loi
        if 'Country/Region' in cot or 'Province/State' in cot:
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
