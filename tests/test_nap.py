"""Kiểm thử nạp JHU, OWID và chuẩn bị tệp từ Drive bằng dữ liệu mẫu."""

from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import gdown
import pytest

from covid19 import nap_du_lieu
from covid19.cau_hinh import CauHinh
from covid19.lop_co_so import DuLieuCOVIDError
from covid19.nap import chuan_bi_nguon

MAU = Path(__file__).parent / "du_lieu_mau" / "jhu_nho.csv"


def test_nap_du_lieu_jhu_giu_nguyen_ban_ghi():
    bang = nap_du_lieu(MAU)
    assert bang.shape == (3, 6)
    assert bang.duplicated().sum() == 1
    assert bang["1/23/20"].tolist() == [2, 2, 3]


def test_nap_du_lieu_khong_co_tep(tmp_path):
    with pytest.raises(DuLieuCOVIDError, match="khong_ton_tai"):
        nap_du_lieu(tmp_path / "khong_ton_tai.csv")


def test_nap_du_lieu_owid():
    tep = MAU.with_name("owid_nho.csv")
    goc = tep.read_bytes()
    bang = nap_du_lieu(str(tep))
    assert bang["iso_code"].tolist() == ["VNM", "VNM", "THA"]
    assert tep.read_bytes() == goc


def test_nap_du_lieu_thieu_cot_va_ten_tep(tmp_path):
    from covid19.lop_co_so import ThieuCotError

    tep = tmp_path / "sai.csv"
    tep.write_text("Country/Region,1/22/20\nVietnam,0\n", encoding="utf-8")
    with pytest.raises(ThieuCotError, match="sai.csv.*Province/State"):
        nap_du_lieu(tep)


@pytest.fixture
def drive_mau(tmp_path, monkeypatch):
    """Dùng tệp mẫu nhỏ và mô phỏng Drive để các ca kiểm thử chạy ngoại tuyến."""
    cfg = CauHinh()
    monkeypatch.chdir(tmp_path)
    tep_mau = {"cases": MAU, "deaths": MAU, "vaccinations": MAU.with_name("owid_nho.csv")}
    ds = []
    for ten, mau in tep_mau.items():
        cfg["tai_du_lieu"]["sha256"][ten] = sha256(mau.read_bytes()).hexdigest()
        ds.append(SimpleNamespace(id=ten, path=Path(cfg["duong_dan"][ten]).name))

    def tai(id, output, **kwargs):
        Path(output).write_bytes(tep_mau[id].read_bytes())
        return output

    monkeypatch.setattr(gdown, "download_folder", Mock(return_value=ds))
    monkeypatch.setattr(gdown, "download", Mock(side_effect=tai))
    return cfg


def test_chuan_bi_nguon_tai_ba_tep_va_dung_lai(drive_mau):
    tep = chuan_bi_nguon(drive_mau)
    assert set(tep) == {"cases", "deaths", "vaccinations"}
    assert all(t.is_file() for t in tep.values())
    assert chuan_bi_nguon(drive_mau) == tep
    assert gdown.download_folder.call_count == 1
    tham_so = gdown.download_folder.call_args.kwargs
    assert tham_so["url"] == drive_mau["tai_du_lieu"]["drive_folder"]
    assert tham_so["skip_download"] is True
    assert gdown.download.call_count == 3
    assert not Path(drive_mau["duong_dan"]["cases"]).parent.exists()


def test_chuan_bi_nguon_co_du_raw_khong_goi_mang(drive_mau):
    p = drive_mau["duong_dan"]
    for ten in ("cases", "deaths", "vaccinations"):
        dich = Path(p[ten])
        dich.parent.mkdir(parents=True, exist_ok=True)
        mau = MAU if ten != "vaccinations" else MAU.with_name("owid_nho.csv")
        dich.write_bytes(mau.read_bytes())
    nguon = chuan_bi_nguon(drive_mau)
    assert all(tep == Path(p[ten]) for ten, tep in nguon.items())
    gdown.download_folder.assert_not_called()
    gdown.download.assert_not_called()
    assert not Path(p["bo_dem_drive"]).exists()


def test_chuan_bi_nguon_chi_tai_tep_thieu(drive_mau):
    p = drive_mau["duong_dan"]
    goc = Path(p["cases"])
    goc.parent.mkdir(parents=True)
    goc.write_bytes(MAU.read_bytes())
    dem = Path(p["bo_dem_drive"]) / Path(p["deaths"]).name
    dem.parent.mkdir(parents=True)
    dem.write_bytes(MAU.read_bytes())
    nguon = chuan_bi_nguon(drive_mau)
    assert nguon["cases"] == goc and nguon["deaths"] == dem
    assert goc.read_bytes() == MAU.read_bytes()
    assert gdown.download.call_count == 1
    assert gdown.download.call_args.kwargs["id"] == "vaccinations"


def test_chuan_bi_nguon_khong_ghi_de_raw_sai_ma(drive_mau):
    goc = Path(drive_mau["duong_dan"]["cases"])
    goc.parent.mkdir(parents=True)
    goc.write_bytes(b"khac ban goc")
    with pytest.raises(DuLieuCOVIDError, match="SHA-256"):
        chuan_bi_nguon(drive_mau)
    assert goc.read_bytes() == b"khac ban goc"
    gdown.download_folder.assert_not_called()


def test_chuan_bi_nguon_loai_ban_tai_sai_ma(drive_mau):
    drive_mau["tai_du_lieu"]["sha256"]["cases"] = "0" * 64
    with pytest.raises(DuLieuCOVIDError, match="SHA-256"):
        chuan_bi_nguon(drive_mau)
    assert not list(Path(drive_mau["duong_dan"]["bo_dem_drive"]).iterdir())


def test_chuan_bi_nguon_mat_mang(drive_mau):
    gdown.download_folder.side_effect = ConnectionError("offline")
    with pytest.raises(DuLieuCOVIDError, match="Kiểm tra mạng"):
        chuan_bi_nguon(drive_mau)
    gdown.download.assert_not_called()


@pytest.mark.parametrize("so_ban", [0, 2])
def test_chuan_bi_nguon_thieu_hoac_trung_ten(drive_mau, so_ban):
    ds = gdown.download_folder.return_value
    gdown.download_folder.return_value = [ds[0]] * so_ban + ds[1:]
    with pytest.raises(DuLieuCOVIDError, match="đúng một tệp"):
        chuan_bi_nguon(drive_mau)
    gdown.download.assert_not_called()
