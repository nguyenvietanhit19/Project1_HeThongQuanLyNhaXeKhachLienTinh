-- Kế toán ghi lại từng cuộc gọi cho khách khi xử lý khoản hoàn (UC-22) — chốt 14/12/2026 (Vanh).
-- Mỗi lần gọi 1 dòng, chỉ được THÊM (trigger chặn sửa / xóa) để đối soát ai đã gọi, lúc nào, kết quả ra sao:
-- - ket_qua: khong_nghe_may · hen_goi_lai (bắt buộc hen_goi_lai_luc) · da_lay_tai_khoan;
-- - noi_dung: ghi chú tự do.
-- Danh sách chờ xử lý đưa khoản đã tới giờ hẹn gọi lại lên đầu.
CREATE TABLE cuoc_goi_hoan_tien (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    hoan_tien_id     UUID NOT NULL REFERENCES lich_su_hoan_tien(id),
    nguoi_id         UUID NOT NULL REFERENCES nguoi_dung(id),
    ket_qua          TEXT NOT NULL CHECK (ket_qua IN ('khong_nghe_may', 'hen_goi_lai', 'da_lay_tai_khoan')),
    hen_goi_lai_luc  TIMESTAMPTZ NULL,
    noi_dung         TEXT NULL,
    thoi_gian        TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK ((ket_qua = 'hen_goi_lai') = (hen_goi_lai_luc IS NOT NULL))
);

CREATE INDEX cuoc_goi_hoan_tien_theo_khoan ON cuoc_goi_hoan_tien (hoan_tien_id, thoi_gian DESC);

CREATE FUNCTION cuoc_goi_hoan_tien_chi_them() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'cuoc_goi_hoan_tien chỉ được thêm dòng, không sửa / xóa';
END;
$$;

CREATE TRIGGER cuoc_goi_hoan_tien_chi_them
    BEFORE UPDATE OR DELETE ON cuoc_goi_hoan_tien
    FOR EACH ROW EXECUTE FUNCTION cuoc_goi_hoan_tien_chi_them();

CREATE TRIGGER cuoc_goi_hoan_tien_khong_truncate
    BEFORE TRUNCATE ON cuoc_goi_hoan_tien
    FOR EACH STATEMENT EXECUTE FUNCTION cuoc_goi_hoan_tien_chi_them();
