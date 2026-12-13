-- Nhật ký thao tác của điều độ viên — chốt 13/12/2026 (Vanh): điều độ viên hủy được chuyến (bất khả kháng / quay về) nên cần lưu lại
-- mọi thao tác điều độ để đối soát trách nhiệm. Khác su_kien_chuyen (diễn biến hiển thị theo chuyến, xóa theo chuyến):
-- - KHÔNG khóa ngoại tới chuyen_xe: chuyến bị xóa / sửa sau này nhật ký vẫn còn nguyên; mã chuyến, tuyến, giờ chạy, biển số chụp lại lúc ghi;
-- - chi_tiet (JSONB): ảnh chụp chi tiết của thao tác hủy chuyến (vé hoàn + số tiền + hoàn VNPay hay thủ công, vé giữ chỗ bị hủy, đơn hàng);
-- - chỉ được THÊM: trigger chặn UPDATE / DELETE.
-- Quản lý xem toàn bộ, điều độ viên xem dòng của chính mình (nhat_ky_dieu_do_service).
CREATE TABLE nhat_ky_dieu_do (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nguoi_id        UUID NOT NULL REFERENCES nguoi_dung(id),  -- điều độ viên thực hiện
    hanh_dong       TEXT NOT NULL,                             -- cùng mã với su_kien_chuyen.loai (gan_xe, huy_truoc_gio_chay, ...)
    chuyen_id       UUID NULL,                                 -- cố ý không khóa ngoại
    ma_chuyen       TEXT NULL,
    ma_tuyen        TEXT NULL,
    ten_tuyen       TEXT NULL,
    gio_khoi_hanh   TIMESTAMPTZ NULL,
    bien_so_xe      TEXT NULL,                                 -- xe đang chạy chuyến lúc ghi (xe chạy thay nếu có)
    noi_dung        TEXT NOT NULL,
    chi_tiet        JSONB NULL,
    thoi_gian       TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX nhat_ky_dieu_do_theo_thoi_gian ON nhat_ky_dieu_do (thoi_gian DESC);
CREATE INDEX nhat_ky_dieu_do_theo_nguoi ON nhat_ky_dieu_do (nguoi_id, thoi_gian DESC);
CREATE INDEX nhat_ky_dieu_do_theo_chuyen ON nhat_ky_dieu_do (chuyen_id);

CREATE FUNCTION nhat_ky_dieu_do_chi_them() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'nhat_ky_dieu_do chỉ được thêm dòng, không sửa / xóa';
END;
$$;

CREATE TRIGGER nhat_ky_dieu_do_chi_them
    BEFORE UPDATE OR DELETE ON nhat_ky_dieu_do
    FOR EACH ROW EXECUTE FUNCTION nhat_ky_dieu_do_chi_them();

CREATE TRIGGER nhat_ky_dieu_do_khong_truncate
    BEFORE TRUNCATE ON nhat_ky_dieu_do
    FOR EACH STATEMENT EXECUTE FUNCTION nhat_ky_dieu_do_chi_them();
