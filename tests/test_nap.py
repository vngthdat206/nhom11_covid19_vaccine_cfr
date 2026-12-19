"""Kiểm thử nạp JHU, OWID và đường dẫn đến ba tệp trong kho Git."""

import shutil
import subprocess
import sys
from pathlib import Path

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
def nguon_mau(tmp_path, monkeypatch):
    """Dùng dữ liệu mẫu để kiểm thử ngay cả khi máy không có data/raw/."""
    shutil.copy("cau_hinh.yaml", tmp_path)
    monkeypatch.chdir(tmp_path)
    cfg = CauHinh()
    p = cfg["duong_dan"]
    for ten in ("cases", "deaths", "vaccinations"):
        mau = MAU if ten != "vaccinations" else MAU.with_name("owid_nho.csv")
        p[ten] = f"{ten}.csv"
        Path(p[ten]).write_bytes(mau.read_bytes())
    return cfg


def test_chuan_bi_nguon_doc_dung_ba_tep(nguon_mau):
    nguon = chuan_bi_nguon(nguon_mau)
    assert set(nguon) == {"cases", "deaths", "vaccinations"}
    for ten, tep in nguon.items():
        assert tep == Path(nguon_mau["duong_dan"][ten])
        bang = nap_du_lieu(tep)
        assert bang.shape == ((3, 16) if ten == "vaccinations" else (3, 6))


def test_chuan_bi_nguon_khong_ghi_tep(nguon_mau):
    truoc = {tep: tep.read_bytes() for tep in Path.cwd().iterdir()}
    chuan_bi_nguon(nguon_mau)
    assert truoc == {tep: tep.read_bytes() for tep in Path.cwd().iterdir()}


@pytest.mark.parametrize("ten", ["cases", "deaths", "vaccinations"])
def test_chuan_bi_nguon_thieu_mot_tep(nguon_mau, ten):
    tep = Path(nguon_mau["duong_dan"][ten])
    tep.unlink()
    with pytest.raises(DuLieuCOVIDError, match=tep.name):
        chuan_bi_nguon(nguon_mau)
    assert not tep.exists()


def test_chuan_bi_nguon_bao_du_cac_tep_thieu(tmp_path, monkeypatch):
    cfg = CauHinh()
    monkeypatch.chdir(tmp_path)
    with pytest.raises(DuLieuCOVIDError) as loi:
        chuan_bi_nguon(cfg)
    for ten in ("cases", "deaths", "vaccinations"):
        assert cfg["duong_dan"][ten] in str(loi.value)
    assert not list(tmp_path.iterdir())


def test_chuan_bi_nguon_khong_nhan_thu_muc(nguon_mau):
    tep = Path(nguon_mau["duong_dan"]["cases"])
    tep.unlink()
    tep.mkdir()
    with pytest.raises(DuLieuCOVIDError, match=tep.name):
        chuan_bi_nguon(nguon_mau)


def test_chay_py_tu_thu_muc_khac_khong_can_pythonpath(tmp_path):
    # -I bỏ qua PYTHONPATH để phát hiện lỗi import mà pytest.ini có thể che đi.
    chay = Path(__file__).resolve().parents[1] / "chay.py"
    kq = subprocess.run(
        [sys.executable, "-I", "-X", "utf8", str(chay), "--help"],
        cwd=tmp_path,
        capture_output=True,
        timeout=30,
    )
    assert kq.returncode == 0, kq.stderr
    assert b"--giai-doan" in kq.stdout
