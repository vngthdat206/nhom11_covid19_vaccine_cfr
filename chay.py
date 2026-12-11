import argparse
import json
import logging
from pathlib import Path
import sys

import pandas as pd

from src.covid19.cau_hinh import CauHinh
from src.covid19.lop_co_so import DuLieuCOVIDError
from src.covid19.nap import NapDuLieuJHU, NapDuLieuOWID
from src.covid19.lam_sach import (
    LamSachDuLieu,
    HopNhatDuLieu,
    KHOA_THONG_KE,
)


def ghi_json(path: Path, noi_dung: dict) -> None:
    """Ghi JSON UTF-8 chuẩn, không ghi NaN không hợp lệ."""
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


def nap(cau_hinh: CauHinh) -> dict[str, pd.DataFrame]:
    """Đọc ba nguồn bằng cùng giao diện nap; không ghi vào raw."""
    p = cau_hinh["duong_dan"]
    cot = cau_hinh["luoc_do"]

    nguon = {
        "cases": NapDuLieuJHU(p["cases"], cot["jhu"]),
        "deaths": NapDuLieuJHU(p["deaths"], cot["jhu"]),
        "vaccinations": NapDuLieuOWID(p["vaccinations"], cot["owid"]),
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

    return raw


def xu_ly(
    raw: dict[str, pd.DataFrame],
    cau_hinh: CauHinh,
) -> tuple[pd.DataFrame, dict]:
    """Làm sạch, lưu interim, ghép và lưu processed; xuất kiểm toán."""
    p = cau_hinh["duong_dan"]
    interim = Path(p["interim"])
    interim.mkdir(parents=True, exist_ok=True)

    cleaned, stats, counts = {}, {}, {}

    for ten, df in raw.items():
        cleaner = LamSachDuLieu(cau_hinh)
        cleaned[ten] = cleaner.lam_sach(df)
        stats[ten] = cleaner.thong_ke_lam_sach(df, cleaned[ten])

        if ten != "vaccinations":
            cleaner.bang_dia_ly.to_csv(
                interim / f"{ten}_dia_ly.csv",
                index=False,
            )
            loai = int(cleaner.bang_dia_ly.iso_code.eq("").sum())
        else:
            loai = (
                len(df)
                - len(cleaned[ten])
                - stats[ten]["ban_ghi_trung"]
            )

        counts[ten] = {
            "raw_rows": len(df),
            "clean_rows": len(cleaned[ten]),
            "excluded_by_scope": loai,
            "duplicates_removed": stats[ten]["ban_ghi_trung"],
        }

        cleaned[ten].to_csv(
            interim / f"{ten}_clean.csv",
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
        interim / "khoa_khong_khop.csv",
        index=False,
    )

    path = Path(p["processed"])
    path.parent.mkdir(parents=True, exist_ok=True)
    bang.to_csv(path, index=False)

    audit = {
        "so_dong_tho": sum(len(df) for df in raw.values()),
        "so_dong_sach": len(bang),
        "thong_ke_lam_sach": {
            k: sum(s[k] for s in stats.values())
            for k in KHOA_THONG_KE
        },
        "chi_tiet_lam_sach": stats,
        "so_dong_tung_buoc": counts,
        "merge": merger.bao_cao,
    }

    ghi_json(interim / "kiem_toan.json", audit)
    logging.info("Ghép: %s", merger.bao_cao)

    return bang, audit


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--giai-doan",
        choices=["nap", "lam-sach"],
        default="lam-sach",
    )
    parser.add_argument(
        "--cau-hinh",
        default="cau_hinh.yaml",
    )
    args = parser.parse_args()

    try:
        cfg = CauHinh(args.cau_hinh)
        out = Path(cfg["duong_dan"]["ket_qua"])
        out.mkdir(parents=True, exist_ok=True)

        logging.basicConfig(
            filename=out / "nhat_ky.log",
            encoding="utf-8",
            level=logging.INFO,
        )

        raw = nap(cfg)
        print("[xong] nap")

        if args.giai_doan == "lam-sach":
            xu_ly(raw, cfg)
            print("[xong] lam-sach")

        return 0

    except (DuLieuCOVIDError, OSError, ValueError, KeyError, TypeError) as loi:
        logging.error("%s", loi)
        print(f"Loi: {loi}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())