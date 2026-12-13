-- Lưới an toàn hoàn tiền — chốt 14/12/2026 (Vanh): VNPay đã trừ tiền nhưng hệ thống không ghi nhận được vé
-- (vé đã hết hạn giữ chỗ vì IPN tới trễ quá 2 phút đệm, hoặc vé đã bị hủy vì điều độ viên hủy chuyến trong lúc khách đang trả).
-- Khi đó IPN tự tạo khoản hoàn `cho_xu_ly` cho kế toán (UC-22) với lý do mới `thanh_toan_khong_ghi_nhan`, và lưu lại giao dịch
-- VNPay đã trừ tiền (vé không được ghi nhận nên ve.ma_giao_dich_cong_thanh_toan vẫn trống):
-- - ma_tham_chieu_vnpay_da_tru: vnp_TxnRef (DC… cả lượt đặt / VE… 1 vé), cũng cho biết ngày giao dịch;
-- - ma_giao_dich_cong_da_tru: vnp_TransactionNo của VNPay.
-- Các khoản hoàn khác để trống 2 cột này (giao dịch nằm trên vé).
ALTER TABLE lich_su_hoan_tien DROP CONSTRAINT lich_su_hoan_tien_ly_do_check;
ALTER TABLE lich_su_hoan_tien ADD CONSTRAINT lich_su_hoan_tien_ly_do_check CHECK (ly_do IN (
    'bat_kha_khang_khong_hoan_thanh', 'loi_nha_xe_giua_duong', 'hoan_truoc_gio_chay', 'tu_dong_hoan_qua_3_tieng',
    'thanh_toan_khong_ghi_nhan'
));
ALTER TABLE lich_su_hoan_tien ADD COLUMN ma_tham_chieu_vnpay_da_tru TEXT NULL;
ALTER TABLE lich_su_hoan_tien ADD COLUMN ma_giao_dich_cong_da_tru TEXT NULL;
