Chỗ dành cho test chạy trên Postgres thật (không mock). **Hiện chưa có test nào ở đây** — toàn bộ test tự động nằm ở `backend/tests/unit/` (chạy: `docker compose exec -T backend python -m pytest tests/unit -q`).

Các phần khóa dòng / chống trùng (giữ ghế, gửi hàng) đang được kiểm thử đồng thời bằng script chạy tay trên DB local, ví dụ `backend/scripts/kiem_thu_dong_thoi_gui_hang.py`; cơ chế xem `NGHIEP_VU.md` mục 6 và `KIEN_THUC_DB_PHUC_TAP.md`.
