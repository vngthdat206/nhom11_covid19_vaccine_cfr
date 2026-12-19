"""Giao diện nạp và các trường hợp ngoại lệ chung của đồ án."""

from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd


class DuLieuCOVIDError(Exception):
    """Ngoại lệ chung khi dữ liệu hoặc cấu hình không hợp lệ.

    Tham so:
        args: Thông tin lỗi gửi đến chương trình gọi.

    Tra ve:
        Ngoại lệ mang thông tin chẩn đoán.

    Ngoai le:
        Không phát sinh thêm ngoại lệ.
    """


class ThieuCotError(DuLieuCOVIDError):
    """Thiếu cột bắt buộc.

    Tham so:
        args: Thông tin lỗi gửi đến chương trình gọi.

    Tra ve:
        Ngoại lệ mang thông tin chẩn đoán.

    Ngoai le:
        Không phát sinh thêm ngoại lệ.
    """


class DuLieuRongError(DuLieuCOVIDError):
    """Bảng không có bản ghi.

    Tham so:
        args: Thông tin lỗi gửi đến chương trình gọi.

    Tra ve:
        Ngoại lệ mang thông tin chẩn đoán.

    Ngoai le:
        Không phát sinh thêm ngoại lệ.
    """


class GiaTriThieuError(DuLieuCOVIDError):
    """Cột bắt buộc có giá trị thiếu không thể phân tích.

    Tham so:
        args: Thông tin lỗi gửi đến chương trình gọi.

    Tra ve:
        Ngoại lệ mang thông tin chẩn đoán.

    Ngoai le:
        Không phát sinh thêm ngoại lệ.
    """


class KhoaKhongHopLeError(DuLieuCOVIDError):
    """Khóa không duy nhất hoặc không ánh xạ được.

    Tham so:
        args: Thông tin lỗi gửi đến chương trình gọi.

    Tra ve:
        Ngoại lệ mang thông tin chẩn đoán.

    Ngoai le:
        Không phát sinh thêm ngoại lệ.
    """


class CauHinhError(DuLieuCOVIDError):
    """Cấu hình không hợp lệ.

    Tham so:
        args: Thông tin lỗi gửi đến chương trình gọi.

    Tra ve:
        Ngoại lệ mang thông tin chẩn đoán.

    Ngoai le:
        Không phát sinh thêm ngoại lệ.
    """


def kiem_tra_bang(
    df: pd.DataFrame, cot: list[str], khong_thieu: list[str], nguon: str = "Bảng"
) -> None:
    """Kiểm tra bảng rỗng, cột bắt buộc và giá trị thiếu ở khóa/biến thiết yếu.

    Tham so:
        df: Bảng dữ liệu đầu vào; không thay đổi đối tượng được truyền.
        cot: Danh sách các cột bắt buộc.
        khong_thieu: Các cột không được chứa giá trị thiếu.
        nguon: Nhãn hoặc tên tệp để báo lỗi.

    Tra ve:
        Không trả giá trị.

    Ngoai le:
        DuLieuRongError, ThieuCotError, GiaTriThieuError: bảng không đạt yêu cầu.
    """
    if df.empty:
        raise DuLieuRongError(f"{nguon}: dữ liệu rỗng.")
    thieu = [c for c in cot if c not in df.columns]
    if thieu:
        raise ThieuCotError(f"{nguon}: Thiếu cột: {thieu}")
    for c in khong_thieu:
        if df[c].isna().any():
            raise GiaTriThieuError(f"{nguon}: Cột {c} có giá trị thiếu.")


class NapDuLieu(ABC):
    """Định nghĩa giao diện chung của các nguồn dữ liệu.

    Tham so:
        duong_dan: Tệp CSV đầu vào.
        cot_bat_buoc: Lược đồ của nguồn.

    Tra ve:
        Giao diện chung cho hai bộ nạp CSV.

    Ngoai le:
        DuLieuCOVIDError: không đọc được dữ liệu.
    """

    def __init__(self, duong_dan: str | Path, cot_bat_buoc: list[str] | None = None) -> None:
        """Khởi tạo đối tượng và lưu các thuộc tính cần thiết.

        Tham so:
            duong_dan: Đường dẫn tệp tính từ thư mục gốc, hoặc Path do người gọi cung cấp.
            cot_bat_buoc: Danh sách cột bắt buộc; None dùng cấu hình mặc định.

        Tra ve:
            Không trả giá trị.

        Ngoai le:
            Không kiểm tra dữ liệu ở bước khởi tạo.
        """
        self.duong_dan = Path(duong_dan)
        self.cot_bat_buoc = cot_bat_buoc

    def _doc_csv(self) -> pd.DataFrame:
        try:
            df = pd.read_csv(self.duong_dan, low_memory=False)
        except (OSError, ValueError, pd.errors.ParserError) as loi:
            raise DuLieuCOVIDError(f"Không đọc được {self.duong_dan}: {loi}") from loi
        if df.empty:
            raise DuLieuRongError(f"Tệp rỗng: {self.duong_dan}")
        return df

    @abstractmethod
    def nap(self) -> pd.DataFrame:
        """Đọc và kiểm tra lược đồ; không ghi tệp, không làm sạch.

        Tham so:
            Không có tham số ngoài self.

        Tra ve:
            DataFrame kết quả, không ghi tệp.

        Ngoai le:
            DuLieuCOVIDError: tệp không đọc được hoặc không đúng lược đồ.
        """
