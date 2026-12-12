DROP TRIGGER IF EXISTS trg_tin_hieu_ve ON ve;
DROP TRIGGER IF EXISTS trg_tin_hieu_chuyen ON chuyen_xe;
DROP TRIGGER IF EXISTS trg_tin_hieu_don_hang ON don_hang;
DROP FUNCTION IF EXISTS tg_tin_hieu_ve();
DROP FUNCTION IF EXISTS tg_tin_hieu_chuyen();
DROP FUNCTION IF EXISTS tg_tin_hieu_don_hang();
DROP FUNCTION IF EXISTS phat_tin_hieu_thay_doi(TEXT[]);
