"""Điểm vào duy nhất để chạy toàn bộ dự án hoặc từng giai đoạn."""

import argparse
import json
import logging
import os
import platform
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

# Khi chạy trực tiếp, Python chưa biết gói covid19 nằm trong src/.
if __name__ == "__main__":
    thu_muc_goc = Path(__file__).resolve().parent
    sys.path.insert(0, str(thu_muc_goc / "src"))
    os.chdir(thu_muc_goc)

from covid19.bieu_do import BieuDoCOVID
from covid19.cau_hinh import CauHinh
from covid19.lam_sach import (
    KHOA_THONG_KE,
    HopNhatDuLieu,
    LamSachDuLieu,
)
from covid19.lop_co_so import DuLieuCOVIDError
from covid19.nap import NapDuLieuJHU, NapDuLieuOWID, chuan_bi_nguon
from covid19.phan_tich import PhanTichCOVID


def ghi_json(path: Path, noi_dung: dict) -> None:
    """Ghi JSON UTF-8 chuẩn, không ghi NaN không hợp lệ.

    Tham so:
        path: Tệp JSON đích.
        noi_dung: Dữ liệu cần lưu.

    Tra ve:
        Không trả về giá trị.

    Ngoai le:
        OSError: không ghi được tệp.
        ValueError: có giá trị không hợp lệ trong JSON.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            noi_dung,
            ensure_ascii=False,
            indent=2,
            allow_nan=False,
        ),
        encoding="utf-8",
    )


def nap(cau_hinh: CauHinh, tep: dict[str, Path]) -> dict[str, pd.DataFrame]:
    """Đọc ba nguồn bằng cùng giao diện nap, không ghi vào raw.

    Tham so:
        cau_hinh: Cấu hình lược đồ ba tệp.
        tep: Đường dẫn đến ba tệp CSV trong data/raw/.

    Tra ve:
        Ba bảng gốc theo tên nguồn.

    Ngoai le:
        DuLieuCOVIDError: lỗi nạp một trong ba tệp.
    """
    cot = cau_hinh["luoc_do"]

    nguon = {
        "cases": NapDuLieuJHU(tep["cases"], cot["jhu"]),
        "deaths": NapDuLieuJHU(tep["deaths"], cot["jhu"]),
        "vaccinations": NapDuLieuOWID(tep["vaccinations"], cot["owid"]),
    }

    raw = {}
    for ten, reader in nguon.items():
        raw[ten] = reader.nap()
        logging.info(
            "Nạp %s: %d dòng, %d cột, %d ô thiếu",
            ten,
            *raw[ten].shape,
            raw[ten].isna().sum().sum(),
        )

    n = sum(len(df) for df in raw.values())
    logging.info("nap | vào %d dòng, ra %d dòng, loại 0 (giữ nguyên nguồn)", n, n)
    return raw


def xu_ly(
    raw: dict[str, pd.DataFrame],
    cau_hinh: CauHinh,
    tep: dict[str, Path],
) -> tuple[pd.DataFrame, dict]:
    """Làm sạch, lưu interim, ghép và lưu processed, xuất kiểm toán.

    Tham so:
        raw: Ba bảng nguồn.
        tep: Đường dẫn dùng để ghi nhận nguồn thực tế trong kiểm toán.
        cau_hinh: Cấu hình dữ liệu và đường dẫn.

    Tra ve:
        Bảng đã ghép và thống kê làm sạch.

    Ngoai le:
        DuLieuCOVIDError: lỗi làm sạch hoặc ghép khóa.
        OSError: lỗi ghi tệp.
    """
    p = cau_hinh["duong_dan"]
    logging.info("Bắt đầu lam-sach")
    interim = Path(p["interim"])
    interim.mkdir(parents=True, exist_ok=True)

    cleaned, stats, counts = {}, {}, {}

    for ten, df in raw.items():
        cleaner = LamSachDuLieu(cau_hinh)
        try:
            cleaned[ten] = cleaner.lam_sach(df)
        except DuLieuCOVIDError as loi:
            raise DuLieuCOVIDError(f"{tep[ten]}: {loi}") from loi
        stats[ten] = cleaner.thong_ke.copy()

        if ten != "vaccinations":
            cleaner.bang_dia_ly.to_csv(
                interim / p["tep_dia_ly"].format(nguon=ten),
                index=False,
            )
            loai = int(cleaner.bang_dia_ly.iso_code.eq("").sum())
        else:
            loai = len(df) - len(cleaned[ten]) - stats[ten]["ban_ghi_trung"]

        counts[ten] = {
            "raw_rows": len(df),
            "clean_rows": len(cleaned[ten]),
            "excluded_by_scope": loai,
            "duplicates_removed": stats[ten]["ban_ghi_trung"],
        }

        cleaned[ten].to_csv(
            interim / p["tep_sach"].format(nguon=ten),
            index=False,
        )

        logging.info(
            "Làm sạch %s: vào %d, ra %d, loại phạm vi %d, trùng %d; %s",
            ten,
            len(df),
            len(cleaned[ten]),
            loai,
            stats[ten]["ban_ghi_trung"],
            stats[ten],
        )

    merger = HopNhatDuLieu(cau_hinh)
    bang = merger.ghep(
        cleaned["cases"],
        cleaned["deaths"],
        cleaned["vaccinations"],
    )

    merger.khoa_khong_khop.to_csv(
        interim / p["khoa_lech"],
        index=False,
    )

    path = Path(p["processed"])
    path.parent.mkdir(parents=True, exist_ok=True)
    bang.to_csv(path, index=False)

    audit = {
        "tep_nguon": {ten: path.as_posix() for ten, path in tep.items()},
        "so_dong_tho": sum(len(df) for df in raw.values()),
        "so_dong_sach": len(bang),
        "thong_ke_lam_sach": {k: sum(s[k] for s in stats.values()) for k in KHOA_THONG_KE},
        "chi_tiet_lam_sach": stats,
        "so_dong_tung_buoc": counts,
        "merge": merger.bao_cao,
    }

    ghi_json(interim / p["kiem_toan"], audit)
    ghep = merger.bao_cao
    logging.info("Ghép: %s", ghep)
    logging.info(
        "Lọc ngày | loại %d khóa JHU và %d khóa OWID ngoài kỳ",
        len(cleaned["cases"]) - len(bang),
        ghep["vaccine_ngoai_giai_doan"],
    )
    logging.info(
        "Ghép trái | vào %d khóa JHU, ra %d dòng, loại %d khóa chỉ có OWID",
        ghep["both"] + ghep["left_only"],
        len(bang),
        ghep["right_only"],
    )

    return bang, audit


def phan_tich(bang: pd.DataFrame, cau_hinh: CauHinh) -> tuple[PhanTichCOVID, list[str], dict]:
    """Tạo bảng Q1–Q3 và phân tích độ nhạy của Q2.

    Tham so:
        bang: Bảng quốc gia theo ngày.
        cau_hinh: Cấu hình phân tích.

    Tra ve:
        Đối tượng phân tích, đường dẫn các bảng CSV và các câu trả lời.

    Ngoai le:
        DuLieuCOVIDError: dữ liệu phân tích không hợp lệ.
        OSError: không ghi được bảng.
    """
    logging.info("Bắt đầu phan-tich | vào %d dòng quốc gia–ngày", len(bang))
    p = cau_hinh["duong_dan"]
    path = Path(p["ket_qua"]) / p["bang"]
    path.mkdir(parents=True, exist_ok=True)
    model = PhanTichCOVID.from_dataframe(bang, cau_hinh)
    chi_tiet_q2, q2, kq_q2 = model.tra_loi_q2()
    do_nhay = []
    for age in cau_hinh["tiem_chung"]["kiem_tra_do_nhay"]:
        kq = (
            kq_q2
            if age == cau_hinh["tiem_chung"]["so_ngay_du_lieu_toi_da"]
            else model.tra_loi_q2(age)[2]
        )
        do_nhay.append({"max_age_days": age, **kq})
    tables = {
        "q1_quoc_gia_thang": model.chi_tiet_q1(),
        "q1_theo_thang": model.tra_loi_q1(),
        "q2_quoc_gia_thang": chi_tiet_q2,
        "q2_theo_thang": q2,
        "q2_toan_ky": pd.DataFrame([kq_q2]),
        "q2_do_nhay": pd.DataFrame(do_nhay),
        "q3_xep_hang": model.tra_loi_q3(),
        "q3_theo_nam": model.theo_nam_q3(),
    }
    q1 = tables["q1_quoc_gia_thang"]
    logging.info(
        "Q1 | vào %d quốc gia–tháng, ra %d tháng, loại %d CFR không hợp lệ",
        len(q1),
        len(tables["q1_theo_thang"]),
        q1.cfr.isna().sum(),
    )
    n = kq_q2["low_country_months"] + kq_q2["high_country_months"]
    logging.info(
        "Q2 | vào %d quốc gia–tháng, ra %d quan sát, loại %d "
        "(ngoài hai nhóm, thiếu CFR hoặc tháng không đủ nhóm)",
        len(chi_tiet_q2),
        n,
        len(chi_tiet_q2) - n,
    )
    logging.info("Trạng thái báo cáo Q2: %s", chi_tiet_q2.status.value_counts().to_dict())
    q3 = tables["q3_xep_hang"]
    logging.info(
        "Q3 | vào %d mã, ra %d nước trong vùng, loại %d mã ngoài vùng, "
        "%d nước không đủ CFR để xếp hạng",
        len(model.toan_cau),
        len(q3),
        len(model.toan_cau) - len(q3),
        q3.cfr.isna().sum(),
    )
    files = []
    for ten, table in tables.items():
        file = path / f"{ten}.csv"
        table.to_csv(file, index=False)
        files.append(file.as_posix())
        logging.info("Phân tích %s: %d dòng", ten, len(table))
    return model, files, model.tra_loi_tat_ca()


def main() -> int:
    """Nhận tham số, chạy từng giai đoạn và ghi kết quả cuối.

    Tham so:
        Nhận --giai-doan và --cau-hinh từ dòng lệnh.

    Tra ve:
        Mã thoát 0 nếu thành công, 1 nếu gặp lỗi xử lý.

    Ngoai le:
        SystemExit: argparse báo sai cú pháp hoặc hiển thị trợ giúp.
    """
    parser = argparse.ArgumentParser(description="Phân tích COVID-19 và vaccine")
    parser.add_argument(
        "--giai-doan",
        choices=["nap", "lam-sach", "phan-tich", "bieu-do", "tat-ca"],
        default="tat-ca",
    )
    parser.add_argument("--cau-hinh", default="cau_hinh.yaml")
    args = parser.parse_args()
    start = time.perf_counter()
    try:
        cfg = CauHinh(args.cau_hinh)
        p = cfg["duong_dan"]
        out = Path(p["ket_qua"])
        out.mkdir(parents=True, exist_ok=True)
        logging.basicConfig(
            filename=out / p["nhat_ky"],
            encoding="utf-8",
            level=logging.INFO,
            format="%(asctime)s %(levelname)s %(message)s",
            filemode="w",
        )
        logging.info("Lệnh %s | cấu hình %s", args.giai_doan, args.cau_hinh)
        np.random.seed(cfg["seed"])
        if args.giai_doan in ("nap", "lam-sach", "tat-ca"):
            logging.info("Bắt đầu nap")
            tep = chuan_bi_nguon(cfg)
            raw = nap(cfg, tep)
            if args.giai_doan != "lam-sach":
                print("[xong] nap")
            if args.giai_doan == "nap":
                return 0
            bang, audit = xu_ly(raw, cfg, tep)
            print("[xong] lam-sach")
            if args.giai_doan == "lam-sach":
                return 0
        else:
            if (
                not Path(p["processed"]).is_file()
                or not (Path(p["interim"]) / p["kiem_toan"]).is_file()
            ):
                raise DuLieuCOVIDError(
                    f"Thiếu {p['processed']} hoặc {p['kiem_toan']}. Hãy chạy --giai-doan lam-sach."
                )
            bang = pd.read_csv(p["processed"], parse_dates=["date"], low_memory=False)
            audit = json.loads((Path(p["interim"]) / p["kiem_toan"]).read_text(encoding="utf-8"))
        if args.giai_doan in ("phan-tich", "tat-ca"):
            model, files, kq = phan_tich(bang, cfg)
            print("[xong] phan-tich")
        else:
            model = PhanTichCOVID.from_dataframe(bang, cfg)
            files = sorted(f.as_posix() for f in (out / p["bang"]).glob("*.csv"))
            kq = model.tra_loi_tat_ca()
        if args.giai_doan in ("bieu-do", "tat-ca"):
            logging.info(
                "Bắt đầu bieu-do | vào %d dòng, loại 0 (dùng bảng đã tổng hợp)", len(bang)
            )
            hinh = [f.as_posix() for f in BieuDoCOVID(model, out / p["hinh"]).ve_tat_ca()]
            logging.info("bieu-do | ra %d hình: %s", len(hinh), hinh)
            print("[xong] bieu-do")
        else:
            hinh = sorted(f.as_posix() for f in (out / p["hinh"]).glob("*.png"))
        summary = {
            "nhom": cfg["nhom"],
            "thanh_vien": cfg["thanh_vien"],
            "cau_hoi": cfg["cau_hoi"],
            "nguon_du_lieu": [
                {"ten": k, "loai": "csv", "duong_dan": audit.get("tep_nguon", p)[k]}
                for k in ["cases", "deaths", "vaccinations"]
            ],
            "so_dong_tho": audit["so_dong_tho"],
            "so_dong_sach": audit["so_dong_sach"],
            "thong_ke_lam_sach": audit["thong_ke_lam_sach"],
            "ket_qua": kq,
            "hinh": hinh,
            "bang": files,
            "seed": cfg["seed"],
            "phien_ban_python": platform.python_version(),
            "thoi_gian_chay_giay": round(time.perf_counter() - start, 2),
        }
        ghi_json(out / p["tom_tat"], summary)
        logging.info("Hoàn tất: %.2f giây", time.perf_counter() - start)
        return 0
    except Exception as loi:
        # Biên CLI: giữ thông báo ngắn cho người chạy, ghi nguyên nhân vào nhật ký.
        thong_bao = f"Lỗi {args.giai_doan} ({args.cau_hinh}): {loi}"
        if logging.getLogger().handlers:
            logging.error("%s", thong_bao)
        print(thong_bao, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
