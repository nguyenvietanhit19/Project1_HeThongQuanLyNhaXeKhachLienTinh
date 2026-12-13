"""Raw SQL cho thẻ "Tuyến phổ biến" trên trang chủ khách hàng (bảng tuyen_pho_bien, migration 20261215_1000).

Chỉ đọc / ghi dữ liệu; quy tắc (chặng phải nằm trên tuyến, điểm đi có văn phòng, khác tỉnh, giá...) thuộc
services/tuyen_pho_bien_service.py.
"""

from datetime import date

from app.db import get_connection, release_connection


def _thanh_list(cur, rows):
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, row)) for row in rows]


def _mot(cur):
    row = cur.fetchone()
    return dict(zip([d[0] for d in cur.description], row)) if row else None


# Khu vực trên từng tuyến, theo thứ tự đi của tuyến (thứ tự = điểm đầu tiên của khu vực đó trên tuyến).
# co_van_phong: khu vực có văn phòng NẰM TRÊN tuyến này (điểm đón luôn là văn phòng — NGHIEP_VU.md mục 3.1).
_SQL_KHU_VUC_TREN_TUYEN = """
    SELECT t.id AS tuyen_id, t.ma AS ma_tuyen, t.ten AS ten_tuyen,
           kv.id, kv.ma, kv.ten, kv.tinh_thanh,
           min(tdt.thu_tu) AS thu_tu, bool_or(d.loai = 'van_phong') AS co_van_phong
    FROM tuyen t
    JOIN tuyen_diem_don_tra tdt ON tdt.tuyen_id = t.id
    JOIN diem_don_tra d ON d.id = tdt.diem_don_tra_id
    JOIN khu_vuc kv ON kv.id = d.khu_vuc_id
    {loc}
    GROUP BY t.id, t.ma, t.ten, kv.id, kv.ma, kv.ten, kv.tinh_thanh
    ORDER BY t.ma, min(tdt.thu_tu)
"""


def khu_vuc_theo_tuyen(tuyen_id: str | None = None) -> list[dict]:
    """Mỗi (tuyến, khu vực trên tuyến) 1 dòng. tuyen_id = None: mọi tuyến."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            if tuyen_id:
                cur.execute(_SQL_KHU_VUC_TREN_TUYEN.format(loc="WHERE t.id = %s"), (tuyen_id,))
            else:
                cur.execute(_SQL_KHU_VUC_TREN_TUYEN.format(loc=""))
            return _thanh_list(cur, cur.fetchall())
    finally:
        release_connection(conn)


def gia_goc_hien_hanh(tuyen_id: str, khu_vuc_a: str, khu_vuc_b: str, ngay: date) -> dict | None:
    """Giá gốc của cặp khu vực (thứ tự nào cũng được — bảng giá lưu 1 dòng cho 2 chiều) trong bộ giá áp dụng ngày `ngay`;
    chưa có bộ nào áp dụng ngày đó thì lấy bộ sắp tới gần nhất. None nếu không có."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT g.gia_goc, b.ap_dung_tu, b.ap_dung_den
                FROM bo_gia_ve b
                JOIN gia_ve g ON g.bo_gia_id = b.id
                     AND ((g.diem_di_id = %(a)s AND g.diem_den_id = %(b)s) OR (g.diem_di_id = %(b)s AND g.diem_den_id = %(a)s))
                WHERE b.tuyen_id = %(t)s AND b.ap_dung_den >= %(ngay)s
                ORDER BY (b.ap_dung_tu <= %(ngay)s) DESC, b.ap_dung_tu
                LIMIT 1
                """,
                {"a": khu_vuc_a, "b": khu_vuc_b, "t": tuyen_id, "ngay": ngay},
            )
            return _mot(cur)
    finally:
        release_connection(conn)


# con_hop_le: 2 khu vực vẫn còn trên tuyến và khu vực đi còn văn phòng trên tuyến (quản lý có thể đã sửa tuyến sau khi tạo thẻ)
_SQL_DANH_SACH = """
    SELECT p.id, p.tuyen_id, t.ma AS ma_tuyen, t.ten AS ten_tuyen,
           p.khu_vuc_di_id, di.ma AS ma_di, di.ten AS ten_di,
           p.khu_vuc_den_id, den.ma AS ma_den, den.ten AS ten_den,
           p.gia_tu, p.gia_goc_gach, p.anh_public_id, p.thu_tu, p.dang_hien, p.ngay_tao,
           (EXISTS (SELECT 1 FROM tuyen_diem_don_tra x JOIN diem_don_tra d ON d.id = x.diem_don_tra_id
                    WHERE x.tuyen_id = p.tuyen_id AND d.khu_vuc_id = p.khu_vuc_di_id AND d.loai = 'van_phong')
            AND EXISTS (SELECT 1 FROM tuyen_diem_don_tra x JOIN diem_don_tra d ON d.id = x.diem_don_tra_id
                        WHERE x.tuyen_id = p.tuyen_id AND d.khu_vuc_id = p.khu_vuc_den_id)) AS con_hop_le
    FROM tuyen_pho_bien p
    JOIN tuyen t ON t.id = p.tuyen_id
    JOIN khu_vuc di ON di.id = p.khu_vuc_di_id
    JOIN khu_vuc den ON den.id = p.khu_vuc_den_id
"""


def danh_sach() -> list[dict]:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(_SQL_DANH_SACH + " ORDER BY p.thu_tu, p.ngay_tao")
            return _thanh_list(cur, cur.fetchall())
    finally:
        release_connection(conn)


def tim(the_id: str) -> dict | None:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(_SQL_DANH_SACH + " WHERE p.id = %s", (the_id,))
            return _mot(cur)
    finally:
        release_connection(conn)


def tao(tuyen_id: str, khu_vuc_di_id: str, khu_vuc_den_id: str, gia_tu: int, gia_goc_gach: int | None, anh_public_id: str) -> str:
    """Thêm thẻ vào CUỐI danh sách. Trùng chặng → psycopg2 UniqueViolation (service đổi thành lỗi dễ hiểu)."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            # Khóa bảng ngắn để 2 quản lý thêm cùng lúc không cùng nhận 1 số thứ tự
            cur.execute("LOCK TABLE tuyen_pho_bien IN SHARE ROW EXCLUSIVE MODE")
            cur.execute(
                """
                INSERT INTO tuyen_pho_bien (tuyen_id, khu_vuc_di_id, khu_vuc_den_id, gia_tu, gia_goc_gach, anh_public_id, thu_tu)
                VALUES (%s, %s, %s, %s, %s, %s, (SELECT COALESCE(max(thu_tu), 0) + 1 FROM tuyen_pho_bien))
                RETURNING id
                """,
                (tuyen_id, khu_vuc_di_id, khu_vuc_den_id, gia_tu, gia_goc_gach, anh_public_id),
            )
            the_id = str(cur.fetchone()[0])
        conn.commit()
        return the_id
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


def sua(the_id: str, gia_tu: int, gia_goc_gach: int | None, anh_public_id_moi: str | None) -> dict | None:
    """Sửa giá (và ảnh nếu có ảnh mới). Trả {"anh_cu": public_id ảnh bị thay hoặc None}; None nếu không có thẻ."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT anh_public_id FROM tuyen_pho_bien WHERE id = %s FOR UPDATE", (the_id,))
            row = cur.fetchone()
            if not row:
                conn.rollback()
                return None
            anh_cu = row[0]
            cur.execute(
                """
                UPDATE tuyen_pho_bien SET gia_tu = %s, gia_goc_gach = %s, anh_public_id = COALESCE(%s, anh_public_id)
                WHERE id = %s
                """,
                (gia_tu, gia_goc_gach, anh_public_id_moi, the_id),
            )
        conn.commit()
        return {"anh_cu": anh_cu if anh_public_id_moi and anh_public_id_moi != anh_cu else None}
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


def dat_hien(the_id: str, dang_hien: bool) -> bool:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("UPDATE tuyen_pho_bien SET dang_hien = %s WHERE id = %s", (dang_hien, the_id))
            co = cur.rowcount == 1
        conn.commit()
        return co
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


def doi_thu_tu(the_id: str, huong: str) -> str:
    """Đổi chỗ thẻ với thẻ ngay trước ("len") / ngay sau ("xuong"); đồng thời đánh số lại 1..n cho liền.
    Trả "khong_co" | "o_bien" (đã đứng đầu / cuối) | "da_doi"."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM tuyen_pho_bien ORDER BY thu_tu, ngay_tao FOR UPDATE")
            ids = [str(r[0]) for r in cur.fetchall()]
            if the_id not in ids:
                conn.rollback()
                return "khong_co"
            i = ids.index(the_id)
            j = i - 1 if huong == "len" else i + 1
            if j < 0 or j >= len(ids):
                conn.rollback()
                return "o_bien"
            ids[i], ids[j] = ids[j], ids[i]
            cur.execute(
                """
                UPDATE tuyen_pho_bien p SET thu_tu = x.so
                FROM unnest(%s::uuid[]) WITH ORDINALITY AS x(id, so)
                WHERE p.id = x.id
                """,
                (ids,),
            )
        conn.commit()
        return "da_doi"
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)


def xoa(the_id: str) -> str | None:
    """Xóa thẻ, trả public_id ảnh để service xóa trên Cloudinary (None nếu không có thẻ)."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM tuyen_pho_bien WHERE id = %s RETURNING anh_public_id", (the_id,))
            row = cur.fetchone()
        conn.commit()
        return row[0] if row else None
    except Exception:
        conn.rollback()
        raise
    finally:
        release_connection(conn)
