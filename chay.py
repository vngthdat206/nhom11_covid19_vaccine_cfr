import argparse
import json
import logging
from pathlib import Path
import platform
import sys
import time

import numpy as np
import pandas as pd

from src.covid19.cau_hinh import CauHinh
from src.covid19.lop_co_so import DuLieuCOVIDError
from src.covid19.nap import NapDuLieuJHU, NapDuLieuOWID
from src.covid19.lam_sach import (
    LamSachDuLieu,
    HopNhatDuLieu,
    KHOA_THONG_KE,
)
from src.covid19.phan_tich import PhanTichCOVID
from src.covid19.bieu_do import BieuDoCOVID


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


def phan_tich(bang: pd.DataFrame, cau_hinh: CauHinh) -> tuple[PhanTichCOVID, list[str], dict]:
    """Tạo bảng Q1–Q3 và phân tích độ nhạy của Q2."""
    path = Path(cau_hinh['duong_dan']['ket_qua']) / 'bang'; path.mkdir(parents=True, exist_ok=True)
    model = PhanTichCOVID.from_dataframe(bang, cau_hinh)
    chi_tiet_q2, q2, kq_q2 = model.tra_loi_q2()
    do_nhay = []
    for age in cau_hinh['tiem_chung']['kiem_tra_do_nhay']:
        kq = kq_q2 if age == cau_hinh['tiem_chung']['so_ngay_du_lieu_toi_da'] else model.tra_loi_q2(age)[2]
        do_nhay.append({'max_age_days': age, **kq})
    tables = {'q1_quoc_gia_thang': model.chi_tiet_q1(), 'q1_theo_thang': model.tra_loi_q1(),
              'q2_quoc_gia_thang': chi_tiet_q2, 'q2_theo_thang': q2,
              'q2_toan_ky': pd.DataFrame([kq_q2]), 'q2_do_nhay': pd.DataFrame(do_nhay),
              'q3_xep_hang': model.tra_loi_q3(),
              'q3_theo_nam': model.theo_nam_q3()}
    files = []
    for ten, table in tables.items():
        file = path / f'{ten}.csv'; table.to_csv(file, index=False); files.append(file.as_posix())
        logging.info('Phân tích %s: %d dòng', ten, len(table))
    return model, files, model.tra_loi_tat_ca()


def main() -> int:
    """Nhận tham số, chạy từng giai đoạn và ghi kết quả cuối."""
    parser = argparse.ArgumentParser(description='Phân tích COVID-19 và vaccine')
    parser.add_argument('--giai-doan', choices=['nap', 'lam-sach', 'phan-tich', 'bieu-do', 'tat-ca'],
                        default='tat-ca')
    parser.add_argument('--cau-hinh', default='cau_hinh.yaml')
    args = parser.parse_args()
    start = time.perf_counter()
    try:
        cfg = CauHinh(args.cau_hinh); p = cfg['duong_dan']
        out = Path(p['ket_qua']); out.mkdir(parents=True, exist_ok=True)
        logging.basicConfig(filename=out / 'nhat_ky.log', encoding='utf-8', level=logging.INFO,
                            format='%(asctime)s %(levelname)s %(message)s', filemode='w')
        logging.info('Bắt đầu %s', args.giai_doan)
        np.random.seed(cfg['seed'])
        if args.giai_doan in ('nap', 'lam-sach', 'tat-ca'):
            raw = nap(cfg); print('[xong] nap')
            if args.giai_doan == 'nap':
                return 0
            bang, audit = xu_ly(raw, cfg); print('[xong] lam-sach')
            if args.giai_doan == 'lam-sach':
                return 0
        else:
            bang = pd.read_csv(p['processed'], parse_dates=['date'], low_memory=False)
            audit = json.loads((Path(p['interim']) / 'kiem_toan.json').read_text(encoding='utf-8'))
        if args.giai_doan in ('phan-tich', 'tat-ca'):
            model, files, kq = phan_tich(bang, cfg); print('[xong] phan-tich')
        else:
            model = PhanTichCOVID.from_dataframe(bang, cfg)
            files = sorted(f.as_posix() for f in (out / 'bang').glob('*.csv'))
            kq = model.tra_loi_tat_ca()
        if args.giai_doan in ('bieu-do', 'tat-ca'):
            hinh = [f.as_posix() for f in BieuDoCOVID(model, out / 'hinh').ve_tat_ca()]
            print('[xong] bieu-do')
        else:
            hinh = sorted(f.as_posix() for f in (out / 'hinh').glob('*.png'))
        summary = {'nhom': cfg['nhom'], 'thanh_vien': cfg['thanh_vien'], 'cau_hoi': cfg['cau_hoi'],
                   'nguon_du_lieu': [{'ten': k, 'loai': 'csv', 'duong_dan': p[k]}
                                     for k in ['cases', 'deaths', 'vaccinations']],
                   'so_dong_tho': audit['so_dong_tho'], 'so_dong_sach': audit['so_dong_sach'],
                   'thong_ke_lam_sach': audit['thong_ke_lam_sach'], 'ket_qua': kq,
                   'hinh': hinh, 'bang': files, 'seed': cfg['seed'],
                   'phien_ban_python': platform.python_version(),
                   'thoi_gian_chay_giay': round(time.perf_counter()-start, 2)}
        ghi_json(out / 'tom_tat.json', summary)
        logging.info('Hoàn tất: %.2f giây', time.perf_counter()-start)
        return 0
    except (DuLieuCOVIDError, OSError, ValueError, KeyError, TypeError, pd.errors.ParserError) as loi:
        logging.error('%s', loi)
        print(f'Lỗi: {loi}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
