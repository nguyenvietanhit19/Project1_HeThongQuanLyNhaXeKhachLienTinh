-- Tuyến phổ biến trên trang chủ khách hàng (chốt 15/12/2026, Vanh) — quản lý cấu hình ở trang "Giao diện khách hàng".
-- Mỗi dòng là 1 thẻ "Hà Nội - SaPa · Từ 300.000đ" kèm ảnh; khách bấm vào là tìm luôn chặng đó, khỏi chọn 2 điểm.
-- - Chặng lấy từ tuyến có sẵn: chọn tuyến rồi chọn khu vực đi / đến nằm trên tuyến đó (có thể là chặng con, VD Hà Nội - SaPa
--   của tuyến Vinh - Hà Nội - SaPa, và chiều nào cũng được). tuyen_id chỉ để biết chặng lấy từ tuyến nào (kiểm tra còn hợp lệ).
-- - Mỗi cặp khu vực đi -> đến chỉ có 1 thẻ.
-- - gia_tu do quản lý nhập (gợi ý = giá gốc của chặng trong bộ giá hiện hành), gia_goc_gach (không bắt buộc) hiện gạch ngang.
-- - Ảnh công khai trên Cloudinary: lưu public_id, URL dựng lúc trả về.
-- - thu_tu: thứ tự hiển thị (nhỏ hiện trước); dang_hien = false thì khách không thấy.
CREATE TABLE tuyen_pho_bien (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tuyen_id        UUID NOT NULL REFERENCES tuyen(id),
    khu_vuc_di_id   UUID NOT NULL REFERENCES khu_vuc(id),
    khu_vuc_den_id  UUID NOT NULL REFERENCES khu_vuc(id),
    gia_tu          NUMERIC(12, 0) NOT NULL CHECK (gia_tu > 0),
    gia_goc_gach    NUMERIC(12, 0) NULL,
    anh_public_id   TEXT NOT NULL,
    thu_tu          INTEGER NOT NULL,
    dang_hien       BOOLEAN NOT NULL DEFAULT true,
    ngay_tao        TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT tuyen_pho_bien_hai_khu_vuc_khac_nhau CHECK (khu_vuc_di_id <> khu_vuc_den_id),
    CONSTRAINT tuyen_pho_bien_gia_gach_lon_hon CHECK (gia_goc_gach IS NULL OR gia_goc_gach > gia_tu),
    CONSTRAINT tuyen_pho_bien_moi_chang_mot_the UNIQUE (khu_vuc_di_id, khu_vuc_den_id)
);

CREATE INDEX tuyen_pho_bien_thu_tu ON tuyen_pho_bien (thu_tu, ngay_tao);
