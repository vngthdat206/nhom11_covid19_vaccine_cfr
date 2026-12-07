"""File này chứa lớp đọc cấu hình từ tệp YAML và
     cung cấp các tham số cho các lớp phân tích phía sau."""

from pathlib import Path
import yaml
import pandas as pd
from .lop_co_so import CauHinhError

class CauHinh:
    """Đọc YAML và cung cấp cấu hình cho các lớp nghiệp vụ."""

    def __init__(self, duong_dan: str | Path = 'cau_hinh.yaml') -> None:
        """Khởi tạo đối tượng và lưu các thuộc tính cần thiết.

        Tham so:
            duong_dan: Đường dẫn tệp tính từ thư mục gốc, hoặc Path do người gọi cung cấp.

        Tra ve:
            Không trả giá trị.

        Ngoai le:
            DuLieuCOVIDError: nếu cấu hình, bảng hoặc khóa đầu vào không hợp lệ (với lớp có kiểm tra).
        """
        try:
            with Path(duong_dan).open(encoding='utf-8') as tep:
                self._du_lieu = yaml.safe_load(tep)
            t = self._du_lieu['tiem_chung']
            p = self._du_lieu['phan_tich']
            if not 0 <= t['nguong_thap'] < t['nguong_cao'] <= 100:
                raise CauHinhError('Ngưỡng vaccine không hợp lệ.')
            if t['so_ngay_du_lieu_toi_da'] < 0:
                raise CauHinhError('Độ cũ tối đa phải không âm.')
            if pd.Timestamp(p['bat_dau']) > pd.Timestamp(p['ket_thuc']):
                raise CauHinhError('Khoảng thời gian phân tích không hợp lệ.')
            for k in ('duong_dan', 'dia_ly', 'luoc_do', 'bieu_do', 'seed'):
                self._du_lieu[k]
        except (OSError, KeyError, TypeError, ValueError, yaml.YAMLError) as loi:
            raise CauHinhError(f'Cấu hình {duong_dan}: {loi}') from loi

    def __getitem__(self, khoa: str) -> object:
        """Lấy một nhóm tham số cấu hình theo tên.

        Tham so:
            khoa: Tên nhóm tham số trong YAML.

        Tra ve:
            Đối tượng hoặc tập kết quả tương ứng với mô tả.

        Ngoai le:
            KeyError: khóa cấu hình không tồn tại.
        """
        return self._du_lieu[khoa]
