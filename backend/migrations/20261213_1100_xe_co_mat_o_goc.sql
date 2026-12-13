-- Xe có mặt ở văn phòng gốc (chốt 13/12/2026).
-- Vị trí xe vốn suy ra từ lịch (điểm cuối chuyến gần nhất). Hai lúc xe "về văn phòng gốc" mà lịch không thể hiện:
--   1. Xe sửa xong: quản lý chuyển Bảo trì / Ngừng → Hoạt động ⇒ coi như xe đã về văn phòng gốc từ lúc đó.
--   2. Xe chạy thay được trả về (điều độ viên "Trả về xe gốc") mà không còn chuyến nào được gán tiếp ⇒ xe chạy rỗng về văn phòng gốc,
--      có mặt vào giờ ước lượng (giờ kết thúc chuyến cuối + thời gian chạy từ điểm cuối về văn phòng gốc theo tuyến).
-- Mốc này chỉ có hiệu lực khi MỚI HƠN chuyến gần nhất của xe; chuyến khởi hành trước mốc ⇒ xe đang chạy về, chưa có mặt.
-- Xóa (NULL) khi xe gốc bị thay (hỏng trước giờ chạy / hỏng giữa đường) — để nhắc "xe gốc đã sửa xong" chỉ hiện sau khi sửa.
ALTER TABLE xe ADD COLUMN co_mat_o_goc_tu timestamptz;

COMMENT ON COLUMN xe.co_mat_o_goc_tu IS
    'Từ lúc này xe có mặt ở văn phòng gốc (sau sửa chữa / sau khi thôi chạy thay); chỉ dùng khi mới hơn chuyến gần nhất của xe';
