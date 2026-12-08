-- Nhánh feature/vanh-sua-loi-quay-ve (08/12/2026): thống kê quầy vé — đối soát tiền theo VĂN PHÒNG ĐÃ THU (NGHIEP_VU.md mục 8.4).
-- Ghi lúc quầy thu tiền (bán tại quầy, thu vé giữ chỗ). Không suy từ điểm đón vì vé đã thu tiền vẫn đổi được điểm đón sang văn
-- phòng khác (lich_su_doi_diem_ve) — khi đó tiền vẫn nằm ở két văn phòng cũ. NULL = không do quầy thu (khách trả online qua cổng).
ALTER TABLE ve ADD COLUMN van_phong_thu_id UUID REFERENCES diem_don_tra(id);

-- Điền lại cho vé cũ do quầy thu (có người thu, không qua cổng thanh toán): văn phòng đón TẠI THỜI ĐIỂM THU = điểm đón cũ của lần
-- đổi điểm đầu tiên sau lúc thu (nếu có), không thì điểm đón hiện tại.
UPDATE ve v
SET van_phong_thu_id = COALESCE(
        (SELECT ls.diem_don_cu_id FROM lich_su_doi_diem_ve ls
         WHERE ls.ve_id = v.id AND ls.thoi_diem > v.gio_thanh_toan
         ORDER BY ls.thoi_diem LIMIT 1),
        v.diem_don_id)
WHERE v.nhan_vien_thu_id IS NOT NULL
  AND v.gio_thanh_toan IS NOT NULL
  AND v.ma_giao_dich_cong_thanh_toan IS NULL;

CREATE INDEX idx_ve_van_phong_thu ON ve (van_phong_thu_id, gio_thanh_toan) WHERE van_phong_thu_id IS NOT NULL;
