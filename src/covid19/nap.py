"""Chuẩn bị CSV từ máy hoặc Google Drive và đọc dữ liệu JHU, OWID."""

import hashlib
import logging
from pathlib import Path
from tempfile import TemporaryDirectory

import gdown
import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import DuLieuCOVIDError, NapDuLieu, ThieuCotError, kiem_tra_bang


def _kiem_tra_ma(tep: Path, ma_goc: str) -> None:
    """Chỉ nhận đúng bản CSV của nhóm, kể cả khi tệp đã có trên máy."""
    with tep.open("rb") as f:
        ma = hashlib.file_digest(f, "sha256").hexdigest()
    if ma != ma_goc:
        raise DuLieuCOVIDError(
            f"{tep}: SHA-256 không khớp. Kiểm tra bản dữ liệu và cau_hinh.yaml."
        )


def _tai_tep_thieu(thieu: dict[str, Path], tai: dict) -> None:
    """Tra tên trong thư mục Drive rồi tải riêng từng CSV còn thiếu."""
    url = tai["drive_folder"]
    timeout = (tai["cho_ket_noi_giay"], tai["cho_doc_giay"])
    ten_tep = ", ".join(tep.name for tep in thieu.values())
    try:
        danh_sach = gdown.download_folder(
            url=url, skip_download=True, use_cookies=False, quiet=True, timeout=timeout
        )
        for ten, dich in thieu.items():
            ten_tep = dich.name
            ids = [f.id for f in danh_sach if f.path == ten_tep]
            if len(ids) != 1:
                raise DuLieuCOVIDError(
                    f"Drive cần đúng một tệp {ten_tep} ở cấp đầu, tìm thấy {len(ids)}."
                )
            logging.getLogger(__name__).info("Tải %s bằng gdown từ %s", ten_tep, url)
            # Tải vào thư mục riêng để tệp đang tải dở không trở thành đầu vào.
            with TemporaryDirectory(dir=dich.parent) as tam:
                tep = Path(tam) / ten_tep
                gdown.download(
                    id=ids[0], output=str(tep), use_cookies=False, quiet=True, timeout=timeout
                )
                if not tep.is_file():
                    raise DuLieuCOVIDError(f"Drive không trả về tệp {ten_tep}.")
                _kiem_tra_ma(tep, tai["sha256"][ten])
                tep.replace(dich)
    except DuLieuCOVIDError:
        raise
    except Exception as loi:
        raise DuLieuCOVIDError(
            f"Không tải được {ten_tep} từ {url}. Kiểm tra mạng, quyền xem Drive và "
            f"quyền ghi bộ đệm ({type(loi).__name__}). Có thể dùng bản ZIP kèm dữ liệu."
        ) from loi


def chuan_bi_nguon(cau_hinh: CauHinh) -> dict[str, Path]:
    """Chọn CSV gốc hoặc bản tải từ Drive trước khi gọi các lớp nạp.

    Tham so:
        cau_hinh: Cấu hình đường dẫn, thư mục Google Drive và mã SHA-256.

    Tra ve:
        Đường dẫn thật của ba tệp đã kiểm tra. Không ghi vào data/raw/.

    Ngoai le:
        DuLieuCOVIDError: sai mã băm, thiếu tệp trên Drive hoặc không tải được.
        OSError: không thể đọc tệp hoặc tạo thư mục bộ đệm.
    """
    p = cau_hinh["duong_dan"]
    tai = cau_hinh["tai_du_lieu"]
    bo_dem = Path(p["bo_dem_drive"])
    nguon, thieu = {}, {}
    for ten in ("cases", "deaths", "vaccinations"):
        goc = Path(p[ten])
        tep = goc if goc.is_file() else bo_dem / goc.name
        nguon[ten] = tep
        if tep.is_file():
            _kiem_tra_ma(tep, tai["sha256"][ten])
        else:
            thieu[ten] = tep
    if thieu:
        bo_dem.mkdir(parents=True, exist_ok=True)
        _tai_tep_thieu(thieu, tai)
    for tep in nguon.values():
        logging.getLogger(__name__).info("Đã xác minh SHA-256: %s", tep)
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
