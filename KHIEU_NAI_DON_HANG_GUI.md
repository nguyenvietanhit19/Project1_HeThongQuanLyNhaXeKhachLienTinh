# Khiếu nại đơn hàng gửi: hàng hỏng / thiếu bên trong kiện

> **Trạng thái: ĐÃ DUYỆT (Vanh, 09/12/2026). Đợt 1 đã làm xong**, các đợt 2 và 3 chưa làm (mục 10).
> **Sửa 09/12/2026 (Vanh nhắc lại):** LẬP BIÊN BẢN = vụ việc đã giải quyết bên ngoài, **quản lý đã đồng ý và nhà xe nhận lỗi**. Vì vậy **không có bước "quản lý xác nhận"** trong hệ thống; **tiền đền bù thêm nhập ngay lúc lập**. Bản trước có trạng thái "chờ quản lý xác nhận" là hiểu sai, đã bỏ (migration `20261209_1500`). Hai câu hỏi mở ở mục 11 làm theo mặc định đề xuất: chấp nhận người nhà đến khiếu nại (chỉ ghi tên và SĐT), không chặn lập biên bản khi đơn thuộc chuyến có sự cố.
> Nhánh: `feature/vanh-xu-ly-su-co-don-hang`. **Không đụng** `HANG_KHI_CHUYEN_HUY_GIUA_DUONG.md`.

## 1. Phạm vi

Chỉ xử lý **khiếu nại của người nhận tại văn phòng nhận**, khi họ đã mang hàng về, mở ra và thấy:

| # | Tình huống | Có phải khiếu nại không |
|---|---|---|
| 1 | Đủ số kiện nhưng **thiếu số lượng bên trong** kiện | Có |
| 2 | **Hỏng hàng bên trong** (ví dụ hàng dễ vỡ bị vỡ do xe xóc) | Có |
| 3 | Chỉ **bao bì ngoài** hỏng, hàng bên trong không sao | **Không** (không có gì để khiếu nại) |
| 3b | Bao bì ngoài hỏng **và** hàng bên trong hư hại | Tính như tình huống 2 |

**Ngoài phạm vi (làm sau hoặc xử lý bên ngoài):**
- Thiếu **số kiện** (đối chiếu nhãn "KIỆN i/N"), điều tra phụ xe. Việc phụ xe báo hư hỏng / thất lạc (UC-28) **đã bỏ 12/12/2026**: sự cố hàng chỉ còn đi qua biên bản khiếu nại.
- Khiếu nại do **người gửi** hoặc ở văn phòng khác.
- Lưu **file video** (hệ thống chỉ ghi nhận đã xem, không lưu video).
- Quyết định **mức đền bù thêm**: xử lý bên ngoài, hệ thống chỉ ghi số tiền.

## 2. Nguyên tắc đã chốt (Vanh, 09/12/2026)

1. **Chỉ lập biên bản khi khiếu nại đủ điều kiện**: phải có **cả hai video** (video đóng hàng + video mở hàng) tại thời điểm lập. **Không có chuyện bổ sung video sau.**
2. Video mở hàng **không cần quay tại quầy**: người nhận về nhà mở hàng, quay video, rồi mang đến văn phòng nhận khiếu nại.
3. **Hạn khiếu nại tối đa 3 ngày** (72 giờ) kể từ lúc giao hàng. Quá hạn thì hệ thống chặn không cho lập.
4. Có khiếu nại thì nhân viên **gọi quản lý, cùng xử lý bên ngoài**. Chỉ khi **quản lý đã đồng ý và nhà xe nhận lỗi** thì nhân viên gửi hàng mới **lập biên bản**. Hệ thống **không có bước quản lý xác nhận** sau khi lập; quản lý ký trên biên bản giấy.
5. **Lập biên bản = nhà xe nhận lỗi** → **hoàn 100% cước (hệ thống tự điền) + đền bù thêm** (số tiền đã thống nhất bên ngoài, **nhân viên nhập ngay trong form lập**). Đền bù thêm có thể bằng 0.
6. **Hoàn cước cho người đến khiếu nại.**
7. **Mọi khoản tiền chi ra do kế toán chuyển khoản, gộp thành một khoản**, không chi tiền mặt tại quầy, **không đụng két quầy**. Quản lý không bấm "đã chi" thay kế toán. Chưa có tài khoản kế toán thì khoản chi cứ ở trạng thái "Chờ chi".
7a. **Thống kê quản lý** (chốt 14/12/2026): phần hoàn 100% cước tính là hoàn cước hàng, trừ vào doanh thu thuần theo ngày lập biên bản; phần đền bù thêm là chi phí bồi thường, không trừ doanh thu, chỉ hiện ở tab Hoàn tiền.
8. Không đủ điều kiện (thiếu video, hoặc quản lý không chấp nhận): **không lập biên bản**, nhưng **ghi một dòng vào lịch sử đơn** để bảo vệ nhân viên.

## 3. Điều kiện để lập biên bản

Tất cả phải đúng, hệ thống chặn nếu sai:
- Đơn đang `da_giao`.
- Chưa quá **72 giờ** kể từ `ngay_giao` (tính theo thời điểm lập).
- Người lập là `nhan_vien_gui_hang` của **văn phòng nhận** của đơn.
- Đơn **chưa có biên bản** (mỗi đơn tối đa 1).
- Đã tick **cả hai ô** "đã xem video đóng hàng" và "đã xem video mở hàng" (thiếu một ô: không lưu được).
- Có mô tả cụ thể món nào thiếu hoặc hỏng, **số CCCD/CMND** người khiếu nại, **tài khoản nhận tiền** (ngân hàng, số tài khoản, tên chủ tài khoản) vì mọi khoản đều chuyển khoản, và **số tiền đền bù thêm** đã thống nhất (có thể 0).

## 4. Luồng

```
Người nhận mang hàng + 2 video tới văn phòng nhận
  → nhân viên gửi hàng kiểm đủ 2 video, gọi quản lý cùng xử lý bên ngoài
        không đủ video / quản lý không chấp nhận → KHÔNG lập; ghi 1 dòng lịch sử đơn "không đủ điều kiện"
        quản lý đồng ý, nhà xe nhận lỗi, thống nhất đền bù thêm
              → nhân viên LẬP BIÊN BẢN (nhập đền bù thêm)  [Chờ chi]  (thông báo kế toán)
              → in biên bản, người khiếu nại + nhân viên + quản lý ký
  → kế toán chuyển khoản TỔNG = cước 100% + đền bù thêm, bấm "Đã chi" kèm mã giao dịch
                                                       → [Hoàn tất]
```

| Trạng thái biên bản | Ý nghĩa | Ai chuyển sang bước sau |
|---|---|---|
| `cho_chi` | Đã lập (nhà xe nhận lỗi), chờ chuyển khoản | `ke_toan`: Đã chi |
| `hoan_tat` | Đã chuyển khoản | (cuối) |

Đơn hàng **vẫn là `da_giao`** suốt luồng này, chỉ có nhãn "Có khiếu nại" kèm trạng thái biên bản. Job quét 7/14 ngày và đối soát két quầy **không bị ảnh hưởng** (hoàn cước không trừ két).

## 5. Dữ liệu (đề xuất)

**Bảng mới `khieu_nai_don_hang`**

| Cột | Ghi chú |
|---|---|
| `id`, `don_hang_id` | Mỗi đơn tối đa 1 biên bản (chỉ mục duy nhất) |
| `so_bien_ban` | Tự sinh `KN-YYYYMMDD-NNNN`, in lên biên bản |
| `loai` | `thieu_ben_trong` / `hu_hong_ben_trong` |
| `mo_ta` | Bắt buộc |
| `da_xem_video_dong_hang`, `da_xem_video_mo_hang` | Cả hai bắt buộc `true` (ràng buộc CHECK) |
| `ghi_chu_bang_chung` | Kênh nhận video (Zalo, email…), tùy chọn |
| `ten_nguoi_khieu_nai`, `sdt_nguoi_khieu_nai` | Mặc định lấy người nhận của đơn, sửa được |
| `so_giay_to_nguoi_khieu_nai` | CCCD 12 số / CMND 9 số, bắt buộc khi lập |
| `ngan_hang`, `so_tai_khoan`, `ten_chu_tai_khoan` | Bắt buộc, nơi chuyển khoản |
| `nhan_vien_lap_id`, `thoi_gian_lap` | |
| `trang_thai` | `cho_chi` / `hoan_tat` (mục 4) |
| `tien_hoan_cuoc` | Chụp lại `don_hang.gia_cuoc` lúc lập, **không sửa được** |
| `tien_den_bu` | Nhân viên nhập lúc lập (đã thống nhất với quản lý), `>= 0` |
| `ke_toan_chi_id`, `thoi_gian_chi`, `ma_giao_dich_chi` | Điền khi `Đã chi`; số tiền **khóa** sau khi chi, chỉ chi được một lần |

**Bảng mới `lich_su_khieu_nai_don`**: nhật ký mọi bước (`don_hang_id`, `khieu_nai_id` có thể trống, `hanh_dong`: `khong_du_dieu_kien` / `lap` / `da_chi`, `ghi_chu`, `nguoi_thuc_hien_id`, `thoi_gian`). Dòng "chưa đủ điều kiện" nằm ở đây vì không có biên bản.

## 6. Quyền theo vai trò

| Vai trò | Làm được |
|---|---|
| `nhan_vien_gui_hang` (văn phòng nhận của đơn) | Lập biên bản (kèm đền bù thêm); ghi dòng "không đủ điều kiện"; xem, in biên bản của đơn |
| `quan_ly` | Xem, in tất cả (đã đồng ý bên ngoài trước khi lập, ký trên giấy). **Không** có thao tác duyệt; **không** bấm "Đã chi" |
| `ke_toan` | Xem khoản chờ chi; bấm "Bắt đầu chuyển khoản" (kế toán khác thấy ai đang chuyển, chỉ nhận thay khi đã hỏi lại), rồi "Đã chi" kèm mã giao dịch (chỉ người đang chuyển) — trang `nhan-vien/ke-toan/chi-khieu-nai.html` (14/12/2026) |
| Vai trò khác | Không có quyền |

## 7. Thông báo

- Lập biên bản → mọi `ke_toan` đang hoạt động ("Biên bản KN-… chờ chuyển khoản X đ cho …").
- Kế toán đã chi → nhân viên đã lập.
- Chưa có `ke_toan` thì không có người nhận thông báo, khoản vẫn nằm ở "Chờ chi".

## 8. Giao diện

- **Hộp Chi tiết đơn** (đơn `da_giao`, đúng văn phòng nhận): thêm khối **Khiếu nại** (nhãn trạng thái, thông tin biên bản, số tiền, dòng lịch sử, nút **In biên bản**) và nút **Lập biên bản** (chỉ hiện khi đủ điều kiện mục 3, trong hạn 72 giờ). Form có hai ô tick bắt buộc và khối **bồi hoàn**: hoàn 100% cước (tự điền), ô đền bù thêm, tổng chuyển khoản.
- **Danh sách đơn gửi đi / hàng đến:** nhãn "Có khiếu nại" kèm trạng thái.
- **Quản lý:** chỉ xem (danh sách biên bản ở đợt 2).
- **Kế toán:** trang Chi bồi thường khiếu nại (`nhan-vien/ke-toan/chi-khieu-nai.html`).

## 9. Thống kê

- Văn phòng: số biên bản trong kỳ.
- Quản lý: số biên bản, tổng hoàn cước, tổng đền bù thêm, tiền đang **chờ chi**; theo tuyến và loại hàng. Thêm vào tab Gửi hàng.
- **Không** thêm dòng nào vào đối soát két quầy.

## 10. Kế hoạch làm

| Đợt | Nội dung |
|---|---|
| 1 ✅ | Migration 2 bảng (`20261209_1200`, `_1400`, `_1500`); backend: lập biên bản (kiểm điều kiện, đền bù nhập lúc lập), API kế toán "Đã chi" (chỉ `ke_toan`), nhật ký, thông báo; hộp Chi tiết đơn có khối Khiếu nại + in biên bản A4; unit test + thử trên bản sao DB |
| 2 | Nhãn trong danh sách; danh sách biên bản cho quản lý (chỉ xem); thống kê |
| 3 ✅ | Vai trò kế toán (14/12/2026, nhánh `feature/vanh-ke-toan`): trang **Chi bồi thường khiếu nại** — bảng Chờ chi / Đã chi, tìm theo số biên bản / mã vận đơn / người khiếu nại / số tài khoản; hộp chi tiết (đơn, mô tả, hoàn cước + đền bù + tổng, tài khoản nhận có nút sao chép) và "Xác nhận đã chi" với mã giao dịch; thông báo lập biên bản bấm vào mở thẳng biên bản ở trang này (`?bien_ban=KN-…`); danh sách Đã chi xếp vừa chi lên trước. Bổ sung: bấm vào dòng mở hộp chi tiết (bỏ nút ở dòng) gồm thông tin đơn, bằng chứng, nhật ký khiếu nại, xem trước + in biên bản (`GET /gui-hang/khieu-nai/{id}/chi-tiet`, quản lý + kế toán) |

## 11. Câu hỏi còn mở

- Người **đến khiếu nại** không phải người nhận trên đơn (người nhà): chấp nhận, chỉ ghi tên và SĐT?
- Có cần chặn lập biên bản khi **đơn thuộc chuyến có sự cố** hay không? (đề xuất: không chặn, chỉ hiển thị để người xử lý bên ngoài tham khảo).

## 12. Ghi chú đợt 1 (đã làm 09/12/2026)

- **Bỏ bước quản lý xác nhận (sửa 09/12):** lập biên bản là chốt luôn sang "Chờ kế toán chuyển khoản"; biên bản thử đang chờ quản lý trên DB dev đã được migration `20261209_1500` chuyển sang chờ chi (đền bù thêm 0). Đường dẫn `gui-hang/index.html?don=<mã>` vẫn dùng cho thông báo mở thẳng đơn.
- **Quá hạn 72 giờ:** chỉ nhân viên văn phòng nhận của đơn thấy dòng "Đã quá hạn khiếu nại…" (chữ mờ); quản lý và văn phòng khác không thấy gì ở các đơn cũ.
- **API kế toán** `POST /gui-hang/khieu-nai/{id}/da-chi` (chỉ vai trò `ke_toan`) và `GET /gui-hang/khieu-nai?trang_thai=` (quản lý, kế toán) đã có; trang riêng của kế toán ở đợt 3.
- **Kiểm tra (sau khi bỏ bước quản lý):** 47 unit test; thử API thật trên bản sao DB: thiếu đền bù → 422, lập → `cho_chi` với tổng = cước + đền bù, lập lần 2 bị chặn, API xác nhận cũ không còn, quản lý chỉ xem và không chi được, kế toán chi → `hoan_tat`, chi lần 2 bị chặn, DB chặn trạng thái cũ.
- **Nơi xem đơn đã giao để tiếp nhận khiếu nại:** tab **Hàng đến & Giao hàng** có thêm thẻ **"Đã giao"** (MỌI đơn đã giao tại văn phòng nhận, lưu toàn bộ để xem lại, có lọc theo ngày giao; `GET /gui-hang/hang-da-giao`). Tab Đơn gửi đi vẫn chỉ là đơn gửi đi từ văn phòng.
- **In biên bản (09/12):** nút "In biên bản" trong khối Khiếu nại (`bien-ban-khieu-nai.js`), khổ A4; thêm cột `so_bien_ban` (tự sinh) và `so_giay_to_nguoi_khieu_nai` (CCCD/CMND, bắt buộc khi lập).
- **Nhãn trạng thái đơn có khiếu nại (09/12, Vanh chọn):** trong DB đơn vẫn `da_giao` (thống kê giao hàng, doanh thu không đổi); API đơn trả thêm `trang_thai_khieu_nai`, giao diện hiện **"Khiếu nại · chờ hoàn tiền" / "Khiếu nại · đã hoàn tiền"** thay cho "Đã giao" ở đầu hộp Chi tiết, tab Hàng đến (thẻ lọc **Khiếu nại**), tab Đơn gửi đi. Sửa lỗi in biên bản bị 2 trang trắng đầu (hộp Chi tiết đang mở vẫn chiếm chỗ khi in).
