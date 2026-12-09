-- Biên bản khiếu nại hàng thiếu / hỏng BÊN TRONG kiện (KHIEU_NAI_DON_HANG_GUI.md, chốt 09/12/2026).
-- Nhân viên gửi hàng (văn phòng nhận) lập khi người nhận xuất trình đủ video đóng hàng + video mở hàng, trong 72 giờ kể từ lúc giao;
-- quản lý xác nhận (= nhà xe nhận lỗi, hoàn 100% cước + đền bù thêm); kế toán chuyển khoản MỘT khoản gộp rồi bấm "đã chi".
-- Hệ thống chỉ ghi nhận "đã xem video" — không lưu file video.
CREATE TABLE khieu_nai_don_hang (
    id                     UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    don_hang_id            UUID NOT NULL REFERENCES don_hang(id),
    loai                   TEXT NOT NULL CHECK (loai IN ('thieu_ben_trong', 'hu_hong_ben_trong')),
    mo_ta                  TEXT NOT NULL CHECK (length(btrim(mo_ta)) >= 5),
    da_xem_video_dong_hang BOOLEAN NOT NULL,
    da_xem_video_mo_hang   BOOLEAN NOT NULL,
    ghi_chu_bang_chung     TEXT,
    -- Người đến khiếu nại (mặc định là người nhận trên đơn, có thể là người nhà) và tài khoản nhận tiền
    ten_nguoi_khieu_nai    TEXT NOT NULL,
    sdt_nguoi_khieu_nai    TEXT NOT NULL,
    ngan_hang              TEXT NOT NULL,
    so_tai_khoan           TEXT NOT NULL,
    ten_chu_tai_khoan      TEXT NOT NULL,
    nhan_vien_lap_id       UUID NOT NULL REFERENCES nguoi_dung(id),
    thoi_gian_lap          TIMESTAMPTZ NOT NULL DEFAULT now(),
    trang_thai             TEXT NOT NULL DEFAULT 'cho_quan_ly'
                           CHECK (trang_thai IN ('cho_quan_ly', 'cho_chi', 'hoan_tat', 'khong_xac_nhan')),
    quan_ly_xac_nhan_id    UUID REFERENCES nguoi_dung(id),
    thoi_gian_xac_nhan     TIMESTAMPTZ,
    ly_do_khong_xac_nhan   TEXT,
    tien_hoan_cuoc         NUMERIC(12, 0),                          -- chụp lại don_hang.gia_cuoc lúc quản lý xác nhận
    tien_den_bu            NUMERIC(12, 0) NOT NULL DEFAULT 0 CHECK (tien_den_bu >= 0),
    ke_toan_chi_id         UUID REFERENCES nguoi_dung(id),
    thoi_gian_chi          TIMESTAMPTZ,
    ma_giao_dich_chi       TEXT,
    -- Không có chuyện lập khi chưa xem đủ 2 video (kể cả khi ai đó ghi thẳng vào DB)
    CONSTRAINT khieu_nai_phai_xem_du_video CHECK (da_xem_video_dong_hang AND da_xem_video_mo_hang),
    -- Mỗi trạng thái phải đi kèm đúng các thông tin của nó
    CONSTRAINT khieu_nai_trang_thai_day_du CHECK (
        (trang_thai = 'cho_quan_ly'
            AND quan_ly_xac_nhan_id IS NULL AND tien_hoan_cuoc IS NULL AND ke_toan_chi_id IS NULL)
        OR (trang_thai = 'khong_xac_nhan'
            AND quan_ly_xac_nhan_id IS NOT NULL AND thoi_gian_xac_nhan IS NOT NULL
            AND ly_do_khong_xac_nhan IS NOT NULL AND ke_toan_chi_id IS NULL)
        OR (trang_thai = 'cho_chi'
            AND quan_ly_xac_nhan_id IS NOT NULL AND thoi_gian_xac_nhan IS NOT NULL
            AND tien_hoan_cuoc IS NOT NULL AND ke_toan_chi_id IS NULL)
        OR (trang_thai = 'hoan_tat'
            AND quan_ly_xac_nhan_id IS NOT NULL AND thoi_gian_xac_nhan IS NOT NULL
            AND tien_hoan_cuoc IS NOT NULL AND ke_toan_chi_id IS NOT NULL
            AND thoi_gian_chi IS NOT NULL AND ma_giao_dich_chi IS NOT NULL)
    )
);

-- Mỗi đơn tối đa 1 biên bản đang hiệu lực; biên bản bị "không xác nhận" thì không tính (còn hạn thì lập lại được)
CREATE UNIQUE INDEX uq_khieu_nai_don_hieu_luc ON khieu_nai_don_hang (don_hang_id) WHERE trang_thai <> 'khong_xac_nhan';
CREATE INDEX idx_khieu_nai_trang_thai ON khieu_nai_don_hang (trang_thai, thoi_gian_lap DESC);

-- Nhật ký mọi bước. Dòng 'khong_du_dieu_kien' (khách phản ánh nhưng thiếu video) không có biên bản nên khieu_nai_id để trống.
CREATE TABLE lich_su_khieu_nai_don (
    id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    don_hang_id        UUID NOT NULL REFERENCES don_hang(id),
    khieu_nai_id       UUID REFERENCES khieu_nai_don_hang(id),
    hanh_dong          TEXT NOT NULL CHECK (hanh_dong IN ('khong_du_dieu_kien', 'lap', 'xac_nhan', 'khong_xac_nhan', 'da_chi')),
    ghi_chu            TEXT,
    nguoi_thuc_hien_id UUID NOT NULL REFERENCES nguoi_dung(id),
    thoi_gian          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_lich_su_khieu_nai_don ON lich_su_khieu_nai_don (don_hang_id, thoi_gian);
