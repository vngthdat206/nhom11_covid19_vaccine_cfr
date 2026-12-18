"""File này chứa lớp đọc cấu hình từ tệp YAML và
cung cấp các tham số cho các lớp phân tích phía sau."""

from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from .lop_co_so import CauHinhError


class CauHinh:
    """Đọc YAML và cung cấp cấu hình cho các lớp nghiệp vụ.

    Tham so:
        duong_dan: Tệp YAML của dự án.

    Tra ve:
        Cấu hình tra cứu bằng tên khóa.

    Ngoai le:
        CauHinhError: tệp hoặc tham số không hợp lệ.
    """

    def __init__(self, duong_dan: str | Path = "cau_hinh.yaml") -> None:
        """Khởi tạo đối tượng và lưu các thuộc tính cần thiết.

        Tham so:
            duong_dan: Đường dẫn tệp tính từ thư mục gốc, hoặc Path do người gọi cung cấp.

        Tra ve:
            Không trả giá trị.

        Ngoai le:
            CauHinhError: cấu hình không hợp lệ.
        """
        try:
            with Path(duong_dan).open(encoding="utf-8") as tep:
                self._du_lieu = yaml.safe_load(tep)
            t = self._du_lieu["tiem_chung"]
            p = self._du_lieu["phan_tich"]
            if not 0 <= t["nguong_thap"] < t["nguong_cao"] <= 100:
                raise CauHinhError("Ngưỡng vaccine không hợp lệ.")
            cac_moc = [t["so_ngay_du_lieu_toi_da"], *t["kiem_tra_do_nhay"]]
            if any(type(moc) is not int or moc < 0 for moc in cac_moc):
                raise CauHinhError("Độ cũ tối đa phải không âm.")
            if pd.Timestamp(p["bat_dau_q2"]) > pd.Timestamp(p["ket_thuc_q2"]):
                raise CauHinhError("Khoảng thời gian Q2 không hợp lệ.")
            if pd.Timestamp(p["bat_dau"]) > pd.Timestamp(p["ket_thuc"]):
                raise CauHinhError("Khoảng thời gian phân tích không hợp lệ.")
            for khoa in ("duong_dan", "dia_ly", "luoc_do", "bieu_do", "seed"):
                if khoa not in self._du_lieu:
                    raise CauHinhError(f"Thiếu cấu hình {khoa}.")
            hinh = self._du_lieu["bieu_do"]
            if hinh["dpi"] < 150 or len(hinh["ten_tep"]) != 5:
                raise CauHinhError("Cần 5 tên hình và độ phân giải ít nhất 150 dpi.")
            for mau in hinh["ten_tep"]:
                ten = mau.format(nam=p["nam_q1"])
                if Path(ten).name != ten or not ten.endswith(".png"):
                    raise CauHinhError(f"Tên hình không hợp lệ: {ten}")
            duong = self._du_lieu["duong_dan"]
            for khoa, gia_tri in duong.items():
                tep = Path(gia_tri)
                if tep.is_absolute() or ".." in tep.parts:
                    raise CauHinhError(f"Đường dẫn {khoa} phải tương đối trong dự án.")
                if khoa in (
                    "bang",
                    "hinh",
                    "tom_tat",
                    "nhat_ky",
                    "kiem_toan",
                    "khoa_lech",
                    "tep_sach",
                    "tep_dia_ly",
                ):
                    if not tep.name or tep.name != gia_tri:
                        raise CauHinhError(f"{khoa} chỉ nhận một tên tệp hoặc thư mục con.")
                if khoa not in ("cases", "deaths", "vaccinations"):
                    if tep.is_relative_to("data/raw") or tep.is_relative_to("data/external"):
                        raise CauHinhError(f"{khoa} không được ghi vào thư mục nguồn.")
            tai = self._du_lieu["tai_du_lieu"]
            if not tai["drive_folder"].startswith("https://drive.google.com/drive/folders/"):
                raise CauHinhError("Cần đường dẫn thư mục Google Drive của nhóm.")
            if min(tai["cho_ket_noi_giay"], tai["cho_doc_giay"]) <= 0:
                raise CauHinhError("Thời gian chờ tải phải dương.")
            if not Path(duong["bo_dem_drive"]).is_relative_to(duong["interim"]):
                raise CauHinhError("Bộ đệm Drive phải nằm trong thư mục trung gian.")
            for ten in ("cases", "deaths", "vaccinations"):
                ma = tai["sha256"][ten]
                if len(ma) != 64 or any(c not in "0123456789abcdef" for c in ma):
                    raise CauHinhError(f"Mã SHA-256 không hợp lệ cho {ten}.")
            luoc_do = self._du_lieu["luoc_do"]
            if not set(luoc_do["cot_dem"] + [luoc_do["cot_ty_le"]]) <= set(luoc_do["owid"]):
                raise CauHinhError("Cột đếm hoặc tỷ lệ không có trong lược đồ OWID.")
        except (OSError, KeyError, TypeError, ValueError, yaml.YAMLError, CauHinhError) as loi:
            raise CauHinhError(f"Cấu hình {duong_dan}: {loi}") from loi

    def __getitem__(self, khoa: str) -> Any:
        """Lấy một nhóm tham số cấu hình theo tên.

        Tham so:
            khoa: Tên nhóm tham số trong YAML.

        Tra ve:
            Giá trị YAML của khóa được yêu cầu.

        Ngoai le:
            CauHinhError: khóa cấu hình không tồn tại.
        """
        if khoa not in self._du_lieu:
            raise CauHinhError(f"Thiếu khóa cấu hình {khoa}.")
        return self._du_lieu[khoa]
