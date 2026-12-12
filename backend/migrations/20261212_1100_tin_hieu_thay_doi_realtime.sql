-- Real-time (chốt 12/12/2026): mỗi khi vé / chuyến / đơn hàng đổi, DB phát 1 tín hiệu NOTIFY trên kênh 'thay_doi' kèm các "chủ đề"
-- bị ảnh hưởng. Backend LISTEN kênh này rồi báo cho các trang đang theo dõi đúng chủ đề (chỉ báo "có thay đổi", KHÔNG gửi dữ liệu —
-- trang tự gọi API, có kiểm tra quyền). Đặt ở DB để bắt được MỌI thay đổi, kể cả job nền (hết hạn giữ chỗ, chuyển hàng tồn...).
-- Chủ đề: chuyen:<id> (sơ đồ ghế, màn phụ xe), tuyen:<id> (trang Gán xe), van_phong:<id> (quầy vé theo điểm đón, gửi hàng).
-- Postgres tự gộp các NOTIFY trùng nội dung trong cùng 1 giao dịch (VD cập nhật hàng loạt vé của 1 chuyến → 1 tín hiệu).

CREATE OR REPLACE FUNCTION phat_tin_hieu_thay_doi(chu_de TEXT[]) RETURNS void LANGUAGE plpgsql AS $$
DECLARE
    ds TEXT[];
BEGIN
    SELECT array_agg(DISTINCT x) INTO ds FROM unnest(chu_de) AS x WHERE x IS NOT NULL AND x NOT LIKE '%:';
    IF ds IS NOT NULL AND array_length(ds, 1) > 0 THEN
        PERFORM pg_notify('thay_doi', json_build_object('chu_de', ds)::text);
    END IF;
END $$;

CREATE OR REPLACE FUNCTION tg_tin_hieu_ve() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP IN ('UPDATE', 'DELETE') THEN
        PERFORM phat_tin_hieu_thay_doi(ARRAY['chuyen:' || COALESCE(OLD.chuyen_id::text, ''), 'van_phong:' || COALESCE(OLD.diem_don_id::text, '')]);
    END IF;
    IF TG_OP IN ('INSERT', 'UPDATE') THEN
        PERFORM phat_tin_hieu_thay_doi(ARRAY['chuyen:' || COALESCE(NEW.chuyen_id::text, ''), 'van_phong:' || COALESCE(NEW.diem_don_id::text, '')]);
    END IF;
    RETURN NULL;
END $$;

CREATE OR REPLACE FUNCTION tg_tin_hieu_chuyen() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP IN ('UPDATE', 'DELETE') THEN
        PERFORM phat_tin_hieu_thay_doi(ARRAY['chuyen:' || OLD.id::text, 'tuyen:' || COALESCE(OLD.tuyen_id::text, '')]);
    END IF;
    IF TG_OP IN ('INSERT', 'UPDATE') THEN
        PERFORM phat_tin_hieu_thay_doi(ARRAY['chuyen:' || NEW.id::text, 'tuyen:' || COALESCE(NEW.tuyen_id::text, '')]);
    END IF;
    RETURN NULL;
END $$;

CREATE OR REPLACE FUNCTION tg_tin_hieu_don_hang() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP IN ('UPDATE', 'DELETE') THEN
        PERFORM phat_tin_hieu_thay_doi(ARRAY['van_phong:' || COALESCE(OLD.diem_gui_id::text, ''), 'van_phong:' || COALESCE(OLD.diem_nhan_id::text, ''),
                                             'chuyen:' || COALESCE(OLD.chuyen_id::text, '')]);
    END IF;
    IF TG_OP IN ('INSERT', 'UPDATE') THEN
        PERFORM phat_tin_hieu_thay_doi(ARRAY['van_phong:' || COALESCE(NEW.diem_gui_id::text, ''), 'van_phong:' || COALESCE(NEW.diem_nhan_id::text, ''),
                                             'chuyen:' || COALESCE(NEW.chuyen_id::text, '')]);
    END IF;
    RETURN NULL;
END $$;

CREATE TRIGGER trg_tin_hieu_ve AFTER INSERT OR UPDATE OR DELETE ON ve FOR EACH ROW EXECUTE FUNCTION tg_tin_hieu_ve();
CREATE TRIGGER trg_tin_hieu_chuyen AFTER INSERT OR UPDATE OR DELETE ON chuyen_xe FOR EACH ROW EXECUTE FUNCTION tg_tin_hieu_chuyen();
CREATE TRIGGER trg_tin_hieu_don_hang AFTER INSERT OR UPDATE OR DELETE ON don_hang FOR EACH ROW EXECUTE FUNCTION tg_tin_hieu_don_hang();
