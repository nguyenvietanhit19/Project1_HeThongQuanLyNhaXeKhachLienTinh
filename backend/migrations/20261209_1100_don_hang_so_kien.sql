-- Số kiện của 1 đơn gửi (chốt 09/12/2026, NGHIEP_VU.md mục 10.1): khách gửi nhiều thùng trong 1 đơn thì mỗi kiện dán 1 nhãn
-- "Kiện i/N" (cùng mã vận đơn); văn phòng nhận kiểm đủ N kiện trước khi giao. Đơn cũ = 1 kiện.
ALTER TABLE don_hang ADD COLUMN so_kien INTEGER NOT NULL DEFAULT 1 CHECK (so_kien BETWEEN 1 AND 99);
