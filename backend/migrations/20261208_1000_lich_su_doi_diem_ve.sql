-- Nhánh feature/vanh-sua-loi-quay-ve (08/12/2026): quầy vé đổi điểm đón / điểm trả cho từng vé (NGHIEP_VU.md mục 8.4).
-- Chỉ đổi trong cùng khu vực (giá vé theo cặp khu vực nên không đổi), trước khi xe chạy. Mỗi lần đổi ghi 1 dòng để đối soát.
CREATE TABLE lich_su_doi_diem_ve (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ve_id            UUID NOT NULL REFERENCES ve(id),
    diem_don_cu_id   UUID NOT NULL REFERENCES diem_don_tra(id),
    diem_tra_cu_id   UUID NOT NULL REFERENCES diem_don_tra(id),
    diem_don_moi_id  UUID NOT NULL REFERENCES diem_don_tra(id),
    diem_tra_moi_id  UUID NOT NULL REFERENCES diem_don_tra(id),
    nhan_vien_id     UUID NOT NULL REFERENCES nguoi_dung(id),
    thoi_diem        TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_lich_su_doi_diem_ve_ve ON lich_su_doi_diem_ve (ve_id, thoi_diem);
