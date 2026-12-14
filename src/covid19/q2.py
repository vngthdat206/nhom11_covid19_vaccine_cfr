"""Các hàm phân tích câu hỏi Q2."""

import pandas as pd
from covid19.phan_tich import PhanTichCOVID


def chi_tiet_q2(
    pt: PhanTichCOVID,
    toi_da_ngay: int | None = None,
) -> pd.DataFrame:
    """Lấy nhóm tại đầu tháng cho từng quốc gia-tháng.

    Lưu cả ngày báo cáo vaccine và độ cũ của báo cáo.

    Tham số:
        pt: Đối tượng chứa dữ liệu và cấu hình phân tích.
        toi_da_ngay: Số ngày tối đa chấp nhận báo cáo cũ.
            Nếu là None, sử dụng giá trị trong cấu hình.

    Trả về:
        DataFrame chứa CFR theo quốc gia-tháng và thông tin
        phân nhóm tiêm chủng, không ghi tệp.
    """
    p = pt.cau_hinh["phan_tich"]
    t = pt.cau_hinh["tiem_chung"]

    age = (
        t["so_ngay_du_lieu_toi_da"]
        if toi_da_ngay is None
        else toi_da_ngay
    )

    thang = pt.toan_cau.cfr_theo_thang()
    bang = thang[
        thang["period"].between(
            pd.Timestamp(p["bat_dau_q2"]),
            pd.Timestamp(p["ket_thuc_q2"]),
        )
    ].copy()

    nhom = []

    for dong in bang.itertuples(index=False):
        q = pt.toan_cau[dong.iso_code]

        kq = q.phan_loai_tiem_chung(
            dong.period,
            t["nguong_cao"],
            t["nguong_thap"],
            age,
        )

        if q.iso_code in t["loai_q2_khong_chac_pham_vi"]:
            kq["group"] = "unknown"
            kq["status"] = "scope_uncertain"

        nhom.append(kq)

    phan_nhom = pd.DataFrame(
        nhom,
        columns=["rate", "report_date", "age_days", "status", "group"],
    )

    return pd.concat(
        [bang.reset_index(drop=True), phan_nhom],
        axis=1,
    )