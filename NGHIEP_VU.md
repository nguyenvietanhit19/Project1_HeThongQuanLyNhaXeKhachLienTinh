# Nghiệp vụ hệ thống — Quản lý Nhà xe Khách

Tài liệu này mô tả đầy đủ nghiệp vụ, vai trò, và luồng hoạt động (kèm ngoại lệ) của hệ thống. Đọc cùng `ARCHITECTURE.md` (chiến lược kỹ thuật — **cần cập nhật lại** cho khớp domain mới, xem ghi chú cuối file) — file này tập trung vào **nghiệp vụ**, không phải công nghệ.

> Đổi đề tài từ "Báo cáo sự cố giao thông cộng đồng" sang **quản lý nhà xe khách liên tỉnh** (mô hình 1 doanh nghiệp vận tải duy nhất, kiểu Phương Trang/FUTA, Hà Sơn — không phải nền tảng tổng hợp nhiều nhà xe). Giữ nguyên công nghệ: FastAPI + raw SQL + PostgreSQL + WebSocket, kiến trúc 3 lớp Route → Service → Repository.

---

## 1. Bài toán tổng quan

Một nhà xe khách liên tỉnh vận hành nhiều **tuyến cố định** (VD: Hà Nội – Đà Nẵng, TP.HCM – Đà Lạt) giữa các bến của chính hãng, chạy nhiều **chuyến/ngày** theo lịch, mỗi chuyến dùng 1 xe cụ thể với tài xế + phụ xe cụ thể. Khách hàng đặt vé online chọn ghế theo sơ đồ thật của xe, hoặc mua trực tiếp tại quầy. Bài toán cốt lõi hệ thống phải giải quyết:

1. **Không bán trùng ghế** khi nhiều khách cùng thao tác một lúc (race condition khi đặt vé).
2. **Không xếp chồng lịch** xe/tài xế/phụ xe giữa các chuyến, và **vị trí xe phải liên tục** giữa 2 chuyến kế tiếp (xe chạy A→B thì chuyến sau chỉ có thể xuất phát từ B).
3. **Bán vé theo chặng trên cùng 1 chuyến** — 1 chuyến A→C thật ra đi qua nhiều điểm đón/trả trung gian (VD A→B→C); phải bán được vé A→C, A→B, và B→C **trên cùng những chỗ ngồi**, miễn hành trình của 2 vé không giẫm lên nhau trên xe.
4. **Xử lý phát sinh vận hành thực tế**: xe hỏng giữa đường, xe hỏng trước giờ chạy, tài xế nghỉ đột xuất, khách không lên xe (no-show). **Chuyến đã lên lịch luôn chạy, không hủy vì lý do ít khách** dù chỉ bán được 1 vé hay không vé nào — đảm bảo uy tín, khách đặt vé luôn tin tưởng chuyến sẽ chạy đúng giờ. **Kể cả khi xe hỏng trước giờ chạy hoặc giữa đường do lỗi nhà xe mà chưa xử lý được kịp, chuyến cũng chỉ hoãn/chờ để tiếp tục tìm xe, LUÔN tìm được cuối cùng, không bao giờ hủy toàn bộ** (mục 3.3, mục 4) — vé được xem như 1 cam kết chắc chắn với khách, đặc biệt quan trọng vào dịp cao điểm khi khách không còn lựa chọn nào khác (nhà xe khác cũng hết vé) nếu bị hủy hẳn. Chỉ **bất khả kháng** (thiên tai, sạt lở...) mới có khả năng thực sự không thể hoàn thành: giữa đường thì hủy cho xe quay về (mục 4); **chưa khởi hành mà đường không đi được thì điều độ viên được hủy chuyến trước giờ chạy** (chốt 12/12/2026, mục 3.3).
5. **Tiền**: giữ chỗ có thời hạn trước khi thanh toán (hủy tự do nếu chưa trả tiền), giá vé tính theo cặp điểm đi/điểm đến (không đổi theo điểm đón/trả cụ thể), **vé đã thanh toán không hủy/không đổi để lấy lại tiền** — chỉ hoàn 100% trong 3 trường hợp ngoại lệ: chuyến hoãn trước giờ chạy, chuyến gặp sự cố do lỗi nhà xe giữa đường, hoặc sự cố khách quan giữa đường thực sự không thể hoàn thành (mục 7).

---

## 2. Tổng quan vai trò

| Vai trò | Cách có tài khoản | Mô tả ngắn |
|---|---|---|
| `khach_hang` | Tự đăng ký công khai bằng **email + mật khẩu + họ tên + SĐT**, xác nhận qua mã OTP gửi email (mục 2.1), **hoặc mua tại quầy không cần tài khoản** (vé vãng lai gắn SĐT) | Tìm chuyến, đặt vé, thanh toán, theo dõi vé, hủy giữ chỗ trước khi thanh toán |
| `nhan_vien_van_hanh` | `chuc_danh = phu_xe` (trong DB/code là `vai_tro = phu_xe`): được **quản lý nhân sự** tạo tài khoản trực tiếp. `chuc_danh = tai_xe`: chỉ là hồ sơ trong biên chế xe (`xe_nhan_su`, mục 3.2), **không có tài khoản** | Phụ xe: soát vé/hỗ trợ hành khách, chất/dỡ hàng gửi (mục 10), và thay tài xế xác nhận mọi mốc trạng thái chuyến (mục 8.2). Tài xế: chỉ lái xe, không thao tác hệ thống (mục 8.3) |
| `nhan_vien_quay_ve` | Được **quản lý nhân sự** tạo trực tiếp, gắn 1 văn phòng tại mỗi thời điểm (chọn lúc tạo, đổi được khi điều chuyển — nhánh kèm theo UC-36) | Bán vé tại quầy/qua hotline, in vé cứng cho khách đặt online/hotline |
| `nhan_vien_gui_hang` | Được **quản lý nhân sự** tạo trực tiếp, gắn 1 văn phòng tại mỗi thời điểm (chọn lúc tạo, đổi được khi điều chuyển — nhánh kèm theo UC-36) | Nhận/gửi hàng, tính cước, giao hàng cho người nhận, thu COD (mục 10) — tách riêng khỏi bán vé hành khách |
| `dieu_do_vien` | Được **quản lý nhân sự** tạo trực tiếp, **không gắn văn phòng** (phụ trách theo tuyến, mục 8.6) | Gán xe cho các chuyến đã được `quan_ly` sinh sẵn từ lịch chạy định kỳ (UC-47), xử lý phát sinh vận hành |
| `ke_toan` | Được **quản lý** tạo trực tiếp, **không gắn văn phòng nào** (phạm vi toàn hệ thống, giống `quan_ly`) | Xử lý hoàn tiền cho khách trả tiền mặt (mục 7) — trường hợp không tự động hoàn được qua cổng thanh toán. Không bán vé, không vận hành xe |
| `quan_ly_nhan_su` | Được **quản lý gốc** tạo trực tiếp, **không gắn văn phòng nào** (phạm vi toàn hệ thống) | Tạo/khóa/mở khóa tài khoản cho `phu_xe`, `nhan_vien_quay_ve`, `nhan_vien_gui_hang`, `dieu_do_vien` (**chỉ vai trò này** làm việc đó — `quan_ly` không còn làm, mục 8.9) — **không** quản lý tài khoản `ke_toan`, `quan_ly`, hay `quan_ly_nhan_su` khác (mục 8.9). **Quản lý hồ sơ nhân sự vận hành** (tài xế + phụ xe: thông tin, giấy tờ, cho nghỉ việc — mục 8.9). Xem nhật ký thao tác của chính mình. Xem thống kê toàn hệ thống. Không có quyền nghiệp vụ nào khác (tuyến, giá, xe, **biên chế xe**, khuyến mãi) |
| `quan_ly` | Tài khoản **gốc** (`la_tai_khoan_goc = true`), seed lúc khởi tạo hệ thống — **không thể bị khóa bởi bất kỳ ai**, và là `quan_ly` **duy nhất** tạo thêm được `quan_ly` khác hoặc `quan_ly_nhan_su`. Các `quan_ly` tạo thêm sau (không phải gốc) toàn quyền nghiệp vụ ngang tài khoản gốc, trừ 2 việc trên, và **không khóa/mở khóa được `quan_ly` khác hay `ke_toan`** (cùng bậc; chỉ gốc làm được — UC-37). **Về tài khoản cán bộ, `quan_ly` chỉ quản lý 3 vai trò cấp cao `ke_toan`, `quan_ly`, `quan_ly_nhan_su`** (tạo / khóa / mở khóa); các vai trò vận hành (`phu_xe`, `nhan_vien_quay_ve`, `nhan_vien_gui_hang`, `dieu_do_vien`), hồ sơ tài xế / phụ xe, cho nghỉ việc và đổi văn phòng do `quan_ly_nhan_su` lo (chốt 6/11/2026) | Toàn quyền: tuyến, giá, đội xe, biên chế xe, khuyến mãi, thống kê toàn hệ thống; tài khoản cấp cao (kế toán, quản lý, quản lý nhân sự); xem toàn bộ nhật ký thao tác |

**Mã nhân viên** (23/10–5/11/2026): mỗi cán bộ có tài khoản (mọi vai trò trừ `khach_hang`) và mỗi tài xế có một mã hiển thị **tự sinh** lúc tạo, dạng `<tiền tố><4 chữ số>`: `PX0001` phụ xe, `QV` quầy vé, `GH` gửi hàng, `DDV` điều độ viên, `KT` kế toán, `NS` quản lý nhân sự, `QL` quản lý, `TX` tài xế. Mỗi vai trò đếm riêng, số không tái sử dụng, mã **không đổi** sau khi tạo (kể cả khi khóa tài khoản hay nghỉ việc). Tài khoản quản lý gốc là `QL0000`. Phụ xe có cả tài khoản lẫn hồ sơ nên **dùng chung một mã** (mã của tài khoản, hồ sơ không có mã riêng). Mã chỉ để nhận diện và tìm kiếm — đăng nhập vẫn bằng email. Chi tiết: `DATABASE.md` mục 10.2.

**Nguyên tắc xuyên suốt**: cán bộ (nhân viên vận hành, nhân viên quầy vé, nhân viên gửi hàng, điều độ viên, kế toán, quản lý, quản lý nhân sự) luôn được **cấp tài khoản** bởi người có quyền (email do công ty cấp + vai trò; mật khẩu ban đầu mặc định, người tạo báo cho cán bộ, cán bộ đổi ngay sau khi đăng nhập) — không ai tự đăng ký rồi được thăng cấp; chỉ `khach_hang` tự đăng ký công khai. Người cấp cụ thể theo từng vai trò (tách quyền chốt 6/11/2026, đúng theo code): `quan_ly_nhan_su` cấp cho 4 vai trò vận hành `phu_xe`/`nhan_vien_quay_ve`/`nhan_vien_gui_hang`/`dieu_do_vien`; `quan_ly` (bất kỳ, gốc hay không) cấp cho `ke_toan` và **không** cấp 4 vai trò vận hành; riêng tài khoản `quan_ly` mới và `quan_ly_nhan_su` **chỉ `quan_ly` gốc** mới tạo được — tránh trường hợp 1 tài khoản cấp cao bị lộ vẫn tự mint thêm tài khoản ngang hàng (mục 8.9). Khác với bản trước: đây là **1 công ty duy nhất** (không chia theo tỉnh/thành hành chính) nên `quan_ly`/`quan_ly_nhan_su` thấy **toàn bộ hệ thống**, còn `nhan_vien_quay_ve`/`nhan_vien_gui_hang` bị giới hạn theo **văn phòng** họ được gán (không phải theo tỉnh), `dieu_do_vien` theo **tuyến** mình phụ trách (không gắn văn phòng) — riêng `ke_toan` cũng thấy toàn bộ hệ thống vì hoàn tiền có thể phát sinh ở bất kỳ chuyến nào.

### 2.1. Đăng ký/đăng nhập của khách hàng — kế thừa cơ chế OTP qua email của bản trước

Giữ nguyên cơ chế xác thực bằng **email** (không phải SĐT) từ bản v1 (`GiaoThongAnToan_API/routes/auth.py` + `quen_mat_khau.py`) — đã chạy ổn định, gửi qua email (miễn phí, không phát sinh chi phí như SMS), chỉ bổ sung thêm **SĐT + họ tên bắt buộc** lúc đăng ký cho đúng nhu cầu nghiệp vụ mới (nhân viên quầy vé tra cứu theo SĐT — mục 8.4; liên hệ khách khi cần):

1. **Gửi mã đăng ký**: khách nhập **email + mật khẩu + họ tên + SĐT** → hệ thống validate, tạo bản ghi tài khoản ở trạng thái **chưa kích hoạt**, sinh mã OTP 6 số ngẫu nhiên, lưu kèm hạn (**1 phút**, theo đúng thay đổi gần nhất của nhóm ở bản trước — ngắn vì gửi lại qua email gần như tức thời, không như SMS), gửi qua email (`email_service.py` gọi Brevo API qua HTTPS — ban đầu định giữ nguyên Gmail SMTP như bản v1 nhưng SMTP thô bị chặn khi deploy lên Render, xem `ARCHITECTURE.md` mục 1).
2. **Xác nhận mã**: khách nhập mã OTP → đúng & còn hạn → kích hoạt tài khoản. Sai hoặc hết hạn → báo lỗi, cho phép yêu cầu gửi lại (không giới hạn số lần gửi lại về mặt nghiệp vụ, nhưng nên có rate limit chặn spam ở tầng kỹ thuật — checklist bảo mật, `ARCHITECTURE.md`).
3. **Đăng nhập**: email + mật khẩu (so khớp hash) → JWT — **không cần OTP mỗi lần**, chỉ cần đúng lúc đăng ký và quên mật khẩu.
4. **Quên mật khẩu**: gửi OTP qua email tương tự (hạn 1 phút) → xác nhận mã → đặt mật khẩu mới. Giữ nguyên chi tiết bảo mật hay của bản trước: nếu email không tồn tại, vẫn trả về "đã gửi mã nếu tồn tại" thay vì báo lỗi rõ ràng — tránh lộ thông tin email nào đã đăng ký trong hệ thống (chống dò quét danh sách khách hàng).
5. **Đổi mật khẩu khi đã đăng nhập**: mật khẩu cũ + mật khẩu mới, không cần OTP (đã xác thực qua JWT).
6. **SĐT không dùng để đăng nhập/xác thực** — chỉ là thông tin hồ sơ bắt buộc, phục vụ tra cứu tại quầy (mã đặt chỗ/SĐT, mục 8.4) và liên hệ khi cần, không cần xác minh riêng qua SMS. **Dạng hợp lệ**: số di động 10 chữ số đầu 03/05/07/08/09 hoặc số bàn 11 chữ số đầu 02; hệ thống bỏ khoảng trắng/dấu chấm/gạch ngang/ngoặc, đổi đầu `+84`/`84` thành `0` rồi mới kiểm tra, và **luôn lưu dạng bắt đầu bằng `0`** để quầy vé tra cứu được thống nhất. Kiểm tra ở cả giao diện (báo lỗi sớm) và backend.
7. **Xem/sửa thông tin cá nhân** (UC-53): khách tự sửa họ tên và SĐT sau khi đăng nhập; email và vai trò không sửa được.

---

## 3. Mô hình tổ chức nền tảng

### 3.1. Đúng 2 tầng địa điểm: điểm đi/đến chứa điểm đón/trả

Toàn hệ thống chỉ có **2 tầng địa điểm**, không hơn:

- **Điểm đi / Điểm đến** (bảng `khu_vuc`) — tầng thô, dùng để **tìm kiếm**. Bản thân 1 `khu_vuc` **không phải 1 địa điểm cụ thể để đón/trả khách** — nó là 1 vùng gộp nhiều địa điểm gần nhau (VD "Lào Cai" gồm TP Lào Cai, Bến Đền, Xuân Giao, Phố Lu). **Vai trò đi/đến mang tính đối xứng, không cố định theo từng `khu_vuc`**: 1 `khu_vuc` là "điểm đi" hay "điểm đến" hoàn toàn phụ thuộc chiều của `tuyen` đang xét (VD "Hà Nội" là điểm đi của tuyến Hà Nội→Sapa nhưng là điểm đến của tuyến Sapa→Hà Nội) — không có cột nào đánh dấu cố định 1 chiều cho `khu_vuc`. 1 chuyến giữa 2 tỉnh thực tế đi qua **nhiều điểm đi/đến khác nhau dọc đường** (không chỉ đúng 2 đầu tuyến) — VD chuyến "Yên Nghĩa – Sapa" đi qua điểm "Hà Nội", rồi điểm "Lào Cai (TP Lào Cai, Bến Đền, Xuân Giao, Phố Lu)", rồi điểm "Sapa, Lào Cai". Cùng 1 tỉnh có thể có **nhiều điểm tách biệt** (quan sát thực tế từ app Futa/Hà Sơn: tỉnh Lào Cai có ít nhất 3 điểm riêng ở trên, vì chúng ở xa nhau, không đi chung 1 đoạn đường).
- **Điểm đón / Điểm trả** (bảng `diem_don_tra`) — tầng chi tiết, **nằm trong** 1 điểm đi/đến (`khu_vuc_id`), là địa chỉ cụ thể **xe khách thật sự đi qua** — không có điểm ảo/điểm hẹn trung chuyển nào khác. Không có bảng `ben_xe` riêng — "văn phòng" chỉ là 1 loại điểm đón/trả cụ thể (`loai = 'van_phong'`), tách riêng ra sẽ trùng lặp dữ liệu.
  - **Hotline văn phòng** (`sdt_lien_he`, chốt 09/12/2026): điểm `loai = 'van_phong'` **bắt buộc** có số hotline (8–11 chữ số — di động, số bàn có mã vùng hoặc 1900xxxx) do quản lý nhập khi tạo / sửa điểm; in lên biên nhận gửi hàng để khách gọi hỏi hàng / vé. Điểm `diem_dung` không có hotline.

`diem_don_tra` có **2 loại**, phân biệt bởi việc có được dùng làm điểm đón hay không:

- **`van_phong`**: có quầy vé + nhân viên (nơi `nhan_vien_quay_ve`/`nhan_vien_gui_hang` gắn cố định; điều độ viên không gắn văn phòng mà phụ trách theo tuyến) — nơi khách **lấy vé cứng / gửi-nhận hàng**, cũng thường là nơi xe xuất phát/kết thúc/đỗ qua đêm. **Trung bình mỗi `khu_vuc` chỉ có đúng 1 văn phòng** (không phải ràng buộc cứng trong DB — chỉ là thực tế phổ biến; 1 `khu_vuc` chỉ là điểm trung gian tuyến đi ngang qua có thể không có văn phòng nào). Hợp lệ làm **cả điểm đón lẫn điểm trả**. `xe.diem_goc_id` và 2 đầu (điểm đầu tiên/cuối cùng) của mọi `tuyen` bắt buộc phải là `van_phong` (mục dưới).
- **`diem_dung`**: điểm dừng dọc đường xe thật sự đi qua nhưng **không có quầy vé/nhân viên** (trạm nghỉ, cây xăng, hoặc 1 điểm tiện tuyến để trả khách trước khi xe chạy tiếp về văn phòng) — **chỉ hợp lệ làm điểm trả, không hợp lệ làm điểm đón** (khách không thể lấy vé cứng ở đây — mục 8.1 điểm 5).

**Điểm đón luôn phải là `van_phong`** (vì vé cứng bắt buộc lấy tại văn phòng trước khi lên xe — mục 8.1); **điểm trả có thể là `van_phong` hoặc `diem_dung`** — khớp đúng quan sát thực tế: nhiều chuyến trả khách dọc đường tại các điểm tiện tuyến trước khi xe chạy tiếp về văn phòng cuối cùng.

- `tuyen`: 1 hành trình vật lý cố định, chạy **CẢ 2 CHIỀU** (không còn tách riêng "tuyến chiều đi"/"tuyến chiều về" thành 2 bản ghi như trước) — VD 1 `tuyen` duy nhất "Hà Nội – Sapa" dùng chung cho cả xe chạy Hà Nội→Sapa lẫn Sapa→Hà Nội. Danh sách điểm đón/trả có thứ tự (`van_phong` lẫn `diem_dung`, mỗi điểm thuộc 1 `khu_vuc` bất kỳ) quản lý qua bảng trung gian `tuyen_diem_don_tra(tuyen_id, diem_don_tra_id, thu_tu, thoi_gian_du_kien_phut)` — chứa **mọi** điểm xe thực sự đi qua, đánh số `thu_tu` theo đúng 1 chiều quy ước gọi là **"chiều xuôi"** (2 đầu, `thu_tu` nhỏ/lớn nhất, bắt buộc là `van_phong`). **"Chiều ngược" chính là đọc lại đúng danh sách này theo `thu_tu` giảm dần** — không lưu thành danh sách riêng, nên chiều ngược **chắc chắn đi qua đúng các điểm của chiều xuôi**, không thể lệch (khác thiết kế cũ, từng để 2 tuyến độc lập nên có thể lỡ tạo khác điểm dừng giữa 2 chiều mà hệ thống không biết). `thoi_gian_du_kien_phut` là số phút lệch **tính theo chiều xuôi** kể từ điểm đầu tiên; khi chạy chiều ngược, hệ thống tự suy ra thời gian giữa 2 điểm liền kề bằng đúng độ lớn đó (giả định thời gian di chuyển giữa 2 điểm cố định là như nhau ở cả 2 chiều — đơn giản hóa có chủ đích, chấp nhận sai số nhỏ, tránh phải nhập tay 2 bộ số liệu cho cùng 1 quãng đường). Một tuyến chạy được nhiều chuyến/ngày theo khung giờ khác nhau, **ở cả 2 chiều**.
- **Không còn khái niệm "nhóm tuyến"** (đã bỏ hẳn so với thiết kế trước) — mỗi `tuyen` giờ độc lập hoàn toàn, không cần gộp nhóm để biểu diễn 2 chiều nữa (vì đã gộp ngay trong 1 bản ghi ở trên). Hệ quả: cũng không còn khái niệm "biến thể nhanh/chậm cùng 1 hành trình dùng chung xe" — 1 tuyến nhanh và 1 tuyến chậm trên cùng hành trình vật lý giờ là **2 `tuyen` hoàn toàn tách biệt** (2 tên, 2 danh sách điểm dừng, 2 cấu hình giá riêng), và **1 xe chỉ cố định được đúng 1 `tuyen`** (mục 3.2) — không dùng chung được giữa 2 biến thể nữa. Đánh đổi này được chấp nhận vì thực tế nhà xe thường dùng hẳn xe khác nhau cho biến thể nhanh (VD limousine) và biến thể chậm (VD ghế ngồi thường), không mix xe giữa 2 biến thể.
- **"Chiều" (xuôi/ngược) là thuộc tính của 1 lần chạy cụ thể, không phải của bản thân `tuyen`** — vì 1 tuyến vật lý chỉ chạy đúng 1 chiều tại 1 thời điểm. Cột `chieu` (`xuoi`/`nguoc`) đặt ở `lich_chay_dinh_ky` (mục 3.5) và kế thừa xuống `chuyen_xe` khi sinh chuyến — KHÔNG đặt ở `tuyen`.
- **`khu_vuc`, `diem_don_tra`, `tuyen`/`tuyen_diem_don_tra`, `gia_ve`, `lich_chay_dinh_ky` (mục 3.5) do `quan_ly` tạo/sửa qua giao diện quản trị — không hardcode trong code.** Thời gian dự kiến giữa các điểm do quản lý **nhập tay** (dựa trên số liệu thực tế nhà xe đã chạy), không tính tự động qua API bản đồ — giữ đơn giản vì tuyến cố định, ít thay đổi. `dieu_do_vien` không tạo tuyến hay lịch chạy — chỉ **gán xe cụ thể** cho các chuyến đã được hệ thống tự sinh sẵn từ lịch chạy định kỳ (mục 3.5, mục 8.6).
- **Giá vé chỉ phụ thuộc cặp điểm đi/điểm đến, không phụ thuộc điểm đón/trả cụ thể**: quan sát thực tế — 2 vé cùng tuyến, khác điểm trả ("Văn phòng 025 Nguyễn Huệ Cửa Khẩu" và "Văn phòng Km 224 Phố Lu") — nhưng cùng giá 290.000đ vì cùng thuộc điểm đến "Lào Cai (TP...)". Mô hình: giá gốc `gia_goc` theo từng cặp khu vực điểm đi/điểm đến, gom thành **bộ giá vé** của tuyến (bảng `bo_gia_ve` + `gia_ve`, mỗi bộ có ngày bắt đầu và ngày kết thúc, xem UC-33); `quan_ly` **nhập tay** — không suy ra tự động từ khoảng cách km, không hard-code. **Không có giá theo mùa/dịp lễ**: muốn giá khác từ 1 ngày nào đó thì tạo bộ giá mới có ngày áp dụng đó.
- **Nhiều loại xe khác nhau cùng chạy 1 tuyến, giá khác nhau — xử lý bằng hệ số, không nhân dòng dữ liệu**: `loai_xe(ten, so_do_ghe)` là danh mục `quan_ly` **tự thêm/sửa tùy ý** (VD "Ghế ngồi", "Giường đơn", "Giường cabin đôi"...) và **không chứa giá**. **Hệ số giá nằm ở lịch chạy** (`lich_chay_dinh_ky.he_so_gia`, mặc định 1, nhập khi lập lịch — mục 3.5) và được **chốt vào từng chuyến lúc sinh chuyến** (`chuyen_xe.he_so_gia`). **Giá bán thực tế của 1 ghế = `gia_ve.gia_goc × chuyen_xe.he_so_gia × he_so_ghe[ghế]`, làm tròn MỘT LẦN ở cuối, nửa-lên tới bội số của 10.000đ** (VD 130.000 × 1,15 = 149.500 → 150.000; tối thiểu 10.000đ) — tính lúc hiển thị/bán vé, không lưu thành cột riêng; vé đã giữ ghế giữ nguyên `ve.gia` (mỗi vé 1 giá riêng của ghế). **Hệ số từng ghế** (`loai_xe.he_so_ghe`, ghế vắng mặt = 1; VD ghế đầu ×1,1) cũng **chốt vào chuyến lúc sinh chuyến** (`chuyen_xe.he_so_ghe`): luôn sửa được kể cả khi sơ đồ ghế đã khóa, chỉ áp dụng cho chuyến sinh sau. Thẻ chuyến ghi giá thấp nhất (và giá cao nhất nếu các ghế khác giá nhau), sơ đồ ghế của khách ghi giá từng ghế, tổng tiền = cộng giá các ghế đã chọn. Sửa hệ số của lịch chỉ ảnh hưởng chuyến **sinh sau đó**; chuyến đã sinh giữ nguyên giá nên khách đang xem không bị đổi giá giữa chừng. Nhờ vậy `quan_ly` chỉ cần nhập giá gốc theo `(tuyến, cặp điểm)` như trên + 1 hệ số cho mỗi lịch (kể cả chuyến đêm, giờ cao điểm có thể đặt hệ số riêng) — tổng số lượt nhập là **phép cộng**, không phải phép nhân giữa 3 chiều (tuyến × cặp điểm × loại xe).
- **Tách biệt rõ với chống trùng ghế (mục 6)**: chống trùng ghế vẫn phải tính theo vị trí vật lý thật của khách trên xe (`thu_tu` của đúng điểm đón/trả khách chọn) — vì đó là câu hỏi "khách ngồi ghế này từ lúc nào đến lúc nào", khác hẳn câu hỏi "khách trả bao nhiêu tiền". Hai cơ chế độc lập, không dùng chung 1 công thức.
- `xe`: biển số, `loai_xe` (danh mục do `quan_ly` tự quản trị — **quyết định sơ đồ ghế thật** (hệ số giá nằm ở lịch chạy, mục 3.5); 2 xe cùng `loai_xe` giống hệt nhau về mọi mặt, chỉ khác biển số, xem mục 3.3), trạng thái `hoat_dong` / `bao_tri` / `ngung_su_dung`, `diem_goc_id` (điểm `loai = 'van_phong'` được gán khi thêm xe vào hệ thống — dùng làm vị trí khởi điểm, xem mục 3.3), `tuyen_id` (**nullable** — nếu có, xe chỉ chạy cố định đúng tuyến này (cả 2 chiều), xem mục 3.2; để trống nếu xe dùng linh hoạt cho nhiều tuyến, VD xe dự phòng). Xe `bao_tri`/`ngung_su_dung` không thể được gán vào chuyến mới.

### 3.2. Biên chế cố định theo xe

Thực tế vận hành: mỗi xe có **biên chế cố định** — đúng **2 tài xế** (thay phiên nhau, đặc biệt cần thiết với tuyến dài phải đổi ca giữa đường) và **tối thiểu 1 phụ xe** — không phải mỗi chuyến được gán ngẫu nhiên nhân sự từ toàn bộ danh sách như suy nghĩ ban đầu.

- `xe_nhan_su(xe_id, nhan_vien_id, vai_tro, loai, trang_thai)`: bảng biên chế **duy nhất** gắn nhân sự với xe — **không có bảng `phan_cong_chuyen` gán riêng theo từng chuyến cho tài xế/phụ xe** (khác thiết kế ban đầu). Cả tài xế lẫn phụ xe đều thuộc về 1 xe theo đúng 1 cách như nhau; sự khác biệt duy nhất giữa 2 `chuc_danh` là **phụ xe có tài khoản, tài xế thì không** (mục dưới).
  - Mỗi xe có đúng 2 dòng `vai_tro = tai_xe` và ≥1 dòng `vai_tro = phu_xe` với `loai = co_dinh` — `quan_ly` quản lý trực tiếp (mục 8.7), cùng tính chất cấu hình ổn định lâu dài như `xe.tuyen_id` (mục 3.1). 1 nhân viên vận hành chỉ thuộc biên chế cố định của **1 xe duy nhất** tại 1 thời điểm.
  - `loai = tam_thoi` + `trang_thai` (`dang_hoat_dong`/`tam_nghi`): dùng khi cần thay người, xem mục "Xử lý nghỉ" dưới đây.
  - **"Chuyến của tôi" của phụ xe được suy ra trực tiếp** (không lưu riêng): 1 chuyến thuộc về phụ xe X nếu `chuyen_xe.xe_id` khớp với 1 dòng `xe_nhan_su(nhan_vien_id = X, vai_tro = phu_xe, trang_thai = dang_hoat_dong)` — tính tại **thời điểm truy vấn** (không phải thời điểm tạo chuyến), nên khi biên chế đổi (mục dưới), mọi chuyến chưa chạy của xe đó **tự động cập nhật đúng người** mà không cần sửa từng chuyến.
- **Tài xế chỉ là hồ sơ nhân sự trong `xe_nhan_su`, không có tài khoản đăng nhập hệ thống** (mục 8.3) — việc **2 tài xế thay phiên nhau lái** hoàn toàn do họ **tự thu xếp nội bộ**, hệ thống không theo dõi ai lái chuyến nào, không tính giờ nghỉ tối thiểu theo từng tài xế. Ngược lại, **phụ xe bắt buộc có tài khoản** vì là người duy nhất thao tác trên hệ thống trong đội vận hành (mục 8.2 — bao gồm cả các xác nhận trạng thái chuyến trước đây gán cho tài xế, xem mục 8.3).
- **Hồ sơ nhân sự vận hành (`nhan_su_van_hanh`) và biên chế (`xe_nhan_su`) do 2 vai trò khác nhau quản lý** (mục 8.9): hồ sơ (thông tin, giấy tờ, trạng thái làm việc) do `quan_ly_nhan_su` hoặc `quan_ly`; biên chế cố định do `quan_ly` (UC-35). **Chỉ hồ sơ đang làm việc (`dang_lam`) mới được đưa vào biên chế xe.** Giấy tờ (bằng lái, giấy khám sức khỏe) hết hạn **không chặn** việc biên chế hay gán xe — hệ thống chỉ nhắc người quản lý nhân sự xử lý (UC-49), quyết định cuối cùng là của con người.
- Khi điều độ viên tạo `chuyen_xe` (mục 8.6), **chỉ cần chọn xe** — không chọn/gán bất kỳ nhân sự nào (kể cả phụ xe): ai là phụ xe của chuyến đó luôn được suy ra live như trên.
- **Xe chưa đủ nhân sự thì KHÔNG gán được chuyến** (UC-44, UC-20): "đủ" = có **2 tài xế và ít nhất 1 phụ xe đang hoạt động** — tức dòng `xe_nhan_su.trang_thai = dang_hoat_dong` (cố định hoặc tạm thời) mà hồ sơ còn `dang_lam`; người tạm nghỉ hoặc đã nghỉ việc không tính, người tạm thời thay chỗ người tạm nghỉ thì được tính. Quy tắc áp dụng cho **mọi xe, kể cả xe dự phòng** (chuyến nào cũng cần người đi xe). Hệ thống chặn lúc gán/đổi xe chạy thay và nêu rõ xe thiếu gì ("thiếu 1 tài xế..."); xe đã gán chuyến mà sau đó thiếu người (VD nghỉ việc) hiện ở mục "Cần chú ý" của điều độ viên.
- **Cảnh báo thiếu nhân sự cho quản lý**: trang Xe có dải cảnh báo + chip "Thiếu nhân sự" liệt kê các xe **đang hoạt động, cố định tuyến** mà chưa đủ nhân sự; hằng ngày quản lý còn nhận thông báo nhắc qua chuông (mỗi tình trạng nhắc một lần). **Xe dự phòng không bị cảnh báo** (nhân sự của xe dự phòng được bố trí theo từng lúc), xe đang bảo trì/ngừng sử dụng cũng không cần.
- **Ràng buộc không trùng lịch** đơn giản hơn hẳn nhờ nhân sự đi theo xe:
  - Xe không được gán 2 chuyến có khung giờ chồng nhau (giờ khởi hành + thời gian di chuyển dự kiến + thời gian nghỉ quay đầu tối thiểu, VD 60 phút) — như cũ.
  - **Phụ xe tự động không trùng lịch** — vì luôn đi theo đúng xe của mình, xe rảnh thì phụ xe rảnh, không cần kiểm tra riêng nữa.
  - Tài xế: không có ràng buộc nào do hệ thống kiểm tra (ngoài phạm vi hệ thống, mục trên).
- **Ràng buộc xe cố định theo tuyến**: nếu `xe.tuyen_id` khác null, chỉ được gán xe đó cho chuyến có `chuyen_xe.tuyen_id` **trùng đúng** giá trị này (bất kể `chieu` xuôi hay ngược — cùng 1 tuyến vẫn được chạy cả 2 chiều bình thường) — không được gán sang chuyến của tuyến khác, dù đang rảnh và đúng vị trí. Vi phạm → hệ thống chặn ngay lúc gán, báo rõ lý do (xe đang cố định cho tuyến nào). Ràng buộc này **độc lập** với ràng buộc vị trí (mục 3.3) — 1 xe có thể đang đứng đúng vị trí khởi hành của 1 chuyến nhưng vẫn bị chặn nếu chuyến đó thuộc tuyến khác; xe không gán `tuyen_id` (dự phòng/linh hoạt) thì chỉ cần thỏa ràng buộc vị trí như bình thường.
- **Nghỉ phép định kỳ của tài xế (VD 2 ngày/tháng theo quy định) — hoàn toàn ngoài phạm vi hệ thống**: 1 trong 2 tài xế nghỉ, người còn lại tự lái 1 mình những ngày đó — xe vẫn đủ biên chế tối thiểu để chạy bình thường, không cần ai can thiệp, không cần ghi nhận gì trong hệ thống. Việc tính lương gấp đôi cho tài xế lái một mình thuộc **hệ thống chấm công/kế toán riêng của công ty**, ngoài phạm vi tính toán của hệ thống này.
- **Xử lý nghỉ (tài xế dài ngày, hoặc phụ xe bất kỳ thời lượng — ngắn/đột xuất lẫn dài ngày)**: cùng **1 cơ chế duy nhất**, do **điều độ viên** thực hiện (thuộc "Xử lý phát sinh nhân sự", mục 8.6) — không cần phân biệt ngắn/dài ngày về mặt thao tác, vì phụ xe đã suy ra live (mục trên) nên sửa biên chế 1 lần là đủ áp dụng cho mọi chuyến, kể cả chuyến sắp chạy trong vài giờ tới:
  1. Điều độ viên chuyển dòng `xe_nhan_su` của người vắng sang `trang_thai = tam_nghi`.
  2. Thêm 1 dòng mới `loai = tam_thoi`, `trang_thai = dang_hoat_dong` cho người thay thế (mượn từ nguồn dự phòng hoặc xe khác đang ít việc).
  3. Nếu không tìm được người thay (hết nguồn dự phòng) → báo lên `quan_ly` (mục 8.6, điểm 4).
  4. Khi người gốc quay lại: gỡ dòng `tam_thoi`, chuyển người gốc về `trang_thai = dang_hoat_dong`.
  - Với **phụ xe**: hiệu lực ngay lập tức vì suy ra live — không cần đụng tới bất kỳ chuyến cụ thể nào, kể cả chuyến chỉ còn vài giờ nữa khởi hành.
  - Với **tài xế**: chỉ mang tính ghi nhận hồ sơ (không ảnh hưởng vận hành, vì tài xế vốn không được hệ thống theo dõi theo chuyến) — báo cáo luôn là thủ công (qua phụ xe hoặc trực tiếp) vì tài xế không có tài khoản.
  - `quan_ly` chỉ can thiệp trực tiếp khi thay đổi biên chế **cố định lâu dài** (`loai = co_dinh` — VD nhân viên nghỉ việc hẳn, cần biên chế lại xe với người mới hoàn toàn), không phải các thay đổi `tam_thoi` mang tính phản ứng nhanh hàng ngày.

### 3.3. Vị trí xe — ràng buộc nối chuyến

> **Bổ sung 12/12/2026 (Vanh) — chuyến sau của xe vừa bị hủy cho quay về:** VD chuyến xuôi Hà Nội → Bắc Hà bị hủy giữa đường vì sạt lở, xe quay về Hà Nội; chuyến ngược 06:00 sáng hôm sau xuất phát ở Bắc Hà vẫn gán xe đó. Hệ thống **báo khẩn (đỏ)** cho điều độ viên: "Xe … đã quay về Hà Nội sau khi hủy chuyến … — không chạy được chuyến … từ Bắc Hà: đổi xe, báo hoãn hoặc hủy chuyến". Hệ thống **chỉ báo, không tự đổi xe hay tự hủy**. Điều độ viên chọn:
> - Đường vẫn chạy được (thông lại, hoặc có đường khác) → **xe khác (đang ở Bắc Hà) chạy thay**; chưa có xe thì **báo hoãn**.
> - Đường vẫn không đi được → **Hủy chuyến (bất khả kháng)** trước giờ chạy: **chỉ điều độ viên**, bắt buộc ghi lý do; vé đã trả tiền **hoàn 100%** (`bat_kha_khang_khong_hoan_thanh`), vé giữ chỗ chưa trả tiền bị hủy, khách được báo; **đơn hàng đã chất lên xe trả về văn phòng gửi**, ở trạng thái chờ xếp xe để đi chuyến sau. Các chuyến khác của xe **không tự hủy theo** — chuyến nào không chạy được thì hủy từng chuyến.
> - **Ai được báo khi hủy chuyến** (cả hủy trước giờ chạy lẫn hủy giữa đường cho xe quay về, chốt 12/12/2026): khách có tài khoản (vé hoàn / vé giữ chỗ bị hủy); phụ xe của xe; **nhân viên quầy vé ở từng điểm đón** (kèm danh sách khách **không có tài khoản** — mua tại quầy / hotline — gồm tên, SĐT, ghế, mã vé để gọi báo; điểm đón không có quầy thì báo quầy của văn phòng đã thu tiền, không có ai thì ghi vào thông báo cho quản lý); **quản lý** (tóm tắt: lý do, người hủy, số vé hoàn + tổng tiền, hàng); **kế toán** (vé chưa hoàn tự động được qua VNPay, chờ chuyển khoản); **nhân viên gửi hàng văn phòng nhận** của đơn đang trên xe (đơn sẽ không tới) — hủy giữa đường thì báo cả **văn phòng gửi** (hàng được chở về); văn phòng gửi có hàng đã chất bị trả về (hủy trước giờ chạy); **điều độ viên khác** cùng phụ trách tuyến (không báo lại chính người hủy).

Một xe không "dịch chuyển tức thời" — chuyến tiếp theo gán cho 1 xe **bắt buộc phải xuất phát đúng từ nơi xe đó đang/sẽ có mặt**, không phải xuất phát từ điểm gốc hay bất kỳ điểm nào điều độ viên muốn.

- **Vị trí dự kiến của xe tại 1 thời điểm** được suy ra, không lưu tĩnh:
  - Nếu chưa có chuyến nào được gán cho xe kết thúc trước thời điểm đó → vị trí = `diem_goc_id`.
  - Ngược lại → vị trí = **điểm cuối cùng (`thu_tu` lớn nhất trong `tuyen_diem_don_tra`, luôn có `loai = 'van_phong'`) của chuyến gần nhất (theo giờ) đã gán cho xe đó, kết thúc trước thời điểm đang xét**.
- **Ràng buộc khi gán xe cho 1 chuyến mới** (kiểm tra ở Service, cùng lúc với kiểm tra trùng giờ ở mục 3.2): điểm khởi hành của chuyến mới phải **trùng đúng** vị trí dự kiến của xe tại giờ khởi hành đó. Ví dụ xe vừa chạy (hoặc đã được lên lịch chạy) A→B thì chuyến kế tiếp gán cho xe này chỉ có thể là B→C hoặc B→A — không thể là 1 chuyến xuất phát từ A hay từ điểm khác.
  - Vi phạm → hệ thống chặn ngay lúc gán, báo rõ lý do (xe đang/sẽ ở đâu, lúc mấy giờ, khác với điểm khởi hành chuyến đang định gán).
- **Khi có sự cố** (`gap_su_co`/`da_huy` giữa đường, mục 4): vị trí thực tế của xe lệch khỏi dự kiến ban đầu — **áp dụng ngay khi chuyến chuyển `gap_su_co`, bất kể sau đó tự khắc phục nhanh, delay dài, hay `da_huy`**, vì trong lúc chưa rõ kết quả, vị trí suy luận theo lịch trình (dựa trên "chuyến gần nhất hoàn thành", mục trên) không còn đáng tin. Điều độ viên xử lý sự cố phải cập nhật lại vị trí thực tế của xe; mọi chuyến `chua_khoi_hanh` đã lên lịch sẵn cùng `xe_id` (xe gốc) đó bị hệ thống **gắn cờ cảnh báo xung đột vị trí**, cần điều độ viên xem lại thủ công (không tự động hủy dây chuyền). Khi sự cố đã resolve (chuyến quay lại `dang_chay`/`hoan_thanh`, hoặc chuyển `da_huy`), điều độ viên xem lại từng chuyến bị gắn cờ:
  - Xe vẫn tới kịp đúng vị trí cho chuyến kế tiếp (chỉ trễ nhẹ) → chuyến chỉ chạy trễ theo thực tế (không sửa giờ trên lịch — không có "dời giờ"), gỡ cờ.
  - Xe không thể tới kịp đúng vị trí/giờ (delay quá lớn, hoặc chuyến trước đã `da_huy` giữa đường khiến xe mắc kẹt nơi khác) → áp dụng **đúng cơ chế UC-20** (chọn xe khác của nhà xe chạy thay, hoặc báo hoãn) cho chuyến đó — bản chất vấn đề giống hệt "xe hỏng đột xuất trước giờ chạy", chỉ khác nguyên nhân là do chuyến trước của cùng xe gây ra chứ không phải sự cố mới; áp dụng tiếp cho các chuyến sau nữa trong chuỗi nếu vẫn còn ảnh hưởng dây chuyền.
- **Phạm vi xem/gán**: điều độ viên chỉ **gán xe cho chuyến** (mục 3.5, UC-44) trong phạm vi **các tuyến mình được `quan_ly` phân công** (trang Tuyến, mục 8.6 và 8.7 điểm 1c) — chuyến đã được `quan_ly` sinh sẵn từ lịch chạy định kỳ (UC-47), không phải điều độ viên tự tạo. Vì xe di chuyển qua nhiều điểm khác nhau theo tuyến, **danh sách "xe đang ở đâu, còn trống lịch lúc nào" là dữ liệu dùng chung toàn hệ thống** — điều độ viên của tuyến phải xem được xe có điểm gốc ở nơi khác nhưng hiện đang/sắp có mặt tại điểm xuất phát của chuyến, để gán cho chuyến của mình.
- **Đổi xe trước giờ khởi hành — dùng "xe thực tế" tạm thời, KHÔNG đổi xe gốc của chuyến** (VD xe A hỏng đột xuất, cần xe B chạy thay): đây là điểm khác biệt quan trọng so với thiết kế ban đầu — `chuyen_xe.xe_id` (xe gốc, quyết định biên chế tài xế/phụ xe theo mục 3.2 và vị trí suy luận ở trên) **không hề thay đổi**. Chỉ thêm 1 giá trị riêng — **"xe thực tế"** (`xe_thuc_te_id`, mặc định `NULL` nghĩa là đúng xe gốc đang chạy) — ghi nhận phương tiện vật lý nào thật sự chở khách, tách biệt khỏi việc "chuyến này thuộc về xe nào" về mặt lịch trình/nhân sự. **Nguyên tắc quan trọng nhất: chuyến KHÔNG BAO GIỜ bị hủy chỉ vì lý do hết xe thay thế** — vé được xem như 1 cam kết chắc chắn với khách (mục 1), nhất là dịp cao điểm khi khách không còn lựa chọn nào khác nếu bị hủy hẳn; hết xe ngay lúc đó chỉ khiến chuyến **hoãn** giờ khởi hành, không bao giờ chuyển `da_huy`:
  1. Điều độ viên chọn xe thay thế **trong số xe đang có của nhà xe** (xe dự phòng hoặc xe khác đang trống lịch, đúng vị trí, mục 3.2) — điều độ viên **không thêm xe mới** vào hệ thống (thêm xe là việc của `quan_ly`, UC-34); nhà xe có thuê / mượn xe ngoài thì quản lý thêm xe đó trước như 1 xe bình thường. **Ưu tiên xe cùng `loai_xe` với xe A** (giữ nguyên sơ đồ ghế, không phải xếp lại chỗ) nhưng **hệ thống không chặn xe khác loại** (chốt 30/11/2026 — cần tính linh động, điều độ viên tự quyết): giao diện cảnh báo rõ "khác loại xe, sơ đồ ghế có thể không khớp" và hỏi lại trước khi chọn; nếu chọn, phụ xe xếp chỗ lại cho khách tại xe. Hệ thống vẫn kiểm tra đúng vị trí + không trùng lịch riêng của xe được chọn.
  2. Chọn 1 xe tìm được, gán làm "xe thực tế" cho chuyến hiện tại **và toàn bộ chuỗi các chuyến tương lai (`chua_khoi_hanh`) hiện đang gán cho xe A** — không chỉ đúng 1 chuyến — vì các chuyến đó vẫn thuộc đúng biên chế/lịch trình xe A (`xe_id` không đổi), chỉ là "cưỡi tạm" trên thân xe khác cho tới khi có quyết định khác. Nhờ vậy: **biên chế tài xế/phụ xe không hề bị xáo trộn** (vẫn suy ra từ `xe_id` = A như cũ, đúng người vẫn làm đúng ca của họ), và **không phát sinh cảnh báo xung đột vị trí dây chuyền** cho các chuyến sau — vì chuỗi chuyến của xe A vẫn nối liền nhau bình thường, chỉ đổi phương tiện.
  3. **Mọi chuyến đang có `xe_thuc_te_id` khác `NULL` được gắn cờ hiển thị rõ** (VD "đang chạy thay bằng xe B") — điều độ viên dễ dàng nhìn thấy chuyến nào đang mượn xe, không cần dò từng chuyến.
  4. Khách có vé trên các chuyến này nhận thông báo qua WebSocket (mục 8.1) về việc đổi xe thực tế (chỉ đổi biển số hiển thị, ghế **luôn** giữ nguyên).
  5. Vị trí vật lý thật của xe A (đang hỏng) cần điều độ viên cập nhật thủ công khi biết được (VD "đang ở xưởng sửa chữa Y") — **tách biệt hoàn toàn** với vị trí suy luận theo lịch trình ở trên (vốn vẫn tính bình thường theo chuỗi chuyến `xe_id = A`, dù thực tế do xe B chạy).
  6. **Khi xe A chuyển trạng thái từ `bao_tri` về `hoat_dong`** (sửa xong — quản lý chuyển khi được báo từ bên ngoài, điều độ viên **không** có nút này; chốt 13/12/2026):
     - **Sửa xong = xe có mặt ở văn phòng gốc của nó**, bất kể trước đó hỏng / sửa ở đâu — hệ thống ghi mốc `xe.co_mat_o_goc_tu` = lúc bật Hoạt động; vị trí suy luận của xe lấy văn phòng gốc từ mốc này (mới hơn chuyến gần nhất thì thắng).
     - Nếu xe A còn chuyến do xe khác chạy thay → thông báo **chỉ gửi điều độ viên phụ trách tuyến của các chuyến đó**: "Xe A đã sửa xong, đang ở văn phòng gốc … — còn N chuyến do xe khác chạy thay: trả về xe gốc ở chu trình xuất phát từ văn phòng gốc". Trang Gán xe nhắc "xe gốc đã sửa xong" (mức cảnh báo) **chỉ ở chu trình chạy thay đầu tiên xuất phát đúng văn phòng gốc** của xe A và trả về được. Chỉ là **nhắc nhở**, không tự đổi gì.
  7. **Việc gán lại xe A ("Trả về xe gốc")** hoàn toàn do điều độ viên thao tác thủ công (chốt 13/12/2026):
     - Bấm "Trả về xe gốc" ở 1 chu trình → hộp **kiểm tra trước** hiện đủ thông tin rồi mới cho xác nhận: điều kiện chặn (xe gốc chưa sửa xong / ngừng sử dụng, sai vị trí, trùng lịch, thiếu nhân sự...), cảnh báo, tổ lái xe gốc, từng chu trình sẽ trả kèm vị trí xe gốc lúc xuất phát và các chuyến (số vé, số đơn hàng), xe chạy thay sau đó ở lại hay về gốc.
     - Trả **chu trình được chọn và mọi chu trình SAU của xe A còn đang chạy thay** trong 1 thao tác, xét lần lượt (chu trình sau tính vị trí / lịch của xe A sau khi đã nhận lại các chu trình trước). Chu trình được chọn bị chặn → không trả chu trình nào. Chu trình sau bị chặn → **giữ xe chạy thay** cho chu trình đó (liệt kê lý do), vẫn trả các chu trình hợp lệ còn lại. Chu trình TRƯỚC chu trình được chọn không bị đụng tới.
     - **Xe chạy thay sau khi thôi chạy thay — hệ thống tự quyết**: còn chuyến chưa chạy được gán → ở lại chạy tiếp; không còn → **chạy rỗng về văn phòng gốc** của nó, tới lúc = max(xong chuyến cuối, bây giờ) + thời gian chạy giữa 2 điểm theo tuyến (ghi mốc `co_mat_o_goc_tu`; trước mốc đó xe được coi là "đang chạy về văn phòng gốc" và không gán được ở nơi khác). Quy tắc này cũng áp dụng khi xe chạy thay **hoàn thành chuyến chạy thay cuối cùng** (phụ xe xác nhận tới điểm cuối) mà không còn chuyến nào được gán.
  8. **Chuyến quá giờ mà chưa xuất phát** (theo code, 15/12/2026): hệ thống **không** tính xe thay thế sẽ tới trễ bao lâu và **không dời giờ** trên vé. Trên tab Điều hành, chuyến `chua_khoi_hanh` đã quá giờ khởi hành **hơn 30 phút** mà chưa xuất phát và chưa hoãn được đánh dấu **khẩn** "Quá giờ … chưa xuất phát" (`PHUT_QUA_GIO_CANH_BAO = 30`, `dieu_do_service.py`) để điều độ viên xử lý: xe sắp tới thì để chuyến chạy trễ theo thực tế; chưa có xe hoặc chưa biết bao giờ có thì bấm **"Báo hoãn"** (điểm 9). Đây chỉ là cảnh báo — hệ thống không tự hoãn chuyến đã có xe (riêng chuyến chưa từng gán xe thì tự hoãn đúng giờ khởi hành, xem đoạn dưới).
  9. **Cơ chế "đang hoãn" — thay thế hoàn toàn cho việc hủy chuyến trước giờ chạy**: chuyến vẫn giữ `chua_khoi_hanh`, **không dời giờ khởi hành** (giờ trên vé giữ nguyên; điều độ viên bấm "Báo hoãn" kèm lý do — `chuyen_xe.ly_do_hoan`, khách được báo, phụ xe thấy lý do) cho tới khi thực sự tìm được xe (bước 1). Nhà xe đặt mục tiêu vận hành **tối đa 6 tiếng** để tìm được xe thay thế — ngưỡng này `quan_ly` cấu hình được, chỉ dùng để **cảnh báo lên `quan_ly`** khi vượt quá (biết mà hỗ trợ thêm nguồn xe), **không** dùng để tự động hủy hay ép buộc hành động gì — điều độ viên tiếp tục tìm xe tới khi có, không có giới hạn cứng nào buộc phải dừng lại. Trong suốt thời gian "đang hoãn": khách có vé `da_thanh_toan` của chuyến (bất kể trả qua kênh nào) nếu không muốn/không thể chờ thì **liên hệ quầy vé / hotline để được hủy nhận hoàn 100%** (mục 7, UC-41 — khách không tự hủy loại này trên ứng dụng) — hủy được **ngay khi chuyến đang hoãn**, không có mốc chờ 2 tiếng như sự cố giữa đường — đây là ngoại lệ **duy nhất** phá vỡ quy tắc "vé đã thanh toán không hủy"; khách không hủy thì giữ nguyên vé, chờ chuyến chạy khi có xe. Hệ thống chỉ hoàn đúng 100% **giá vé** — không có cơ chế bồi thường thiệt hại phát sinh khác (lỡ chuyến bay, chi phí phát sinh...), theo đúng giới hạn trách nhiệm tiêu chuẩn của hợp đồng vận chuyển hành khách, ngoài phạm vi hệ thống. Khi cuối cùng tìm được xe: tắt cờ "đang hoãn" (gán / đổi / cho xe chạy thay tự hết hoãn, hoặc điều độ viên "Bỏ hoãn" khi xe đã sẵn sàng), chuyến tiếp tục vòng đời bình thường — khách chưa hủy giữ nguyên đúng ghế/đoạn đã đặt.

- **Chuyến chưa từng được gán xe mà đã tới giờ khởi hành (`xe_id` vẫn `NULL`)** — nguồn gốc **khác hẳn** tình huống trên: không có "xe gốc" nào để giữ nguyên, vì lịch chạy định kỳ sinh chuyến ra với `xe_id = NULL` ngay từ đầu, chỉ được điều độ viên gán trong cửa sổ trước giờ chạy (mục 3.5) — nếu tìm mãi không ra xe, tới đúng giờ khởi hành mà vẫn chưa gán được. Đây là 1 tình huống khác về **trigger** (thời gian, không phải sự cố hay hành động điều độ viên) nhưng bản chất vấn đề giống hệt trên ("chuyến sắp/đã tới giờ mà không có xe") nên **dùng chung 100% cơ chế "đang hoãn"** vừa mô tả — hệ thống **tự động** (không cần điều độ viên thao tác) chuyển sang "đang hoãn" ngay khi tới `gio_khoi_hanh` mà `xe_id` vẫn `NULL` (UC-44 ⏱): không dời giờ, lý do hoãn "Chưa có xe", cảnh báo `quan_ly` sau 6 tiếng, khách được hủy nhận hoàn 100% qua quầy vé / hotline (UC-41) — y hệt như trên. Khác biệt duy nhất: khi điều độ viên cuối cùng tìm được xe qua UC-44, gán **thẳng vào `xe_id`** (không qua `xe_thuc_te_id` — không có xe gốc nào để giữ nguyên cả).

### 3.4. Luồng tìm & đặt vé — chọn ghế trước, điểm đón/trả sau

1. **Tìm kiếm**: khách chọn **điểm đi** + **điểm đến** (cả hai tham chiếu `khu_vuc`, mục 3.1) + ngày — Service tìm mọi `chuyen_xe` chạy ngày đó có ít nhất 1 điểm **`van_phong`** thuộc khu_vực điểm đi (vì điểm đón bắt buộc là văn phòng, mục 3.1), đứng trước ít nhất 1 điểm đón/trả bất kỳ (`van_phong` hoặc `diem_dung`) thuộc khu_vực điểm đến — **"đứng trước" tính theo thứ tự hiệu lực của đúng `chieu` chuyến đó chạy** (mục 3.1): `chieu = xuoi` thì so `thu_tu` tăng dần như lưu trong `tuyen_diem_don_tra`; `chieu = nguoc` thì so theo chiều **giảm dần** (đọc ngược danh sách).
2. **Kết quả**: danh sách chuyến (mỗi thẻ = 1 `chuyen_xe` cụ thể) — loại xe, giá vé (theo bộ giá của tuyến áp dụng cho **ngày khởi hành của chuyến đó** × `he_so_gia` của chính chuyến đó (chốt lúc sinh chuyến, mục 3.1); chuyến chưa có giá thì ẩn), số ghế trống, giờ dự kiến.
3. **Chọn 1 chuyến** → hệ thống hiển thị **sơ đồ ghế** của đúng chuyến đó. Vì điểm đón/trả cụ thể **chưa được chọn** ở bước này, "còn trống" tính theo đoạn **rộng nhất có thể**: từ điểm `van_phong` đầu tiên hợp lệ làm điểm đón trong khu_vực điểm đi, tới điểm cuối cùng hợp lệ làm điểm trả (`van_phong`/`diem_dung`) trong khu_vực điểm đến — đoạn bảo thủ nhất, đảm bảo ghế hiện "còn trống" ở bước này chắc chắn còn trống cho **mọi** cặp điểm đón/trả cụ thể nằm trong 2 khu_vực đã tìm.
4. **Chọn 1 hoặc nhiều ghế** trên sơ đồ → bấm **"Cập nhật điểm đón trả"** để sang bước chọn điểm đón/trả. **Bước này chưa khóa gì** — mọi khách đều chọn được cùng 1 ghế và cùng sang bước kế tiếp, kể cả chưa đăng nhập (đăng nhập được yêu cầu ở bước "Tiếp tục").
5. **Chọn điểm đón + điểm trả cụ thể** (`diem_don_tra` do `quan_ly` tạo/quản lý trước, mục 3.1; khách chỉ **chọn**, không tự nhập/tạo mới địa điểm — **điểm đón**: chỉ hiện các `van_phong` thuộc khu_vực điểm đi; **điểm trả**: hiện mọi điểm (`van_phong` lẫn `diem_dung`) thuộc khu_vực điểm đến, đứng sau điểm đón theo `thu_tu`; dùng chung cho tất cả ghế đã chọn trong lần đặt này) rồi bấm **"Tiếp tục"** — đây là **mốc khóa ghế** (chống trùng, mục 6): hệ thống tạo `ve` trạng thái `giu_cho` cho từng ghế trên đúng đoạn `[điểm đón, điểm trả)` khách đã chọn, trong 1 transaction. **Ai bấm "Tiếp tục" trước thì giữ được ghế (hạn giữ 10 phút)**; người bấm sau cho cùng ghế bị chặn ngay, được báo "ghế đã có người chọn" và quay về sơ đồ ghế đã làm mới. Từ đây lượt đặt nằm trong **giỏ hàng** của khách: thoát giữa chừng vẫn quay lại hoàn tất được, ghế tiếp tục đếm ngược hạn giữ.
6. **Tới màn hình thanh toán**, chọn phương thức (mục 6): "thanh toán ngay" hoặc "thanh toán tại quầy khi nhận vé" (**không có hạn/mốc chốt nào** — coi như đặt vé thành công ngay, giữ nguyên tới khi xe rời điểm đón, kể cả khi xe trễ/hoãn; chỉ mất khi khách tự hủy hoặc phụ xe xác nhận khách không đến, mục 6/9) — **có thể bị bắt buộc đặt cọc một phần nếu đặt nhiều vé giá trị cao**, xem ngay dưới đây. Nếu chọn "thanh toán ngay": **hạn 5 phút được tính từ đúng lúc này** (khi tới màn thanh toán) — không tính từ bước 4 — nhưng nếu cổng thanh toán báo kết quả sớm hơn (thành công/hủy) thì xử lý ngay, không đợi hết 5 phút. Chỉ khi không có tín hiệu gì trả về và quá 5 phút mới `het_han`, ghế mở lại.

Toàn bộ vé cùng 1 lần đặt (nhiều ghế) nhóm theo **`ma_dat_cho`** chung — dùng để nhân viên quầy vé tra cứu (mục 8.4) và khách xem lịch sử (mục 8.1).

**Bắt buộc đặt cọc khi chọn "thanh toán tại quầy" cho lô nhiều vé giá trị cao** (chống lạm dụng giữ nhiều ghế dài hạn mà không cam kết gì):

- **1 vé**: không bao giờ yêu cầu đặt cọc, dù giá bao nhiêu — giữ nguyên tới giờ khởi hành (mục 6), khách không có mặt khi xe rời điểm đón (phụ xe xác nhận) thì tính `khong_den` (mục 9), không có `het_han` cho trường hợp này.
- **≥ 2 vé và tổng giá trị cả lô ≤ 600.000đ** (ngưỡng `quan_ly` cấu hình): không yêu cầu đặt cọc, toàn bộ vé đều được "tại quầy" bình thường.
- **≥ 2 vé và tổng giá trị cả lô > 600.000đ**: bắt buộc thanh toán ngay **`floor(so_ve × 50%)`** vé trong lô (tỷ lệ 50% `quan_ly` cấu hình, làm tròn **xuống** theo số lượng vé, không phải theo tiền) — VD đặt 5 vé → phải trả ngay 2 vé, đặt 6 vé → phải trả ngay 3 vé. Số vé "cọc" này theo đúng hạn "thanh toán ngay" (5 phút, mục 6); nếu không hoàn tất trong hạn đó → **toàn bộ lô** (kể cả các vé định để "tại quầy") chuyển `het_han`, không chỉ riêng phần cọc.
- Vé đã trả trước theo diện "cọc" tuân theo đúng chính sách hoàn tiền của vé `da_thanh_toan` (mục 7 — không hoàn nếu khách đổi ý sau đó, vì thực chất là thanh toán đủ trước cho đúng số vé đó, không phải khoản cọc riêng có thể hoàn).

### 3.5. Lịch chạy định kỳ và gán xe — tách rời việc lên lịch khỏi việc chọn xe cụ thể

Thực tế vận hành (quan sát từ app Futa/Hà Sơn): khách đặt được vé cho chuyến tận nhiều tuần/tháng sau, nhưng biển số xe cụ thể chỉ xuất hiện gần ngày chạy. Vì vậy việc "chuyến này chạy khi nào, dùng loại xe gì" (kế hoạch dài hạn) phải tách rời khỏi việc "xe cụ thể nào (biển số) sẽ chạy" (quyết định vận hành ngắn hạn).

- **Lịch chạy luôn đi theo CẶP (1 lịch chiều đi + 1 lịch chiều về của cùng 1 tuyến)**, tạo/hiển thị/ngừng/xóa cùng nhau — để không bao giờ có chuyến 1 chiều mà thiếu chiều kia (trước đây 2 lịch tạo rời nhau nên dễ có 3 lịch đi mà 0 lịch về). Mỗi lịch là 1 dòng `lich_chay_dinh_ky(tuyen_id, chieu, gio_khoi_hanh, loai_xe_id, dang_ap_dung, cap_id, ngay_lech)` do **`quan_ly`** thiết lập: chọn 1 `tuyen` có sẵn, nhập **giờ khởi hành riêng cho từng chiều**, chọn 1 `loai_xe` dự kiến **dùng chung cho cả 2 chiều** của cặp. 1 tuyến có nhiều cặp (nhiều khung giờ/loại xe khác nhau) — VD cặp "đi 7h00 / về 20h00" và cặp "đi 23h00 / về 7h00" cùng trỏ 1 `tuyen_id`.
- **Giờ chiều về do quản lý nhập, hệ thống chỉ chặn tối thiểu**: xe đi xong chiều đi (giờ khởi hành + thời gian chạy cả tuyến, lấy từ mốc muộn nhất mà quản lý đã nhập ở tuyến) rồi phải **nghỉ ít nhất 30 phút** mới được chạy chiều về. **Chiều đi kết thúc ngay trong ngày thì chiều về cũng phải chạy cùng ngày**, từ lúc xe nghỉ đủ 30 phút trở lên — nhập giờ về sớm hơn thì bị chặn (VD tuyến 6 giờ, đi 6h00 → tới 12h00 mà đặt về 10h00 là không hợp lệ). Chỉ khi chiều đi chạy qua nửa đêm, hệ thống mới tự tính **số ngày lệch** của chiều về: nhỏ nhất sao cho đủ 30 phút nghỉ. VD tuyến chạy 6 giờ, đi 23h00 → tới 5h00 hôm sau → chiều về 7h00 chạy **sau chiều đi 1 ngày**; đi 6h00 → tới 12h00 → chiều về từ 12h30 trở đi chạy **cùng ngày**. Độ lệch này được lưu cố định trên cặp lịch (sửa thời gian chạy của tuyến sau này không làm lệch các cặp đã có) và hiển thị ngay trên form tạo lịch ("xe tới nơi lúc … · chuyến về chạy sau chuyến đi … ngày").
- **Lập lịch không cần giá vé, nhưng sinh chuyến chỉ được trong khoảng ngày của các bộ giá vé**: khách chỉ đặt được vé khi chuyến có giá, nên chuyến chỉ sinh được cho các ngày nằm trong thời gian áp dụng của bộ giá vé đầy đủ chặng của tuyến (UC-33). Vì chuyến về lệch +N ngày so với chuyến đi, **chuyến đi muộn nhất sinh được = ngày kết thúc của bộ giá mới nhất trừ N** (cả chu kỳ đi + về phải nằm trong bộ giá). Chưa có bộ giá, hoặc chọn ngày ngoài khoảng đó thì bị chặn và báo mốc cho phép; lập/sửa/ngừng lịch vẫn bình thường.
- **`quan_ly` chủ động sinh chuyến cho cả cặp** (UC-47) — **không có job nền tự động, không có tham số "N ngày tới"**: quan_ly bấm "Sinh chuyến" ở tuyến, **tick chọn các cặp** đang `dang_ap_dung` cần sinh (mỗi cặp là cả 2 chiều, không sinh riêng 1 chiều) và **tự chọn hẳn ngày bắt đầu và ngày kết thúc** chung (không chọn ngày quá khứ, tối đa 180 ngày mỗi lần để tránh nhỡ tay gõ nhầm). Với mỗi ngày D trong khoảng, hệ thống tạo chuyến chiều đi vào ngày D và chuyến chiều về vào ngày D + số ngày lệch của cặp; **tự bỏ qua (lịch, ngày) đã có chuyến** — nên bấm lại hoặc chọn khoảng ngày chồng lấn vẫn an toàn, không sinh trùng, và 2 lần sinh liền kề nối khít nhau. **Chuyến đi của 1 ngày đã quá giờ hiện tại thì bỏ cả chu kỳ của ngày đó** — không sinh chuyến đi lẫn chuyến về đi kèm (VD 12/10 lúc 10h mà lịch đi 5h: không sinh chuyến đi 5h hôm nay và cũng không sinh chuyến về của chu kỳ này), để không thừa chuyến về lẻ không có chuyến đi tương ứng; hệ thống báo số ngày bị bỏ vì lý do này. Hệ quả tự nhiên của chu kỳ: ngày đầu của khoảng chưa có chuyến về buổi sáng (xe chưa đi lượt nào), còn chuyến về của ngày cuối có thể rơi sau ngày kết thúc. Toàn bộ trong **1 giao dịch** (lỗi ở đâu thì không chuyến nào được tạo, không để cặp bị sinh dở). Mỗi `chuyen_xe` sinh ra có `tuyen_id`, `chieu` (copy từ lịch), `gio_khoi_hanh` (ngày cụ thể + giờ từ lịch, tính theo giờ Việt Nam), `loai_xe_id` (copy từ lịch) — **`xe_id` để trống (`NULL`)**, chưa gán xe cụ thể. Lý do chọn thủ công: người vận hành muốn kiểm soát rõ ràng chuyến nào được mở bán tới ngày nào, thay vì để 1 tham số ngầm định quyết định thay. Chuyến đi và chuyến về của cùng một chu kỳ (cùng cặp lịch, ngày đi D; chuyến về chạy ngày D + số ngày lệch) mang chung `chu_trinh_id` để điều độ viên gán xe cho cả chu trình (UC-44).
- **Nhờ đúng nguyên tắc "2 xe cùng `loai_xe` giống hệt nhau"** (mục 3.1) — chỉ cần `loai_xe_id` đã có, hệ thống **đã đủ để bán vé** (hiển thị đúng sơ đồ ghế, tính đúng giá `gia_ve.gia_goc × chuyen_xe.he_so_gia`) — khách đặt vé bình thường dù chưa biết xe nào (biển số) sẽ chạy. **Biển số xe chỉ hiển thị cho khách sau khi đã gán xe** — trước đó khách chỉ thấy tên loại xe (VD "Giường nằm 40 chỗ").
- **`dieu_do_vien` thực hiện gán xe** (mục 8.6, UC-44) cho từng **chu trình** (chuyến đi + chuyến về, chung `chu_trinh_id`) đã sinh sẵn — chọn 1 xe cụ thể **bắt buộc đúng `loai_xe_id`** đã cam kết ở lịch định kỳ, kiểm tra trùng lịch/vị trí liên tục như bình thường (mục 3.2/3.3). Có thể gán lại (đổi xe) **bất cứ lúc nào** trước giờ khởi hành, miễn xe mới vẫn đúng `loai_xe_id` — không giới hạn số lần đổi.
- **Ngưỡng nhắc gán xe**: hệ thống cảnh báo `dieu_do_vien` nếu chuyến còn ≤ 48 tiếng (mặc định, `quan_ly` cấu hình được) mà vẫn chưa gán xe (`xe_id IS NULL`) — chỉ là **nhắc nhở**, không tự động chặn hay hủy gì cả (giống các cơ chế cảnh báo khác trong hệ thống, VD mục 3.3).
- Khi `quan_ly` ngừng áp dụng 1 **cặp** lịch chạy (`dang_ap_dung = false` cho cả 2 lịch): chỉ ngừng **sinh chuyến mới** từ thời điểm đó — các `chuyen_xe` đã sinh sẵn trước đó (có thể đã có khách đặt vé) **không bị xóa/hủy**, vẫn chạy bình thường theo đúng vòng đời (mục 4). Có thể bật lại bất cứ lúc nào.
- **Cặp đã sinh chuyến thì khóa sửa**: nếu 1 trong 2 lịch của cặp đã từng sinh ít nhất 1 chuyến thì **không sửa được** giờ/loại xe của cả 2 chiều (tuyến thì luôn không đổi được sau khi tạo) — vì các chuyến cũ giữ nguyên giờ/loại xe lúc sinh, sửa lịch sẽ làm lịch và chuyến lệch nhau, và những ngày đã có chuyến sẽ không bao giờ được sinh lại theo lịch mới (chống sinh trùng theo lịch + ngày). Muốn đổi: **ngừng áp dụng cặp cũ, tạo cặp mới**. Cặp chưa sinh chuyến nào thì sửa giờ từng chiều tự do (đổi loại xe thì đổi cho cả cặp) (số ngày lệch tự tính lại theo giờ mới; vẫn phải giữ nghỉ tối thiểu 30 phút); xóa cặp cũng chỉ được khi chưa sinh chuyến nào.
- **Quản lý từng chuyến đã sinh** (UC-48): `quan_ly` xem toàn bộ chuyến (lọc theo tuyến/chiều/ngày/trạng thái, tìm theo mã chuyến), và **chỉ với chuyến còn nguyên "sạch"** — chưa gán xe (`xe_id IS NULL`), chưa khởi hành (`chua_khoi_hanh`), chưa có vé nào đang giữ chỗ hoặc đã thanh toán — mới được **sửa giờ khởi hành** hoặc **xóa**. Sửa giờ **chỉ đổi giờ, giữ nguyên ngày** (muốn chuyến ở ngày khác thì xóa rồi sinh lại từ lịch), giờ mới phải còn ở phía trước, và không được trùng loại xe + trùng giờ xuất phát với chuyến khác trong cùng ngày. Chuyến đã gán xe hay đã có khách thuộc về điều độ viên (đổi xe, hoãn — mục 3.3) và quy trình hoàn tiền (mục 7), `quan_ly` không đụng ở đây; giao diện luôn nói rõ lý do khi không cho sửa/xóa thay vì ẩn nút đi.
- **Vị trí suy luận theo lịch trình và biên chế tài xế/phụ xe** (mục 3.2/3.3) chỉ có ý nghĩa **từ lúc `xe_id` đã được gán** — chuyến chưa gán xe hiển thị rõ "chưa gán xe" cho điều độ viên, không phải lỗi.

### 3.6. Mã hiển thị (mã tự sinh)

Mỗi đối tượng danh mục và mỗi chuyến có thêm **mã ngắn dễ đọc** để nhân viên tra cứu, đối chiếu, đọc qua điện thoại — **bên cạnh** định danh nội bộ (id), không thay thế nó: id vẫn là khóa liên kết giữa các bảng, mã chỉ để con người dùng, nên đổi cách đặt mã không ảnh hưởng dữ liệu liên quan.

| Đối tượng | Dạng mã | Ví dụ |
|---|---|---|
| Khu vực | `KV` + số thứ tự | `KV001` |
| Điểm đón/trả | mã khu vực + `-DT` + số thứ tự **đếm riêng trong từng khu vực** | `KV001-DT001`, `KV002-DT001` |
| Tuyến | `T` + số thứ tự | `T001` |
| Loại xe | `LX` + số thứ tự | `LX001` |
| Chuyến | mã tuyến – mã loại xe – ngày giờ khởi hành (giờ Việt Nam, `yymmdd-hhmm`) – chiều (`DI` = xuôi, `VE` = ngược) | `T001-LX001-260930-0630-DI` |

Quy tắc chung:
- **Hệ thống tự sinh** lúc tạo, người dùng không nhập, không sửa được.
- **Số thứ tự tăng dần, không bao giờ dùng lại** kể cả khi xóa bản ghi — mã đã từng cấp luôn chỉ ứng với đúng 1 bản ghi (số có 3 chữ số trở lên, vượt 999 thì tự dài thêm).
- **Không nhúng tên** vào mã (tên khu vực/tuyến có thể sửa, mã thì không đổi); riêng mã điểm đón/trả có mã khu vực nên **điểm không được đổi khu vực sau khi tạo** (UC-30).
- **Mã chuyến có nghĩa** (nhìn là biết tuyến, loại xe, ngày giờ, chiều) và gồm cả loại xe vì 1 tuyến có thể có 2 chuyến cùng chiều, cùng giờ nhưng khác loại xe. Mã được sinh lúc sinh chuyến (UC-47) và **đổi theo giờ khi quản lý sửa giờ** (UC-48) — để giờ trong mã luôn khớp giờ thực; việc này an toàn vì quản lý chỉ sửa giờ được khi chuyến còn "sạch" (chưa gán xe, chưa khởi hành, chưa có vé) nên chưa ai ngoài hệ thống dùng tới mã. **Ngoại lệ: khi giờ chạy bị dời vì lý do khác** (điều độ viên cập nhật giờ mới lúc chuyến "đang hoãn", mục 3.3 — chuyến khi đó đã có khách) thì **mã giữ nguyên**, không đổi theo giờ mới.
- Mọi màn hình quản trị hiển thị mã, cho phép tìm theo mã.

---

## 4. Vòng đời chuyến xe

```
chua_khoi_hanh   ← KHÔNG BAO GIỜ hủy vì lý do kinh doanh (ít/không có khách, mục 1) VÀ KHÔNG BAO GIỜ hủy vì hết xe thay thế (mục 3.3)
  ├─ [Xe hỏng đột xuất, chưa tìm được xe thay thế — mục 3.3 điểm 9] → vẫn chua_khoi_hanh, giữ nguyên giờ, gắn cờ "đang hoãn" kèm lý do (Báo hoãn)
  │      ├─ [Khách đã thanh toán không muốn/không thể chờ — mục 7, UC-41] → vé đó chuyển da_huy, hoàn 100% (chuyến vẫn tiếp tục hoãn cho các khách khác)
  │      └─ [Cuối cùng tìm được xe (xe khác của nhà xe) — mục 3.3] → tắt cờ "đang hoãn", tiếp tục bình thường
  ├─ [Tới giờ khởi hành mà chưa từng gán được xe, xe_id vẫn NULL — mục 3.3, UC-44 ⏱] → vẫn chua_khoi_hanh, TỰ ĐỘNG gắn cờ "đang hoãn" (dùng chung nhánh xử lý y hệt trên; khi có xe thì gán thẳng xe_id, không qua xe_thuc_te_id)
  └─ [Đến giờ khởi hành, phụ xe xác nhận xuất phát] → dang_chay
                                                         ├─ [Hỏng nhẹ, phụ xe/tài xế tự sửa được tại chỗ] → KHÔNG báo sự cố, vẫn dang_chay (trễ đáng kể thì phụ xe "Báo trễ" — chỉ báo khách + điều độ viên)
                                                         ├─ [Xe không tự đi tiếp được: phụ xe báo, chọn nguyên nhân, ghi giờ xe dừng — UC-17] → gap_su_co (loai_su_co = loi_nha_xe / loi_khach_quan)
                                                         │      ├─ [loi_nha_xe — điều xe thay thế, LUÔN tìm được cuối cùng, không có khái niệm "không thể tiếp tục" — UC-19]
                                                         │      │      ├─ [Khách muốn rời xe, xe dừng CHƯA đủ 2 tiếng] → khách được xuống, KHÔNG hoàn (phụ xe ghi "khách xuống giữa đường")
                                                         │      │      ├─ [Khách muốn hủy, xe dừng từ ≥2 tiếng, chưa chạy tiếp — UC-41] → vé da_huy, hoàn 100%, HẾT nghĩa vụ phục vụ (phụ xe thao tác tại chỗ)
                                                         │      │      ├─ [Khách đồng ý chờ] → không hoàn gì, tiếp tục được chở tới nơi
                                                         │      │      └─ [Xe thay đã tới (hoặc tự sửa được) — phụ xe hoặc điều độ viên bấm "chạy tiếp"] → quay lại dang_chay
                                                         │      ├─ [loi_khach_quan, vẫn còn khả năng hoàn thành] → chờ tại chỗ, KHÔNG hoàn (bất khả kháng); khách muốn tự xuống là quyền của họ, không hoàn → khi xong "chạy tiếp", quay lại dang_chay
                                                         │      └─ [loi_khach_quan, điều độ viên xác nhận thực sự không thể đi tiếp, ghi lý do — UC-19] → da_huy + "đang quay về": xe quay lại THEO LỘ TRÌNH, trả từng khách về đúng điểm đã lên, trả hàng về đúng văn phòng gửi; hoàn 100% vé chưa tới nơi
                                                         └─ [Phụ xe xác nhận đến điểm cuối] → hoan_thanh
```

## 5. Vòng đời vé

Mỗi `ve` gắn với 1 chuyến + 1 ghế + **1 cặp điểm đón (`diem_don_id`) / điểm trả (`diem_tra_id`)** — tham chiếu thẳng tới `diem_don_tra`, là đúng điểm khách chọn ở bước 5 của mục 3.4 (`diem_don_id` luôn là `van_phong`; `diem_tra_id` là `van_phong` hoặc `diem_dung`, mục 3.1). Ràng buộc hợp lệ: cả hai phải nằm trong `tuyen_diem_don_tra` của tuyến mà chuyến đó chạy, và điểm đón phải đứng trước điểm trả theo `thu_tu`. Vòng đời trạng thái không đổi so với trước, chỉ khác ở cách kiểm tra ghế trống (mục 6):

```
giu_cho (bản ghi tạo ngay khi bấm "Cập nhật điểm đón trả" — mục 3.4 bước 4; ghế coi như bị khóa từ đây, nhưng CHƯA tính giờ)
  ├─ [Khách tự hủy trước khi thanh toán, VÀ trước mốc chốt lên xe tại điểm đón — mục 7] → da_huy (mở ghế lại ngay, không mất gì vì chưa trả tiền)
  ├─ [Chọn "Thanh toán ngay"] → tới màn thanh toán (mục 3.4 bước 6) — **hạn 5 phút bắt đầu tính từ đây** (hạn chót an toàn), không phải từ lúc khóa ghế ở bước 4
  │     ├─ [Cổng thanh toán báo thành công — xử lý ngay, không đợi hết hạn] → da_thanh_toan
  │     └─ [Cổng báo hủy/thất bại, hoặc hết 5 phút không có tín hiệu gì] → het_han (tự động giải phóng ghế, không mất gì vì chưa trả tiền)
  └─ [Chọn "Thanh toán tại quầy khi nhận vé"] → **coi như đặt vé thành công ngay, không có hạn/mốc chốt nào** — giữ nguyên tới khi xe rời điểm đón, kể cả khi xe trễ/hoãn (mục 6)
        ├─ [Ra quầy trả tiền + lấy vé cứng, bất kỳ lúc nào trước khi lên xe] → da_thanh_toan
        └─ [Xe rời điểm đón (phụ xe xác nhận khách không đến) mà vẫn chưa ra quầy trả tiền] → khong_den trực tiếp (mục 9 — không qua `het_han`, vì không còn mốc chốt nào để "hết hạn")

da_thanh_toan   ← từ đây KHÔNG còn đường quay lại het_han/hủy do khách yêu cầu, TRỪ đúng 3 ngoại lệ (mục 7)
  ├─ [Phụ xe xác nhận khách xuất trình vé cứng lúc lên xe — mục 8.2] → da_len_xe
  │     └─ [Phụ xe xác nhận khách đã xuống đúng điểm trả — mục 8.2] → da_xuong_xe (kết thúc vòng đời vé)
  ├─ [Xe rời điểm đón, phụ xe xác nhận khách không đến] → khong_den (không hoàn tiền)
  ├─ [Chuyến gặp sự cố khách quan, điều độ viên hủy chuyến (không thể đi tiếp) — UC-19] → da_huy, hoàn 100% (mục 7). Khách đang trên xe được chở quay về đúng điểm đã lên rồi mới xuống; khách chưa lên → da_huy ngay
  ├─ [Ngoại lệ: chuyến gặp sự cố do lỗi nhà xe giữa đường, xe đã dừng từ ≥2 tiếng, chưa chạy tiếp, khách không muốn/không thể chờ — UC-41] → da_huy (hoàn 100%) — áp dụng cả vé đang trên xe (da_len_xe) lẫn vé đang chờ ở điểm sau
  ├─ [Ngoại lệ: chuyến đang "hoãn" trước giờ chạy do hết xe thay thế (mục 3.3), khách chủ động không muốn/không thể chờ — UC-41] → da_huy (hoàn 100%)
  └─ [Khách tự rời xe giữa đường khi KHÔNG được hoàn (lỗi nhà xe chưa đủ 2 tiếng, hoặc sự cố khách quan) — phụ xe ghi nhận] → da_xuong_xe (đã dùng dịch vụ tới đây, không hoàn — chốt 07/12/2026)
```

---

## 6. Cơ chế giữ ghế & bán vé theo chặng — chống bán trùng vé

Đây là bài toán kỹ thuật-nghiệp vụ trung tâm của hệ thống (đóng vai trò tương đương cơ chế đối chiếu EXIF GPS ở bản trước). Vì 1 chuyến có thể bán vé cho nhiều chặng khác nhau trên cùng 1 ghế (mục 5), "ghế trống hay không" **không còn là true/false cố định cho cả chuyến**, mà phụ thuộc vào đoạn hành trình khách định mua.

- Biểu diễn hành trình của mỗi vé bằng khoảng **`[thu_tu(diem_don), thu_tu(diem_tra))`** (nửa mở — khách xuống ở đâu thì từ điểm đó ghế coi như trống lại) — **dùng `thu_tu` hiệu lực theo đúng `chieu` của chuyến đó** (mục 3.1/3.4): chuyến `chieu = nguoc` thì đảo dấu `thu_tu` trước khi so sánh, để khoảng vẫn luôn tăng dần đúng chiều di chuyển thật (không đảo cách tính overlap). 2 vé trên cùng `(chuyen_id, so_ghe)` **được phép cùng tồn tại** khi và chỉ khi 2 khoảng này **không giao nhau**: `ve_moi.tra ≤ ve_cu.don` HOẶC `ve_cu.tra ≤ ve_moi.don`.
  - VD ghế 5: khách 1 đặt A(0)→B(1) chiếm `[0,1)`; khách 2 đặt B(1)→C(2) chiếm `[1,2)` → không giao nhau, **cả hai đặt được cùng ghế 5**. Khách 3 muốn đặt A→C chiếm `[0,2)` → giao với cả hai vé trên → **bị chặn**, phải chọn ghế khác.
- Khi khách chọn xong ghế + điểm đón/trả và bấm **"Tiếp tục"** (mục 3.4 bước 5 — đây là mốc khóa, không phải lúc mới bôi đen/xem thử ghế trên sơ đồ hay lúc chọn điểm đón/trả), hệ thống tạo `ve` trạng thái `giu_cho` cho đúng đoạn `[don, tra)` đã chọn **trong 1 transaction**: khóa dòng `chuyen_xe` (tuần tự hóa mọi lượt đặt cùng chuyến, kể cả khi ghế chưa có vé nào để khóa), khóa các dòng `ve` đang `giu_cho`/`da_thanh_toan` cùng `(chuyen_id, so_ghe)` (`SELECT ... FOR UPDATE`), kiểm tra không giao với bất kỳ dòng nào trong số đó rồi mới insert — ràng buộc unique đơn giản `(chuyen_id, so_ghe)` **không đủ** vì giờ 1 ghế hợp lệ có nhiều vé cùng lúc, nên bắt buộc khóa + kiểm tra overlap ở tầng Service/Repository. Sơ đồ ghế ở bước chọn ghế vẫn tính theo đoạn **rộng nhất** (mục 3.4 bước 3), nên ghế hiện "trống" ở đó chắc chắn còn trống cho mọi đoạn khách chọn sau; ngược lại ghế hiện "đã có người" có thể vẫn đặt được nếu đoạn khách chọn hẹp hơn và không giao — việc phán quyết duy nhất nằm ở bước khóa này.
- **Sơ đồ ghế trả về cho khách phải theo đúng đoạn họ đang tìm**: 1 ghế hiển thị "còn trống" cho đoạn `[don, tra)` khi không có vé active nào (kể cả `giu_cho` của người khác) overlap đoạn đó — nghĩa là cùng 1 chuyến, 2 khách tìm 2 đoạn khác nhau có thể thấy **cùng 1 ghế** với 2 trạng thái "trống"/"đã có người giữ" khác nhau.
- **Quan trọng: tính độc quyền của ghế và thời hạn giữ chỗ là 2 việc tách biệt.** Ghế đã bị khóa độc quyền cho đúng khách đó ngay từ lúc bấm "Tiếp tục" (bước 5) — **không ai khác chọn được ghế đó kể từ giây đó** trên đoạn giao nhau, bất kể hạn giữ chỗ là bao lâu. Hạn giữ chỗ (mục dưới) chỉ quyết định "nếu khách này không hoàn tất thì đợi bao lâu mới nhả ghế cho người khác" — không ảnh hưởng gì tới việc chống trùng ghế.
- **Hạn giữ trước khi chọn cách thanh toán**: từ lúc khóa ghế (bấm "Tiếp tục") tới lúc khách chọn loại hình thanh toán và bấm "Thanh toán", vé mang **hạn giữ mặc định 10 phút** (`HAN_GIU_TAM_PHUT`); hết hạn thì tự nhả ghế. Trong thời gian này lượt đặt nằm trong **giỏ hàng** và đếm ngược tiếp dù khách đã thoát ra. Khách bấm "thanh toán tại quầy" thì bỏ hạn; bấm "VNPay" thì chuyển sang hạn thanh toán bên dưới.
- **Chờ thanh toán VNPay (bổ sung khi cài đặt)**: bấm "Thanh toán" bằng VNPay là **đặt vé thành công ở trạng thái chờ thanh toán** — khách có **5 phút** để trả (vẫn nằm trong giỏ hàng, quay lại trả tiếp được trong hạn); không trả hoặc thoát thì cả lượt đặt hết hạn và ghế mở lại. Hạn giữ vé trên hệ thống dài hơn hạn của cổng **2 phút** (`HAN_DE_DUNG_TRE_IPN_PHUT`) để thông báo IPN — đi qua mạng nên luôn tới trễ vài giây — vẫn tìm thấy vé còn hiệu lực khi khách trả sát giờ cuối; cổng thanh toán vốn đã từ chối mọi giao dịch sau mốc 5 phút.
- **Hạn giữ chỗ chỉ áp dụng cho "thanh toán ngay"** — "thanh toán tại quầy" **không có hạn nào cả**:
  - **Thanh toán ngay**: hạn mặc định **5 phút** (đủ thời gian cho 1 lượt thanh toán qua cổng online thật — chuyển hướng sang app ngân hàng/ví điện tử, nhập OTP, quay lại — thực tế thường lâu hơn 1 phút), tính từ lúc khách **tới màn hình thanh toán** (mục 3.4 bước 6) — không tính từ lúc khóa ghế (bước 4) hay lúc chọn điểm đón/trả (bước 5). **Không cần đợi tới hết 5 phút mới biết kết quả**: khi cổng thanh toán gọi webhook/callback báo giao dịch thành công hoặc thất bại/hủy, hệ thống xử lý **ngay lập tức** (chuyển `da_thanh_toan` hoặc `het_han` luôn, không chờ hết hạn) — 5 phút chỉ là **hạn chót an toàn** cho trường hợp khách bỏ dở mà không có tín hiệu gì trả về (đóng tab, mất mạng...). Quá hạn chưa thanh toán → chuyển `het_han`, đoạn hành trình đó mở lại. `quan_ly` cấu hình được giá trị 5 phút này.
  - **Thanh toán tại quầy khi nhận vé**: **coi như đặt vé thành công ngay lập tức, không có mốc chốt/hạn giữ nào** — ghế/đoạn hành trình đó thuộc về khách này liên tục cho tới khi xe rời điểm đón, bất kể bao lâu (kể cả khi chuyến trễ/hoãn). Chỉ có đúng 2 cách kết thúc: (1) khách chủ động hủy trước khi thanh toán **và trước mốc chốt lên xe tại điểm đón** (mục 7) → mở đoạn ngay; qua mốc chốt đó không tự hủy được nữa; (2) xe rời điểm đón mà khách chưa trả tiền, phụ xe xác nhận khách không đến → chuyển thẳng `khong_den` (mục 9; trước đó, kể cả khi xe trễ/hoãn, khách vẫn trả tiền tại quầy được), **không** qua trạng thái `het_han` vì không có "hạn" nào để hết. Đây là điểm khác biệt cố ý so với "thanh toán ngay": không đặt áp lực thời gian nào lên khách chọn trả sau, đổi lại rủi ro chiếm ghế lâu dài được xử lý bằng cơ chế đặt cọc (mục 3.4) + đếm vi phạm no-show (mục 9), không phải bằng 1 mốc chốt cứng.
- Khách mua tại quầy (`nhan_vien_quay_ve`) đi thẳng `giu_cho` → `da_thanh_toan` gần như ngay lập tức, không áp dụng hạn giữ chỗ nào ở trên (tiền mặt trả ngay tại chỗ).
- **Điểm đón/trả hợp lệ**: `diem_don`/`diem_tra` phải nằm trong tập điểm của đúng tuyến chuyến đó chạy qua (`tuyen_diem_don_tra`), `diem_don` phải có `loai = 'van_phong'`, và `diem_don` phải đứng trước `diem_tra` theo `thu_tu` — Service chặn nếu khách gửi lên cặp điểm không hợp lệ (ví dụ điểm trả đứng trước điểm đón, điểm không thuộc tuyến, hoặc chọn điểm đón là `diem_dung`).

- **Sơ đồ ghế tự cập nhật (từ 12/12/2026):** khi khách khác (online hoặc tại quầy) giữ / mua / trả ghế trên cùng chuyến, sơ đồ đang mở tự làm mới, không cần tải lại trang. Ghế khách đang bôi đen mà vừa bị người khác khóa thì tự bỏ chọn và báo "Ghế … vừa có người khác đặt". Chỉ là tiện ích hiển thị — **chốt chặn bán trùng vẫn là bước khóa ghế ở "Tiếp tục"** như trên. Cơ chế kỹ thuật: `ARCHITECTURE.md` mục 6.1.
---

## 7. Chính sách hoàn tiền

**Không có cơ chế đổi vé** (đổi chuyến / đổi khu vực). Ngoại lệ duy nhất: quầy được **đổi điểm đón / điểm trả trong cùng khu vực** (mục 8.4 điểm 5) — giá không đổi nên không phải thu thêm / hoàn. Vé đã `da_thanh_toan` **không thể hủy hoặc đổi để lấy lại tiền**, bất kể còn bao lâu tới giờ khởi hành — khách đổi ý sau khi đã trả tiền coi như mất vé. **Chuyến đã lên lịch luôn chạy — không có khái niệm nhà xe chủ động hủy vì ít khách, và cũng không bao giờ hủy hẳn vì hết xe thay thế (trước giờ chạy lẫn giữa đường do lỗi nhà xe)** (mục 1, mục 3.3, mục 4) — hết xe chỉ khiến chuyến hoãn/chờ để tiếp tục tìm xe, luôn tìm được cuối cùng. Chỉ **sự cố khách quan giữa đường** (thiên tai, sạt lở, bão lũ, tai nạn gây tắc đường...) mới có khả năng thực sự không thể hoàn thành. Hệ thống có **3 trường hợp hoàn tiền**, đều đi kèm hủy vé (chốt lại 07/12/2026 — **bỏ** trường hợp "hoàn 100% khi chờ quá 3 tiếng mà vẫn chở tiếp"):

| Trường hợp | Hoàn tiền | Vé có bị hủy không |
|---|---|---|
| Chuyến gặp sự cố **khách quan** giữa đường, điều độ viên xác nhận không thể đi tiếp → **hủy chuyến, xe quay về theo lộ trình** (mục 3.3/4, UC-19) | Hoàn 100% cho vé **chưa tới nơi** (đang trên xe hoặc chưa lên) — dịch vụ chắc chắn không được cung cấp | Có, `da_huy` |
| Chuyến gặp sự cố do **lỗi nhà xe** giữa đường, **xe đã dừng từ ≥ 2 tiếng** (tính từ giờ xe dừng phụ xe ghi khi báo) và chưa chạy tiếp, khách không muốn/không thể chờ (UC-41) — áp dụng cả khách **đang trên xe** lẫn khách **chờ ở điểm sau** | Hoàn 100%, hết nghĩa vụ phục vụ | Có, `da_huy` |
| Chuyến đang **"hoãn"** trước giờ chạy — điều độ viên bấm "Báo hoãn", hoặc hệ thống tự hoãn khi tới giờ khởi hành mà chưa gán xe (mục 3.3) — khách không muốn/không thể chờ (UC-41, qua quầy vé / hotline). **Hủy được ngay khi chuyến đang hoãn, không có mốc 2 tiếng** | Hoàn 100% | Có, `da_huy` |

**Cả 3 trường hợp đều hoàn đúng 100% — không có cơ chế hoàn theo tỷ lệ chặng đường đã đi/chưa đi** (đơn giản hóa có chủ đích). Đây là các ngoại lệ **duy nhất** cho phép hủy vé `da_thanh_toan` / `da_len_xe`.

**Không hoàn tiền trong các trường hợp sau** (chốt 07/12/2026):
- **Lỗi nhà xe, xe dừng chưa đủ 2 tiếng**: khách không được hủy đòi hoàn — sự cố thường xử lý được trong 1–2 tiếng. Khách vẫn nhất quyết **tự xuống xe** là quyền của họ: phụ xe ghi nhận "khách xuống giữa đường", **không hoàn**.
- **Lỗi nhà xe, khách đồng ý chờ** tới khi xe chạy tiếp (dù chờ lâu): **không hoàn** — khách vẫn được chở tới nơi, tức đã nhận đủ dịch vụ; quyền hoàn chỉ dành cho người không nhận được dịch vụ.
- **Sự cố khách quan, chuyến vẫn đi tiếp được**: bất khả kháng, khách **không có quyền đòi hoàn**; muốn tự xuống là quyền của khách, phụ xe ghi nhận, không hoàn. Nguyên tắc "khách quan thì không hoàn" chỉ áp dụng khi dịch vụ vẫn được cung cấp — khi chuyến bị hủy (không đi tiếp được) thì vẫn hoàn 100% (dòng 1 bảng trên).
- **Trước giờ chạy, phụ xe báo xe hỏng nhưng điều độ viên chưa báo hoãn** (giữ nguyên theo code, 15/12/2026): báo xe hỏng chỉ để điều độ viên xử lý, chuyến vẫn `chua_khoi_hanh` và **chưa hoãn** nên khách **chưa được hủy nhận hoàn**, dù đã quá giờ khởi hành bao lâu (phụ xe không có nút hủy hoàn cho chuyến chưa xuất phát, quầy vé bấm cũng bị từ chối). Điều độ viên được nhắc liên tục (thẻ khẩn "Phụ xe báo xe hỏng", quá giờ 30 phút chưa xuất phát — mục 3.3 điểm 8). Khi điều độ viên bấm **"Báo hoãn"** thì khách hủy nhận hoàn được **ngay**. **Mốc 2 tiếng chỉ áp dụng cho sự cố giữa đường** (chuyến đã xuất phát, `gap_su_co`).

**Cách thực hiện hoàn tiền — 2 luồng tùy khách trả bằng gì ban đầu**: cả 3 trường hợp trên đều xử lý theo đúng 1 trong 2 cách sau, không có ngoại lệ nào khác:
- **Khách trả qua chuyển khoản (VNPay)**: hoàn **tự động** qua cổng thanh toán, ngay khi hệ thống xác định phải hoàn — không cần ai thao tác.
- **Khách trả tiền mặt**: không thể hoàn tự động (không có giao dịch điện tử nào để đảo ngược) — vai trò `ke_toan` (mục 2) chủ động gọi điện khách xin thông tin chuyển khoản, thực hiện chuyển khoản (ngoài phạm vi hệ thống — qua ứng dụng ngân hàng công ty), rồi đánh dấu hoàn tất trên hệ thống (UC-22).

- **Lưới an toàn — tiền đã trừ nhưng vé không ghi nhận được** (chốt 14/12/2026): VNPay báo thanh toán thành công (chữ ký đúng, số tiền khớp) nhưng vé không còn giữ được — vé đã **hết hạn giữ chỗ** (kết quả tới trễ quá 2 phút đệm, mục 6) hoặc đã **bị hủy** (điều độ viên hủy chuyến lúc khách đang ở cổng thanh toán). Hệ thống **không ghi nhận vé** (ghế có thể đã bán cho người khác) mà tự tạo khoản hoàn 100% `cho_xu_ly` cho từng vé (`lich_su_hoan_tien.ly_do = 'thanh_toan_khong_ghi_nhan'`, lưu mã giao dịch VNPay đã trừ), **báo kế toán** và **báo khách** (khách có tài khoản; trang kết quả thanh toán cũng nói rõ sẽ được hoàn). Cổng gọi lại nhiều lần chỉ tạo / báo 1 lần. Không áp dụng khi giao dịch thất bại, sai chữ ký hoặc sai số tiền.
- Trước khi thanh toán (`giu_cho`), khách hủy tự do không mất gì — vì chưa trả tiền (mục 5), không tính là "hoàn tiền". **Chỉ được hủy trước mốc chốt lên xe tại điểm đón** (X phút trước giờ đón dự kiến tại điểm đón — mốc này **chỉ dùng cho việc tự hủy**, không dùng để tính no-show; no-show do phụ xe xác nhận, mục 8.2 điểm 6, mục 9): qua mốc đó, hệ thống **ẩn nút hủy**, khách chỉ còn 2 lựa chọn — ra quầy trả tiền (quầy thu được tới khi xe rời điểm đón) rồi lên xe, hoặc bị phụ xe tính `khong_den` khi xe rời điểm. Lý do: hủy sát giờ chạy gây thiệt hại cho nhà xe gần như y hệt no-show (ghế bị chiếm tới sát giờ, không kịp bán lại cho khách khác) — nếu cho hủy miễn phí vô thời hạn, khách có thể cố tình chờ tới sát giờ mới hủy để né hẳn vi phạm.
- Ở mọi trường hợp hoàn tiền, hệ thống chỉ hoàn đúng **giá vé đã trả** — **không có cơ chế bồi thường thiệt hại phát sinh** (lỡ chuyến bay, chi phí phát sinh khác do trễ chuyến...), theo đúng giới hạn trách nhiệm tiêu chuẩn của hợp đồng vận chuyển hành khách thực tế, nằm ngoài phạm vi hệ thống.

---

## 8. Luồng nghiệp vụ theo vai trò

> **Màn hình tự cập nhật (từ 12/12/2026):** các màn hình nhiều người cùng thao tác tự làm mới khi dữ liệu đổi — sơ đồ ghế (khách, quầy), danh sách lượt vé ở quầy, trang Gán xe của điều độ viên, màn chuyến đang chạy của phụ xe, các tab Hàng đến / Hàng chờ lâu / Đơn gửi đi của gửi hàng. Đang mở hộp thoại hoặc đang gõ thì đợi xong mới làm mới. Thông báo (chuông) vẫn như cũ.

### 8.1. Khách hàng (`khach_hang`)

1. Tra cứu chuyến công khai theo **điểm đi + điểm đến + ngày** (mục 3.4, không cần đăng nhập), hoặc bấm 1 thẻ **Tuyến đường phổ biến** ở trang chủ (do quản lý cấu hình, mục 8.7 ý 1f) để tìm luôn chặng đó theo ngày đang chọn → chọn 1 chuyến trong danh sách kết quả (giá vé, số ghế trống, giờ dự kiến).
2. Đăng nhập → **chọn 1 hoặc nhiều ghế** trên sơ đồ (mục 3.4 bước 3) → bấm "Cập nhật điểm đón trả" (**mốc khóa ghế**, mục 6) → **chọn** điểm đón (văn phòng) + điểm trả cụ thể (văn phòng hoặc điểm dừng dọc đường) từ danh sách có sẵn (chung cho các ghế đã chọn — khách không tự nhập/tạo địa điểm mới, mục 3.1).
3. Tới màn thanh toán, chọn phương thức: **"Thanh toán ngay"** (hạn 5 phút tính từ khi tới màn này — xử lý ngay nếu cổng thanh toán báo kết quả sớm hơn, không cần đợi hết hạn, mục 6) hoặc **"Thanh toán tại quầy khi nhận vé"** (**coi như đặt vé thành công ngay, không có hạn/mốc chốt nào** — giữ nguyên tới khi xe rời điểm đón; chỉ nên chọn nếu chắc chắn sẽ ra quầy, vì không có mặt khi xe rời điểm đón thì bị phụ xe tính vi phạm no-show, mục 9). Đặt ≥ 2 vé với tổng giá trị vượt ngưỡng (mặc định 600.000đ) → bị yêu cầu trả ngay 1 phần vé trong lô trước khi hoàn tất (mục 3.4).
4. Xem lịch sử vé, trạng thái từng vé (trang **Booking**: chia 3 nhóm *Sắp đi* / *Đã đi* / *Đã hủy hoặc hết hạn*, mỗi lượt đặt kèm trạng thái và tiền đã trả/còn lại; bấm vào để xem từng vé với **mã vé riêng** như tờ vé: tuyến, điểm đầu/cuối, thời gian, ghế, loại xe, biển số, giá, đã trả/còn lại; lượt còn trong giỏ hàng có nút "Tiếp tục" để hoàn tất; vé **đã chốt "thanh toán tại quầy" trả online riêng được qua VNPay** trước mốc chốt — trả không xong thì vé vẫn là vé trả tại quầy, không hết hạn), nhận thông báo qua WebSocket (trang **Thông báo**, có huy hiệu số chưa đọc; bấm vào thông báo gắn với vé thì mở chi tiết lượt đặt) khi: vé được xác nhận (đặt vé thành công, thanh toán thành công), thanh toán không thành công, hết hạn giữ chỗ, không đến, chuyến gặp sự cố/đổi xe/**đang hoãn** (kèm giờ dự kiến mới, mục 3.3), chuyến bị hủy giữa đường do bất khả kháng (kèm tự động hoàn tiền — hiếm khi xảy ra, chuyến không bao giờ hủy hẳn vì ít khách hay vì hết xe thay thế, mục 1), sắp đến giờ khởi hành.
5. **Trước giờ khởi hành, ra đúng văn phòng tại điểm đón đã chọn để nhận vé cứng** (`nhan_vien_quay_ve` tra theo mã đặt chỗ/SĐT rồi in — mục 8.4) — bắt buộc với **mọi kênh đặt** (tự đặt online, đặt qua hotline, hay mua trực tiếp tại quầy); nếu chọn "thanh toán tại quầy" thì đây cũng chính là lúc trả tiền. Phụ xe chỉ xác nhận lên xe dựa trên vé cứng xuất trình (mục 8.2), không dựa vào điện thoại/tài khoản của khách.
6. Tự hủy giữ chỗ (`giu_cho`) nếu đổi ý **trước khi thanh toán VÀ trước mốc chốt lên xe tại điểm đón** — không mất gì. Qua mốc chốt đó, nút hủy biến mất, không tự hủy được nữa (mục 7). Vé đã `da_thanh_toan` không tự hủy/đổi được nữa ở bất kỳ thời điểm nào (mục 7), **trừ 2 ngoại lệ**: chuyến đang "hoãn" trước giờ chạy do chưa tìm được xe thay thế (mục 3.3, UC-41), hoặc chuyến đang gặp sự cố do lỗi nhà xe giữa đường (mục 3.3/4, UC-41) — cả 2 đều được hủy nhận hoàn 100% — khách liên hệ quầy vé / hotline hoặc phụ xe để nhân viên hủy giúp (ứng dụng không có nút tự hủy loại này).

**Ngoại lệ:**
- Bị hạn chế đặt vé giữ chỗ trả sau nếu no-show quá nhiều lần (mục 9) — chỉ được thanh toán ngay khi đặt.
- Không thấy được sơ đồ ghế/giá của chuyến đã `da_huy`/`hoan_thanh` theo cách hiển thị chọn ghế thông thường (chỉ xem trong lịch sử vé của chính mình).

### 8.2. Nhân viên vận hành — phụ xe (`chuc_danh = phu_xe`)

Phụ xe là **người duy nhất trong đội vận hành thao tác trực tiếp trên hệ thống** — gồm cả các xác nhận trạng thái chuyến trước đây gán cho tài xế (mục 8.3), vì tài xế không có tài khoản (mục 3.2).

1. Xem danh sách chuyến mình được phân công; tại **mỗi điểm** của tuyến, xem danh sách khách cần **lên** tại điểm đó (`diem_don_id` = điểm hiện tại) và khách cần **xuống** tại điểm đó (`diem_tra_id` = điểm hiện tại), không chỉ danh sách chung cho cả chuyến.
1b. **Xem mình thuộc biên chế xe nào** (đầu trang "Chuyến của tôi"): biển số, loại xe, tuyến cố định của xe (hoặc xe dự phòng), cố định hay tạm thời / đang tạm nghỉ, kèm **tên và số điện thoại tài xế, phụ xe cùng xe** và **điều độ viên phụ trách tuyến của xe** để gọi nhau. Chưa thuộc xe nào thì hiện rõ "chưa được xếp vào biên chế xe nào — liên hệ quản lý" (chốt 29/11/2026).
2. **Bến mở 15 phút trước giờ chạy**: từ lúc đó phụ xe mới cho khách lên xe và chất hàng tại điểm đầu tuyến. **Xuất phát chỉ được từ đúng giờ chạy** bằng nút "Xuất phát" (không còn bước "xác nhận xuất phát" riêng) → chuyến chuyển `dang_chay` và xe vào pha **đang di chuyển** tới điểm kế tiếp.
3. **Khi khách lên xe**: khách xuất trình **vé cứng** (đã lấy tại văn phòng — mục 8.1 điểm 5) cho phụ xe → phụ xe xác nhận trên hệ thống → đánh dấu `da_len_xe`.
4. **Khi khách xuống xe**: phụ xe **chủ động xác nhận trên hệ thống** khi khách xuống đúng điểm trả (không chỉ nhắc miệng) → đánh dấu `da_xuong_xe` — giúp phụ xe đối chiếu đúng số khách còn lại trên xe sau mỗi điểm dừng, tránh sót khách ngủ quên/xuống nhầm điểm.
5. **Mỗi điểm có 2 pha: đang dừng rồi đang di chuyển.** Xe đang dừng thì lên/xuống xe, chất/dỡ hàng; muốn đi tiếp phải bấm **"Bắt đầu di chuyển"** — **bị chặn** nếu còn khách phải xuống hoặc hàng phải dỡ tại điểm đó, **cảnh báo** (phụ xe xác nhận mới đi) nếu còn hàng chưa chất; còn khách chưa lên thì phụ xe phải **tích xác nhận từng người** (điểm 6). Trong lúc di chuyển không lên/xuống xe, chất/dỡ hàng được. Khi tới nơi, **xác nhận đã đến từng điểm trung gian** (không chỉ điểm cuối) → ghi nhận giờ thực tế, dùng để cập nhật ETA cho khách đang chờ đón ở các điểm phía sau (báo qua WebSocket, mục 8.1) và mở lại danh sách lên/xuống của điểm đó (điểm 1). Khách chưa lên xe ở điểm đang rời bị đánh dấu `khong_den` ngay lúc phụ xe xác nhận và bấm "Bắt đầu di chuyển" (điểm 6). Xe chỉ xuống khách tại **đúng điểm xe đang đứng** — đã rời điểm trả thì không xác nhận xuống được nữa (báo điều độ viên).
6. **Không đến (`khong_den`) — chỉ do phụ xe xác nhận, KHÔNG có job tự đánh dấu theo giờ** (chốt 27/11/2026): khi bấm "Bắt đầu di chuyển" mà còn khách chưa lên ở điểm đó, phụ xe phải **tích xác nhận từng người**; ngay lúc đó vé của họ — `da_thanh_toan`, hoặc `giu_cho` trả tại quầy chưa trả tiền — chuyển `khong_den` (mục 9). Vé đang giữ tạm có hạn (khách đang thanh toán dở) không bị tính, tự `het_han`. Phụ xe **linh động đợi khách** bao lâu tùy tình hình; chuyến chưa chạy / đang hoãn thì không ai bị tính và vé giữ chỗ **không bị hủy** vì qua giờ khởi hành. **Chặn đi sớm:** ở điểm đón dọc đường, còn khách chưa lên thì chưa được rời trước giờ đón dự kiến của điểm đó. **Hoàn tác:** tích nhầm hoặc khách đuổi kịp xe thì phụ xe hoàn tác được (vé đã trả tiền → `da_len_xe`, gỡ vi phạm, gỡ hạn chế nếu hạn chế do chính lần này) **khi xe chưa tới điểm kế tiếp**. Mốc "X phút trước giờ đón dự kiến" vẫn là hạn chót để khách tự hủy giữ chỗ (mục 7, mục 8.1 điểm 6).
7. **Sự cố giữa đường — chỉ báo khi xe không tự đi tiếp được** (chốt 30/11/2026, bổ sung 07/12/2026):
   - **Hỏng nhẹ, tự sửa được tại chỗ** (thủng lốp, lỗi nhỏ...): **không báo sự cố**, sửa xong đi tiếp — không ảnh hưởng quyền lợi khách, tránh khóa thao tác. Độ trễ vẫn thấy qua giờ thực tế tới từng điểm. Trễ đáng kể thì bấm **"Báo trễ"** (chọn trễ khoảng bao lâu + lý do): khách và điều độ viên được báo, **chuyến không đổi trạng thái, không khóa gì**.
   - **Xe không tự đi tiếp được** (hỏng nặng, tai nạn, đường bị chặn...): bấm **"Xe không đi tiếp được — báo điều độ viên"**, mô tả (theo lời tài xế), chọn nguyên nhân (lỗi nhà xe / khách quan) và **giờ xe dừng** (mặc định lúc báo, chỉnh lùi được, không sớm hơn lúc xuất phát — **mốc tính 2 tiếng** để khách được hủy nhận hoàn với lỗi nhà xe) → chuyến chuyển `gap_su_co`, tạm khóa lên / xuống theo điểm trả, chất / dỡ hàng; điều độ viên nhận cảnh báo ngay (UC-17, UC-19).
   - **Trong lúc gặp sự cố, trang chuyến VẪN HIỆN ĐỦ THÔNG TIN** (chỉ khóa thao tác, không ẩn — chốt 07/12/2026): bảng xử lý sự cố (nguyên nhân, xe dừng từ lúc nào / đã bao lâu, các bước, số điện thoại điều độ viên dạng chữ, ô gửi tình hình); **hành trình** (điểm đã qua kèm giờ thực tế, **vị trí xe đang dừng**, điểm phía sau kèm giờ dự kiến); **khách đang trên xe** và **khách đang chờ ở các điểm sau** (ghế, tên, số điện thoại — để trấn an, báo trễ); **hàng đang trên xe**.
   - **Khách rời xe / hủy vé ngay tại chỗ — phụ xe thao tác** (chốt 07/12/2026):
     - **Lỗi nhà xe, xe dừng chưa đủ 2 tiếng**, hoặc **sự cố khách quan** (chuyến vẫn đi tiếp được): khách nhất quyết tự xuống → phụ xe bấm **"Khách xuống giữa đường"** — **không hoàn**, vé đóng ở `da_xuong_xe` (đã dùng dịch vụ tới đây), ghi diễn biến.
     - **Lỗi nhà xe, xe dừng từ ≥ 2 tiếng**, chưa chạy tiếp: khách không muốn chờ → phụ xe bấm **"Khách hủy, hoàn 100%"** (UC-41) — vé `da_huy`, tạo yêu cầu hoàn 100% (VNPay hoàn ngay, tiền mặt chờ kế toán), ghi diễn biến (ai bấm, lúc nào) để đối soát. Áp dụng cả khách đang trên xe lẫn khách đang chờ ở điểm sau (khách gọi điện cho phụ xe; quầy vé / hotline cũng hủy được như UC-41).
   - Khi **đường thông lại / xe sửa được / xe thay đã tới** (khách và hàng đã chuyển sang): phụ xe bấm **"Xe chạy tiếp được"** → chuyến quay lại `dang_chay`, điều độ viên và khách được báo. Có xe thay thì **khách, hàng gửi và phụ xe chuyển sang xe mới** — đơn hàng vẫn thuộc chuyến, không thao tác riêng; bảng xử lý có danh sách khách + hàng để tích "đã chuyển".
   - **Chuyến bị hủy do sự cố khách quan — xe quay về** (UC-19): xe đi **ngược lại theo lộ trình**; tại mỗi điểm đã đi qua, phụ xe **trả khách về đúng điểm khách đã lên** (xác nhận từng người) và **trả hàng về đúng văn phòng gửi** (xác nhận từng đơn — hàng gửi qua văn phòng, không phải hành lý xách tay). Trả hết thì bấm **"Đã quay về xong"**.
8. Xác nhận đến điểm cuối cùng của tuyến → chuyến chuyển `hoan_thanh`.
9. Xác nhận đã chất/dỡ hàng gửi (`don_hang`, mục 10) tại từng điểm dừng, song song với soát vé hành khách — báo thất lạc/hư hỏng nếu có.

**Ngoại lệ:**
- Không tự ý hủy chuyến — mọi quyết định hủy/điều xe thay thế thuộc về điều độ viên (mục 8.6), phụ xe chỉ báo cáo tình trạng thực tế.

**Giao diện & cách thao tác trên hệ thống** (chỉ phụ xe dùng — tài xế không có tài khoản, mục 3.2/8.3 — 1 giao diện di động riêng, khác hẳn giao diện khách hàng):

- Dùng **điện thoại thông thường của nhân viên**, không cần thiết bị quét chuyên dụng — giao diện web di động (responsive), đăng nhập bằng tài khoản cá nhân (`nhan_vien_van_hanh`).
- Sau đăng nhập, hệ thống **tự hiển thị đúng chuyến đang/sắp chạy của xe mình thuộc biên chế** (mục 3.2) — không cần tự tìm/chọn chuyến giữa hàng loạt chuyến của toàn hệ thống. Danh sách xếp theo **dòng thời gian**: nhóm theo ngày (Hôm nay, Ngày mai, thứ + ngày), mỗi **chu trình** là 1 thẻ gồm chặng Đi và chặng Về, chu trình đang/sắp chạy được làm nổi (chốt 30/11/2026). Trang Thống kê nhóm "chuyến đã chạy" cùng kiểu.
- **Không quét mã (không QR, không camera)** — khách xuất trình **vé cứng** (in tại văn phòng khi khách tới lấy, mục 8.1 điểm 5), phụ xe nhìn thông tin trên vé (số ghế, họ tên) rồi **thao tác trực tiếp trên màn hình**: danh sách khách cần lên/xuống tại điểm hiện tại (điểm 1) đã hiển thị sẵn theo số ghế — phụ xe tìm đúng dòng khớp với vé, bấm xác nhận → hệ thống tự đánh dấu `da_len_xe`/`da_xuong_xe` tương ứng. Nếu không tìm thấy đúng dòng ngay (VD trùng tên), tra thêm theo mã vé dạng chữ in trên vé cứng để chắc chắn đúng người.
- Cách này đơn giản hơn cơ chế quét (không cần camera hoạt động tốt/ánh sáng đủ), phù hợp thao tác nhanh khi khách xếp hàng lên xe — chỉ cần màn hình hiển thị danh sách và vài lần chạm.
- **Chất hàng gửi (mục 10.2, UC-26) dùng đúng kiểu thao tác này, chỉ khác thứ để khớp**: màn hình hiển thị danh sách đơn hàng đang chờ tại điểm hiện tại, cùng `tuyen_id` với chuyến mình đang chạy, sắp theo thời gian nhận hàng (đơn cũ hiện trước, chỉ để tham khảo thứ tự ưu tiên). Mỗi dòng hiện `mã vận đơn` + tên người nhận + điểm đến + cân nặng (tham khảo khi ước lượng còn chỗ). Phụ xe cầm từng kiện hàng, đọc **mã vận đơn in trên nhãn dán** (mục 10.4.1), tìm đúng dòng khớp trong danh sách — không bắt buộc theo đúng thứ tự hiển thị, có thể bỏ qua 1 đơn không xếp vừa để chọn đơn khác — bấm xác nhận ngay khi đã đặt lên xe, hệ thống tự gán `chuyen_id` = đúng chuyến mình đang chạy cho đơn đó.
- **Giả định có sóng di động dọc tuyến** (hợp lý với hạ tầng viễn thông hiện tại) — không làm đồng bộ offline phức tạp trong phạm vi BTL; nếu nhóm dư thời gian có thể nâng cấp cache danh sách vé trước khi xuất phát + đồng bộ lại khi có mạng.

### 8.3. Tài xế (`chuc_danh = tai_xe`) — không có tài khoản

**Tài xế không đăng nhập/thao tác trên hệ thống.** Chỉ là 1 dòng hồ sơ nhân sự trong biên chế xe (`xe_nhan_su`, mục 3.2), do `quan_ly` quản lý — dùng để nhà xe biết ai đang lái xe nào (liên hệ, hồ sơ nhân sự), không phục vụ đăng nhập.

- **Việc 2 tài xế thay phiên lái** hoàn toàn do họ tự thu xếp nội bộ — hệ thống không theo dõi/ràng buộc giờ nghỉ theo từng tài xế (mục 3.2).
- **Mọi xác nhận trạng thái chuyến** (xuất phát, đến từng điểm, báo sự cố, hoàn thành) đều do **phụ xe** thao tác trên hệ thống (mục 8.2) — tài xế chỉ cung cấp thông tin bằng lời cho phụ xe khi cần (VD mô tả sự cố), lý do: tài xế không nên thao tác điện thoại khi đang lái, và phụ xe đã sẵn có tài khoản/thiết bị cho việc soát vé.

### 8.4. Nhân viên quầy vé (`nhan_vien_quay_ve`)

**Phạm vi theo văn phòng** (chốt 08/12/2026): khách gọi hotline không biết máy đang nối tới văn phòng nào, nên các việc làm **từ xa** áp dụng cho vé của **mọi văn phòng** — tra cứu / xem chi tiết, đặt hotline cho chuyến và văn phòng đón bất kỳ, hủy giữ chỗ, đổi điểm đón / trả, hủy nhận hoàn. Các việc cần khách **có mặt** chỉ làm ở **văn phòng khách đã chọn làm điểm đón**: thu tiền và in vé cứng; bán tại quầy thì điểm đón luôn là văn phòng mình. Người tiếp nhận ghi trên vé luôn là nhân viên đã đặt (VD nhân viên văn phòng A đặt hộ, khách đón ở văn phòng B → vẫn ghi nhân viên A) để truy xuất.

1. Bán vé trực tiếp cho khách vãng lai tại quầy (không cần tài khoản khách hàng) — nhập tên + SĐT, chọn ghế, thu tiền (tiền mặt hoặc chuyển khoản QR VNPay), tạo vé `da_thanh_toan` ngay, in vé cứng đưa khách luôn.
2. **Bán vé qua hotline**: nhận cuộc gọi, thực hiện y hệt luồng bán tại quầy (điểm 1) thay khách qua điện thoại — khác biệt là **hotline chỉ giữ chỗ, mọi vé thanh toán tại quầy** (không link VNPay, không đặt cọc; đặt 1 hay nhiều vé do nhân viên quyết định — chốt 08/12/2026) và khách **chưa cầm vé cứng ngay** (họ sẽ ra đúng văn phòng đã chọn làm điểm đón để nhận trước giờ khởi hành, theo điểm 3 dưới). Hotline chọn được **điểm đi bất kỳ** và **văn phòng đón bất kỳ** trên chuyến (thuộc khu vực điểm đi), không bị giới hạn ở văn phòng của nhân viên nghe máy.
3. **In vé cứng cho khách đã đặt online/hotline khi họ ra văn phòng nhận** (mục 8.1 điểm 5) — tra theo mã đặt chỗ hoặc SĐT, xác minh đúng người. Nếu vé đang ở `giu_cho` (khách chọn "thanh toán tại quầy", mục 3.4/6) → **thu tiền trước** (tiền mặt hoặc chuyển khoản vào tài khoản nhà xe — khách quét QR ngân hàng ngoài hệ thống, nhân viên kiểm tra nhận đủ rồi xác nhận), chuyển `da_thanh_toan`, rồi mới in; nếu vé đã `da_thanh_toan` từ trước (thanh toán ngay online) → in thẳng. Quầy chỉ thấy vé đã chốt — vé khách đang thao tác dở trên web (chưa bấm thanh toán, hoặc đã bấm ✕ bỏ) không hiện khi tra SĐT. **Thu tiền (tiền mặt hay chuyển khoản) không chặn theo giờ** (chốt 27/11/2026): vé còn `giu_cho` và chuyến chưa `hoan_thanh`/`da_huy` là thu được — kể cả chuyến trễ/hoãn hay đã sát giờ — vì phụ xe linh động đợi khách; xe rời điểm đón và phụ xe tích khách không đến thì vé thành `khong_den`, không thu nữa. Vé `khong_den` chỉ in được nếu trước đó đã thu tiền. Đây là bước bắt buộc trước khi khách có thể lên xe (phụ xe chỉ xác nhận dựa trên vé cứng, mục 8.2).
4. **Hỗ trợ đăng ký tài khoản cho khách tại quầy** (mục 2.1) — dành cho khách không rành thao tác email/OTP (VD người lớn tuổi): nhập giúp thông tin đăng ký, đọc/nhập hộ mã OTP nếu khách đọc được mã trên điện thoại/hộp thư của họ. Với khách hoàn toàn không muốn/không thể dùng email, vẫn luôn có lựa chọn **mua vé không cần tài khoản** (điểm 1) — không bắt buộc ai cũng phải có tài khoản mới mua được vé.
5. **Đổi điểm đón / điểm trả cho từng vé** (chốt 08/12/2026) — khách ra quầy hoặc gọi hotline muốn lên / xuống ở điểm khác: nhân viên chọn **đúng vé cần đổi** (các vé khác cùng mã đặt chỗ giữ nguyên). Chỉ đổi **trong cùng khu vực** (điểm đón mới là văn phòng cùng khu vực điểm đón cũ, điểm trả mới cùng khu vực điểm trả cũ) nên giá vé không đổi, không thu thêm / hoàn; muốn sang khu vực khác thì hủy và đặt vé mới. Vé `giu_cho` hoặc `da_thanh_toan`, chuyến **chưa khởi hành** (xe đã chạy thì phụ xe xử lý ngoài hệ thống); ghế phải còn trống trên đoạn mới. Đổi điểm đón sang văn phòng khác thì vé chuyển sang quầy văn phòng đó. Mỗi lần đổi lưu lịch sử (ai đổi, lúc nào, điểm cũ → mới — `lich_su_doi_diem_ve`); khách đã cầm vé cứng thì in lại vé.
6. **Trang Thống kê** (chốt 08/12/2026 — gộp trang Tổng quan + Thống kê cũ; đăng nhập vào tab Tổng quan). Thanh lọc chung: kỳ Ngày / Tuần / Tháng / Tùy chọn (so với kỳ trước cùng loại; kỳ đang dở so với cùng số ngày đã qua) + phạm vi **Cả văn phòng** / **Của tôi**; xuất Excel. Nhân viên cùng văn phòng xem được số của nhau (bảng chốt ca).
   - **Tổng quan**: tiền quầy đã thu (tiền mặt / chuyển khoản), vé đã bán, đang chờ thu, hủy / hết hạn, không đến; khối **Cần xử lý** (lượt chờ thu đã quá giờ đón / đón trong 2 giờ tới / muộn hơn, chuyến hoãn hoặc gặp sự cố có khách đón tại văn phòng); biểu đồ tiền thu; danh sách lượt chờ thu và chuyến đón tại văn phòng từ 0h hôm nay tới hết hôm nay (hoặc 12 giờ tới nếu muộn hơn) — bấm mở Tra cứu đã lọc sẵn. Tự làm mới mỗi phút.
   - **Thu tiền & đối soát**: tiền quầy tính theo **ngày thu** và **văn phòng đã thu** (`ve.van_phong_thu_id`), kể cả vé sau đó bị hủy (tiền đã vào két; hoàn do kế toán); khách trả online qua VNPay ghi riêng, không tính vào két. Bảng chốt ca theo nhân viên thu, chi tiết từng lượt thu (phân trang).
   - **Bán vé**: theo **ngày đặt** trên vé đã chốt; phạm vi văn phòng = vé đón tại văn phòng (mọi kênh), "của tôi" = vé mình tiếp nhận kể cả đặt hộ văn phòng khác. Theo kênh, giờ cao điểm (0–23h), kết quả giữ chỗ hotline, tuyến bán chạy, theo nhân viên tiếp nhận (có cột đặt hộ văn phòng khác).

**Không xử lý hoàn tiền** (kể cả khi khách ra quầy/gọi hotline hỏi) — vé trả qua chuyển khoản được hoàn tự động qua cổng, còn vé trả tiền mặt do `ke_toan` chủ động liên hệ và chuyển khoản (mục 7, UC-22, mục 8.8). Nhân viên quầy vé chỉ có quyền **tra cứu (xem, không sửa)** tình trạng hoàn tiền theo mã đặt chỗ/SĐT để trả lời khách khi được hỏi (VD "đang chờ kế toán xử lý" / "đã chuyển khoản ngày X") — không tự xử lý hay đổi trạng thái; nếu khách phàn nàn chờ quá lâu thì báo lên `quan_ly`.

### 8.5. Nhân viên gửi hàng (`nhan_vien_gui_hang`)

Vai trò **tách riêng** khỏi `nhan_vien_quay_ve` — không bán vé, không soát vé hành khách. Chỉ thao tác trong phạm vi văn phòng mình được gán.

1. **Tại điểm gửi**: nhận hàng từ người gửi, cân/đo, kiểm tra không thuộc danh mục hàng cấm (mục 10.1), chọn **tuyến** (không phải chuyến cụ thể, mục 10.2) + điểm nhận, **tự quyết định và nhập giá cước** dựa trên cân nặng/loại hàng/điểm đến, tạo `don_hang` trạng thái `cho_van_chuyen`, in mã vận đơn, thu tiền nếu `nguoi_gui_tra_truoc`.
2. **Tại điểm nhận**: **chủ động gọi điện thoại báo người nhận** khi hàng vừa tới (mục 10.3.1 — không còn SMS, đây là kênh báo tin duy nhất). Khi người nhận tới lấy, nhập `ma_van_don` họ đọc lại để xác minh, thu COD nếu `cod_nguoi_nhan_tra`, đánh dấu `da_giao`.
3. Xử lý hàng chờ quá lâu tại điểm nhận (mục 10.3/10.3.1, UC-25) — theo cờ cảnh báo (7 ngày) hoặc "hàng tồn" (14 ngày) hệ thống tự bật, gọi lại người nhận hoặc người gửi tùy tình huống, báo lên `quan_ly` nếu không liên hệ được ai.
4. **Lập biên bản khiếu nại** hàng thiếu / hỏng bên trong kiện tại văn phòng nhận (mục 10.6): trong 72 giờ từ lúc giao, đủ hai video, sau khi quản lý đã đồng ý bên ngoài; nhập đền bù thêm ngay lúc lập, in biên bản A4. Không đủ điều kiện thì chỉ ghi lịch sử đơn.

### 8.6. Điều độ viên (`dieu_do_vien`)

Chỉ thao tác các chuyến thuộc **những tuyến mình được `quan_ly` phân công phụ trách** (cả chiều đi lẫn chiều về; điều độ viên **không gắn văn phòng**). Tuyến chưa có điều độ viên thì `quan_ly` phân công người (quản lý **không** gán xe thay — chốt 29/11/2026, mục 8.7 điểm 1e); cảnh báo sự cố của tuyến đó gửi tất cả điều độ viên đang hoạt động, không có ai thì gửi `quan_ly`.

1. **Gán xe cho chu trình** (UC-44, mục 3.5; chu trình = chuyến đi + chuyến về của cùng một chu kỳ — gán xe một lần thì cả hai chuyến nhận cùng xe): các chuyến đã được `quan_ly` sinh sẵn từ lịch chạy định kỳ (UC-18 thiết lập lịch, UC-47 sinh chuyến) — điều độ viên **chọn 1 xe cụ thể** đúng `loai_xe` đã cam kết, trong số xe đủ điều kiện — hệ thống chặn nếu trùng lịch (mục 3.2), sai tuyến cố định của xe (mục 3.2), hoặc xe không có mặt đúng điểm khởi hành (mục 3.3). Có thể gán lại (đổi xe) bất cứ lúc nào trước giờ khởi hành. Hệ thống nhắc (thông báo qua chuông + mục "Cần chú ý" đầu trang Gán xe) nếu chuyến còn ≤48 tiếng mà chưa gán xe, nhắc khẩn thêm một lần khi còn ≤6 tiếng. Trang Gán xe có **ô tìm kiếm** (mã chuyến, biển số kể cả xe chạy thay, tuyến, điểm đi/đến, loại xe; không cần gõ dấu) và **bộ lọc** theo tuyến, loại xe, khoảng 3/5/7 ngày, ngày khởi hành và tình trạng (cần chú ý / chưa gán xe / đang hoãn / đã gán xe / xe chạy thay), kèm số lượng từng tình trạng. **Xe hỏng thì cho xe khác chạy thay** (UC-20): ở chu trình đã có xe, điều độ viên chọn xe khác "chạy thay" các chuyến chưa khởi hành (hệ thống chỉ ghi xe chạy thay, vẫn giữ xe gốc, kiểm tra cùng quy tắc như lúc gán, báo khách có vé biển số mới); xe gốc sửa xong thì "trả về xe gốc" (mục 3.3 điểm 6–7). **Không cần chọn tài xế/phụ xe** — cả hai đều tự suy ra từ biên chế cố định của xe (mục 3.2), không phải thao tác của điều độ viên. Điều độ viên **không tự tạo chuyến hay tuyến mới**. Nếu tìm mãi không ra xe và chuyến đã tới đúng giờ khởi hành mà vẫn chưa gán được → hệ thống **tự động** chuyển sang "đang hoãn" (UC-44 ⏱, mục 3.3) — điều độ viên tiếp tục gán xe qua UC-44 như bình thường cho tới khi có, không có gì thay đổi trong thao tác gán, chỉ khác lúc gán thành công thì tắt luôn cờ "đang hoãn".
2. **Theo dõi tỷ lệ lấp đầy ghế**: chỉ mang tính thống kê/tham khảo (VD để cân nhắc điều xe lớn/nhỏ hơn cho các chuyến sau) — **không dùng để hủy chuyến**, vì chuyến đã lên lịch luôn phải chạy dù ít khách đến đâu (mục 1). Khối lượng hàng **không do điều độ viên theo dõi** — việc xếp hàng hoàn toàn do phụ xe tự đánh giá trực tiếp lúc chất hàng (mục 10.2).
3. **Cho xe khác chạy thay khi chuyến chưa xuất phát** (VD xe hỏng đột xuất khi chuyến còn `chua_khoi_hanh` — **kể cả đã quá giờ khởi hành**, chốt 29/11/2026): gán `chuyen_xe.xe_thuc_te_id` sang xe khác đủ điều kiện, ưu tiên cùng `loai_xe` (khác loại chỉ cảnh báo, điều độ viên tự quyết — chốt 30/11/2026) — **không đổi `xe_id` gốc**, nên biên chế tài xế/phụ xe không đổi. Áp dụng cho cả chuỗi chuyến tương lai của xe hỏng, tới khi điều độ viên chủ động gán lại — chi tiết cơ chế (chọn xe khác đang có của nhà xe; chưa tìm được thì báo hoãn, giữ nguyên giờ khởi hành — **không hủy chuyến vì hết xe**) ở mục 3.3.
3b. **Gán lại xe gốc khi đã sửa xong** (chốt 13/12/2026, mục 3.3 điểm 6–7): quản lý bật xe hỏng về `hoat_dong` (UC-34) → điều độ viên phụ trách tuyến nhận thông báo, trang Gán xe nhắc ở chu trình xuất phát từ văn phòng gốc. Bấm **"Trả về xe gốc"** → hộp kiểm tra trước (chặn / cảnh báo / vị trí / tổ lái / số vé, số đơn từng chuyến / xe chạy thay sau đó ở lại hay về gốc) → xác nhận trả chu trình đó **và các chu trình sau còn chạy thay** (chu trình sau bị chặn thì giữ xe chạy thay). Hoàn toàn thủ công, hệ thống chỉ nhắc.
4. **Xử lý sự cố giữa đường** (UC-19, chốt 30/11/2026, sửa 07/12/2026; chuyến `gap_su_co` — phụ xe chỉ báo khi xe không tự đi tiếp được): trong hộp chi tiết chuyến ở tab Điều hành, thẻ chuyến ghi nguyên nhân, **xe dừng từ lúc nào, đã bao lâu**, và nhắc khi **đủ 2 tiếng** (lỗi nhà xe — từ đây khách được hủy nhận hoàn 100%, phụ xe thao tác tại chỗ). Các thao tác (mỗi thao tác ghi diễn biến và báo phụ xe, khách liên quan):
   - **Điều xe thay thế — mỗi sự cố chỉ điều 1 lần**: đã điều thì thẻ chuyến ghi **"Chờ xe thay"**, nhãn **"🔁 Xe thay đang tới"** + viền cam, nút điều xe ẩn đi (máy chủ cũng chặn), việc còn lại là "Cho chạy tiếp" khi xe tới. **Ngoại lệ duy nhất — xe thay hỏng trên đường tới** (chốt 13/12/2026): nút **"Xe thay hỏng trên đường"** → xe thay đó chuyển bảo trì, chọn xe khác như lần đầu (xe mới phải rảnh mọi chuyến xe hỏng đang gánh); xe thay không hỏng mà chỉ tới chậm thì **không** đổi, chờ tiếp.
   - **Xe đang chạy thay lại hỏng** (chốt 13/12/2026): xe hỏng là xe **đang chạy** (xe chạy thay), không phải xe gốc — điều xe khác như thường; xe mới phải rảnh **mọi chuyến xe hỏng đang gánh** (coi như 1 xe dự phòng khác). Xe gốc của từng chuyến giữ nguyên (sửa xong vẫn trả về được); diễn biến các chuyến sau ghi rõ "chạy thay xe gốc X (thay xe chạy thay Y bị hỏng…)". Chọn xe đang rảnh (xe bận ở chuyến khác / trùng lịch với các chuyến sắp nhận bị khóa; **khác loại xe chỉ cảnh báo, không chặn**). Xe hỏng **tự chuyển bảo trì**; xe thay nhận chuyến đang sự cố **và các chuyến sắp chạy của xe hỏng** (biên chế phụ xe giữ nguyên, phụ xe đi theo khách). Khách, hàng gửi chuyển sang xe mới.
   - **Cho chạy tiếp** (phụ xe cũng bấm được): chuyến quay lại `dang_chay`.
   - **Cập nhật tình hình**: nội dung + giờ dự kiến chạy lại → báo khách và phụ xe.
   - **Đổi nguyên nhân** (lỗi nhà xe ↔ khách quan) khi phụ xe chọn nhầm — chỉ khi chưa có vé nào được hoàn trong sự cố này.
   - **Hủy chuyến, quay về** — chỉ sự cố khách quan, khi thật sự không thể đi tiếp, bắt buộc ghi lý do: chuyến `da_huy` + pha **"đang quay về"**; hoàn 100% cho mọi vé chưa tới nơi (khách đang trên xe — được chở về đúng điểm đã lên; khách chưa lên — hủy ngay); vé đã xuống xe giữ nguyên. Hàng đang trên xe được trả về văn phòng gửi. Lỗi nhà xe **không** có nút này — luôn phải tìm xe thay.
   - **Không còn** nút "Hoàn 100% (chờ quá 3 tiếng)" (bỏ 07/12/2026 — khách chờ tiếp thì không hoàn).
5. **Xử lý phát sinh nhân sự**: phụ xe báo nghỉ (dù đột xuất sát giờ hay biết trước dài ngày), hoặc cả 2 tài xế cố định của xe đều không thu xếp được (báo qua phụ xe) → sửa `xe_nhan_su` để tìm người thay thế tạm thời (mục 3.2 — chuyển người vắng sang `tam_nghi`, thêm dòng `tam_thoi` cho người thay), hoặc báo lên `quan_ly` nếu không đủ nhân sự khả dụng.
6. Xem thống kê vận hành của các điểm/tuyến mình phụ trách.
7. **Giao diện 4 tab** (chốt 29/11/2026; đăng nhập vào **Tổng quan**):
   - **Tổng quan**: số liệu nhanh, bấm vào việc khẩn / sự cố mở tab Điều hành.
   - **Điều hành** (việc đang diễn ra): bảng 4 cột — *Cần xử lý ngay* (**phụ xe báo xe hỏng**, đang hoãn kèm lý do, chưa có xe, xe bảo trì, quá giờ hơn 30 phút chưa xuất phát, gặp sự cố…) · *Chờ xuất phát* (trong 3 giờ tới) · *Đang chạy* (điểm gần nhất phụ xe xác nhận) · *Đã xong hôm nay*. Chuyến quá giờ vừa được gán xe **không biến mất** mà chuyển cột cho tới khi phụ xe cho xe chạy; tự làm mới 30 giây, thẻ vừa đổi cột nháy sáng. Bấm 1 thẻ xem chi tiết + hành trình từng điểm (giờ dự kiến / thực tế) và thao tác: Gán xe, Đổi xe, **Gỡ xe**, Xe hỏng — xe khác chạy thay, Trả về xe gốc, **Báo hoãn** (khách được báo, có quyền hủy nhận hoàn 100%; không đổi giờ chạy) / **Bỏ hoãn** (khi xe đã sẵn sàng; gán / đổi / cho xe chạy thay cũng tự hết hoãn).
   - **Gán xe** (lên kế hoạch những ngày tới): như mục 1, thêm nút Gỡ xe.
   - **Tra cứu chuyến**: mọi chuyến (cả đã chạy) của tuyến phụ trách theo khoảng ngày (tối đa 92 ngày), tìm theo mã, biển số, tuyến, điểm, lý do sự cố; xem chi tiết + hành trình.
   - **Nhật ký của tôi** (chốt 13/12/2026, bảng `nhat_ky_dieu_do`): mọi thao tác của điều độ viên (gán / đổi / gỡ xe, cho xe chạy thay, trả về xe gốc, báo / bỏ hoãn, điều xe thay giữa đường, hủy chuyến...) được ghi **chỉ thêm, không sửa / xóa**, kèm chuyến liên quan; hủy chuyến lưu thêm ảnh chụp chi tiết (vé, đơn hàng lúc hủy). Điều độ viên xem nhật ký của mình; `quan_ly` xem toàn bộ (mục 8.7).
9. **Xử lý báo xe hỏng của phụ xe** (chốt 29/11/2026, mục 8.2 điểm 7b): thẻ chuyến ở *Cần xử lý ngay* ghi "Phụ xe báo xe hỏng lúc … : mô tả", nút chính **Xe hỏng — xe khác chạy thay**, kèm **Xe vẫn chạy được** (đóng báo, phụ xe xuất phát được — nếu đang hoãn thì còn phải Bỏ hoãn), Đổi xe, Gỡ xe, Báo hoãn. **Lý do hoãn được lưu** và hiện cho phụ xe; hết hoãn thì xóa. Hộp chi tiết chuyến có mục **Diễn biến** giống phía phụ xe. Mọi quyết định đều ghi diễn biến và báo phụ xe của xe liên quan.
8. **Mã nhân viên và tuyến phụ trách luôn thấy được** (chốt 29/11/2026): điều độ viên thấy ở khối ngay trên nút tài khoản trong sidebar (mọi tab) và trong "Tài khoản của tôi"; phụ xe thấy mã ở lời chào trang "Chuyến của tôi", và mã + xe + tuyến (theo biên chế đang hoạt động) trong menu ☰ và "Tài khoản của tôi". Chưa được phân công tuyến / chưa xếp xe thì ghi rõ.

### 8.7. Quản lý (`quan_ly`)

1. Quản lý danh mục: `khu_vuc` (điểm đi/đến), `diem_don_tra` (điểm đón/trả, kể cả văn phòng), `tuyen` (chạy cả 2 chiều, kể cả thứ tự + thời gian dự kiến từng điểm trong `tuyen_diem_don_tra` — mục 3.1), `loai_xe` (danh mục loại xe — quyết định chung sơ đồ ghế cho mọi xe cùng loại, tự thêm tùy ý — mục 3.1), `gia_ve` theo từng cặp điểm đi/điểm đến (giá gốc, không phân biệt loại xe — nhân với hệ số giá của chuyến lúc bán, mục 3.1; theo từng bộ giá có ngày áp dụng, UC-33; **không áp dụng cho hàng gửi**, mục 10.1, do nhân viên gửi hàng tự quyết định giá), danh mục `loai_hang` (kể cả hàng cấm), `xe` (thêm/sửa/đổi trạng thái bảo trì, gán/gỡ `tuyen_id` cố định, gán `loai_xe`, quản lý biên chế **cố định** `xe_nhan_su` (`loai = co_dinh`) — 2 tài xế + phụ xe mỗi xe; các thay đổi **tạm thời** (`loai = tam_thoi`, khi có người nghỉ) do điều độ viên tự xử lý (mục 3.2, mục 8.6), chỉ báo lên `quan_ly` khi không tìm được người thay).
1b. **Thiết lập lịch chạy định kỳ, sinh chuyến, quản lý chuyến đã sinh** (UC-18/47/48, mục 3.5): chọn tuyến + loại xe dự kiến + giờ khởi hành chiều đi và chiều về của 1 cặp lịch (UC-18); bấm "Sinh chuyến" cho tuyến, tick các cặp cần sinh và tự chọn khoảng ngày — hệ thống tạo chuyến cả 2 chiều cho các ngày đó, chưa gán xe cụ thể (UC-47); xem, sửa giờ, xóa chuyến còn "sạch" (UC-48). Đây là cách duy nhất để có chuyến mới trong hệ thống — điều độ viên không tự tạo chuyến, chỉ gán xe (mục 8.6).
1c. **Phân công điều độ viên phụ trách tuyến** (trang Tuyến): mỗi thẻ tuyến hiện tên các điều độ viên phụ trách hoặc nhãn "Chưa có điều độ viên"; nút "Phân công" mở hộp tích chọn trong số điều độ viên đang hoạt động (quan hệ nhiều–nhiều: 1 tuyến nhiều điều độ viên để chia ca, 1 điều độ viên nhiều tuyến; lưu là thay cả danh sách của tuyến). Tuyến chưa có ai phụ trách không bị chặn gì. Chỉ `quan_ly` phân công được (tuyến là danh mục của quản lý); `quan_ly_nhan_su` chỉ tạo/khóa tài khoản.
1d. **Tra cứu nhân sự vận hành** (trang "Nhân sự vận hành", nhóm Đội xe — chỉ xem): danh sách tài xế/phụ xe đang làm kèm **xe và tuyến** mỗi người thuộc; tìm theo tên, mã, SĐT, biển số, tuyến (không cần gõ dấu); lọc theo chức danh, tuyến (kể cả xe dự phòng / chưa có xe) và tình trạng (đã có xe, chưa có xe, giấy tờ cần gia hạn); bấm 1 người xem toàn bộ hồ sơ. Thêm/gỡ biên chế vẫn ở trang Xe (UC-35) (chốt 29/11/2026).
1e. **Giám sát, không làm thay vai trò khác** (chốt 29/11/2026): mọi chỗ quản lý thấy việc tồn đọng — danh sách "Cần xử lý" ở trang Thống kê, thông báo chuông — đều mở **trang của chính quản lý** (VD chuyến đang hoãn / gặp sự cố / chưa gán xe mở trang **Chuyến** đã lọc sẵn hoặc đúng chu trình; đơn hàng tồn mở tab Gửi hàng của Thống kê), không sang giao diện của điều độ viên hay nhân viên gửi hàng. Quản lý **không gán / đổi xe** (API điều độ chỉ cho `dieu_do_vien`). Trong chi tiết 1 chuyến chưa có xe / đang hoãn / gặp sự cố có nút **"Nhắc điều độ viên phụ trách"** (kèm lời nhắn tùy chọn): gửi thông báo cho đúng các điều độ viên phụ trách tuyến (bấm vào mở thẳng chu trình ở trang Gán xe), ghi nhật ký thao tác của quản lý; tuyến chưa có ai phụ trách thì báo quản lý phân công trước.
1f. **Giao diện khách hàng — Tuyến phổ biến** (trang "Giao diện khách hàng", chốt 15/12/2026): quản lý tạo các thẻ tuyến phổ biến hiện trên trang chủ khách hàng (ảnh, "Hà Nội - SaPa", "Từ 300.000đ", có thể kèm giá gạch ngang). Thêm thẻ: chọn **tuyến có sẵn** → chọn khu vực đi và đến **nằm trên tuyến đó** (được chọn chặng con và chiều ngược; điểm đi phải có văn phòng trên tuyến, hai khu vực khác tỉnh) → nhập **giá từ** (hệ thống gợi ý giá gốc của chặng trong bộ giá hiện hành, chưa nhân hệ số; quản lý tự quyết con số hiển thị) và giá gạch ngang (không bắt buộc, phải lớn hơn giá từ) → chọn ảnh (JPEG / PNG / WebP ≤ 5MB). Mỗi cặp đi → đến chỉ 1 thẻ. Thẻ đã tạo: sửa giá / đổi ảnh, ẩn / hiện, đổi thứ tự, xóa. Khách chỉ thấy thẻ đang hiện và còn hợp lệ (tuyến sau này bỏ khu vực đó thì thẻ tự ẩn, trang quản lý báo "Tuyến không còn chặng này").
1g. **Giao diện khách hàng — Hotline chung** (chốt 15/12/2026): cùng trang có mục "Thông tin liên hệ" để sửa **hotline chung** của nhà xe (8–11 chữ số, cùng quy tắc hotline văn phòng; hỏi xác nhận trước khi lưu; ghi ai sửa, lúc nào). Số này hiện ở thanh trên trang khách hàng, trang tra cứu đơn (khi văn phòng nhận không có số), dòng "Tra cứu, khiếu nại" của biên nhận gửi hàng và chân biên bản khiếu nại. Hotline **riêng của từng văn phòng** vẫn sửa ở trang Điểm đón/trả (mục 3.1). Trước đây số này gán cứng trong code.
2. Tạo tài khoản cán bộ **cấp cao**: kế toán, quản lý, quản lý nhân sự. **Các vai trò vận hành** (phụ xe, quầy vé, gửi hàng, điều độ viên) do `quan_ly_nhan_su` tạo (mục 8.9), `quan_ly` không còn tạo (chốt 6/11/2026). Văn phòng của quầy vé / gửi hàng gán lúc tạo và **đổi được** khi điều chuyển (nhánh kèm theo UC-36) — cũng do `quan_ly_nhan_su` làm. **Chỉ tài khoản `quan_ly` gốc** (`la_tai_khoan_goc = true`, seed lúc khởi tạo, mục 2) mới tạo thêm được tài khoản `quan_ly` khác hoặc `quan_ly_nhan_su` — các `quan_ly` không phải gốc không tạo được 2 loại tài khoản này (mục 8.9).
3. Cấu hình các tham số nghiệp vụ: 2 mốc hạn giữ ghế (thanh toán ngay / thanh toán tại quầy — mục 6), ngưỡng giá trị + tỷ lệ bắt buộc đặt cọc cho lô nhiều vé (mặc định 600.000đ / 50%, mục 3.4), ngưỡng no-show, **ngưỡng nhắc gán xe (mặc định 48 tiếng, mục 3.5)**. (Không còn tham số "số ngày sinh chuyến trước" — chuyến được `quan_ly` sinh thủ công theo khoảng ngày tự chọn, UC-47.)
4. Xem thống kê toàn hệ thống: doanh thu theo tuyến/điểm/ngày, tỷ lệ lấp đầy trung bình, chuyến bị hủy/sự cố, hiệu suất tài xế, **tổng tiền đã/đang chờ hoàn theo lý do** (từ `lich_su_hoan_tien`, mục 7) — biết được có bao nhiêu khoản còn tồn đọng chưa xử lý.
5. Xử lý khiếu nại nghiêm trọng, khóa/mở khóa tài khoản **cán bộ cấp cao** (quản lý, quản lý nhân sự, kế toán; vai trò vận hành do `quan_ly_nhan_su` lo) (chốt 6/11/2026) — không xóa vĩnh viễn, giữ lịch sử. **Không ai khóa hay mở khóa được tài khoản khách hàng**: khách vi phạm thì hệ thống tự khóa theo luật ở mục 9, bị khóa coi như mất tài khoản. **Chỉ khóa/mở khóa được tài khoản có bậc thấp hơn mình** (quản lý gốc > quản lý thường = kế toán > quản lý nhân sự > các vai trò vận hành) — cùng bậc hoặc cao hơn thì không được; riêng `ke_toan` chỉ quản lý gốc khóa/mở khóa được (UC-37). **Tài khoản `quan_ly` gốc không thể bị khóa bởi bất kỳ ai, kể cả `quan_ly` khác** — tránh trường hợp toàn bộ `quan_ly` lỡ khóa lẫn nhau, không còn ai vào được hệ thống.
6. ~~Xem xét gỡ hạn chế đặt vé cho khách hàng bị khóa do no-show~~ — **đã bỏ** (quyết định 23/10/2026): khách bị hệ thống tự khóa theo mục 9 thì không ai gỡ, kể cả `quan_ly`.
7. **Nhận thông báo qua chuông ở thanh trên cùng** (huy hiệu số chưa đọc, bảng thả xuống, toast khi có tin mới; bấm vào thông báo mở đúng trang liên quan nếu có): hàng tồn cần xử lý (UC-25), hàng thất lạc/hư hỏng do phụ xe báo, và hai nhắc việc hằng ngày — **sinh thêm chuyến** khi cặp lịch đang áp dụng chỉ còn chuyến trong 7 ngày tới (hoặc đã hết, chưa sinh chuyến nào) và **tạo bộ giá nối tiếp** khi bộ giá cuối kết thúc trong 14 ngày (hoặc đã hết, chưa có bộ giá). Chỉ nhắc, quản lý tự quyết định bấm "Sinh chuyến"/tạo bộ giá.

- **Xem nhật ký điều độ** (chốt 13/12/2026): trang "Nhật ký điều độ" xem toàn bộ thao tác của mọi điều độ viên (lọc theo người, loại thao tác, ngày; chỉ xem).
- **Chi tiết chuyến** (chốt 13/12/2026): ngoài thông tin chuyến và vé có thêm tab **Hàng hóa** (đơn trên chuyến, mở được **hành trình chi tiết** từng đơn — mục 10, `NGHIEP_VU_GUI_HANG.md` 5.7) và tab **Diễn biến**.
- **Nhận biết chuyến dùng xe thay thế** (chốt 30/11/2026): ở tab Chuyến, chuyến đang chạy bằng xe thay (xe gốc hỏng) có nhãn **"🔁 Xe thay thế"** + viền cam nét đứt, ghi "thay xe <biển số gốc>"; ô số liệu **"Xe thay thế"** lọc nhanh các chuyến này; hộp chi tiết chuyến ghi rõ xe thay cho xe nào. Ô tìm kiếm tìm được theo mã chuyến hoặc biển số (cả xe gốc lẫn xe chạy thay).

### 8.8. Kế toán (`ke_toan`)

Phạm vi **toàn hệ thống** (không gắn văn phòng, mục 2) — chỉ xử lý phần hoàn tiền không tự động được qua cổng thanh toán.

0. **Tổng quan** (trang chủ sau đăng nhập, 14/12/2026): số khoản hoàn vé / biên bản đang chờ (kèm tiền, chờ lâu nhất bao nhiêu ngày), số khoản tới giờ hẹn gọi lại / chưa gọi / hoàn lại qua VNPay được, đã chi tháng này; bảng **Việc cần làm** (tới giờ hẹn gọi lại lên đầu, hẹn chưa tới giờ không tính, bấm vào mở thẳng khoản / biên bản); biểu đồ tiền đã chi theo ngày trong tháng và theo nhóm (hoàn qua VNPay / hoàn vé chuyển khoản / bồi thường khiếu nại); các khoản chi gần nhất.
1. Xem **danh sách hoàn tiền đang chờ xử lý** (`lich_su_hoan_tien.trang_thai = 'cho_xu_ly'`) trên toàn hệ thống — phát sinh khi khách trả tiền mặt (hoặc API hoàn tiền VNPay thất bại) ở bất kỳ trường hợp nào: chuyến hoãn trước giờ chạy (UC-41), sự cố lỗi nhà xe giữa đường (UC-41/19), hoặc sự cố khách quan không thể hoàn thành (UC-19).
2. **Chủ động gọi điện khách** (theo số đã lưu — tài khoản hoặc `sdt_khach_vang_lai`) xin thông tin tài khoản ngân hàng và **lưu ngay số tài khoản/tên ngân hàng/tên chủ tài khoản vào hệ thống** (kiểm tra lại được, đóng hộp chi tiết không mất), bấm **"Bắt đầu chuyển khoản"** để kế toán khác không chuyển trùng, thực hiện chuyển khoản qua ứng dụng ngân hàng công ty (**ngoài phạm vi hệ thống**), rồi nhập mã giao dịch và đánh dấu hoàn tất (UC-22, chốt 14/12/2026).
3. Ghi lại từng cuộc gọi (không nghe máy / hẹn gọi lại / đã lấy được tài khoản); khoản khách trả qua VNPay thì thử hoàn lại qua VNPay trước khi chuyển khoản tay (UC-22).
4. **Chi bồi thường khiếu nại hàng** (trang Chi bồi thường khiếu nại): bấm "Bắt đầu chuyển khoản" (giống hoàn vé: người khác thấy ai đang chuyển, chỉ nhận thay khi đã hỏi lại), chuyển khoản tổng = hoàn 100% cước + đền bù thêm vào tài khoản ghi trên biên bản, bấm "Đã chi" kèm mã giao dịch (mục 10.6).
5. **Lịch sử chi tiền** (sổ chi chung, 14/12/2026): mọi khoản đã chi ra — hoàn vé (qua VNPay hoặc chuyển khoản tay) và bồi thường khiếu nại — lọc theo ngày chi xong (giờ Việt Nam, mặc định từ đầu tháng), loại, cách chi, người xử lý (kể cả "Tự động"), tìm theo mã / khách / số tài khoản / mã giao dịch; có tổng tiền và **xuất CSV** để đối soát với sao kê ngân hàng.
6. Nhận thông báo khi có khoản hoàn mới (bấm vào mở trang Hoàn tiền vé) hoặc biên bản khiếu nại mới (mở thẳng biên bản): hủy chuyến (mục 3.3) và **thanh toán không ghi nhận được** (VNPay đã trừ tiền nhưng vé hết hạn / bị hủy, mục 7) — khoản sau có kèm mã giao dịch VNPay đã trừ để đối soát.
7. Không bán vé, không thao tác gì liên quan vận hành xe/chuyến.

**Kế toán không có hotline riêng, không nhận cuộc gọi đến từ khách** — chỉ **gọi đi** theo đúng số đã lưu sẵn trong hệ thống. Khách muốn hỏi về hoàn tiền vẫn gọi vào hotline của nhân viên quầy vé như bình thường (mục 8.4) — nhân viên quầy vé tra cứu tình trạng trả lời khách, không chuyển máy hay đưa số kế toán cho khách. Thiết kế này vừa giữ đúng 1 đầu mối liên hệ duy nhất cho khách, vừa tránh bị mạo danh gọi tới yêu cầu chuyển khoản.

### 8.9. Quản lý nhân sự (`quan_ly_nhan_su`)

Phạm vi **toàn hệ thống** (không gắn văn phòng, giống `ke_toan`/`quan_ly`, mục 2) — sinh ra để san bớt việc quản lý nhân sự vận hành khỏi `quan_ly` khi quy mô công ty lớn (nhiều văn phòng, hàng trăm nhân sự). Chỉ xử lý **tài khoản và hồ sơ** nhân sự cấp vận hành — **không có quyền nghiệp vụ nào khác** (không sửa tuyến, giá, xe, biên chế xe, khuyến mãi, lịch chạy định kỳ). **Chỉ `quan_ly_nhan_su` làm các việc dưới đây** — `quan_ly` (gốc hay thường) **không còn** tạo / khóa / mở khóa tài khoản vận hành, quản lý hồ sơ, cho nghỉ việc hay đổi văn phòng; `quan_ly` chỉ **xem nhật ký** của quản lý nhân sự để giám sát (chốt 6/11/2026). Hồ sơ nhân sự **trong hệ thống chỉ có tài xế và phụ xe** (chủ yếu để nhắc hạn giấy tờ); hồ sơ của `ke_toan` / `quan_ly` / `quan_ly_nhan_su` do bộ phận nhân sự bên ngoài quản lý, **không đưa vào hệ thống**.

1. Tạo tài khoản cho đúng **4 vai trò**: `phu_xe` (`nhan_vien_van_hanh` là tên nhóm gồm phụ xe và tài xế; chỉ phụ xe có tài khoản, tài xế không có), `nhan_vien_quay_ve`, `nhan_vien_gui_hang`, `dieu_do_vien` — qua đúng quy trình như `quan_ly` (UC-36: mật khẩu ban đầu mặc định, không gửi email; mục 8.7 điểm 2). **Không** tạo được tài khoản `ke_toan`, `quan_ly`, hay `quan_ly_nhan_su` khác — các vai trò này nhạy cảm hơn (tiền, hoặc chính quyền quản trị), chỉ `quan_ly` (với `ke_toan`) hoặc `quan_ly` gốc (với `quan_ly`/`quan_ly_nhan_su`) mới tạo được.
2. Khóa/mở khóa tài khoản cho đúng 4 vai trò trên — không đụng được tới `ke_toan`/`quan_ly`/`quan_ly_nhan_su` khác (kể cả `quan_ly_nhan_su` cùng bậc).
3. Xem **thống kê nhân sự** ở trang Tổng quan (UC-39, điểm 3b) — **không** xem thống kê doanh thu / vận hành (không có trang Thống kê như `quan_ly`).
3b. **Trang Tổng quan** (chốt 29/11/2026): thẻ số (đang làm, giấy tờ cần xử lý, chưa thuộc xe nào, vào làm / nghỉ việc 12 tháng, thâm niên và tuổi trung bình, tài khoản vận hành), danh sách **cần xử lý** (giấy tờ hết hạn / hết hạn trong ngưỡng cảnh báo, tài xế thiếu bằng lái hoặc giấy khám sức khỏe, phụ xe chưa có tài khoản, người chưa thuộc xe nào — bấm để mở đúng trang), bảng giấy tờ sắp/đã hết hạn, biểu đồ vào làm & nghỉ việc theo tháng, cơ cấu tài xế/phụ xe, hạng bằng lái, tài khoản theo vai trò, thâm niên, độ tuổi và vài thao tác gần đây.
4. Chỉ **tài khoản `quan_ly` gốc** (mục 2, mục 8.7 điểm 2) mới tạo được tài khoản `quan_ly_nhan_su` — không tự đăng ký, không được `quan_ly_nhan_su` khác hay `quan_ly` không phải gốc tạo hộ.
5. **Quản lý hồ sơ nhân sự vận hành** (UC-49): tạo/sửa hồ sơ **tài xế và phụ xe** (họ tên, SĐT, CCCD, ngày sinh, ngày vào làm) kèm **giấy tờ** (bằng lái, giấy khám sức khỏe, ngày hết hạn). Tài xế không có tài khoản (mục 3.2), nên đây là nơi duy nhất lưu thông tin của họ. Hệ thống tự nhắc khi giấy tờ sắp hết hạn (UC-49). Danh sách hồ sơ hiện thêm cột **Xe / Tuyến** (xe mỗi người thuộc biên chế, chỉ để xem), tìm được theo biển số, tuyến và lọc theo tuyến / xe dự phòng / chưa có xe (chốt 29/11/2026). Bấm vào 1 hồ sơ (hoặc 1 tài khoản ở trang Tài khoản cán bộ) mở **hộp chi tiết**: ảnh chân dung, thông tin cá nhân, xe & tuyến, tài khoản đăng nhập, giấy tờ kèm ảnh — bấm ảnh để phóng to. Ảnh chân dung và ảnh giấy tờ chọn được ngay khi **thêm** hồ sơ (tải lên sau khi hồ sơ lưu xong; ảnh giấy tờ cần giấy tờ đó có ngày hết hạn).
6. **Cho nghỉ việc** nhân sự vận hành (UC-51): đóng hồ sơ (không xóa, giữ lịch sử), khóa tài khoản nếu là phụ xe, và **báo ngay** cho `quan_ly` + điều độ viên biết xe nào vừa thiếu người để bổ sung. Quản lý nhân sự **không** tự gỡ/thay biên chế xe — đó là việc của `quan_ly` (UC-35).
7. Xem **nhật ký thao tác của chính mình** (UC-52) — mọi thao tác tạo/khóa/mở khóa tài khoản, tạo/sửa hồ sơ, cho nghỉ việc đều được ghi lại. `quan_ly` xem được nhật ký của mọi người, dùng để giám sát người có quyền cao này. Hành động của `quan_ly` (gốc hay thường) ghi ở `nhat_ky_admin`, hành động của `quan_ly_nhan_su` ghi ở `nhat_ky_quan_ly_nhan_su` (hai bảng riêng, `DATABASE.md` mục 6.2–6.3); `quan_ly` xem cả hai.

**Ranh giới với `quan_ly`**: quản lý nhân sự trả lời câu hỏi "**ai** là nhân sự của công ty, giấy tờ còn hạn không" (hồ sơ); `quan_ly` trả lời "người đó **đi xe nào**" (biên chế, UC-35). Hai phần tách hẳn (chốt 6/11/2026): quản lý nhân sự lo hồ sơ + tài khoản các vai trò vận hành; `quan_ly` lo biên chế (UC-35) + tài khoản cấp cao (`ke_toan`, `quan_ly`, `quan_ly_nhan_su`) và **không** làm các việc hồ sơ / tài khoản vận hành của quản lý nhân sự.

---

## 9. Cơ chế no-show và hạn chế

- **1 loại vi phạm duy nhất** cho `khach_hang` (vé vãng lai tại quầy không tính, vì không gắn tài khoản để theo dõi được): xe rời điểm đón mà khách chưa lên, phụ xe tích xác nhận khách không đến → chuyển `khong_den` (mục 8.2 điểm 6). Áp dụng như nhau cho cả 2 trường hợp — vé đã `da_thanh_toan` nhưng không lên xe, lẫn vé chọn "thanh toán tại quầy" nhưng chưa từng ra quầy trả tiền (vì không còn `het_han` cho trường hợp này, mục 3.4/5/6 — thẳng tới `khong_den`).
- Đủ N lần trong M ngày gần nhất (mặc định 3 lần / 30 ngày, `quan_ly` cấu hình) → tự động **khóa lựa chọn "thanh toán tại quầy"** — khách chỉ còn được đặt vé với **"thanh toán ngay"** (hạn giữ 5 phút), không thể đặt vé "chiếm chỗ tự do không hạn" nữa; **khóa** tài khoản nếu vi phạm nghiêm trọng hơn ngưỡng thứ 2 (hệ thống tự khóa, không ai mở lại — khách bị khóa coi như mất tài khoản).
- **Không ai gỡ**: hệ thống tự áp dụng luật trên; `quan_ly` và `quan_ly_nhan_su` **không khóa, không mở khóa, không gỡ hạn chế** tài khoản khách hàng (UC-37 chỉ áp dụng cho cán bộ).

---

## 10. Dịch vụ gửi hàng (không kèm hành khách)

Ngoài chở khách, nhà xe còn nhận gửi hàng hóa độc lập — người gửi mang hàng tới quầy, **không cần đi cùng chuyến**; người nhận là người khác, ra nhận tại điểm đến. Không nói tới hành lý xách tay của khách đi xe (mặc định đi kèm miễn phí, ngoài phạm vi hệ thống) — mục này chỉ nói tới hàng gửi độc lập. Đây là mảng nghiệp vụ **tách biệt khỏi vé hành khách** nhưng **dùng chung hạ tầng tuyến/chuyến/điểm đi-đến/điểm đón-trả** đã có, không tạo khái niệm địa điểm mới.

### 10.1. Mô hình dữ liệu

- `don_hang`: `tuyen_id` (tuyến khách muốn gửi qua — chọn lúc nhận hàng, **thay vì** chọn 1 chuyến cụ thể, mục 10.2), `chuyen_id` (**nullable** — chỉ có giá trị **sau khi** phụ xe thực sự chất hàng lên 1 chuyến cụ thể, mục 10.2/UC-26; `NULL` nghĩa là đơn còn đang chờ, chưa biết đi chuyến nào), `diem_gui_id`/`diem_nhan_id` (tham chiếu `diem_don_tra` — **khác vé hành khách**: cả 2 đầu **bắt buộc là `van_phong`**, không được là `diem_dung`, vì gửi/nhận hàng luôn cần nhân viên gửi hàng thao tác tại quầy ở cả 2 đầu, mục 3.1), `can_nang_kg`, kích thước (dài×rộng×cao hoặc quy đổi thể tích — vẫn cân đo để nhân viên tham khảo lúc định giá, mục 10.2, **không** dùng để tính sức chứa xe), `loai_hang` (thường/dễ vỡ/hàng lạnh/tài liệu — `quan_ly` cấu hình danh mục; hàng cấm bị chặn ngay khi tạo đơn), `gia_cuoc`, `nguoi_gui`/`nguoi_nhan` (tên + SĐT, không cần tài khoản — **không thu email**, vì đây là người vãng lai không đăng ký tài khoản, khác khách hàng ở mục 2.1), `phuong_thuc_thanh_toan` (`nguoi_gui_tra_truoc` / `cod_nguoi_nhan_tra`), `ma_van_don` (mã tra cứu **duy nhất mỗi đơn**, in trên biên nhận đưa cho người gửi lúc tạo đơn — không gửi qua SMS/email tự động, vì không có kênh nào phù hợp cho người nhận không có tài khoản; dùng làm mã xác minh khi giao hàng, mục 10.3), `trang_thai`.
- **Chỉ tạo được tại quầy** (`nhan_vien_gui_hang`, mục 8.5 — tách riêng khỏi `nhan_vien_quay_ve`) — không có luồng khách tự đặt gửi hàng online, vì cần cân/đo/kiểm tra hàng thực tế trước khi nhận (quyết định đơn giản hóa có chủ đích, cùng tinh thần với mục 3.4 — nếu nhóm dư thời gian có thể mở thêm luồng "đặt hẹn gửi hàng online" sau, không đổi mô hình dữ liệu ở trên).
- **Không còn khái niệm "sức chứa khoang hàng" tính bằng hệ thống** (bỏ hẳn `loai_xe.suc_chua_hang_kg` so với thiết kế trước, mục 10.2) — xếp hàng lên xe thực tế phụ thuộc hình dạng/thể tích, không thể tính đúng chỉ bằng số kg cộng dồn (khác ghế, vốn là 1 vị trí rời rạc đếm được); việc "còn chỗ hay không" giao hẳn cho phụ xe đánh giá trực tiếp lúc chất hàng, hệ thống không tự động chặn/tính toán gì cả.
- **Giá cước KHÔNG tính tự động** (khác hẳn `gia_ve` — mục 3.1, vốn cố định do `quan_ly` cấu hình): `nhan_vien_gui_hang` **tự nhập tay** `gia_cuoc` trực tiếp khi tạo đơn, dựa trên kinh nghiệm về cân nặng/kích thước/loại hàng/điểm đến — hệ thống chỉ lưu lại đúng số nhân viên nhập, không có công thức hay bảng giá nào ràng buộc/gợi ý.
- **Chi tiết hàng** (`mo_ta_hang`, chốt 09/12/2026): ngoài loại hàng, nhân viên **bắt buộc** ghi bên trong có gì (VD "2 thùng quần áo, 1 đôi giày", 2–200 ký tự) — có nút gợi ý nhanh theo loại hàng, bấm là chèn vào ô, vẫn sửa được. Chi tiết hàng hiện ở danh sách đơn, hàng đến, biên nhận, nhãn dán, màn phụ xe; tìm đơn được theo chi tiết hàng. Sửa được như tên / SĐT khi đơn chưa giao, chưa hủy (không cần lý do, có nhật ký, văn phòng còn lại được báo). Đơn tạo trước ngày này để trống.
- **Số kiện và giấy tờ in** (`so_kien`, chốt 09/12/2026): khách gửi nhiều thùng / bao trong 1 đơn thì nhân viên nhập **số kiện** (1–99, mặc định 1). In **biên nhận** (đưa người gửi: mã vận đơn + mã QR, giờ gửi, văn phòng gửi kèm địa chỉ / SĐT, **nhân viên tiếp nhận**, văn phòng nhận kèm địa chỉ / SĐT, tuyến, người gửi / nhận, hàng hóa + số kiện, cước, **hotline nhà xe**) và **mỗi kiện 1 nhãn dán** "KIỆN i/N" cùng mã vận đơn (nơi đến, gửi từ văn phòng nào lúc nào, người nhận, hàng hóa, cước COD; hàng dễ vỡ / đông lạnh có dòng cảnh báo xếp dỡ in to). Lúc giao, nhân viên xác nhận người nhận đã kiểm đủ N kiện; phiếu bàn giao ghi số kiện. **Mã QR thay mã vạch** (chốt 09/12/2026): biên nhận, nhãn từng kiện, phiếu bàn giao, phiếu hủy chỉ in QR chứa đường dẫn `https://project1-he-thong-quan-ly-nha-xe-kh.vercel.app/khach-hang/tra-cuu-don.html?ma=<mã vận đơn>` — khách / người nhận quét bằng camera điện thoại để xem hành trình đơn (trang công khai, không có tên / SĐT / cước); nhân viên dùng máy quét 2D thì ô "Quét hoặc gõ mã vận đơn" (tab Hàng đến) tự tách mã từ đường dẫn, không có máy 2D thì gõ mã in chữ to cạnh QR. Số kiện không sửa được sau khi tạo (in lại nhãn sai số) — nhập nhầm thì hủy đơn tạo lại.
- **Hủy đơn tại văn phòng gửi** (UC-54, chốt 09/10/2026): chỉ khi đơn đang `cho_van_chuyen`, chưa gắn chuyến, tại đúng văn phòng gửi; chọn lý do; cước trả trước đã thu → **hoàn đủ tiền mặt** tại quầy (ghi vào người hủy, đối soát két theo ngày hủy, không qua kế toán), COD → không hoàn; không thu phí hủy; in phiếu hủy / hoàn tiền. Hủy vì nhập sai thì tạo đơn mới ngay (điền sẵn thông tin). Chi tiết `NGHIEP_VU_GUI_HANG.md` mục 5.4.
- **Khiếu nại hàng thiếu / hỏng bên trong kiện** (chốt 09/12/2026): người nhận mang đủ video đóng hàng + mở hàng tới văn phòng nhận trong **72 giờ** kể từ lúc giao → gọi quản lý xử lý bên ngoài; **quản lý đồng ý, nhà xe nhận lỗi thì nhân viên gửi hàng mới lập biên bản** (không có bước quản lý xác nhận trong hệ thống) → hoàn 100% cước + đền bù thêm (đã thống nhất bên ngoài, nhập ngay lúc lập), **kế toán chuyển khoản một khoản gộp** (`ke_toan` bấm "đã chi"), không đụng két quầy. Thiếu video thì không lập biên bản, chỉ ghi lịch sử đơn. Bảng `khieu_nai_don_hang`, `lich_su_khieu_nai_don` (`DATABASE.md` 5.3b); chi tiết mục 10.6. Phụ xe báo hư hỏng (UC-28) đã bỏ 12/12/2026; thiếu số kiện chưa đụng tới.

### 10.2. Chất hàng lên xe — chọn tuyến trước, xác định chuyến cụ thể lúc xếp hàng thực tế

Khác với ghế (mục 6 — hệ thống tự tính chống trùng chính xác bằng số liệu vì ghế là vị trí rời rạc, đếm được), việc "xe còn chỗ chứa hàng hay không" **không tính đúng được chỉ bằng số kg cộng dồn** — 2 kiện hàng nặng bằng nhau có thể khác hẳn về hình dạng/thể tích, chỉ con người đứng trước khoang hàng thực tế mới biết có xếp vừa hay không. Vì vậy hệ thống **không tự động chống quá tải** như với ghế — toàn bộ quyết định "được xếp hay không, xếp được bao nhiêu" thuộc về con người (phụ xe):

- **Lúc nhận hàng (UC-23, nhân viên gửi hàng)**: khách chỉ cần cho biết muốn gửi tới đâu — nhân viên chọn **tuyến** phù hợp (không phải 1 chuyến cụ thể với giờ chạy nhất định). Đơn hàng tạo ra ở trạng thái `cho_van_chuyen`, gắn `tuyen_id`, **`chuyen_id` để trống** — chưa biết sẽ đi chuyến nào, xe gì, loại xe gì; **bất kỳ xe nào, loại xe nào chạy đúng tuyến này đều hợp lệ để chở**, không ràng buộc gì thêm.
- **Lúc chất hàng thực tế (UC-26, phụ xe)**: mỗi khi có 1 chuyến (bất kỳ xe/loại xe nào) chuẩn bị xuất phát hoặc đi qua điểm đang đứng, phụ xe xem danh sách đơn hàng đang `cho_van_chuyen` cùng đúng `tuyen_id` với chuyến này, sắp theo **thứ tự thời gian tạo đơn (đơn cũ hiện trước)** — đây là **thứ tự ưu tiên hiển thị để tham khảo, không phải ràng buộc cứng**: phụ xe có thể bỏ qua 1 đơn không xếp vừa (hàng cồng kềnh) để lấy đơn tiếp theo trong danh sách, tùy đánh giá thực tế của mình. Xếp được bao nhiêu đơn hoàn toàn do phụ xe tự quyết theo khoang hàng thực tế của xe đang chạy chuyến đó.
- Với mỗi đơn phụ xe xác nhận đã xếp lên xe → hệ thống mới gán `chuyen_id` = chuyến đó, chuyển `da_len_xe` (UC-26). Đơn chưa được chọn vẫn giữ nguyên `cho_van_chuyen`, `chuyen_id` vẫn để trống, tự động còn hợp lệ cho chuyến tiếp theo cùng tuyến — **không cần thao tác "dời chuyến" nào**, vì đơn chưa từng gắn với 1 chuyến cụ thể để phải dời.
- Vẫn cân/đo hàng lúc nhận (`can_nang_kg`, kích thước, mục 10.1) — chỉ để nhân viên gửi hàng tham khảo khi tự định giá cước, **không** dùng để tính toán/chặn sức chứa nào cả.

### 10.3. Vòng đời đơn hàng

```
cho_van_chuyen (đã nhận hàng tại quầy gửi, chuyen_id còn để trống, chờ 1 chuyến bất kỳ cùng tuyen_id có chỗ)
  └─ [Phụ xe chọn xếp lên 1 chuyến cụ thể — mục 10.2/UC-26, lúc này chuyen_id mới được gán] → da_len_xe
                                                       └─ [Xe tới điểm nhận, phụ xe xác nhận đã dỡ hàng — mục 8.2] → cho_lay (bắt đầu tính mốc thời gian chờ, mục 10.3.1)
                                                                                   ├─ [Người nhận ra lấy, giao đúng theo mục 10.3.1] → da_giao
                                                                                   ├─ [Đủ 7 ngày kể từ lúc tới điểm nhận, vẫn chưa ai lấy — UC-25 ⏱] → vẫn cho_lay, chỉ bật cờ cảnh báo, nhắc nhân viên gọi lại (mục 10.3.1)
                                                                                   └─ [Đủ 14 ngày kể từ lúc tới điểm nhận, vẫn chưa ai lấy — UC-25 ⏱] → qua_han_luu_kho ("hàng tồn", KHÔNG tự hủy — nhân viên xử lý thủ công qua UC-25, liên hệ người gửi/thanh lý)
```

#### 10.3.1. Thông báo & xác minh khi giao hàng — không còn kênh tự động (SMS/email), toàn bộ thủ công

Khác với khách hàng (có tài khoản + email, mục 2.1), **người gửi/người nhận hàng không có tài khoản và không thu email** — hệ thống không có kênh nào để tự động báo tin cho họ. Toàn bộ khâu thông báo đổi thành thủ công, dựa trên 2 điểm chạm đã có sẵn:

1. **Lúc tạo đơn** (mục 10.4.1): ngoài nhãn dán lên kiện hàng, hệ thống in thêm **1 biên nhận riêng đưa cho người gửi**, ghi rõ `ma_van_don` + điểm nhận + thông tin liên hệ điểm nhận. Người gửi **tự báo mã này cho người nhận** qua liên lạc cá nhân của họ (điện thoại, tin nhắn riêng...) — ngoài phạm vi hệ thống, đúng thói quen thực tế phổ biến khi gửi hàng qua xe khách.
2. **Khi hàng tới điểm nhận** (`cho_lay`): `nhan_vien_gui_hang` **chủ động gọi điện thoại** cho người nhận theo SĐT trên đơn để báo hàng đã tới (không còn là bước "dự phòng khi cần" như trước — giờ là bước bắt buộc duy nhất để báo tin, vì không còn kênh tự động nào khác). Nhân viên có thể đọc lại `ma_van_don` qua điện thoại nếu người nhận chưa có/quên mã từ người gửi. **Gọi thành công thì tích xác nhận "đã thông báo được người nhận" trên hệ thống** — hệ thống chỉ lưu đúng 1 cờ này (đã/chưa), không đếm số cuộc gọi cụ thể; nếu chưa gọi được ngay, nhân viên tự chủ động thử gọi lại thêm vài lần trong 1-2 ngày đầu theo kinh nghiệm thực tế (không phải quy tắc cứng của hệ thống) trước khi tích được.
3. **Nếu quá 7 ngày kể từ lúc hàng tới mà vẫn chưa có ai tới lấy** (UC-25 ⏱, tự động): hệ thống bật cờ cảnh báo, nhắc nhân viên xử lý tiếp — nếu **đã** tích "đã thông báo được" trước đó → gọi lại người nhận hỏi khi nào tới lấy, hoặc gọi người gửi nếu cần; nếu **chưa từng** thông báo được (mất liên lạc hoàn toàn với người nhận ngay từ đầu) → chuyển hẳn sang gọi **người gửi** để hỏi hướng xử lý luôn, không cần tiếp tục cố liên lạc người nhận nữa.
4. **Nếu quá 14 ngày** vẫn chưa ai tới lấy (UC-25 ⏱) → đơn chuyển hẳn "hàng tồn" (`qua_han_luu_kho`) — **không tự hủy**, chờ nhân viên xử lý thủ công theo đúng UC-25 (liên hệ người gửi theo thỏa thuận, hoặc báo `quan_ly` thanh lý nếu không liên hệ được ai).
5. Khi người nhận tới quầy, họ đọc `ma_van_don` (đã biết từ người gửi hoặc từ cuộc gọi của nhân viên) cho `nhan_vien_gui_hang` để tra đúng đơn — nếu quên mã, tra theo SĐT + xác minh thêm tên.
6. Nếu `phuong_thuc_thanh_toan = cod_nguoi_nhan_tra` → thu tiền COD trước khi giao; nếu `nguoi_gui_tra_truoc` → giao thẳng, không thu thêm.
7. Xác nhận giao → `da_giao`, ghi nhận thời điểm + nhân viên xử lý.

### 10.4. Thao tác cụ thể của nhân viên gửi hàng trên hệ thống

#### 10.4.1. Khi khách tới **gửi** hàng

1. Đăng nhập bằng tài khoản `nhan_vien_gui_hang` — hệ thống tự biết điểm gửi = văn phòng nhân viên đang gắn (mục 2), không cần chọn lại.
2. Vào màn "Tạo đơn gửi hàng" → nhập người gửi (tên + SĐT) và người nhận (tên + SĐT, dùng để nhân viên điểm nhận gọi điện báo khi hàng tới — mục 10.3.1) — cả hai không cần có tài khoản, không thu email.
3. Chọn **điểm đến** (khu_vực) rồi **văn phòng nhận cụ thể** (`diem_nhan_id`, chỉ được chọn `loai = 'van_phong'`, mục 10.1) trong khu_vực đó — cùng cơ chế 2 tầng điểm đi/đến → điểm đón/trả như đặt vé (mục 3.4).
4. Hệ thống xác định **tuyến** đi từ đúng điểm gửi tới điểm nhận đã chọn (nếu có nhiều tuyến cùng nối 2 điểm này, nhân viên chọn 1) — **không chọn chuyến cụ thể nào cả** (mục 10.2): bất kỳ chuyến nào sau này chạy đúng tuyến này, dù xe gì, loại xe gì, cũng hợp lệ để chở đơn hàng.
5. Cân/đo hàng thực tế, nhập `can_nang_kg` + kích thước + chọn `loai_hang` từ danh mục có sẵn → hệ thống **tự chặn ngay** nếu là hàng cấm (mục 10.2 — **không** còn kiểm tra sức chứa gì ở bước này, việc đó để phụ xe tự đánh giá lúc chất hàng thực tế).
6. Nhân viên **tự nhập `gia_cuoc`** dựa trên cân nặng, loại hàng, điểm đến vừa chọn (kinh nghiệm cá nhân — hệ thống không tự tính, không gợi ý), rồi báo giá cho khách xác nhận trước khi tạo đơn.
7. Chọn `phuong_thuc_thanh_toan`: `nguoi_gui_tra_truoc` (thu tiền mặt ngay tại đây) hoặc `cod_nguoi_nhan_tra` (không thu, để người nhận trả).
8. Xác nhận tạo đơn → hệ thống sinh `ma_van_don`, đơn chuyển `cho_van_chuyen`, in **2 bản**: (a) nhãn dán lên kiện hàng (mã vận đơn + điểm đến + SĐT người nhận) để phụ xe và nhân viên điểm nhận đối chiếu, và (b) **biên nhận riêng đưa cho người gửi** (mục 10.3.1) để họ tự báo mã vận đơn cho người nhận.
9. Nhân viên dán nhãn, xếp hàng vào khu vực chờ đúng **tuyến** (chưa biết chuyến cụ thể nào, mục 10.2) — chờ phụ xe chọn xếp lên 1 chuyến bất kỳ đi tuyến này (UC-26).

#### 10.4.2. Khi khách tới **nhận** hàng

1. Đăng nhập bằng tài khoản `nhan_vien_gui_hang` tại điểm nhận. Xem "Danh sách đơn đang chờ lấy tại điểm mình" (trạng thái `cho_lay`, có đánh dấu riêng đơn nào đang cảnh báo chờ quá 7 ngày — mục 10.3.1) — với đơn vừa chuyển sang trạng thái này, **chủ động gọi điện báo người nhận ngay** (mục 10.3.1, không còn kênh tự động nào khác) thay vì chờ họ tự tới, rồi **tích xác nhận "đã thông báo được"** trên hệ thống nếu gọi thành công.
2. Vào màn "Tra cứu / Giao hàng" → nhập `ma_van_don` người nhận đọc (đã biết từ người gửi hoặc từ cuộc gọi ở điểm 1). Nếu người nhận làm mất/quên mã, tra theo SĐT + xác minh thêm tên để tìm đúng đơn.
3. Hệ thống hiện chi tiết đơn (người gửi/nhận, cân nặng, cước, phương thức thanh toán) — chỉ cho giao tiếp nếu trạng thái đúng là `cho_lay` (chặn nếu hàng chưa tới hoặc đã giao rồi, tránh giao nhầm/giao 2 lần).
4. Nếu `cod_nguoi_nhan_tra` → hệ thống hiện số tiền cần thu, nhân viên thu tiền mặt, xác nhận đã thu trên hệ thống trước khi cho giao.
5. Bấm "Xác nhận giao hàng" → đơn chuyển `da_giao`, ghi nhận thời điểm + nhân viên xử lý, in biên nhận nếu cần.

### 10.5. Luồng theo vai trò

Trách nhiệm cụ thể theo từng vai trò đã mô tả tại đúng mục của vai trò đó, không lặp lại ở đây: `nhan_vien_gui_hang` (mục 8.5, và chi tiết thao tác ở mục 10.4 — nhận/giao hàng, tính cước, xử lý quá hạn lưu kho), `nhan_vien_van_hanh`/phụ xe (mục 8.2, điểm 9 — xác nhận chất/dỡ hàng song song soát vé, **tự quyết định chọn đơn nào lên xe** theo mục 10.2), `quan_ly` (mục 8.7, điểm 1 — cấu hình danh mục hàng cấm/loại hàng; **không còn cấu hình sức chứa** vì đã bỏ cơ chế tính tự động, mục 10.2).

### 10.6. Khiếu nại hàng thiếu / hỏng bên trong kiện *(chốt 09/12/2026, Vanh; đã làm xong 14/12/2026)*

> Bảng dữ liệu: `DATABASE.md` 5.3b. Thao tác chi tiết phía văn phòng: `NGHIEP_VU_GUI_HANG.md` mục 5.6.

**Phạm vi.** Chỉ xử lý khiếu nại của **người nhận tại văn phòng nhận**, sau khi đã mang hàng về, mở ra và thấy:

| Tình huống | Có phải khiếu nại không |
|---|---|
| Đủ số kiện nhưng **thiếu số lượng bên trong** kiện | Có (`thieu_ben_trong`) |
| **Hỏng hàng bên trong** (VD hàng dễ vỡ bị vỡ do xe xóc) | Có (`hu_hong_ben_trong`) |
| Chỉ **bao bì ngoài** hỏng, hàng bên trong không sao | **Không** |
| Bao bì ngoài hỏng **và** hàng bên trong hư hại | Tính như hỏng hàng bên trong |

Ngoài phạm vi: thiếu **số kiện** (đối chiếu nhãn "KIỆN i/N"); khiếu nại của **người gửi** hoặc ở văn phòng khác; lưu **file video** (hệ thống chỉ ghi nhận đã xem); quyết định **mức đền bù** (xử lý bên ngoài, hệ thống chỉ ghi số tiền). Phụ xe báo thất lạc / hư hỏng (UC-28) đã bỏ 12/12/2026 — sự cố hàng chỉ còn đi qua biên bản khiếu nại.

**Nguyên tắc.**
1. **Lập biên bản = vụ việc đã giải quyết bên ngoài**: nhân viên gọi quản lý cùng xử lý; chỉ khi **quản lý đã đồng ý và nhà xe nhận lỗi** thì nhân viên gửi hàng mới lập. Hệ thống **không có bước quản lý xác nhận** sau khi lập; quản lý ký trên biên bản giấy.
2. Phải có **cả hai video** (đóng hàng + mở hàng) ngay lúc lập, **không bổ sung sau**. Video mở hàng không cần quay tại quầy (người nhận mở ở nhà, mang video tới).
3. **Hạn khiếu nại 72 giờ** kể từ lúc giao hàng; quá hạn hệ thống chặn.
4. Bồi hoàn = **hoàn 100% cước** (hệ thống tự điền, chụp lại `gia_cuoc` lúc lập, không sửa) **+ đền bù thêm** (số đã thống nhất bên ngoài, nhân viên nhập ngay lúc lập, có thể bằng 0), trả cho **người đến khiếu nại** (chấp nhận người nhà, chỉ ghi tên + SĐT + CCCD/CMND).
5. **Kế toán chuyển khoản một khoản gộp** (mục 8.8 điểm 4); không chi tiền mặt tại quầy, **không đụng két quầy**. Quản lý không bấm "đã chi" thay. Chưa có tài khoản kế toán thì khoản ở "Chờ chi".
6. Không đủ điều kiện (thiếu video, quản lý không chấp nhận) → **không lập biên bản**, chỉ ghi một dòng "không đủ điều kiện" vào lịch sử đơn để bảo vệ nhân viên.
7. Không chặn lập biên bản khi đơn thuộc chuyến có sự cố.

**Điều kiện lập** (hệ thống chặn nếu sai): đơn đang `da_giao`; chưa quá 72 giờ từ `ngay_giao`; người lập là `nhan_vien_gui_hang` của **văn phòng nhận**; đơn **chưa có biên bản** (mỗi đơn tối đa 1); đã tick **cả hai ô** "đã xem video đóng hàng / mở hàng"; có mô tả món thiếu / hỏng, CCCD (12 số) / CMND (9 số) người khiếu nại, **tài khoản nhận tiền** (ngân hàng, số tài khoản, chủ tài khoản) và số tiền đền bù thêm.

**Luồng và trạng thái biên bản.**

```
Người nhận mang hàng + 2 video tới văn phòng nhận
  → nhân viên kiểm đủ 2 video, gọi quản lý xử lý bên ngoài
        thiếu video / quản lý không chấp nhận → KHÔNG lập; ghi lịch sử đơn "không đủ điều kiện"
        quản lý đồng ý, nhà xe nhận lỗi, thống nhất đền bù
              → nhân viên LẬP BIÊN BẢN  [cho_chi]  (thông báo mọi kế toán)
              → in biên bản A4, người khiếu nại + nhân viên + quản lý ký
  → kế toán chuyển khoản TỔNG = 100% cước + đền bù, bấm "Đã chi" kèm mã giao dịch  [hoan_tat]
                                                       (thông báo nhân viên đã lập)
```

Số biên bản tự sinh `KN-YYYYMMDD-NNNN`. Số tiền khóa sau khi chi, chỉ chi một lần. Đơn hàng **vẫn là `da_giao`** (thống kê giao hàng, doanh thu giữ nguyên); giao diện hiện nhãn "Khiếu nại · chờ hoàn tiền" / "Khiếu nại · đã hoàn tiền". Job quét hàng quá hạn và đối soát két quầy không bị ảnh hưởng.

**Quyền.**

| Vai trò | Làm được |
|---|---|
| `nhan_vien_gui_hang` (văn phòng nhận của đơn) | Lập biên bản, ghi dòng "không đủ điều kiện", xem và in biên bản của đơn |
| `quan_ly` | Chỉ xem, in (đã đồng ý bên ngoài trước khi lập). Không duyệt, không bấm "Đã chi". Thấy biên bản đang chờ chi ở trang Thống kê (tab Hoàn tiền) |
| `ke_toan` | Trang **Chi bồi thường khiếu nại**: bấm "Bắt đầu chuyển khoản" (người khác thấy ai đang chuyển), rồi "Đã chi" kèm mã giao dịch |

**Giao diện.** Hộp Chi tiết đơn (đơn đã giao, đúng văn phòng nhận) có khối **Khiếu nại** (trạng thái, biên bản, số tiền, lịch sử, nút **In biên bản**) và nút **Lập biên bản** khi đủ điều kiện; quá 72 giờ thì chỉ nhân viên văn phòng nhận thấy dòng mờ "Đã quá hạn khiếu nại". Tab Hàng đến có thẻ **"Đã giao"** (mọi đơn đã giao tại văn phòng, lọc theo ngày giao) để tìm đơn tiếp nhận khiếu nại, và thẻ lọc **Khiếu nại**.

**Thống kê** (chốt 14/12/2026). Văn phòng: số biên bản trong kỳ và tiền bồi hoàn. Quản lý: số biên bản theo loại (tab Gửi hàng); hoàn 100% cước tính là **hoàn cước hàng**, trừ vào doanh thu thuần theo ngày lập; đền bù thêm là **chi phí bồi thường**, không trừ doanh thu, chỉ hiện ở tab Hoàn tiền cùng tiền đang chờ chi. Không thêm dòng nào vào đối soát két quầy.

---

## 11. Ma trận use case tổng hợp

**Nguyên tắc xác định use case (quan trọng)**: mỗi use case mô tả **"cái gì"** mà tác nhân cần hệ thống làm, không mô tả **"như thế nào"** hệ thống thực hiện. Vì vậy: (1) một use case phải có **tác nhân người dùng** với một mục tiêu có giá trị trọn vẹn; (2) các biến thể cùng mục tiêu (khác kênh, khác chiều, khác điều kiện của chuyến) là **nhánh rẽ của cùng 1 use case**, không tách riêng; (3) cơ chế chạy nền theo thời gian (job quét, tự động hoàn tiền, tự đánh dấu...) **không phải use case riêng** — nó là hệ quả được mô tả ngay trong use case gây ra nó (mục "Nhánh kèm theo" ở mục 12). Ký hiệu `⚠` = **use case ngoại lệ**: chỉ xảy ra khi có sự cố bất thường (xe hỏng, tai nạn...), không phải thao tác thường ngày — vẫn vẽ như use case bình thường, đã ghi rõ trong "Tiền điều kiện".

| # | Use case | khách hàng | phụ xe | tài xế | nhân viên quầy vé | nhân viên gửi hàng | điều độ viên | kế toán | quản lý nhân sự | quản lý |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| UC-01 | Đăng ký tài khoản | ✅ | — | — | — | — | — | — | — | — |
| UC-02 | Đăng nhập | ✅ | ✅ | — (không có tài khoản) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| UC-03 | Quên mật khẩu | ✅ | ✅ | — (không có tài khoản) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| UC-04 | Tra cứu chuyến công khai | ✅ (không cần đăng nhập) | — | — | — | — | — | — | — | — |
| UC-05 | Đặt vé online (chọn ghế, giữ chỗ, thanh toán) | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| UC-08 | Hủy giữ chỗ trước khi thanh toán | ✅ (của mình) | ❌ | ❌ | ✅ (thay khách hotline) | ❌ | ❌ | ❌ | ❌ | ❌ |
| UC-09 | Bán vé trực tiếp cho khách (tại quầy hoặc qua hotline) *(gộp từ UC-09 + UC-10 cũ)* | ❌ | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| UC-11 | In vé cứng cho khách đặt online/hotline | ❌ | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| UC-12 | Xác nhận khách lên xe *(gồm cơ chế UC-14 cũ)* | ❌ | ✅ | — (không có tài khoản) | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| UC-13 | Xác nhận khách xuống xe | ❌ | ✅ | — (không có tài khoản) | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| UC-15 | Cập nhật hành trình chuyến (xuất phát, đến điểm) *(gộp từ UC-15 + UC-16 cũ)* | ❌ | ✅ | — (không có tài khoản) | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| UC-17 | Báo sự cố giữa đường | ❌ | ✅ | — (không có tài khoản) | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| UC-18 | Thiết lập lịch chạy định kỳ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ |
| UC-19 | Xử lý sự cố giữa đường ⚠ *(gồm cơ chế UC-21 cũ; UC-43 đã bỏ 07/12/2026)* | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ |
| UC-20 | Đổi xe trước giờ khởi hành và gán lại xe gốc ⚠ *(gộp từ UC-20 + UC-40 cũ)* | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ |
| UC-22 | Kế toán chuyển khoản hoàn tiền | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ | ❌ |
| UC-23 | Nhận/gửi hàng tại quầy, tính cước | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ |
| UC-24 | Giao hàng cho người nhận, thu COD | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ |
| UC-25 | Xử lý hàng quá hạn lưu kho *(gồm cơ chế UC-46 cũ)* | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ |
| UC-26 | Xác nhận chất hàng lên xe | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| UC-27 | Xác nhận dỡ hàng khỏi xe | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| UC-28 | ~~Báo thất lạc/hư hỏng hàng~~ (đã bỏ 12/12/2026) | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| UC-29 | Quản lý khu vực | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ |
| UC-30 | Quản lý điểm đón/trả | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ |
| UC-31 | Tạo tuyến | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ |
| UC-32 | Quản lý loại xe | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ |
| UC-33 | Cấu hình giá vé | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ |
| UC-34 | Quản lý xe | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ |
| UC-35 | Quản lý biên chế xe | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ |
| UC-36 | Tạo tài khoản cán bộ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ (4 vai trò vận hành, không `ke_toan`/`quan_ly`/`quan_ly_nhan_su`) | ✅ (chỉ `ke_toan`, `quan_ly`, `quan_ly_nhan_su`; hai vai trò sau chỉ tài khoản gốc tạo được; **không** tạo vai trò vận hành) |
| UC-37 | Khóa / mở khóa tài khoản *(gộp từ UC-37 + UC-38 cũ)* | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ (chỉ 4 vai trò vận hành; không `ke_toan`/`quan_ly`/`quan_ly_nhan_su` khác) | ✅ theo **bậc**, chỉ với tài khoản cấp cao: gốc khóa được `quan_ly_nhan_su`, `ke_toan`, `quan_ly` khác; `quan_ly` thường chỉ khóa `quan_ly_nhan_su`; **không** khóa vai trò vận hành; không ai khóa được gốc; **không áp dụng cho khách hàng** |
| UC-39 | Xem thống kê doanh thu/vận hành | ❌ | ✅ (chuyến mình) | — (không có tài khoản) | ✅ (vé, điểm mình) | ✅ (hàng, điểm mình) | ✅ (điểm/tuyến mình) | ❌ (trang Tổng quan của kế toán thuộc UC-22) | ✅ (thống kê nhân sự — trang Tổng quan) | ✅ (toàn hệ thống) |
| UC-41 | Hủy vé nhận hoàn toàn bộ khi chuyến đang hoãn hoặc gặp sự cố do lỗi nhà xe ⚠ *(gộp từ UC-41 + UC-42 cũ)* | ❌ (liên hệ quầy vé / hotline hoặc phụ xe) | ✅ (tại chỗ, sự cố lỗi nhà xe ≥ 2 tiếng) | ❌ | ✅ (thay khách hotline) | ❌ | ❌ | ❌ | ❌ | ❌ |
| UC-44 | Gán xe cho chuyến *(gồm cơ chế UC-45 cũ)* | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ |
| UC-47 | Sinh chuyến từ lịch chạy định kỳ (chọn khoảng ngày) | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ |
| UC-48 | Quản lý chuyến đã sinh (xem, sửa giờ, xóa) | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ |
| UC-49 | Quản lý hồ sơ nhân sự vận hành (tài xế/phụ xe) *(gồm cơ chế UC-50 cũ)* | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ |
| UC-51 | Cho nghỉ việc nhân sự vận hành | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ |
| UC-52 | Xem nhật ký thao tác | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ (của mình) | ✅ (toàn bộ) |
| UC-53 | Xem và sửa thông tin cá nhân (họ tên, SĐT) | ✅ | — | — | — | — | — | — | — | — |
| UC-54 | Hủy đơn gửi hàng (hoàn cước trả trước tại quầy) | ❌ | ❌ | ❌ | ❌ | ✅ (văn phòng gửi) | ❌ | ❌ | ❌ | ❌ |

**UC-49, UC-51, UC-52 (thêm sau khi mở rộng vai trò quản lý nhân sự)**: hồ sơ + giấy tờ nhân sự vận hành (kèm cơ chế tự nhắc giấy tờ hết hạn), cho nghỉ việc, nhật ký thao tác — mục 8.9. UC-52 của `quan_ly_nhan_su` chỉ thấy dòng do chính mình thực hiện, `quan_ly` thấy toàn bộ. **UC-49 và UC-51 chỉ `quan_ly_nhan_su` làm** (`quan_ly` không làm — chốt 6/11/2026).

**UC-53**: khách hàng tự xem và sửa họ tên + SĐT ngay trên trang (cửa sổ "Thông tin tài khoản"). API `PUT /auth/toi` dùng chung cho mọi vai trò đăng nhập nhưng giao diện hiện chỉ làm cho khách hàng; email và vai trò không sửa được. Đổi mật khẩu vẫn là chức năng riêng (mục 2.1 điểm 5).

**UC-54**: nhân viên gửi hàng hủy đơn khi hàng còn ở văn phòng gửi (đơn `cho_van_chuyen`, chưa gắn chuyến), hoàn đủ cước trả trước bằng tiền mặt — đặc tả ở `NGHIEP_VU_GUI_HANG.md` mục 5.4 và 8.7, tóm tắt ở mục 10.1.

**Về "tài xế"**: không có dòng nào tài xế thực hiện — đúng như mục 8.3, chỉ cung cấp thông tin bằng lời cho phụ xe trong UC-17.

**Số UC-06 và UC-07 không còn dùng** (đã gộp vào UC-05) — giữ nguyên số các UC còn lại (UC-08 trở đi) thay vì đánh số lại toàn bộ, để không phải sửa hàng loạt tham chiếu chéo. Lý do gộp: "chọn ghế và giữ chỗ" một mình không phải 1 mục đích có giá trị đứng riêng được (elementary business process) — chỉ khi gộp với bước thanh toán mới thành 1 mục đích hoàn chỉnh ("khách đặt vé thành công"). Bên trong UC-05, "thanh toán ngay" và "thanh toán tại quầy" là 2 **nhánh rẽ của cùng 1 activity diagram** (decision node bình thường), không phải 2 use case riêng.

**Các UC đã gộp (giữ nguyên số của các UC còn lại, số cũ không dùng lại)** — tài liệu và mã nguồn vẫn có thể nhắc số cũ như tên gọi của nhánh/cơ chế đó; bảng này cho biết số cũ nay nằm trong UC nào:

| Số cũ | Nay thuộc | Loại |
|---|---|---|
| UC-10 Bán vé qua hotline | UC-09 | Gộp (cùng actor, cùng mục tiêu, khác kênh) |
| UC-16 Xác nhận đến điểm | UC-15 | Gộp (cùng phụ xe, cùng việc báo mốc chạy) |
| UC-38 Mở khóa tài khoản | UC-37 | Gộp (cùng actor, cùng quy tắc phân quyền) |
| UC-42 Hủy vé khi chuyến gặp sự cố lỗi nhà xe | UC-41 | Gộp (cùng actor, cùng mục tiêu hủy nhận hoàn 100%) |
| UC-40 Gán lại xe gốc | UC-20 | Gộp (cùng điều độ viên, cùng việc quản lý xe chạy thay) |
| UC-14 Đánh dấu no-show tự động ⏱ | UC-12 | Cơ chế nền → nhánh kèm theo |
| UC-45 Tự động chuyển "đang hoãn" ⏱ | UC-44 | Cơ chế nền → nhánh kèm theo |
| UC-46 Tự động cảnh báo "hàng tồn" ⏱ | UC-25 | Cơ chế nền → nhánh kèm theo |
| UC-21 Tự động tính & thông báo hoàn tiền ⏱ | UC-19 | Cơ chế nền → nhánh kèm theo |
| UC-43 Tự động hoàn tiền sau 3 tiếng ⏱ | UC-19 | Cơ chế nền → nhánh kèm theo — **đã bỏ 07/12/2026** (khách chờ tiếp không hoàn; muốn bỏ chuyến thì hủy nhận hoàn từ mốc 2 tiếng, UC-41) |
| UC-50 Tự động cảnh báo giấy tờ hết hạn ⏱ | UC-49 | Cơ chế nền → nhánh kèm theo |

Bảng trên có 41 dòng; trừ UC-28 đã bỏ (12/12/2026), còn **40 use case** đang dùng.

**UC-47 và UC-48 (thêm sau khi chốt cách sinh chuyến)**: trước đây UC-18 gộp cả "thiết lập lịch" lẫn "job tự sinh chuyến N ngày tới". Nay quan_ly sinh chuyến **thủ công** theo khoảng ngày tự chọn (mục 3.5) nên tách thành: UC-18 (thiết lập/ngừng/sửa lịch), UC-47 (sinh chuyến từ lịch — 1 trigger: quan_ly bấm "Sinh chuyến"), UC-48 (xem/sửa giờ/xóa chuyến đã sinh — trigger khác: quan_ly quản lý chuyến). Các UC cũ giữ nguyên số, UC mới nối tiếp sau UC-25.

---

## 12. Đặc tả luồng hoạt động theo use case (dùng để vẽ activity diagram)

Mỗi use case dưới đây viết theo cùng khuôn: **Actor / Tiền điều kiện / Luồng chính (đánh số tuần tự) / Luồng rẽ nhánh (điều kiện rõ ràng + điểm đến) / Hậu điều kiện**. Đánh số khớp đúng mục 11 — **mỗi use case chỉ có đúng 1 trigger và 1 luồng liên tục**, không gộp nhiều sự kiện độc lập.

### UC-01. Đăng ký tài khoản

- **Actor**: Khách hàng (chưa có tài khoản).
- **Tiền điều kiện**: Chưa đăng nhập.
- **Luồng chính** (mục 2.1):
  1. Nhập email + mật khẩu + họ tên + SĐT.
  2. Hệ thống validate định dạng dữ liệu.
  3. Hệ thống tạo bản ghi tài khoản trạng thái "chưa kích hoạt", sinh mã OTP 6 số, lưu hạn 1 phút.
  4. Hệ thống gửi email chứa mã OTP.
  5. Khách nhập mã OTP.
  6. Hệ thống kiểm tra mã.
- **Luồng rẽ nhánh**:
  - Tại bước 2: email đã tồn tại và đã kích hoạt → báo lỗi "email đã được sử dụng" → kết thúc, quay lại form.
  - Tại bước 6: mã sai hoặc hết hạn → báo lỗi → khách chọn "gửi lại mã" → quay lại bước 3 (sinh mã mới); hoặc khách bỏ dở → kết thúc.
  - Tại bước 6: mã đúng & còn hạn → tài khoản chuyển "đã kích hoạt" → kết thúc, chuyển sang UC-02.
- **Hậu điều kiện**: Tài khoản khách hàng ở trạng thái hoạt động, đăng nhập được.

### UC-02. Đăng nhập

- **Actor**: Khách hàng hoặc cán bộ (mọi vai trò có tài khoản).
- **Tiền điều kiện**: Đã có tài khoản.
- **Luồng chính**:
  1. Nhập email + mật khẩu.
  2. Hệ thống so khớp mật khẩu đã băm.
- **Luồng rẽ nhánh**:
  - Sai mật khẩu → báo lỗi → quay lại bước 1.
  - Đúng mật khẩu nhưng tài khoản bị khóa (`dang_hoat_dong = false` hoặc `bi_khoa = true`, mục 8.7/9) → báo lỗi "tài khoản bị khóa" → kết thúc.
  - Đúng mật khẩu, tài khoản hoạt động bình thường → cấp JWT, vào hệ thống theo đúng vai trò (`nguoi_dung.vai_tro`) → kết thúc.
- **Hậu điều kiện**: Có JWT hợp lệ cho các use case tiếp theo.

### UC-03. Quên mật khẩu

- **Actor**: Khách hàng hoặc cán bộ.
- **Luồng chính** (mục 2.1 điểm 4):
  1. Nhập email, yêu cầu gửi mã.
  2. Hệ thống luôn trả về "đã gửi mã nếu tồn tại" (không tiết lộ email có tồn tại hay không).
  3. (Nếu email tồn tại, ẩn với người dùng) hệ thống sinh OTP, gửi email.
  4. Người dùng nhập mã OTP nhận được.
  5. Hệ thống kiểm tra mã.
- **Luồng rẽ nhánh**:
  - Tại bước 5: sai/hết hạn → báo lỗi → quay lại bước 1 (gửi lại).
  - Tại bước 5: đúng → cho nhập mật khẩu mới → cập nhật → kết thúc.
- **Hậu điều kiện**: Mật khẩu mới có hiệu lực.

### UC-04. Tra cứu chuyến công khai

- **Actor**: Khách hàng (kể cả chưa đăng nhập).
- **Tiền điều kiện**: Không cần đăng nhập. Ô tìm nằm ở **trang chủ** (đường dẫn gốc `/`); kết quả hiển thị ở **trang riêng** `tim-chuyen.html` (đường dẫn mang đủ điểm đi/đến/ngày nên chia sẻ, tải lại được).
- **Luồng chính** (mục 3.4 bước 1–3, mục 8.1 điểm 1):
  1. Chọn điểm đi + điểm đến (chọn **tỉnh trước, rồi khu vực** trong tỉnh đó, mục 3.1) + ngày.
  2. Hệ thống tìm mọi `chuyen_xe` còn `chua_khoi_hanh`, chưa quá giờ khởi hành, chạy đúng ngày đó, có tuyến đi qua đúng cặp khu_vực theo đúng thứ tự **của chiều chuyến đang chạy** (điểm đón hợp lệ = văn phòng thuộc khu_vực đi, đứng trước ≥1 điểm thuộc khu_vực đến; chuyến `nguoc` đọc danh sách điểm theo chiều giảm dần).
  3. Chuyển sang trang kết quả và hiển thị danh sách chuyến (có thể lọc theo khung giờ đón, loại xe, chỉ chuyến còn ghế; sắp xếp theo giờ/giá/số ghế trống; đổi ngày ngay trên thanh chọn ngày): loại xe, giá vé (giá của cặp khu_vực trong bộ giá áp dụng cho ngày khởi hành của chuyến, nhân `he_so_gia` của chuyến, làm tròn), số ghế trống, giờ đón và giờ đến dự kiến tại khu_vực đi/đến (tính từ `gio_khoi_hanh` + thời gian dự kiến của điểm, chiều ngược tính đảo). Có thể sắp xếp theo giờ hoặc giá.
  4. Bấm thẳng vào 1 chuyến (không cần nút riêng) → xem sơ đồ ghế (đoạn rộng nhất có thể, mục 3.4 bước 3). Ở bước chọn ghế có nút **Xem lộ trình**: hiện mọi điểm đón/trả của chuyến theo thứ tự chạy thật cùng giờ dự kiến xe tới từng điểm, đánh dấu các điểm nằm trong chặng khách tìm (có thể lên/xuống xe); quay lại vẫn giữ nguyên ghế đã chọn.
- **Luồng rẽ nhánh**:
  - Tại bước 2: không có chuyến nào khớp → hiển thị "không tìm thấy chuyến phù hợp" → kết thúc.
  - Tại bước 3: chuyến khớp nhưng **chưa có giá** cho cặp khu_vực này (`quan_ly` chưa đặt, UC-33) → chuyến **không hiển thị** (không bán được khi chưa có giá).
  - Tại bước 4: ghế đang có vé `da_thanh_toan`, hoặc `giu_cho` còn hạn, giao với đoạn đang xét → hiện "đã có người"; vé `giu_cho` đã quá hạn không tính (mục 6).
  - Sơ đồ ghế **không lộ thông tin khách** — chỉ cho biết ghế trống hay đã có người.
- **Hậu điều kiện**: Khách xem được sơ đồ ghế của 1 chuyến cụ thể — có thể tiếp tục UC-05 nếu đã đăng nhập. Trạng thái tìm kiếm được giữ trên đường dẫn (điểm đi, điểm đến, ngày) để chia sẻ/tải lại.

### UC-05. Đặt vé online (chọn ghế, giữ chỗ, thanh toán)

- **Actor**: Khách hàng (đã đăng nhập), Cổng thanh toán (nhánh "thanh toán ngay").
- **Tiền điều kiện**: Đã đăng nhập, đã hoàn tất UC-04.
- **Mục đích**: khách đặt được 1 vé hoàn chỉnh — kết thúc ở trạng thái `da_thanh_toan` (đã trả tiền xong) hoặc "đặt thành công, cam kết trả tiền tại quầy" (`giu_cho` không hạn) — cả hai đều là kết quả có giá trị, khác với việc chỉ dừng ở "giữ ghế" nửa chừng.
- **Luồng chính** (mục 3.4, mục 6, mục 9):
  1. Chọn 1 hoặc nhiều ghế trên sơ đồ (chưa khóa gì).
  2. Bấm "Cập nhật điểm đón trả" → chọn điểm đón (chỉ hiện văn phòng thuộc khu_vực đi) + điểm trả (văn phòng hoặc điểm dừng thuộc khu_vực đến, đứng sau điểm đón). Bước này chưa khóa gì, chưa cần đăng nhập.
  3. Bấm "Tiếp tục" (cần đăng nhập) → hệ thống khóa ghế trên đúng đoạn `[điểm đón, điểm trả)` trong 1 transaction (`SELECT ... FOR UPDATE` + kiểm tra overlap) → tạo `ve` trạng thái `giu_cho`, hạn giữ 10 phút. Ai bấm "Tiếp tục" trước thì giữ được ghế.
  4. Tới màn thanh toán: hiện từng ghế đã giữ — khách tích ghế muốn thanh toán (hoặc "Chọn tất cả"), có thể bấm ✕ để bỏ hẳn 1 ghế (ghế mở lại ngay). Ghế không được tích khi bấm "Thanh toán" coi như không đặt và được nhả. Hệ thống kiểm tra `ho_so_khach_hang.khoa_thanh_toan_tai_quay` (mục 9).
  5. Chọn **loại hình thanh toán** (`loai_hinh_thanh_toan`, mục 6) trong ô chọn — "Thanh toán tại quầy" hoặc "VNPay – VNPay QR" (= thanh toán ngay) — rồi bấm **"Thanh toán"**; chỉ áp dụng cho các ghế được tích.
- **Luồng rẽ nhánh**:
  - Tại bước 3: ghế đã bị người khác giữ (đoạn giao nhau — người bấm "Tiếp tục" trước thắng) → báo lỗi "ghế đã có người chọn" → quay về sơ đồ ghế đã làm mới, giữ nguyên các ghế còn trống khách đã chọn.
  - **Thoát giữa chừng ở màn thanh toán** (đóng cửa sổ): hiện hộp hỏi "Vé của bạn chưa hoàn thành. Bạn có đồng ý quay lại? Nếu muốn tiếp tục hoàn thành, hãy kiểm tra giỏ hàng." — chọn "Quay lại" thì ở nguyên màn thanh toán, chọn "Thoát" thì đóng cửa sổ nhưng **ghế vẫn được giữ** và đếm ngược tiếp trong **giỏ hàng** (biểu tượng giỏ trên thanh trên cùng, hiện ở mọi trang khách hàng); khách bấm "Tiếp tục" trong giỏ để quay lại đúng bước đã dở, hoặc "Xóa" để nhả ghế ngay. Hết hạn thì lượt đặt tự rời giỏ.
  - Tại bước 4: nếu `khoa_thanh_toan_tai_quay = true` (đã vi phạm no-show đủ ngưỡng) → chỉ hiển thị "Thanh toán ngay", ẩn "Thanh toán tại quầy" → bắt buộc đi nhánh A.
  - **Nhánh A — "Thanh toán ngay"** (từ bước 5):
    0. *Cổng thanh toán*: mặc định là **cổng giả lập tự làm để demo** (không có tiền thật; vẫn ký và kiểm tra chữ ký HMAC-SHA512, gọi IPN, đưa khách về trang kết quả đúng như VNPay). Chuyển sang VNPay sandbox thật chỉ cần đổi cấu hình `VNPAY_CHE_DO=sandbox` + mã đơn vị/khóa bí mật (biến môi trường). Ở chế độ sandbox, ngoài IPN hệ thống còn **tự hỏi VNPay kết quả giao dịch** (khi khách về trang kết quả, và định kỳ 30 giây cho các lượt đang chờ) để vẫn xác nhận được khi IPN không tới (VD merchant sandbox chưa khai báo được địa chỉ IPN); kết quả lấy từ phản hồi có chữ ký của VNPay, xử lý lặp lại nhiều lần vẫn an toàn.
    1. Hệ thống báo **"Đặt vé thành công — vui lòng thanh toán trong 5 phút"**: vé ở trạng thái chờ thanh toán (nằm trong giỏ hàng), hạn 5 phút tính từ lúc khách bấm "Thanh toán"; các ghế không được tích bị nhả ngay.
    2. Khi khách bấm **"Thanh toán VNPay"** (kể cả quay lại từ giỏ hàng trong hạn — mỗi lần có mã giao dịch mới nhưng cùng hạn), backend gọi API VNPay tạo giao dịch, trả về `payUrl` — khách được chuyển hướng sang thẳng trang thanh toán VNPay (không phải hệ thống nhà xe tự sinh QR), tại đó khách quét QR bằng app ngân hàng hoặc nhập thẻ trực tiếp.
    3. VNPay báo thành công qua webhook (kèm mã giao dịch, xác thực chữ ký) — xử lý ngay, không đợi hết hạn → vé chuyển `da_thanh_toan`, `phuong_thuc_thanh_toan = 'chuyen_khoan'`, lưu `ma_giao_dich_cong_thanh_toan` → **kết thúc UC** (dẫn sang UC-12 khi lên xe).
    4. VNPay báo thất bại/hủy (webhook), hoặc hết 5 phút không có tín hiệu gì → vé chuyển `het_han`, ghế/đoạn mở lại → **kết thúc UC**.
  - **Nhánh B — "Thanh toán tại quầy"** (từ bước 5):
    1. Hệ thống kiểm tra điều kiện đặt cọc **tính trên các ghế được tích để thanh toán** (không tính ghế đã bỏ/không tích; VD đặt 5 ghế nhưng chỉ tích 2 ghế mà tổng >600.000đ vẫn phải cọc 1 vé): 1 vé → không cọc; ≥2 vé và tổng giá trị ≤600.000đ → không cọc; ≥2 vé và tổng giá trị >600.000đ → bắt buộc thực hiện nhánh A (ngay bên trên) cho riêng `floor(số vé×50%)` vé trong lô — không hoàn tất trong 5 phút → **toàn bộ lô** (cùng `ma_dat_cho`) chuyển `het_han`, không chỉ phần cọc → **kết thúc UC**.
       - Khi phải cọc, **các vé trả VNPay là `số vé cọc` ghế đầu tiên theo thứ tự ghế** trong số ghế được tích (VD 4 ghế cần cọc 2 vé → 2 ghế đầu trả VNPay, 2 ghế sau trả tại quầy); các vé trả tại quầy chỉ được chốt khi phần cọc thanh toán xong, cùng chung hạn 5 phút.
    2. Qua được bước cọc (hoặc không cần cọc) → **coi như đặt vé thành công ngay** — giữ nguyên tới giờ khởi hành tại điểm đón, không có mốc chốt/hạn nào → **kết thúc UC** (dẫn sang UC-11 khi khách ra quầy trả tiền, hoặc UC-12 nếu đến giờ lên xe vẫn chưa ra quầy).
  - Tại bất kỳ bước nào trước khi hoàn tất thanh toán: khách tự hủy → xem UC-08.
- **Hậu điều kiện**: Vé `da_thanh_toan`, `het_han`, "đặt thành công chờ thanh toán tại quầy" (`giu_cho` không hạn), hoặc `da_huy` (nếu hủy).

### UC-08. Hủy giữ chỗ trước khi thanh toán

- **Actor**: Khách hàng (của chính mình) hoặc Nhân viên quầy vé (thay khách hotline chưa thanh toán).
- **Tiền điều kiện**: Vé đang ở trạng thái `giu_cho` (từ UC-05/09).
- **Luồng chính** (mục 7):
  1. Chọn "Hủy giữ chỗ".
  2. Hệ thống kiểm tra trạng thái vé và mốc chốt lên xe tại điểm đón.
- **Luồng rẽ nhánh**:
  - Vé đã `da_thanh_toan` → không cho hủy qua UC này, báo lỗi "vé đã thanh toán không thể hủy" → kết thúc (trừ khi chuyến đang "hoãn" trước giờ chạy — UC-41, hoặc đang gặp sự cố do lỗi nhà xe giữa đường — UC-41).
  - Vé đang `giu_cho` nhưng đã qua mốc chốt lên xe tại điểm đón → ẩn nút hủy, không cho hủy nữa → kết thúc (khách chỉ còn ra quầy trả tiền hoặc bị tính `khong_den`).
  - Vé đang `giu_cho` và còn trước mốc chốt → chuyển `da_huy`, ghế mở lại ngay, không mất gì → kết thúc.
  - Khách hủy được **riêng từng vé** trong trang Booking: các vé khác của cùng lượt đặt giữ nguyên. Ngoại lệ: vé trả VNPay của lượt đang chờ thanh toán không hủy lẻ (số tiền cổng đã tính cho cả nhóm) — khách hoàn tất hoặc hủy cả lượt trong giỏ hàng.
- **Hậu điều kiện**: Đoạn hành trình khả dụng lại cho khách khác (nếu hủy thành công).

### UC-09. Bán vé trực tiếp cho khách (tại quầy hoặc qua hotline) *(gộp từ UC-09 + UC-10 cũ)*

*Gộp UC-09 (tại quầy) và UC-10 (qua hotline) cũ: cùng nhân viên quầy vé, cùng mục tiêu bán vé trực tiếp cho khách, chỉ khác kênh — luồng cho từng kênh ghi bên dưới.*

- **Actor**: Nhân viên quầy vé.
- **Tiền điều kiện**: Đã đăng nhập, đang ở đúng văn phòng phụ trách; khách có mặt trực tiếp tại quầy.
- **Luồng chính** (mục 8.4 điểm 1):
  1. Khách yêu cầu mua vé tại quầy.
  2. Tìm chuyến theo điểm đi/đến/ngày.
  3. Chọn chuyến, chọn ghế trên sơ đồ.
  4. Nhập tên + SĐT khách vãng lai (hoặc tra theo tài khoản nếu khách đã có).
  5. Chọn điểm đón + điểm trả cụ thể.
  6. Hỏi khách trả bằng tiền mặt hay chuyển khoản — thu tiền, vé chuyển `da_thanh_toan` ngay (`loai_hinh_thanh_toan = 'thanh_toan_tai_quay'`, `phuong_thuc_thanh_toan` ghi đúng lựa chọn). Chuyển khoản: khách quét mã QR tài khoản ngân hàng của nhà xe (ngoài hệ thống), nhân viên kiểm tra tài khoản đã nhận đủ rồi xác nhận (chốt 08/12/2026, bỏ QR VNPay tại quầy).
  7. In vé cứng, đưa cho khách (dẫn sang UC-12 khi khách lên xe).
- **Hậu điều kiện**: Vé `da_thanh_toan`, khách cầm vé cứng ngay.

#### Nhánh kèm theo — trước đây là UC-10 (Bán vé qua hotline)

- **Actor**: Nhân viên quầy vé.
- **Tiền điều kiện**: Đã đăng nhập; khách gọi điện đặt vé, không có mặt trực tiếp.
- **Luồng chính** (mục 8.4 điểm 2):
  1. Nhận cuộc gọi từ khách.
  2. Chuyển sang chế độ "Đặt qua hotline", tìm chuyến theo điểm đi (khu vực bất kỳ) / điểm đến / ngày.
  3. Chọn chuyến, chọn ghế trên sơ đồ.
  4. Nhập tên + SĐT khách.
  5. Chọn văn phòng đón (văn phòng bất kỳ trên chuyến, thuộc khu vực điểm đi — khách sẽ ra đó trả tiền, nhận vé) + điểm trả cụ thể.
  6. Giữ chỗ: vé tạo `giu_cho`, `loai_hinh_thanh_toan = 'thanh_toan_tai_quay'`, `phuong_thuc_thanh_toan` để trống (chọn lúc UC-11 khi thực sự thu tiền) → dẫn sang UC-11.
- **Quy tắc (chốt 08/12/2026)**: hotline **chỉ giữ chỗ, mọi vé thanh toán tại quầy** — không gửi link VNPay, không đặt cọc, không giới hạn số vé hay tổng tiền trong hệ thống. Cho khách đặt 1 hay nhiều vé là do nhân viên quyết định theo nghiệp vụ bên ngoài (VD khách quen, gọi xác nhận lại).
- **Hậu điều kiện**: Vé `giu_cho`, khách chưa cầm vé cứng; người tiếp nhận ghi là nhân viên đã đặt, kể cả khi văn phòng đón là văn phòng khác.

### UC-11. In vé cứng cho khách đặt online/hotline

- **Actor**: Nhân viên quầy vé.
- **Tiền điều kiện**: Vé đang `giu_cho` (từ UC-05 nhánh B hoặc UC-09, chưa thanh toán) hoặc `da_thanh_toan` (từ UC-05 nhánh A). Với vé `giu_cho`: chuyến chưa `hoan_thanh`/`da_huy` — **không chặn theo giờ khởi hành** (kể cả chuyến trễ/hoãn), chỉ hết thu được khi xe rời điểm đón và phụ xe tích khách không đến.
- **Luồng chính** (mục 8.1 điểm 5, mục 8.4 điểm 3):
  1. Khách ra đúng văn phòng điểm đón đã chọn, cung cấp mã đặt chỗ hoặc SĐT. Chỉ nhân viên văn phòng điểm đón mới thu tiền / in được vé (văn phòng khác chỉ xem).
  2. Nhân viên tra cứu vé.
  3. Xác minh đúng người (đối chiếu tên/SĐT).
  4. Kiểm tra trạng thái vé.
  5. In vé cứng, đưa cho khách.
- **Luồng rẽ nhánh**:
  - Tại bước 2: không tìm thấy → xác minh lại thông tin → kết thúc/thử lại.
  - Tại bước 4: vé đang `giu_cho` → hỏi khách trả bằng tiền mặt hay chuyển khoản (quét QR tài khoản nhà xe ngoài hệ thống, nhân viên kiểm tra đã nhận đủ), thu tiền → ghi nhận `phuong_thuc_thanh_toan` tương ứng → chuyển `da_thanh_toan` → sang bước 5. Lượt khách đang trả VNPay trực tuyến thì quầy không thu.
  - Tại bước 4: vé đã `da_thanh_toan` → sang thẳng bước 5.
  - Tại bước 4: vé đã `het_han`/`khong_den` → báo khách vé không còn hiệu lực, không thể lấy → kết thúc (khách phải đặt lại từ đầu).
- **Hậu điều kiện**: Khách cầm vé cứng, đủ điều kiện lên xe (UC-12).

### UC-12. Xác nhận khách lên xe *(gồm cơ chế UC-14 cũ)*

*Khách không lên xe bị ghi "không đến" khi phụ xe xác nhận lúc rời điểm (thay cơ chế tự động UC-14 cũ, ghi ở cuối mục này và mục 9).*

- **Actor**: Phụ xe.
- **Tiền điều kiện**: Chuyến `dang_chay`, vé `da_thanh_toan`.
- **Luồng chính** (mục 8.2 điểm 1, 3):
  1. Hệ thống hiển thị danh sách khách cần lên tại điểm hiện tại.
  2. Khách xuất trình vé cứng.
  3. Phụ xe tìm đúng dòng khớp (số ghế/họ tên, hoặc tra thêm mã vé nếu trùng tên).
  4. Bấm xác nhận.
- **Luồng rẽ nhánh**:
  - Tại bước 3: không tìm thấy/vé không hợp lệ (VD vé của chuyến khác) → từ chối, báo lỗi → kết thúc.
  - Tại bước 4: hợp lệ → hệ thống đánh dấu `da_len_xe`.
- **Hậu điều kiện**: Vé `da_len_xe`, sẵn sàng cho UC-13.

#### Nhánh kèm theo — trước đây là UC-14 (Đánh dấu khách không đến)

- **Actor**: Phụ xe (không còn job tự động theo giờ — chốt 27/11/2026).
- **Tiền điều kiện**: Xe đang dừng ở điểm đón, còn vé chưa `da_len_xe` tại điểm đó. Ở điểm dọc đường phải đã tới giờ đón dự kiến.
- **Luồng chính** (mục 8.2 điểm 6, mục 9):
  1. Phụ xe bấm "Bắt đầu di chuyển"; hệ thống liệt kê khách chưa lên.
  2. Phụ xe tích xác nhận từng người không đến, rồi xác nhận đi.
  3. Vé của họ (`da_thanh_toan`, hoặc `giu_cho` trả tại quầy chưa trả) chuyển `khong_den`; ghi 1 lần vi phạm cho khách có tài khoản và báo khách.
- **Luồng rẽ nhánh**:
  - Phụ xe chọn "Ở lại xử lý tiếp" → không ai bị tính.
  - Tích nhầm / khách đuổi kịp, xe chưa tới điểm kế tiếp → phụ xe hoàn tác (chỉ vé đã trả tiền): vé `da_len_xe`, gỡ vi phạm.
- **Hậu điều kiện**: Vé `khong_den`; bộ đếm vi phạm no-show cập nhật.

### UC-13. Xác nhận khách xuống xe

- **Actor**: Phụ xe.
- **Tiền điều kiện**: Vé `da_len_xe`, xe tới đúng điểm trả của vé đó.
- **Luồng chính** (mục 8.2 điểm 4):
  1. Khách xuống đúng điểm trả.
  2. Phụ xe chủ động xác nhận trên hệ thống (không chỉ nhắc miệng).
  3. Hệ thống đánh dấu `da_xuong_xe`.
- **Hậu điều kiện**: Vé `da_xuong_xe` — kết thúc vòng đời vé.

### UC-15. Cập nhật hành trình chuyến (xuất phát, đến điểm) *(gộp từ UC-15 + UC-16 cũ)*

*Gộp UC-15 (xác nhận xuất phát) và UC-16 (xác nhận đến điểm) cũ: cùng phụ xe, cùng mục tiêu báo mốc chạy của chuyến — xuất phát là mốc đầu, mỗi lần tới điểm là mốc tiếp theo.*

- **Actor**: Phụ xe.
- **Tiền điều kiện**: Chuyến `chua_khoi_hanh`, tới giờ khởi hành tại điểm đầu tuyến (bến mở từ 15 phút trước để cho khách lên xe/chất hàng).
- **Luồng chính** (mục 8.2 điểm 2):
  1. Phụ xe bấm "Bắt đầu di chuyển" tại điểm đầu tuyến — đây cũng là xác nhận xuất phát, không có nút "Xuất phát" riêng; chỉ được từ đúng giờ khởi hành, khi chuyến không đang hoãn, xe không còn bận ở chuyến khác và không có báo xe hỏng chưa đóng (cảnh báo nếu còn hàng chưa chất; còn khách chưa lên thì phụ xe tích xác nhận từng người không đến — UC-12 nhánh kèm theo).
  2. Chuyến chuyển `dang_chay`, xe vào pha đang di chuyển tới điểm kế tiếp.
- **Hậu điều kiện**: Chuyến `dang_chay`.

#### Nhánh kèm theo — trước đây là UC-16 (Xác nhận đến điểm (trung gian/cuối cùng))

- **Actor**: Phụ xe.
- **Tiền điều kiện**: Chuyến `dang_chay`, xe vừa tới 1 điểm dừng trên tuyến.
- **Luồng chính** (mục 8.2 điểm 5, 8):
  1. Phụ xe xác nhận đã đến điểm hiện tại (xe phải đang ở pha di chuyển — đã bấm "Bắt đầu di chuyển" ở điểm trước).
  2. Hệ thống ghi giờ thực tế, cập nhật ETA cho khách chờ ở các điểm phía sau (WebSocket).
  3. Hệ thống kích hoạt đúng danh sách lên/xuống của điểm đó (UC-12/UC-13).
- **Luồng rẽ nhánh**:
  - Điểm này là điểm cuối cùng của tuyến → chuyến chuyển `hoan_thanh` → kết thúc.
  - Điểm này là điểm trung gian → kết thúc (1 lần thực hiện UC này); khi xe tới điểm kế tiếp, thực hiện lại UC này 1 lần nữa.
  - Xác nhận đến điểm **không** đánh dấu ai là không đến. Khi rời điểm ("Bắt đầu di chuyển"): ở điểm đón dọc đường còn khách chưa lên thì **chưa được rời trước giờ đón dự kiến**; khách chưa lên phải được tích xác nhận (UC-12 nhánh kèm theo).
- **Hậu điều kiện**: Giờ tới được ghi nhận; `hoan_thanh` nếu là điểm cuối.

### UC-17. Báo sự cố giữa đường

- **Actor**: Phụ xe (nhận thông tin bằng lời từ Tài xế — actor phụ, không thao tác hệ thống).
- **Tiền điều kiện**: Chuyến `dang_chay`, phát sinh sự cố khiến **xe không tự đi tiếp được** (hỏng nặng, tai nạn, thiên tai/sạt lở chặn đường...). Hỏng nhẹ tự sửa được tại chỗ thì **không** dùng UC này — phụ xe sửa xong đi tiếp, có thể "Báo trễ" (chỉ báo khách + điều độ viên, không đổi trạng thái chuyến) — chốt 30/11/2026.
- **Luồng chính** (mục 8.2 điểm 7):
  1. Phụ xe nhập thông tin sự cố (theo mô tả của tài xế) và **giờ xe dừng** (mặc định lúc báo, chỉnh lùi được, không sớm hơn lúc xuất phát).
  2. Chọn **nguyên nhân**: `loi_nha_xe` (hỏng xe, thủng lốp, tai nạn do nhà xe gây ra) hoặc `loi_khach_quan` (thiên tai, sạt lở, sự cố ngoại cảnh không do nhà xe) — quyết định quyền hoàn tiền của khách sau này (mục 3.3/4/7).
  3. Chuyến chuyển `gap_su_co`, lưu `loai_su_co` tương ứng.
  4. Điều độ viên nhận cảnh báo ngay. Sự cố được ghi vào **diễn biến** của chuyến (mục 8.2 điểm 7c).
- **Luồng rẽ nhánh — xe hỏng trước giờ chạy** (chuyến còn `chua_khoi_hanh`, mục 8.2 điểm 7b, chốt 29/11/2026):
  1. Phụ xe bấm "Báo xe hỏng, chưa chạy được", mô tả tình trạng (theo lời tài xế).
  2. Hệ thống ghi nhận (chuyến vẫn `chua_khoi_hanh`, không tự hoãn), báo điều độ viên phụ trách tuyến; chuyến chưa xuất phát được trong lúc báo còn mở. Báo xe hỏng **không mở quyền hủy nhận hoàn** cho khách — chỉ khi điều độ viên báo hoãn (UC-41); không tính mốc 2 tiếng như sự cố giữa đường.
  3. Xe sửa xong ngay → phụ xe bấm "Xe đã sửa xong", điều độ viên được báo. Nếu không → điều độ viên chọn: cho xe khác chạy thay (UC-20), báo hoãn (kèm lý do), hoặc xác nhận xe vẫn chạy được.
  4. Phụ xe nhận thông báo và thấy quyết định trong "Diễn biến xử lý".
- **Hậu điều kiện**: Chuyến `gap_su_co` kèm phân loại nguyên nhân, dẫn sang UC-19 (nhánh trước giờ chạy: chuyến vẫn `chua_khoi_hanh`, dẫn sang UC-20 hoặc chạy bình thường).

### UC-18. Thiết lập lịch chạy định kỳ (theo cặp chiều đi + chiều về)

- **Actor**: Quản lý.
- **Tiền điều kiện**: Tuyến đã tồn tại (UC-31), có thời gian chạy giữa các điểm dừng, `loai_xe` cần dùng đã tồn tại (UC-32). **Không cần có giá vé** — lập lịch trước, cấu hình giá sau đều được (giá chỉ cần đủ khi sinh chuyến, UC-47).
- **Luồng chính** (mục 8.7 điểm 1b, mục 3.5):
  1. Chọn 1 tuyến có sẵn.
  2. Chọn loại xe dự kiến — **dùng chung cho cả chiều đi và chiều về**.
  3. Nhập giờ khởi hành của **chiều đi** và của **chiều về**. Form hiện ngay xe tới nơi lúc mấy giờ và chuyến về chạy cùng ngày hay sau chuyến đi mấy ngày.
  3b. Nhập **hệ số giá** của cặp (mặc định 1 = bán đúng giá gốc của bộ giá). Form xem trước giá bán từng chặng theo bộ giá hiện tại và cảnh báo hệ số khác thường (dưới 0,5 hoặc trên 3). Hệ số được **chốt vào từng chuyến lúc sinh chuyến** (UC-47).
  4. Xác nhận tạo → hệ thống kiểm tra từng chiều không trùng lịch có sẵn (cùng tuyến, chiều, giờ, loại xe) rồi lưu **cả 2 lịch cùng lúc** (`dang_ap_dung = true`) kèm số ngày lệch của chiều về. **Chưa sinh chuyến nào** — việc đó là UC-47.
- **Luồng rẽ nhánh**:
  - Tại bước 4: tuyến chưa có thời gian chạy, hoặc 1 trong 2 chiều trùng với lịch đã có → chặn, báo lý do, **không tạo lịch nào cả** → kết thúc.
  - Quản lý **ngừng áp dụng** (hoặc bật lại) 1 cặp (`dang_ap_dung = false` cho cả 2 lịch) → chỉ ngừng sinh chuyến mới, các chuyến đã sinh sẵn trước đó (có thể đã bán vé) giữ nguyên, không bị hủy.
  - Quản lý **sửa** giờ của 1 chiều hoặc loại xe của cả cặp: chỉ được khi cặp **chưa từng sinh chuyến nào** (kể cả chuyến của chiều kia); đã sinh chuyến → chặn, báo "hãy ngừng áp dụng cặp này rồi tạo cặp mới" (mục 3.5). Số ngày lệch tự tính lại theo giờ mới. Không bao giờ đổi được tuyến của 1 cặp.
  - Quản lý **đổi hệ số giá** của cặp: **luôn được**, kể cả khi cặp đã sinh chuyến, vì chuyến đã sinh giữ hệ số cũ — hệ số mới chỉ áp dụng cho chuyến sinh sau đó (muốn đổi giá chuyến đã sinh thì xóa các chuyến chưa gán xe/chưa có vé, UC-48, rồi sinh lại).
  - Quản lý **xóa** cả cặp: chỉ được khi chưa sinh chuyến nào; đã sinh chuyến → chặn, gợi ý ngừng áp dụng thay vì xóa.
- **Hậu điều kiện**: Có cặp lịch chạy đang áp dụng, sẵn sàng để sinh chuyến (UC-47).

### UC-47. Sinh chuyến từ lịch chạy định kỳ (cả cặp, chọn khoảng ngày)

- **Actor**: Quản lý.
- **Tiền điều kiện**: Có cặp lịch chạy đang `dang_ap_dung` (UC-18); tuyến đã có bộ giá vé, và các ngày khởi hành của chuyến sắp sinh (cả chuyến về lệch ngày) nằm trong khoảng ngày của các bộ giá (UC-33).
- **Luồng chính** (mục 8.7 điểm 1b, mục 3.5):
  1. Chọn 1 tuyến, bấm "Sinh chuyến"; tick chọn các cặp lịch cần sinh (mặc định chọn hết các cặp đang áp dụng).
  2. Chọn **ngày bắt đầu** và **ngày kết thúc** chung của khoảng cần sinh (không chọn ngày quá khứ; tối đa 180 ngày mỗi lần).
  3. Xác nhận → hệ thống, với mỗi cặp và mỗi ngày D trong khoảng, tạo chuyến chiều đi vào ngày D và chuyến chiều về vào ngày D cộng số ngày lệch của cặp; mỗi chuyến có `tuyen_id`/`chieu`/`gio_khoi_hanh`/`loai_xe_id` copy từ lịch, **chưa gán `xe_id`**, và tự sinh **mã chuyến** (mục 3.6). Chuyến (lịch, ngày) đã có thì **bỏ qua**. Tất cả trong 1 giao dịch.
  4. Hệ thống báo kết quả: số chuyến đi và số chuyến về mới sinh, số chuyến đã có sẵn bị bỏ qua, số ngày bị bỏ vì chuyến đi đã quá giờ.
- **Luồng rẽ nhánh**:
  - Tại bước 1: không tick cặp nào → chặn, báo chọn ít nhất 1 cặp. Khoảng ngày vượt ngoài các bộ giá của tuyến → hệ thống chặn, nêu ngày muộn nhất sinh được cho cặp đó ("chỉ sinh được đến ngày …", đã trừ độ lệch chuyến về) hoặc ngày bắt đầu của bộ giá đầu tiên, và không chuyến nào được tạo. Giao diện đã giới hạn sẵn ô chọn ngày theo các cặp đang tick (đặt mặc định đến mốc tối đa nếu 1 tuần sau vượt mốc) và ghi "sinh đến …" cạnh từng cặp; cặp của tuyến chưa có bộ giá thì không tick được. Trang Lịch chạy còn khóa nút "Sinh chuyến" kèm cảnh báo khi bộ giá hiện hành của tuyến còn thiếu chặng.
  - Tại bước 2: ngày bắt đầu sau ngày kết thúc, có ngày quá khứ, hoặc khoảng dài hơn 180 ngày → chặn, báo lý do.
  - Tại bước 3: cặp đã ngừng áp dụng → chặn, báo "hãy bật lại cặp lịch trước khi sinh chuyến" (cặp đã ngừng không tick được trên giao diện).
  - Ngày có chuyến đi **đã quá giờ hiện tại** (VD sinh lúc 10h cho lịch đi 5h hôm nay) → bỏ cả ngày đó, không sinh chuyến đi lẫn chuyến về kèm theo, rồi báo số ngày bị bỏ.
  - Bấm lại cho khoảng ngày chồng lấn với lần trước → an toàn, chỉ sinh các chuyến còn thiếu, không tạo trùng.
- **Hậu điều kiện**: Các chuyến mới sẵn sàng cho khách tìm kiếm và đặt vé (UC-04/05) dù chưa gán xe cụ thể, và cho điều độ viên gán xe (UC-44).

### UC-48. Quản lý chuyến đã sinh (xem, sửa giờ, xóa)

- **Actor**: Quản lý.
- **Tiền điều kiện**: Đã có chuyến sinh từ UC-47.
- **Luồng chính** (mục 8.7 điểm 1b, mục 3.5):
  1. Mở danh sách chuyến, lọc theo tuyến/chiều/khoảng ngày/trạng thái, tìm theo mã chuyến; xem chuyến nhóm theo ngày, kèm trạng thái, xe (nếu đã gán), số vé.
  2. Chọn 1 chuyến → xem chi tiết (cửa sổ lớn): mã chuyến, loại xe, xe, số vé đang giữ/đã bán, hệ số giá chuyến, **sơ đồ ghế kèm giá từng ghế** (chọn chặng để xem giá theo chặng; ghế tô màu theo trạng thái trống / đang giữ chỗ / có vé; bấm 1 ghế xem hệ số, giá ở mọi chặng và các vé đang giữ ghế đó), **giá vé từng chặng** (bộ giá áp dụng cho ngày khởi hành của chuyến × hệ số giá của chuyến; nếu các ghế khác giá nhau thì mỗi chặng ghi khoảng giá thấp nhất – cao nhất kèm danh sách ghế theo từng hệ số ghế đã chốt vào chuyến; chuyến về đọc chặng theo chiều về; ngày đó chưa có bộ giá đầy đủ thì báo rõ khách không thấy chuyến), lộ trình kèm giờ đến từng điểm.
  3. Nếu chuyến còn "sạch" (chưa gán xe, chưa khởi hành, chưa có vé giữ chỗ/đã thanh toán): **sửa giờ khởi hành** hoặc **xóa chuyến**.
  4. Sửa giờ: nhập giờ mới → hệ thống **giữ nguyên ngày**, chỉ đổi giờ, rồi lưu.
- **Luồng rẽ nhánh**:
  - Tại bước 3: chuyến đã gán xe / đã khởi hành / đã có vé → không cho sửa/xóa, **nói rõ lý do** (không ẩn nút); việc của chuyến đã gán xe hay đã có khách thuộc điều độ viên và quy trình hoàn tiền.
  - Tại bước 4: giờ mới đã qua, hoặc trùng loại xe + trùng giờ xuất phát với chuyến khác cùng ngày → chặn, báo lý do.
  - Muốn chuyến sang **ngày khác** → xóa chuyến rồi sinh lại từ lịch (UC-47), không sửa ngày.
- **Hậu điều kiện**: Danh sách chuyến phản ánh đúng giờ/số lượng mới; mã chuyến được cập nhật theo giờ mới (mục 3.6) — riêng hoãn chuyến không đổi giờ chạy nên không đổi mã.

### UC-49. Quản lý hồ sơ nhân sự vận hành (tài xế/phụ xe) *(gồm cơ chế UC-50 cũ)*

*Cơ chế tự nhắc giấy tờ sắp hết hạn (UC-50 cũ) đi kèm hồ sơ nên ghi bên dưới.*

- **Actor**: Quản lý nhân sự (`quan_ly` không còn làm (chốt 6/11/2026)).
- **Tiền điều kiện**: Không cần tài khoản — hồ sơ tạo trước; phụ xe cần đăng nhập thì tạo tài khoản sau ở UC-36 từ hồ sơ này. Tài xế không có tài khoản (mục 3.2).
- **Luồng chính** (mục 8.9 điểm 5, mục 3.2):
  1. Chọn "Thêm hồ sơ", hoặc chọn 1 hồ sơ có sẵn để sửa.
  2. Nhập họ tên, số điện thoại, chức danh (`tai_xe`/`phu_xe`), số CCCD, ngày sinh, ngày vào làm; hồ sơ **tạo trước**, không gắn tài khoản — phụ xe cần đăng nhập thì tài khoản được tạo **sau** ở UC-36, chọn hồ sơ này (họ tên, số điện thoại của tài khoản lấy từ hồ sơ).
  3. Nhập/cập nhật giấy tờ: bằng lái và giấy khám sức khỏe — mỗi giấy tờ gồm số, hạng (chỉ bằng lái), ngày cấp, ngày hết hạn.
  4. Hệ thống kiểm tra, lưu hồ sơ, **tự cấp mã nhân viên** nếu là tài xế (`TX0001`...; phụ xe dùng mã của tài khoản, nên hồ sơ phụ xe chưa có tài khoản thì chưa có mã, mục 2) và ghi nhật ký thao tác (UC-52).
- **Luồng rẽ nhánh**:
  - Tại bước 2: trùng số CCCD hoặc số điện thoại với hồ sơ khác (kể cả hồ sơ đã nghỉ việc) → chặn, báo rõ trùng với ai.
  - Phụ xe đã có tài khoản: họ tên và số điện thoại **chỉ sửa ở hồ sơ**, tự đồng bộ sang tài khoản; phụ xe không tự sửa được hai thông tin này ở "Tài khoản của tôi".
  - Tại bước 3: hồ sơ `tai_xe` chưa có bằng lái → chặn, báo "tài xế bắt buộc có thông tin bằng lái".
  - Tại bước 3: ngày hết hạn đã qua → **vẫn cho lưu** (cập nhật hồ sơ cũ), hệ thống hiển thị cờ "đã hết hạn" — UC-49 sẽ nhắc ngay ở lần quét kế tiếp.
  - Tại bước 3: gia hạn giấy tờ (nhập ngày hết hạn mới) → hệ thống xóa cờ đã cảnh báo, chu kỳ nhắc bắt đầu lại từ đầu.
  - Không có thao tác xóa hồ sơ, không đổi chức danh sau khi tạo; nhân sự thôi việc dùng UC-51.
- **Hậu điều kiện**: Hồ sơ đầy đủ và có mã nhân viên; nhân sự đang làm việc có thể được `quan_ly` đưa vào biên chế xe (UC-35).

#### Nhánh kèm theo — trước đây là UC-50 (Tự động cảnh báo giấy tờ nhân sự vận hành sắp hết hạn/đã hết hạn)

- **Actor**: Hệ thống (job định kỳ — không phải actor người dùng thao tác trực tiếp).
- **Tiền điều kiện**: Hồ sơ nhân sự `dang_lam` có giấy tờ với ngày hết hạn còn ≤ 30 ngày (ngưỡng do `quan_ly` cấu hình, mục 8.7 điểm 3) hoặc đã qua.
- **Luồng chính** (mục 8.9 điểm 5):
  1. Job quét giấy tờ của toàn bộ nhân sự đang làm việc, mỗi ngày 1 lần.
  2. Giấy tờ còn ≤ 30 ngày mà chưa có cờ "đã cảnh báo sắp hết hạn" → bật cờ, gửi thông báo tới mọi tài khoản `quan_ly_nhan_su` đang hoạt động (nêu họ tên, loại giấy tờ, ngày hết hạn).
  3. Giấy tờ đã qua ngày hết hạn mà chưa có cờ "đã cảnh báo hết hạn" → bật cờ, gửi thông báo mức khẩn tới cùng nhóm người nhận.
- **Luồng rẽ nhánh**:
  - Không có tài khoản `quan_ly_nhan_su` nào đang hoạt động → gửi cho `quan_ly`.
  - Nhân sự đã `da_nghi_viec` → bỏ qua.
  - Giấy tờ được gia hạn (UC-49) → 2 cờ được xóa, giấy tờ quay lại chu kỳ cảnh báo từ đầu.
  - Không có nhánh nào tự khóa tài khoản, tự gỡ biên chế hay chặn gán xe — cả 2 mốc chỉ **nhắc con người xử lý** (cùng nguyên tắc UC-25).
- **Hậu điều kiện**: Người quản lý nhân sự nhận được nhắc; giấy tờ có cờ tương ứng. Hồ sơ và biên chế giữ nguyên, chờ xử lý thủ công (UC-49).

### UC-51. Cho nghỉ việc nhân sự vận hành

- **Actor**: Quản lý nhân sự (`quan_ly` không còn làm (chốt 6/11/2026)).
- **Tiền điều kiện**: Hồ sơ đang `dang_lam`. Chỉ áp dụng cho nhân sự vận hành (tài xế, phụ xe); tài khoản quầy vé/gửi hàng/điều độ viên nghỉ việc thì dùng UC-37 (khóa tài khoản).
- **Luồng chính** (mục 8.9 điểm 6, mục 3.2):
  1. Tìm và chọn hồ sơ cần cho nghỉ việc (theo mã nhân viên, họ tên hoặc số điện thoại), nhập ngày nghỉ và lý do. Ngày nghỉ mặc định là hôm nay, **không được ở tương lai** và không được trước ngày vào làm; lý do **bắt buộc**.
  2. Hệ thống liệt kê các dòng biên chế `xe_nhan_su` mà người này đang thuộc, kèm xe nào sẽ **thiếu người** sau khi họ nghỉ (so với quy tắc 2 tài xế + ≥1 phụ xe cố định mỗi xe).
  3. Người thao tác xem cảnh báo và xác nhận.
  4. Hệ thống: đặt hồ sơ `da_nghi_viec` (kèm ngày, lý do); nếu là phụ xe thì khóa tài khoản (đặt `dang_hoat_dong = false`, như UC-37); chuyển mọi dòng `xe_nhan_su` của người này sang `tam_nghi` để hệ thống ngừng suy ra chuyến cho họ ngay.
  5. Hệ thống gửi thông báo tới `quan_ly` (để gỡ hẳn/biên chế người mới, UC-35) và tới các điều độ viên (để dùng nguồn dự phòng tạm thời, mục 3.2), nêu rõ xe nào đang thiếu tài xế/phụ xe.
  6. Ghi nhật ký thao tác (UC-52).
- **Luồng rẽ nhánh**:
  - Tại bước 1: hồ sơ đã `da_nghi_viec` rồi → chặn, báo "hồ sơ này đã nghỉ việc" → kết thúc.
  - Tại bước 1: xe mà người này thuộc biên chế đang có chuyến `dang_chay` **hoặc `gap_su_co`** → chặn, báo "chờ chuyến kết thúc / xử lý xong sự cố rồi thực hiện lại" → kết thúc. (Chuyến `gap_su_co` vẫn có thể quay lại `dang_chay` và xe vẫn ở ngoài đường nên cũng chặn — chốt 5/11/2026.) "Xe của chuyến" là xe **thực tế** đang chạy (`xe_thuc_te_id` nếu đã đổi xe, ngược lại `xe_id`): người của xe thay thế bị chặn, người của xe gốc đã được thay thì không.
  - Tại bước 2: xe chỉ bị coi là **thiếu người** khi biên chế **cố định** đang hoạt động của xe, không tính người này, còn dưới 2 tài xế hoặc không còn phụ xe nào. Chỉ xét **chức danh của chính người nghỉ** (tài xế nghỉ → xét thiếu tài xế; phụ xe nghỉ → xét thiếu phụ xe) để không nhắc lại chỗ vốn đã thiếu từ trước. Phụ xe chỉ được tính khi hồ sơ còn `dang_lam` và tài khoản còn hoạt động. Dòng biên chế tạm thời của người này vẫn chuyển sang `tam_nghi` nhưng không tạo cảnh báo thiếu người.
  - Tại bước 2: người này không thuộc biên chế xe nào → bỏ qua bước 2 và bước 5, chuyển thẳng sang bước 4 (không khóa thêm gì nếu là tài xế).
  - Hệ thống **không xóa cứng** hồ sơ và **không tự gỡ** dòng biên chế cố định — việc gỡ hẳn và biên chế người mới thuộc `quan_ly` (UC-35, mục 8.7), giữ đúng ranh giới ở mục 8.9.
- **Hậu điều kiện**: Hồ sơ `da_nghi_viec` (giữ lịch sử); tài khoản phụ xe (nếu có) không đăng nhập được; các xe bị ảnh hưởng đã được báo cho `quan_ly` và điều độ viên.

### UC-52. Xem nhật ký thao tác

- **Actor**: Quản lý nhân sự (chỉ thấy các dòng do chính mình thực hiện), hoặc Quản lý (thấy toàn bộ).
- **Luồng chính** (mục 8.9 điểm 7):
  1. Mở màn hình nhật ký.
  2. Lọc theo khoảng thời gian, loại hành động (tạo/khóa/mở khóa tài khoản, tạo/sửa hồ sơ, cho nghỉ việc, …), đối tượng bị tác động; riêng `quan_ly` lọc thêm được theo người thực hiện.
  3. Hệ thống hiển thị danh sách (người thực hiện và đối tượng ghi kèm mã nhân viên), dòng mới nhất trước, chia trang (mặc định 50 dòng mỗi lần, tối đa 200). Ngày lọc tính theo **giờ Việt Nam**. `quan_ly` thấy cả dòng của nhóm chức năng khác ghi vào `nhat_ky_admin` (nhật ký dùng chung); đối tượng mà hệ thống không tra được tên (loại khác người / hồ sơ nhân sự) hiện **loại đối tượng + 8 ký tự đầu của id**, hành động lạ hiện nguyên giá trị (chốt 5/11/2026).
- **Luồng rẽ nhánh**: Nhật ký **chỉ xem** — không có thao tác sửa hay xóa dòng nào (bảng chỉ thêm mới).
- **Hậu điều kiện**: Không thay đổi dữ liệu.

### UC-53. Xem và sửa thông tin cá nhân

- **Actor**: Khách hàng (đã đăng nhập).
- **Tiền điều kiện**: Đã đăng nhập (UC-02).
- **Luồng chính** (mục 2.1 điểm 6):
  1. Chọn "Tài khoản của tôi" ở thanh trên → hệ thống mở cửa sổ hiển thị họ tên, SĐT, email, vai trò, ngày tham gia.
  2. Bấm biểu tượng bút cạnh họ tên hoặc SĐT → nhập giá trị mới.
  3. Hệ thống kiểm tra và lưu.
- **Luồng rẽ nhánh**:
  - Tại bước 3: họ tên để trống → báo lỗi → nhập lại.
  - Tại bước 3: SĐT không hợp lệ → báo lỗi → nhập lại. SĐT hợp lệ là số di động 10 chữ số (đầu 03/05/07/08/09) hoặc số bàn 11 chữ số (đầu 02); hệ thống bỏ khoảng trắng, dấu chấm, gạch ngang, ngoặc và đổi đầu `+84`/`84` thành `0` trước khi kiểm tra và lưu. Cùng quy tắc này áp dụng lúc đăng ký (UC-01).
  - Email và vai trò **không sửa được** (email là định danh đăng nhập, mục 2.1).
- **Hậu điều kiện**: Thông tin mới được lưu (SĐT luôn ở dạng bắt đầu bằng `0`); email, vai trò, mật khẩu không đổi.

### UC-44. Gán xe cho chuyến *(gồm cơ chế UC-45 cũ)*

*Khi tới giờ chạy mà chưa gán được xe, hệ thống tự chuyển chuyến sang "đang hoãn" (cơ chế UC-45 cũ, ghi bên dưới).*

- **Actor**: Điều độ viên.
- **Tiền điều kiện**: Chu trình (chuyến đi + chuyến về của cùng một chu kỳ, chung `chu_trinh_id`) thuộc **tuyến mình được `quan_ly` phân công**, còn chuyến `chua_khoi_hanh`, `xe_id` đang `NULL` (chưa gán) hoặc muốn đổi sang xe khác. **Chỉ điều độ viên** gán / đổi xe — quản lý **không làm thay** (chốt 29/11/2026): quản lý giám sát ở trang Chuyến của mình và bấm **"Nhắc điều độ viên phụ trách"** (mục 8.7 điểm 1e); tuyến chưa có ai phụ trách thì quản lý phân công điều độ viên trước.
- **Lưu ý về nhân sự**: điều độ viên **chỉ chọn xe, không phân tài xế/phụ xe** — mỗi xe đã có biên chế cố định sẵn (`xe_nhan_su`, do `quan_ly` quản lý ở UC-35, mục 3.2), nên chọn xe nào là tự khắc biết nhân sự của chuyến đó, suy ra live tại thời điểm truy vấn.
- **Luồng chính** (mục 8.6 điểm 1, mục 3.2, mục 3.3, mục 3.5):
  1. Xem danh sách chu trình đã sinh sẵn từ lịch chạy định kỳ của các tuyến mình phụ trách, khởi hành trong **cửa sổ 3 ngày tới** (chọn được 3, 5 hoặc 7 ngày; gán xa hơn cửa sổ vẫn được). Tìm theo mã chuyến, biển số, tuyến, điểm, loại xe (không cần gõ dấu); lọc theo tuyến, loại xe, ngày khởi hành và tình trạng. Mục "Cần chú ý" nhắc chu trình còn ≤48 tiếng mà chưa gán xe (khẩn khi còn ≤6 tiếng).
  2. Chọn 1 chu trình cần gán xe.
  3. Hệ thống liệt kê xe đủ điều kiện: đúng tuyến cố định của xe (hoặc xe dự phòng), đang/sẽ có mặt đúng điểm khởi hành đúng giờ, không trùng lịch (kể cả khoảng nghỉ tối thiểu 30 phút giữa hai chuyến liên tiếp của xe) và không làm hỏng chuyến kế tiếp của xe. Xe không đủ điều kiện hiện mờ kèm **mọi** lý do. Xe chưa đủ biên chế (2 tài xế + ≥ 1 phụ xe) không gán được; xe **khác `loai_xe`** đã cam kết ở lịch chạy định kỳ **chỉ cảnh báo, không chặn** (chốt 30/11/2026 — giao diện hỏi lại trước khi gán).
  4. Chọn 1 xe cụ thể.
  5. Hệ thống cập nhật `xe_id` cho **cả chuyến đi và chuyến về của chu trình trong một giao dịch** — tài xế/phụ xe **tự suy ra** từ biên chế cố định của xe, không có bước chọn người nào. Biển số xe từ đây hiển thị cho khách đã đặt vé trên chuyến này.
- **Luồng rẽ nhánh**:
  - Tại bước 3: không có xe nào đủ điều kiện → báo lỗi, gợi ý chờ xe khác rảnh → kết thúc/thử lại. Nếu đã tới đúng `gio_khoi_hanh` mà vẫn chưa gán được → hệ thống tự động chuyển "đang hoãn" (UC-44 ⏱) — điều độ viên tiếp tục quay lại bước 1 cho tới khi có xe.
  - Chu trình đã có xe từ trước (điều độ viên muốn đổi xe; cả chuyến đi và chuyến về đổi theo) → thực hiện lại bước 3-5 để gán xe khác, không giới hạn số lần đổi, miễn chuyến **chưa xuất phát** (kể cả đã quá giờ khởi hành — chốt 29/11/2026).
  - Gán nhầm, muốn chọn lại từ đầu → **Gỡ xe**: bỏ xe gốc khỏi mọi chuyến chưa xuất phát của chu trình (không gỡ được khi đang có xe chạy thay — trả về xe gốc trước); chuyến đã quá giờ chuyển ngay "đang hoãn"; khách có vé được báo.
  - Hai điều độ viên cùng gán một xe cho hai chu trình chồng giờ → hệ thống khóa dòng xe trong giao dịch: người đến trước thành công, người đến sau nhận lý do trùng lịch.
  - Chuyến đang "đang hoãn" do UC-44 (chưa từng có `xe_id`) → gán xe vẫn qua đúng bước 3-5, chỉ khác lúc thành công thì tắt luôn cờ "đang hoãn" thay vì chỉ cập nhật `xe_id` đơn thuần.
- **Hậu điều kiện**: Chuyến có `xe_id` cụ thể, sẵn sàng cho các bước vận hành tiếp theo (UC-15 trở đi).

#### Nhánh kèm theo — trước đây là UC-45 (Tự động chuyển "đang hoãn" khi tới giờ chạy mà chưa gán được xe)

- **Actor**: Hệ thống (job định kỳ — không phải actor người dùng thao tác trực tiếp).
- **Tiền điều kiện**: Chuyến `chua_khoi_hanh`, đã tới đúng `gio_khoi_hanh` đã lên lịch mà `xe_id` vẫn `NULL` (điều độ viên chưa gán được xe nào qua UC-44, dù đã có nhắc từ ngưỡng 48 tiếng, mục 3.5).
- **Mục đích**: đảm bảo chuyến chưa từng có xe cũng được đối xử công bằng như chuyến có xe rồi hỏng (UC-20) — không âm thầm trễ vô thời hạn mà không ai biết, khách đã trả tiền vẫn có quyền lợi hủy nhận hoàn rõ ràng như mọi trường hợp "đang hoãn" khác.
- **Luồng chính** (mục 3.3):
  1. Job quét các chuyến `chua_khoi_hanh` có `gio_khoi_hanh ≤ now()` và `xe_id IS NULL`.
  2. Bật cờ `dang_hoan = true` kèm lý do "Chưa có xe" — **không dời giờ khởi hành**.
  3. Gửi thông báo WebSocket cho khách đã có vé trên chuyến này.
- **Hậu điều kiện**: Chuyến ở đúng trạng thái "đang hoãn" như UC-20 — điều độ viên tiếp tục tìm xe qua UC-44; khi tìm được, gán **thẳng vào `xe_id`** (không qua `xe_thuc_te_id` — chưa từng có xe gốc nào để giữ nguyên), tắt cờ "đang hoãn". Khách có vé `da_thanh_toan` trên chuyến này được hủy nhận hoàn 100% trong lúc chờ, qua quầy vé / hotline (UC-41).

### UC-19. Xử lý sự cố giữa đường ⚠ *(gồm cơ chế UC-21 + UC-43 cũ)*

*Chốt lại ngày 07/12/2026: phụ xe chỉ báo sự cố khi xe không tự đi tiếp được; lỗi nhà xe — khách được hủy nhận hoàn 100% khi **xe dừng từ ≥ 2 tiếng** (phụ xe thao tác tại chỗ, UC-41), khách chờ tiếp thì **không hoàn** (bỏ cơ chế hoàn sau 3 tiếng — UC-43 cũ); khách quan — không hoàn, trừ khi chuyến bị hủy: xe **quay về theo lộ trình**, trả khách về đúng điểm đã lên, trả hàng về văn phòng gửi, hoàn 100% vé chưa tới nơi (UC-21 cũ). Xe thay khác loại không bị chặn.*

- **Actor**: Điều độ viên (phụ xe cũng bấm được "chạy tiếp" từ hiện trường, và thao tác khách rời xe / hủy vé tại chỗ — mục 8.2 điểm 7). **Use case ngoại lệ ⚠** — chỉ chạy khi có sự cố giữa đường.
- **Tiền điều kiện**: Chuyến `gap_su_co` (từ UC-17), đã có `loai_su_co` và giờ xe dừng.
- **Nguyên tắc chung**: chuyến **không bao giờ bị bỏ dở giữa đường vì lỗi nhà xe** — luôn tìm cách hoàn thành (điều xe thay thế, dù mất bao lâu). Chỉ **sự cố khách quan** mới có khả năng thực sự không thể hoàn thành. Quyền hoàn tiền của khách tùy nguyên nhân (mục 7).
- **Luồng chính** (mục 8.6 điểm 4, mục 4):
  1. Nhận cảnh báo sự cố (thẻ chuyến ở cột *Cần xử lý ngay*: nguyên nhân, xe dừng từ lúc nào, đã bao lâu), gọi điện cho phụ xe / tài xế để đánh giá.
  2. Nếu phụ xe chọn nhầm nguyên nhân → **đổi nguyên nhân** (chỉ khi chưa có vé nào được hoàn trong sự cố này).
  3. **Cập nhật tình hình** (nội dung, giờ dự kiến chạy lại) cho khách và phụ xe khi có thông tin mới — làm được nhiều lần.
  4. Xử lý theo `loai_su_co` (luồng rẽ nhánh).
- **Luồng rẽ nhánh**:
  - **`loi_nha_xe`** → **điều xe thay thế** tới đúng vị trí xe hỏng (mỗi sự cố 1 lần; xe bận / trùng lịch bị khóa; khác loại xe chỉ cảnh báo). Xe hỏng (= xe **đang chạy**, kể cả khi đó là xe chạy thay) tự chuyển `bao_tri`; xe thay thành "xe thực tế" của chuyến đang sự cố **và mọi chuyến `chua_khoi_hanh` của xe hỏng** (phải rảnh cho tất cả); khách, **hàng gửi** và phụ xe chuyển sang xe mới. **Xe thay hỏng trên đường tới** → điều độ viên bấm "Xe thay hỏng trên đường": xe đó chuyển `bao_tri`, điều xe khác (chốt 13/12/2026). **Luôn tìm được xe cuối cùng** (mục tiêu nội bộ tối đa 6 tiếng, chỉ để cảnh báo `quan_ly` nếu vượt quá).
    - Trong lúc chờ, **xe dừng chưa đủ 2 tiếng**: khách không được hủy đòi hoàn; khách nhất quyết tự xuống → phụ xe ghi "khách xuống giữa đường", **không hoàn**.
    - **Xe dừng từ ≥ 2 tiếng** (chưa chạy tiếp): khách không muốn chờ → **phụ xe bấm hủy vé, hoàn 100% ngay tại chỗ** (UC-41; khách đang chờ ở điểm sau cũng vậy) → hết nghĩa vụ phục vụ vé đó.
    - Khách **đồng ý chờ** → **không hoàn gì**, được chở tới nơi khi xe chạy tiếp.
    - Xe thay tới nơi (hoặc cuối cùng tự sửa được) → **phụ xe hoặc điều độ viên bấm "chạy tiếp"** → chuyến quay lại `dang_chay` → kết thúc, tiếp tục UC-15.
  - **`loi_khach_quan`, vẫn còn khả năng đi tiếp** (đường sẽ thông trong ngày / hôm sau) → chờ tại chỗ, cập nhật tình hình — **khách không có quyền đòi hoàn** (bất khả kháng); khách muốn tự xuống là quyền của họ, phụ xe ghi nhận, **không hoàn** → khi thông đường, bấm "chạy tiếp", chuyến quay lại `dang_chay`. (Nếu xe cũng hư hại, điều độ viên vẫn điều xe thay như trên.)
  - **`loi_khach_quan`, điều độ viên xác nhận thực sự không thể đi tiếp** → **hủy chuyến, quay về**, bắt buộc ghi lý do → chuyến chuyển `da_huy` + pha "đang quay về" → nhánh kèm theo (UC-21 cũ) → kết thúc.
- **Hậu điều kiện**: Chuyến quay lại `dang_chay`, hoặc chuyển `da_huy` và quay về xong (chỉ với `loai_su_co = loi_khach_quan`). Mọi thao tác ghi vào diễn biến của chuyến — phụ xe và điều độ viên đều xem được.

#### Nhánh kèm theo — trước đây là UC-21 (Hủy chuyến do sự cố khách quan: quay về theo lộ trình, hoàn tiền)

- **Actor**: Điều độ viên (quyết định hủy), phụ xe (đưa khách và hàng về), hệ thống (hoàn tiền).
- **Tiền điều kiện**: Chuyến `gap_su_co` do **khách quan**, điều độ viên xác nhận không thể đi tiếp (chỉ `loai_su_co = 'loi_khach_quan'` mới tới được đây).
- **Luồng chính** (mục 7):
  1. Điều độ viên bấm "Hủy chuyến, quay về", ghi lý do → chuyến `da_huy`, bắt đầu pha **"đang quay về"**.
  2. **Hoàn tiền ngay**: mỗi vé **chưa tới nơi** (đã trả: chưa lên hoặc đang trên xe) tạo 1 dòng `lich_su_hoan_tien` (`ly_do = 'bat_kha_khang_khong_hoan_thanh'`, `so_tien = gia`); vé chưa lên xe → `da_huy` ngay; vé giữ chỗ chưa trả → `da_huy`. Vé đã xuống xe giữ nguyên (đã được phục vụ xong). Khách được báo.
  3. Xe **đi ngược lại theo lộ trình**. Tại mỗi điểm đã đi qua (từ gần tới xa):
     - Phụ xe **trả khách về đúng điểm khách đã lên** — xác nhận từng người → vé đó `da_huy`.
     - Phụ xe **trả hàng về đúng văn phòng gửi** của từng đơn — xác nhận từng đơn (hàng gửi qua văn phòng, không phải hành lý xách tay). Phụ xe bấm trả từng đơn → đơn về lại `cho_van_chuyen`, gỡ khỏi chuyến, nằm ở văn phòng gửi như đơn mới nhận. Văn phòng gửi gọi người gửi: **gửi tiếp** thì đơn chờ chuyến sau cùng tuyến như bình thường (không thu thêm cước); **lấy lại hàng** thì làm **hủy đơn** (UC-54, `NGHIEP_VU_GUI_HANG.md` mục 5.4): cước trả trước hoàn đủ tiền mặt tại quầy, đơn người nhận trả thì không thu không hoàn. Không có trạng thái hay văn phòng "giữ hàng tạm" riêng.
  4. Trả hết khách và hàng → phụ xe bấm **"Đã quay về xong"**, kết thúc pha quay về.
- **Luồng rẽ nhánh**:
  - Vé trả qua VNPay → gọi API hoàn tiền VNPay → thành công thì `trang_thai = 'da_hoan_tu_dong'`; tiền mặt hoặc API thất bại → `cho_xu_ly`, dẫn sang UC-22 để `ke_toan` xử lý.
  - Khách đang trên xe muốn xuống dọc đường quay về (gần nhà hơn điểm đã lên) → phụ xe xác nhận khách xuống tại đó, vé vẫn `da_huy` (đã hoàn).
- **Hậu điều kiện**: Khách được hoàn 100% và về đúng điểm đã lên, hàng về đúng văn phòng gửi; chuyến kết thúc ở `da_huy`.

#### ~~Nhánh kèm theo — trước đây là UC-43 (Hoàn tiền khi chờ quá 3 tiếng)~~ — **bỏ ngày 07/12/2026**

Khách lỗi nhà xe chờ tiếp thì **không hoàn** (vẫn được chở tới nơi = nhận đủ dịch vụ). Khách không muốn chờ thì hủy nhận hoàn 100% từ mốc **2 tiếng** (UC-41). Giá trị `lich_su_hoan_tien.ly_do = 'tu_dong_hoan_qua_3_tieng'` chỉ còn cho dữ liệu cũ, không tạo mới.

### UC-20. Đổi xe trước giờ khởi hành và gán lại xe gốc ⚠ *(gộp từ UC-20 + UC-40 cũ)*

*Gộp UC-20 (đổi xe) và UC-40 (gán lại xe gốc) cũ: cùng điều độ viên, cùng việc quản lý xe chạy thay — đổi xe khi xe gốc hỏng, trả về xe gốc khi sửa xong.*

- **Actor**: Điều độ viên. **Use case ngoại lệ ⚠** — chỉ chạy khi xe gán cho chuyến không thể có mặt đúng vị trí/giờ khởi hành, không phải thao tác thường ngày (chuyến bình thường giữ nguyên xe đã gán ở UC-44).
- **Tiền điều kiện**: Chuyến `chua_khoi_hanh`, **đã có `xe_id`** (đã từng gán xe qua UC-44) nhưng xe gốc không thể có mặt đúng vị trí/giờ khởi hành — do **xe hỏng đột xuất** (trực tiếp), hoặc do **chuyến trước đó của cùng xe gặp sự cố giữa đường** khiến xe bị delay/lệch vị trí không tới kịp (mục 3.3, gắn cờ cảnh báo xung đột vị trí). Trường hợp chuyến **chưa từng được gán xe** (`xe_id` vẫn `NULL`) mà đã tới giờ khởi hành xem UC-44 — không dùng UC này vì không có "xe gốc" nào để giữ nguyên.
- **Mục đích**: gán 1 **xe thực tế** (`xe_thuc_te_id`) tạm thời chạy thay — **không đổi xe gốc** (`chuyen_xe.xe_id`) của chuyến, để biên chế tài xế/phụ xe (suy ra từ xe gốc, mục 3.2) không bị xáo trộn. **Chuyến không bao giờ bị hủy vì lý do này** (mục 1, mục 3.3) — chỉ hoãn giờ khởi hành nếu chưa tìm được xe kịp.
- **Luồng chính** (mục 3.3):
  1. Trên thẻ chu trình (cột *Cần xử lý ngay*: phụ xe báo xe hỏng, xe gốc đang bảo trì, xe còn kẹt ở chuyến trước gặp sự cố / quay về sai điểm), điều độ viên bấm "Xe khác chạy thay". Hệ thống liệt kê mọi xe kèm lý do theo **đúng quy tắc như gán xe (UC-44)**: chặn khi xe không hoạt động, chưa đủ biên chế, chạy cố định tuyến khác, trùng lịch, không có mặt ở điểm xuất phát, làm hỏng chuyến kế tiếp của xe; **khác `loai_xe` chỉ cảnh báo, không chặn** (chốt 30/11/2026, giao diện hỏi lại trước khi chọn). Hệ thống không có nguồn xe thuê / mượn ngoài.
  2. Chọn 1 xe, ghi lý do (không bắt buộc).
  3. Trong 1 giao dịch: gán `xe_thuc_te_id` = xe vừa chọn cho **mọi chuyến `chua_khoi_hanh` đã có xe gốc của chu trình** (chuyến đi + chuyến về) — `xe_id` gốc giữ nguyên nên tài xế/phụ xe vẫn là biên chế xe gốc; đồng thời tắt "đang hoãn", đóng báo xe hỏng, tắt cờ cảnh báo vị trí, bỏ mốc "có mặt ở văn phòng gốc" của xe gốc. Ghế giữ nguyên (khác loại thì phụ xe xếp chỗ lại tại xe).
  4. Chuyến hiển thị "đang chạy thay bằng xe khác"; ghi diễn biến + nhật ký điều độ, báo phụ xe của cả xe gốc lẫn xe thay.
  5. Khách có vé trên các chuyến này được báo biển số xe mới (kèm lý do nếu có).
- **Luồng rẽ nhánh**:
  - Xe hóa ra vẫn chạy được (lỗi nhẹ đã khắc phục) → **"Xe vẫn chạy được"**: đóng báo xe hỏng, phụ xe xuất phát được (nếu đang hoãn thì còn phải "Bỏ hoãn").
  - Chọn đúng xe gốc → từ chối, hướng dẫn dùng "Trả về xe gốc".
  - **Chưa có xe nào đủ điều kiện** → điều độ viên bấm **"Báo hoãn"** kèm lý do (giữ nguyên giờ khởi hành — không có "dời giờ"), khách và phụ xe được báo — **không hủy chuyến**. Tiếp tục tìm xe cho tới khi có (cho chạy thay → tự hết hoãn), hoặc xe gốc sửa xong nhanh → **"Bỏ hoãn"** (chỉ khi chuyến có xe đang hoạt động). Trong lúc "đang hoãn", khách có vé `da_thanh_toan` được hủy nhận hoàn 100% (UC-41) nếu không muốn chờ — ngay khi báo hoãn, không chờ 2 tiếng; trước khi báo hoãn thì chưa được.
  - Bất khả kháng (thiên tai chặn đường...) khiến chuyến không thể chạy → **hủy chuyến trước giờ chạy** (nhánh kèm theo bên dưới).
- **Hậu điều kiện**: Các chuyến chưa khởi hành của chu trình có `xe_thuc_te_id` trỏ vào xe thay thế, gắn cờ hiển thị, khách được thông báo — hoặc chuyến "đang hoãn" (vẫn `chua_khoi_hanh`, giữ nguyên giờ khởi hành) nếu chưa tìm được xe. Xem nhánh dưới để trả về xe gốc khi sửa xong, UC-41 nếu khách muốn hủy nhận hoàn trong lúc hoãn (qua quầy vé / hotline).

#### Nhánh kèm theo — Hủy chuyến trước giờ chạy do bất khả kháng (chốt 12/12/2026)

- **Actor**: Điều độ viên (tuyến mình phụ trách).
- **Tiền điều kiện**: Chuyến `chua_khoi_hanh`, không thể chạy do bất khả kháng (VD sạt lở đèo, thiên tai chặn đường). Chuyến đã chạy mà gặp sự cố thì dùng "Hủy chuyến, xe quay về" (UC-19).
- **Luồng chính**:
  1. Bấm "Hủy chuyến", ghi lý do (bắt buộc).
  2. Hệ thống lưu ảnh chụp vé + đơn hàng lúc hủy vào nhật ký điều độ; chuyến `da_huy`.
  3. Vé đã trả tiền → hoàn 100% (VNPay thử hoàn ngay; không được hoặc trả tiền mặt → `cho_xu_ly` cho kế toán, UC-22); vé giữ chỗ chưa trả → `da_huy`; đơn hàng đã chất lên xe → trả về "chờ xếp xe" ở văn phòng gửi.
  4. Báo khách có tài khoản, phụ xe, nhân viên gửi hàng ở văn phòng gửi, quầy vé theo điểm đón (kèm danh sách khách không có tài khoản cần gọi), quản lý, kế toán (vé chờ hoàn thủ công), điều độ viên khác cùng tuyến.
- **Luồng rẽ nhánh**: Không tự hủy dây chuyền chuyến khác — chuyến nào không chạy được thì điều độ viên hủy từng chuyến.
- **Hậu điều kiện**: Chuyến `da_huy`, khách đã trả tiền được hoàn 100%, hàng về văn phòng gửi.

#### Nhánh kèm theo — trước đây là UC-40 (Gán lại xe gốc cho chuyến đang chạy thay)

- **Actor**: Điều độ viên. **Use case ngoại lệ ⚠** — chỉ chạy khi có chuyến đang dùng xe thực tế khác xe gốc (kết quả của UC-20) và xe gốc đã sửa xong.
- **Tiền điều kiện**: Có ≥1 chuyến `chua_khoi_hanh` đang gắn cờ "chạy thay bằng xe khác" (`xe_thuc_te_id` khác `NULL`), xe gốc đã chuyển `trang_thai = hoat_dong` (UC-34 — ghi mốc xe có mặt ở văn phòng gốc, kèm thông báo cho điều độ viên phụ trách tuyến).
- **Luồng chính** (mục 3.3 điểm 6–7, chốt 13/12/2026):
  1. Điều độ viên chọn 1 chu trình đang chạy thay (thường là chu trình được nhắc "xe gốc đã sửa xong" — xuất phát tại văn phòng gốc), bấm "Trả về xe gốc".
  2. Hệ thống **xem trước, chưa đổi gì**: điều kiện chặn, cảnh báo, tổ lái xe gốc; chu trình được chọn và mọi chu trình sau của xe gốc còn chạy thay — mỗi chu trình kèm vị trí xe gốc lúc xuất phát, các chuyến (số vé, số đơn), trả được hay giữ xe chạy thay; xe chạy thay sau đó ở lại hay về văn phòng gốc (tới khoảng mấy giờ).
  3. Điều độ viên xác nhận → trong 1 giao dịch, lần lượt đặt `xe_thuc_te_id = NULL` cho các chu trình trả được (chu trình sau xét với lịch / vị trí xe gốc đã gồm các chu trình trả trước).
  4. Bỏ cờ "chạy thay" khỏi các chuyến vừa gán lại; khách có vé được báo biển số; ghi diễn biến + nhật ký điều độ.
  5. Xe thay thế: còn chuyến được gán → ở lại; không còn → chạy về văn phòng gốc (ghi mốc tới nơi ước lượng).
- **Luồng rẽ nhánh**:
  - Xe gốc chưa sửa xong (`bao_tri`) / ngừng sử dụng, sai vị trí, trùng lịch, thiếu nhân sự ở chu trình được chọn → chặn, không trả chu trình nào.
  - Chu trình sau bị chặn → giữ xe chạy thay cho chu trình đó (hộp liệt kê lý do), vẫn trả các chu trình còn lại.
- **Hậu điều kiện**: Các chu trình trả được dùng lại đúng xe gốc, không còn gắn cờ; xe chạy thay ở lại hoặc đang về văn phòng gốc.

### UC-22. Kế toán chuyển khoản hoàn tiền

- **Actor**: Kế toán.
- **Mục đích**: xử lý phần hoàn tiền **không tự động được** qua cổng thanh toán (khách trả tiền mặt ban đầu, hoặc API hoàn tiền VNPay gọi thất bại) — phần này không thể tự động hóa vì tiền mặt không có giao dịch điện tử nào để đảo ngược.
- **Tiền điều kiện**: Có dòng `lich_su_hoan_tien` với `trang_thai = 'cho_xu_ly'` (từ UC-19, UC-41, hủy chuyến trước giờ chạy, hoặc **thanh toán không ghi nhận được** — `ly_do = 'thanh_toan_khong_ghi_nhan'`, mục 7).
- **Điểm vào — trang Tổng quan của kế toán** (`GET /ke-toan/tong-quan`): danh sách **việc đang chờ** (khoản hoàn `cho_xu_ly`: tới giờ hẹn gọi lại / chưa gọi khách / đã lấy được tài khoản / gọi chưa được; biên bản khiếu nại chờ chi), **số tiền đã chi trong tháng** theo ngày và **các khoản chi gần nhất**. Đây là bảng việc của kế toán, không phải thống kê doanh thu / vận hành — kế toán không có UC-39.
- **Luồng chính** (mục 7):
  1. Xem **danh sách hoàn tiền đang chờ xử lý** (`trang_thai = 'cho_xu_ly'`) — phạm vi toàn hệ thống (trang `nhan-vien/ke-toan/hoan-tien.html`, cài đặt 14/12/2026). Khoản đã tới giờ hẹn gọi lại lên đầu, rồi khoản chờ lâu nhất, khoản hẹn chưa tới giờ xuống cuối. **Khoản khách đã trả qua VNPay** (có mã tham chiếu + mã giao dịch của cổng) có nút **"Thử hoàn lại qua VNPay"**: vé là cả giao dịch thì hoàn toàn phần, vé nằm trong giao dịch cả lượt đặt nhiều vé thì hoàn một phần đúng giá vé; VNPay nhận yêu cầu → `da_hoan_tu_dong` (lưu mã hoàn, người bấm), từ chối → giữ `cho_xu_ly` và hiện lý do, kế toán chuyển khoản tay. 2 người bấm cùng lúc chỉ 1 người gửi được (khóa dòng).
  2. Chủ động gọi điện cho khách theo đúng số điện thoại đã lưu trong hệ thống (tài khoản, hoặc `sdt_khach_vang_lai` nếu là khách vãng lai) — không xử lý theo cuộc gọi đến tự xưng là khách, tránh bị mạo danh.
  3. Thông báo khoản hoàn, xin số tài khoản ngân hàng + tên ngân hàng + tên chủ tài khoản của khách.
  3a. **Lưu trước tài khoản nhận** ngay khi khách đọc (chốt 14/12/2026): số tài khoản + ngân hàng + chủ tài khoản lưu vào khoản hoàn (ghi ai nhập, lúc nào), xem lại / sửa được tới khi bắt đầu chuyển — đóng hộp chi tiết không mất thông tin.
  4. Bấm **"Bắt đầu chuyển khoản"** (chốt 14/12/2026; cần đã lưu tài khoản) → hệ thống ghi **ai đang chuyển, từ lúc nào**; kế toán khác mở khoản này thấy tên người đó, không bắt đầu / xác nhận / thử hoàn VNPay được, chỉ **"Nhận chuyển thay"** sau khi đã hỏi lại người kia. Đang chuyển thì không sửa tài khoản. Rồi thực hiện chuyển khoản qua ứng dụng ngân hàng của công ty (ngoài phạm vi hệ thống). Chưa chuyển tiền mà muốn dừng → **"Thôi, chưa chuyển"** (chỉ người đang chuyển).
  Mỗi lần gọi, kế toán **ghi cuộc gọi** (`cuoc_goi_hoan_tien`): Không nghe máy · Hẹn gọi lại lúc … (bắt buộc giờ, phải ở tương lai) · Đã lấy được tài khoản, kèm ghi chú; chỉ thêm, không sửa / xóa.
  5. Xác nhận chuyển khoản thành công (chỉ người đang chuyển) → nhập **mã giao dịch chuyển khoản (bắt buộc, lưu vào `ma_giao_dich_hoan_tien`)**, tài khoản nhận là tài khoản đã lưu ở bước 3a — **không gửi thông báo cho khách** (chốt 14/12/2026) (lưu vết đối soát nếu sau này phát sinh tranh chấp) → cập nhật dòng `lich_su_hoan_tien`: `trang_thai = 'da_hoan_chuyen_khoan_thu_cong'`, `nhan_vien_xu_ly_id`, `thoi_gian_hoan_xong`.
- **Luồng rẽ nhánh**:
  - Tại bước 2: không liên lạc được khách → giữ nguyên `cho_xu_ly`, thử lại sau.
  - Tại bước 3: khách chưa cung cấp được tài khoản ngay → hẹn gọi lại, giữ nguyên `cho_xu_ly`.
- **Hậu điều kiện**: Khách nhận đủ tiền hoàn qua chuyển khoản, `lich_su_hoan_tien` chuyển `da_hoan_chuyen_khoan_thu_cong`, kèm thông tin tài khoản đã chuyển để đối soát khi cần.

### UC-23. Nhận/gửi hàng tại quầy, tính cước

- **Actor**: Nhân viên gửi hàng.
- **Tiền điều kiện**: Đã đăng nhập, tại đúng văn phòng phụ trách.
- **Luồng chính** (mục 8.5 điểm 1, mục 10.4.1):
  1. Nhập thông tin người gửi + người nhận (tên + SĐT).
  2. Chọn điểm đến (khu_vực) → chọn văn phòng nhận cụ thể.
  3. Hệ thống xác định **tuyến** đi từ điểm gửi tới điểm nhận (nếu có nhiều tuyến cùng nối 2 điểm này, nhân viên chọn 1) — **không chọn chuyến cụ thể** (mục 10.2).
  4. Cân/đo hàng thực tế, nhập cân nặng + kích thước, chọn loại hàng.
  5. Hệ thống kiểm tra hàng cấm.
  6. Nhập giá cước, báo giá cho khách xác nhận.
  7. Chọn phương thức thanh toán.
  8. Tạo `don_hang` trạng thái `cho_van_chuyen` (gắn `tuyen_id`, `chuyen_id` để trống), in biên nhận + mã vận đơn cho người gửi.
- **Luồng rẽ nhánh**:
  - Tại bước 3: không có tuyến nào nối 2 điểm này → báo lỗi, từ chối nhận → kết thúc.
  - Tại bước 5: hàng cấm → chặn ngay, từ chối nhận → kết thúc.
  - Tại bước 7: người gửi trả trước → thu tiền mặt ngay.
  - Tại bước 7: COD → không thu, để người nhận trả sau.
- **Hậu điều kiện**: Đơn hàng `cho_van_chuyen`, chưa gắn chuyến cụ thể nào, sẵn sàng chờ phụ xe chọn xếp lên 1 chuyến cùng tuyến bất kỳ (UC-26).

### UC-24. Giao hàng cho người nhận, thu COD

- **Actor**: Nhân viên gửi hàng (tại điểm nhận).
- **Tiền điều kiện**: Đơn hàng `cho_lay` (từ UC-27), người nhận có mặt tại quầy.
- **Luồng chính** (mục 8.5 điểm 2, mục 10.3.1):
  1. Người nhận tới quầy, đọc mã vận đơn (hoặc SĐT + xác minh tên nếu quên mã).
  2. Tra đúng đơn hàng.
  3. Kiểm tra phương thức thanh toán.
  4. Xác nhận giao → đơn hàng chuyển `da_giao`, ghi nhận thời điểm + nhân viên xử lý.
- **Luồng rẽ nhánh**:
  - Tại bước 2: không khớp/không tìm thấy → xác minh lại thông tin → kết thúc/thử lại.
  - Tại bước 3: COD → thu tiền trước khi giao → sang bước 4.
  - Tại bước 3: người gửi đã trả trước → giao thẳng, không thu thêm → sang bước 4.
- **Hậu điều kiện**: Đơn hàng `da_giao`.

### UC-25. Xử lý hàng chờ quá lâu tại điểm nhận *(gồm cơ chế UC-46 cũ)*

*Cơ chế tự động cảnh báo/chuyển hàng tồn (UC-46 cũ) là phần mồi của use case này nên ghi bên dưới.*

- **Actor**: Nhân viên gửi hàng.
- **Tiền điều kiện**: Đơn hàng `cho_lay` đang có cờ cảnh báo (đủ 7 ngày, UC-25) hoặc đã chuyển `qua_han_luu_kho`/"hàng tồn" (đủ 14 ngày, UC-25) mà chưa ai tới lấy (mục 10.3/10.3.1).
- **Luồng chính**:
  1. Xem danh sách đơn đang cảnh báo/hàng tồn tại điểm mình.
  2. Kiểm tra đơn này trước đó đã từng thông báo được người nhận chưa (mục 10.3.1).
  3. Liên hệ theo đúng tình huống (xem luồng rẽ nhánh).
- **Luồng rẽ nhánh**:
  - Đã từng thông báo được người nhận → gọi lại người nhận, hỏi khi nào tới lấy hoặc hướng xử lý khác (VD nhờ người khác lấy hộ).
  - Chưa từng thông báo được người nhận (mất liên lạc hoàn toàn từ đầu) → gọi thẳng người gửi để hỏi hướng xử lý.
  - Liên hệ được (người nhận hoặc người gửi), có hướng xử lý rõ ràng → xử lý theo thỏa thuận (chờ thêm, gửi lại, hoàn, hoặc hủy hàng) → kết thúc.
  - Không liên hệ được ai (cả người nhận lẫn người gửi) → báo `quan_ly` xử lý thủ công (thanh lý) → kết thúc.
- **Hậu điều kiện**: Đơn hàng được xử lý theo thỏa thuận, hoặc chờ `quan_ly` thanh lý nếu không liên hệ được ai.

#### Nhánh kèm theo — trước đây là UC-46 (Tự động cảnh báo và chuyển "hàng tồn" khi hàng chờ quá lâu tại điểm nhận)

- **Actor**: Hệ thống (job định kỳ — không phải actor người dùng thao tác trực tiếp).
- **Tiền điều kiện**: Đơn hàng `cho_lay`, đã đủ 7 ngày hoặc 14 ngày kể từ lúc hàng thực sự tới điểm nhận (phụ xe xác nhận dỡ hàng, UC-27) mà vẫn chưa `da_giao`.
- **Luồng chính** (mục 10.3/10.3.1):
  1. Job quét các đơn hàng `cho_lay` đã đủ 7 ngày kể từ lúc tới điểm nhận, chưa có cờ cảnh báo → bật cờ cảnh báo, gửi thông báo nhắc nhân viên gửi hàng tại điểm đó xử lý (dẫn sang UC-25).
  2. Job quét các đơn hàng `cho_lay` đã đủ 14 ngày kể từ lúc tới điểm nhận → chuyển hẳn `qua_han_luu_kho` ("hàng tồn").
- **Luồng rẽ nhánh**: Không có nhánh nào tự động hủy hay thanh lý — cả 2 mốc trên chỉ đổi cờ/trạng thái để **nhắc con người xử lý** (UC-25), đúng nguyên tắc không tự động hủy hàng của khách.
- **Hậu điều kiện**: Đơn có cờ cảnh báo (mốc 7 ngày) hoặc chuyển `qua_han_luu_kho` (mốc 14 ngày) — hàng vẫn được giữ nguyên, không mất, chờ xử lý thủ công.

### UC-26. Xác nhận chất hàng lên xe

- **Actor**: Phụ xe. **Lưu ý**: việc bê/chất hàng lên xe là hành động vật lý ngoài hệ thống (do phụ xe hoặc nhân viên bốc xếp thực hiện tay chân) — thao tác **trên hệ thống** chỉ là bấm xác nhận sau khi đã chất xong, y hệt cách UC-12 không phải là hành động khách tự bước lên xe. **Đây cũng là bước duy nhất xác định đơn hàng đi chuyến nào** (mục 10.2) — trước đó đơn chỉ gắn `tuyen_id`, chưa có `chuyen_id`.
- **Tiền điều kiện**: Chuyến `chua_khoi_hanh`/`dang_chay` đang tại hoặc chuẩn bị đi qua điểm gửi, có đơn hàng `cho_van_chuyen` cùng `tuyen_id` đang chờ tại điểm đó.
- **Luồng chính** (mục 8.2 điểm 9, mục 10.2, mục 10.3):
  1. Xem danh sách đơn hàng đang `cho_van_chuyen` cùng `tuyen_id` với chuyến này, còn chờ tại điểm đang đứng — sắp theo thứ tự thời gian tạo đơn (đơn cũ hiện trước, chỉ mang tính tham khảo).
  2. Phụ xe tự đánh giá khoang hàng thực tế, chọn lần lượt từng đơn để chất lên xe (có thể bỏ qua 1 đơn không xếp vừa, chọn đơn khác trong danh sách).
  3. Với mỗi đơn đã chất xong ngoài thực tế → bấm xác nhận trên hệ thống.
  4. Hệ thống gán `chuyen_id` = chuyến này cho đơn đó, chuyển `da_len_xe`.
- **Luồng rẽ nhánh**:
  - Phát hiện hư hỏng ngay lúc chất hàng → không báo trên hệ thống (UC-28 đã bỏ); nếu người nhận thấy hàng thiếu / hỏng thì khiếu nại tại văn phòng nhận.
  - Đơn hàng không được chọn (hết chỗ, hoặc không xếp vừa) → giữ nguyên `cho_van_chuyen`, `chuyen_id` vẫn để trống, tiếp tục hợp lệ cho chuyến sau cùng tuyến — không cần thao tác gì thêm.
- **Hậu điều kiện**: Đơn hàng được chọn chuyển `da_len_xe`, gắn đúng `chuyen_id`; đơn chưa được chọn vẫn `cho_van_chuyen`, chờ chuyến tiếp theo.

### UC-27. Xác nhận dỡ hàng khỏi xe

- **Actor**: Phụ xe. **Lưu ý**: tương tự UC-26, dỡ hàng vật lý là hành động ngoài hệ thống — trên hệ thống chỉ bấm xác nhận sau khi đã dỡ xong.
- **Tiền điều kiện**: Đơn hàng `da_len_xe`, xe tới điểm nhận, hàng đã được dỡ khỏi xe trên thực tế.
- **Luồng chính** (mục 8.2 điểm 9, mục 10.3):
  1. Xác nhận dỡ hàng khỏi xe.
  2. Đơn hàng chuyển `cho_lay`, ghi nhận thời điểm này (mốc bắt đầu tính 7/14 ngày cho UC-25, mục 10.3.1) — dẫn sang UC-24.
- **Luồng rẽ nhánh**:
  - Phát hiện thất lạc/hư hỏng lúc dỡ hàng → không báo trên hệ thống (UC-28 đã bỏ); nếu người nhận thấy hàng thiếu / hỏng thì khiếu nại tại văn phòng nhận.
- **Hậu điều kiện**: Đơn hàng `cho_lay`.

### UC-28. Báo thất lạc/hư hỏng hàng — **ĐÃ BỎ (12/12/2026, Vanh)**

> Phụ xe **không còn** báo thất lạc / hư hỏng hàng trên hệ thống. Hàng bị thiếu / hỏng bên trong kiện do **người nhận khiếu nại tại văn phòng nhận**, nhân viên gửi hàng lập biên bản (mục 10.6). Bảng `bao_cao_su_co_hang` giữ lại dữ liệu cũ nhưng không dùng nữa. Mô tả cũ bên dưới chỉ để tham khảo.

- **Actor**: Phụ xe.
- **Tiền điều kiện**: Phát hiện thất lạc/hư hỏng trong lúc UC-26 hoặc UC-27.
- **Luồng chính**:
  1. Ghi nhận báo cáo thất lạc/hư hỏng trên hệ thống.
  2. Thông tin chuyển tới nhân viên gửi hàng/`quan_ly` xử lý tiếp (ngoài phạm vi luồng hệ thống chính).
- **Hậu điều kiện**: Sự cố được ghi nhận, không chặn UC-26/UC-27.

### UC-54. Hủy đơn gửi hàng

> Đặc tả đầy đủ (actor, tiền điều kiện, luồng chính, luồng rẽ nhánh, hậu điều kiện) ở `NGHIEP_VU_GUI_HANG.md` mục 8.7; sơ đồ hoạt động `AD_UC40_HuyDonGuiHang` (UC40 trong `UML_DIAGRAMS.md`).

### UC-29. Quản lý khu vực

- **Actor**: Quản lý.
- **Luồng chính** (mục 8.7 điểm 1, mục 3.1):
  1. Chọn tạo mới hoặc sửa 1 `khu_vuc`.
  2. Nhập tên, tỉnh/thành.
  3. Lưu.
- **Hậu điều kiện**: Danh mục `khu_vuc` cập nhật, sẵn sàng dùng cho UC-30.

### UC-30. Quản lý điểm đón/trả

- **Actor**: Quản lý.
- **Tiền điều kiện**: `khu_vuc` liên quan đã tồn tại (UC-29).
- **Luồng chính** (mục 8.7 điểm 1, mục 3.1):
  1. Chọn tạo mới hoặc sửa 1 `diem_don_tra`.
  2. Gắn `khu_vuc_id`, nhập địa chỉ, chọn `loai` (`van_phong`/`diem_dung`).
  3. Lưu — hệ thống tự sinh **mã điểm** theo khu vực (VD `KV001-DT001`, mục 3.6).
- **Luồng rẽ nhánh**:
  - Khi **sửa** điểm đã tạo: có thể đổi tên/địa chỉ/loại nhưng **không đổi được khu vực** (mã điểm gắn với khu vực lúc tạo, mục 3.6) → nếu cố đổi, chặn và báo lý do. Muốn điểm ở khu vực khác: tạo điểm mới rồi xóa điểm cũ (nếu chưa được tuyến/vé/đơn hàng nào dùng).
- **Hậu điều kiện**: Danh mục `diem_don_tra` cập nhật, sẵn sàng dùng cho UC-31.

### UC-31. Tạo tuyến

- **Actor**: Quản lý.
- **Tiền điều kiện**: Các `diem_don_tra` liên quan đã tồn tại (UC-30).
- **Luồng chính** (mục 8.7 điểm 1, mục 3.1):
  1. Tạo `tuyen` mới — nhập tên (VD "Hà Nội – Sapa").
  2. Thêm các dòng `tuyen_diem_don_tra` theo đúng thứ tự **chiều xuôi** (`thu_tu`, `thoi_gian_du_kien_phut`) — danh sách này dùng chung cho cả chiều ngược (đọc ngược lại), không nhập riêng.
- **Luồng rẽ nhánh**:
  - Điểm có `thu_tu` nhỏ nhất hoặc lớn nhất không phải `van_phong` → chặn, báo lỗi → sửa lại danh sách điểm.
  - Các điểm cùng 1 `khu_vuc` không nằm liền nhau (xen kẽ với khu vực khác, VD Hà Nội → Bắc Hà → Hà Nội) → chặn, báo lỗi → sắp lại thứ tự. Lý do: xe không được quay lại 1 khu vực đã rời đi, và chiều ngược đọc lại đúng danh sách này.
  - 1 tuyến có 2 `khu_vuc` khác nhau cùng thuộc 1 `tinh_thanh` → chặn, báo lỗi (tuyến liên tỉnh, mỗi tỉnh chỉ đi qua đúng 1 khu vực).
- **Hậu điều kiện**: Tuyến sẵn sàng cho UC-33 (giá, cả 2 chiều) và UC-18 (thiết lập lịch chạy định kỳ, chọn thêm chiều xuôi/ngược).

### UC-32. Quản lý loại xe

- **Actor**: Quản lý.
- **Luồng chính** (mục 3.1):
  1. Chọn tạo mới hoặc sửa 1 `loai_xe`.
  2. Nhập tên + vẽ sơ đồ ghế (hệ số giá chuyến **không** nhập ở đây — nằm ở lịch chạy, UC-18). Chuyển sang tab **Giá ghế** để đặt hệ số từng ghế (chọn nhiều ghế rồi nhập 1 lần; ghế khác 1 được tô màu; bảng xem trước giá làm tròn 10.000đ kèm cảnh báo hệ số khác thường hoặc bị làm tròn mất). Bỏ trống = mọi ghế cùng giá.
  3. Lưu. Khi **tạo mới**, hệ thống hỏi xác nhận lần cuối để quản lý kiểm tra lại mã ghế, vị trí ghế, số tầng.
- **Luồng rẽ nhánh**: loại xe **đã có xe (hoặc chuyến) thuộc loại đó** thì **không sửa được sơ đồ ghế** (vé có thể đang trỏ tới mã ghế) — chỉ sửa được tên và hệ số giá từng ghế (tab Giá ghế luôn dùng được; hệ số mới chỉ áp dụng cho chuyến sinh sau, chuyến đã sinh giữ nguyên).
  - **Hai người cùng sửa 1 loại xe**: form mang theo `phien_ban` đang xem; nếu người khác đã lưu trước thì hệ thống báo xung đột (HTTP 409) thay vì ghi đè, hãy tải lại rồi sửa lại. Việc kiểm tra "đã có xe/chuyến chưa" và ghi nằm trong cùng 1 giao dịch có khóa dòng loại xe nên không ai chen được vào giữa (VD vừa tạo xe thuộc loại này ngay lúc đang sửa sơ đồ).
- **Hậu điều kiện**: Danh mục `loai_xe` cập nhật, dùng cho UC-33/UC-34.

### UC-33. Cấu hình giá vé (theo bộ giá)

- **Actor**: Quản lý.
- **Tiền điều kiện**: Tuyến đã tồn tại (UC-31).
- **Khái niệm**: mỗi tuyến có nhiều **bộ giá** **nối liền nhau**; mỗi bộ có **ngày bắt đầu và ngày kết thúc (bắt buộc)** và gồm giá của MỌI chặng (mọi cặp khu vực mà điểm đi đứng trước điểm đến theo chiều đi của tuyến — VD tuyến Vinh – Hà Nội – Sapa có 3 chặng nên 1 bộ có 3 giá). **Bộ mới luôn bắt đầu ngay ngày liền sau ngày kết thúc của bộ cuối cùng** (không chồng, không hở); chỉ bộ đầu tiên của tuyến được chọn ngày bắt đầu (mặc định ngày mai). Chuyến khởi hành ngày nào dùng bộ giá bao ngày đó (chuyến về lệch +1 ngày thì lấy bộ theo ngày chuyến về khởi hành). **Không có giá theo mùa/dịp lễ.** Muốn đổi giá 1 chặng thì **bắt buộc tạo bộ mới** nối tiếp, các chặng còn lại giữ nguyên giá. **Sinh chuyến chỉ được trong khoảng các bộ giá** (UC-47): hết bộ cuối là hết hạn bán, muốn bán tiếp thì gia hạn hoặc tạo bộ mới.
- **Luồng chính** (mục 3.1):
  1. Chọn 1 tuyến, bấm "Tạo bộ giá mới".
  2. Ngày bắt đầu: tuyến chưa có bộ nào thì chọn (mặc định ngày mai); đã có bộ thì tự là ngày liền sau bộ cuối (không sửa được). Chọn **ngày kết thúc** (gợi ý 30 ngày, sửa tự do).
  3. Nhập giá gốc (`gia_goc`) cho **từng chặng** — giao diện điền sẵn giá của bộ đang áp dụng để chỉ cần sửa chặng cần đổi, và hiện luôn số tiền có dấu chấm phân cách để nhìn ra gõ thiếu/thừa số 0.
  4. Hệ thống **xem trước** và hiện màn hình xác nhận: khoảng ngày áp dụng, nối tiếp bộ nào, chặng nào đổi từ giá nào sang giá nào (chặng giữ nguyên chỉ đếm số lượng), cùng các **cảnh báo giá bất thường** (nếu có). Quản lý đọc lại rồi bấm "Xác nhận lưu" (hoặc "Tôi chắc chắn, vẫn lưu" khi có cảnh báo), hoặc quay lại sửa.
  5. Lưu bộ mới cùng toàn bộ giá trong 1 giao dịch.
- **Luồng rẽ nhánh**:
  - Bộ thiếu chặng, thừa chặng, chặng sai chiều, giá không dương hoặc **giá gốc không phải bội số của 10.000đ** (khớp bước làm tròn giá bán, mục 3.1) → chặn, báo rõ chặng nào.
  - Thiếu ngày kết thúc, ngày kết thúc trước ngày bắt đầu, hoặc ngày kết thúc ở quá khứ → chặn.
  - Cảnh báo giá bất thường (chỉ cảnh báo, vẫn lưu được nếu quản lý xác nhận): giá chặng dưới 50.000đ hoặc trên 5.000.000đ; giá chặng giảm hơn một nửa hoặc tăng hơn gấp đôi so với bộ liền trước; chặng ngắn nằm trong chặng dài mà lại đắt hơn chặng dài.
  - Ngày bắt đầu bộ đầu tiên ở quá khứ → chặn. Bắt đầu từ hôm nay trở về trước chỉ cho phép khi tuyến chưa có chuyến nào khởi hành từ ngày đó (tránh đổi giá chuyến đã sinh).
  - **Sửa/xóa bộ đã có**: vé đã đặt luôn giữ giá lúc khách giữ ghế nên đổi giá không ảnh hưởng vé cũ; nhưng chuyến đã sinh mà chưa có ai đặt sẽ nhận giá mới, nên bộ nào **đã được dùng để sinh chuyến** (tuyến có chuyến khởi hành trong khoảng ngày của bộ đó) thì **không sửa giá, không đổi ngày bắt đầu, không xóa** — kể cả khi chưa có khách đặt vé. Riêng **bộ cuối cùng** vẫn **kéo dài hoặc rút ngắn được ngày kết thúc** (gia hạn) nhưng không rút ngắn trước ngày của chuyến xa nhất đã sinh; muốn đổi giá thì tạo bộ mới nối tiếp.
  - **Bộ chưa có chuyến nào sinh ra**: sửa giá tự do; đổi ngày bắt đầu chỉ ở bộ đầu tiên; đổi ngày kết thúc và xóa chỉ ở bộ cuối cùng (bộ ở giữa mà đổi ngày/xóa sẽ làm hở hoặc chồng với bộ bên cạnh).
- **Theo dõi hạn giá**: trang Giá vé phân loại từng tuyến theo thời hạn của bộ giá cuối — *Đang có giá* (còn hơn 14 ngày), *Sắp hết hạn* (còn ≤ 14 ngày hoặc bộ đầu chưa tới ngày áp dụng), *Hết hạn / chưa có giá* (bộ cuối đã kết thúc hoặc tuyến chưa có bộ nào) — vì hết hạn thì không sinh được chuyến mới. Không còn trạng thái "thiếu chặng": bộ luôn đủ mọi chặng (chặn từ lúc nhập). Trang Lịch chạy chỉ báo "Chưa có bộ giá" và khóa nút Sinh chuyến khi tuyến chưa có bộ nào.
- **Hậu điều kiện**: bộ giá sẵn sàng — giá bán thực tế = `gia_goc × chuyen_xe.he_so_gia` (hệ số nhập ở lịch chạy và chốt vào chuyến lúc sinh, mục 3.1/3.5). Sinh chuyến (UC-47) chỉ được trong khoảng các bộ giá. UC-04 hiển thị giá theo bộ áp dụng cho ngày khởi hành của chuyến.

### UC-34. Quản lý xe

- **Actor**: Quản lý.
- **Tiền điều kiện**: `loai_xe` và `diem_don_tra` (văn phòng) liên quan đã tồn tại.
- **Luồng chính** (mục 3.1):
  1. Thêm mới hoặc sửa 1 `xe`: biển số, gán `loai_xe`, `diem_goc_id`, `tuyen_id` (nếu cố định tuyến).
  2. Lưu.
- **Luồng rẽ nhánh**:
  - `diem_goc_id` không phải `van_phong` → chặn, báo lỗi.
  - Sửa `trang_thai` sang `bao_tri`/`ngung_su_dung` → xe không còn được gán vào chuyến mới cho tới khi đổi lại `hoat_dong`.
  - Sửa `trang_thai` từ `bao_tri` về `hoat_dong` (xe sửa xong) → hệ thống ghi mốc **xe có mặt ở văn phòng gốc từ lúc này** (`co_mat_o_goc_tu`, chốt 13/12/2026). Nếu xe đang có ≥1 chuyến chạy thay bằng xe khác (mục 3.3) → thông báo **chỉ cho điều độ viên phụ trách tuyến của các chuyến đó**, nhắc trả về xe gốc ở chu trình xuất phát từ văn phòng gốc (UC-20).
- **Hậu điều kiện**: Xe sẵn sàng gán vào biên chế (UC-35) và chuyến (UC-44).

### UC-35. Quản lý biên chế xe

- **Actor**: Quản lý.
- **Tiền điều kiện**: Xe đã tồn tại (UC-34), nhân sự (tài xế/phụ xe) đã có hồ sơ/tài khoản.
- **Luồng chính** (mục 3.2, mục 8.7 điểm 1):
  1. Chọn 1 xe — hộp Biên chế hiện biên chế hiện tại (2 tài xế + ít nhất 1 phụ xe, chỗ còn trống nêu rõ) và xe đang đủ hay thiếu nhân sự.
  2. Chọn người để thêm từ danh sách nhân sự đang làm: lọc theo tài xế / phụ xe và theo "chưa có xe" / "đang ở xe khác", tìm theo **mã, tên, số điện thoại, email, biển số xe đang ở**; bấm vào một người để mở **hộp hồ sơ riêng** (có dấu × để đóng, không che danh sách) xem **toàn bộ hồ sơ nhân sự** trước khi thêm: họ tên, mã, số điện thoại, CCCD, ngày sinh, ngày vào làm, ảnh, tài khoản của phụ xe, từng giấy tờ (số, hạng, ngày cấp, ngày hết hạn, còn hạn / sắp / đã hết hạn, ảnh), đang ở xe nào. **Chỉ xem** — chỉnh sửa hồ sơ vẫn do `quan_ly_nhan_su` làm (mục 8.9).
  3. Gán/gỡ tài xế + phụ xe cố định (`xe_nhan_su`, `loai = co_dinh`); hộp cập nhật ngay trạng thái đủ/thiếu và tự chuyển sang chức danh còn thiếu.
- **Luồng rẽ nhánh**:
  - Tại bước chọn nhân sự đưa vào biên chế: hồ sơ đang `da_nghi_viec` → chặn, chỉ hồ sơ `dang_lam` mới được biên chế (mục 3.2). Người đang thuộc biên chế cố định của xe khác → chặn (gỡ khỏi xe đó trước); phụ xe chưa có tài khoản → chặn; xe đã đủ 2 tài xế cố định → chặn.
  - Xe chưa đủ nhân sự: trang Xe cảnh báo (trừ xe dự phòng) và xe không gán được chuyến cho tới khi đủ (mục 3.2).
- **Hậu điều kiện**: Biên chế cố định cập nhật — "chuyến của tôi" của phụ xe (UC-12/13/15/17) tự động phản ánh ngay, không cần sửa từng chuyến.

### UC-36. Tạo tài khoản cán bộ

- **Actor**: Quản lý (chỉ tạo `ke_toan`; `quan_ly` và `quan_ly_nhan_su` chỉ quản lý gốc tạo được; **không tạo vai trò vận hành**), hoặc Quản lý nhân sự (chỉ 4 vai trò vận hành). (chốt 6/11/2026)
- **Luồng chính** (mục 8.7 điểm 2, mục 8.9):
  1. Nhập email + họ tên + số điện thoại + vai trò muốn tạo (nhân viên vận hành/quầy vé/gửi hàng/điều độ viên/kế toán/quản lý/quản lý nhân sự) + văn phòng phụ trách. Họ tên và số điện thoại bắt buộc vì `nguoi_dung.ho_ten`/`so_dien_thoai` là cột `NOT NULL` (DATABASE.md mục 1.1); cán bộ tự sửa lại sau khi đăng nhập (UC-53). Văn phòng **chỉ bắt buộc với `nhan_vien_quay_ve`/`nhan_vien_gui_hang`** — `phu_xe`, `dieu_do_vien`, `ke_toan`, `quan_ly`, `quan_ly_nhan_su` không gắn văn phòng (mục 2).
  2. Hệ thống kiểm tra actor đang đăng nhập có quyền tạo đúng vai trò vừa chọn hay không (xem luồng rẽ nhánh).
  3. Hệ thống tạo tài khoản **đã xác nhận** (`da_xac_nhan = true`) kèm **mã nhân viên** tự sinh theo vai trò (mục 2) và **mật khẩu ban đầu mặc định `12345678`** (chỉ lưu bản băm; cố ý đơn giản vì chỉ dùng đến lần đổi mật khẩu đầu tiên) và nhắc người tạo báo mã và mật khẩu này cho cán bộ. Email do công ty cấp nên không cần xác minh qua OTP và hệ thống **không gửi email** lúc tạo.
  4. Người tạo báo mã nhân viên và mật khẩu ban đầu cho cán bộ (ngoài hệ thống, VD trực tiếp). Cán bộ đăng nhập bằng email + mật khẩu đó và nên **đổi mật khẩu ngay** (đổi mật khẩu, mục 2.1 điểm 5). OTP chỉ dùng về sau khi cán bộ quên mật khẩu (mục 2.1) — nếu làm mất mật khẩu ban đầu cũng dùng "Quên mật khẩu" với email công ty.
- **Luồng rẽ nhánh**:
  - Tại bước 1: email đã tồn tại → báo lỗi → nhập lại.
  - Tại bước 1: số điện thoại sai định dạng, hoặc vai trò cần văn phòng nhưng chưa chọn / chọn điểm không phải văn phòng → báo lỗi → nhập lại.
  - Tại bước 2: actor là `quan_ly_nhan_su` nhưng vai trò muốn tạo là `ke_toan`/`quan_ly`/`quan_ly_nhan_su` → chặn, báo "không đủ quyền" → kết thúc.
  - Tại bước 2: actor là `quan_ly` nhưng vai trò muốn tạo là vận hành (`phu_xe`, `nhan_vien_quay_ve`, `nhan_vien_gui_hang`, `dieu_do_vien`) → chặn, báo "không đủ quyền" (việc của quản lý nhân sự) → kết thúc.
  - Tại bước 2: actor là `quan_ly` **không phải tài khoản gốc** nhưng vai trò muốn tạo là `quan_ly` hoặc `quan_ly_nhan_su` → chặn, báo "chỉ tài khoản quản lý gốc mới tạo được" → kết thúc.
  - Tại bước 2: các trường hợp còn lại (đúng quyền) → tiếp tục bước 3.
- **Hậu điều kiện**: Cán bộ có tài khoản và mã nhân viên, đăng nhập được (UC-02).

#### Nhánh kèm theo — Đổi văn phòng của cán bộ

*Văn phòng của `nhan_vien_quay_ve` / `nhan_vien_gui_hang` được chọn lúc tạo tài khoản và là phạm vi làm việc của họ tại mỗi thời điểm. Khi nhân viên điều chuyển sang văn phòng khác, hoặc gán nhầm lúc tạo, dùng nhánh này thay vì khóa tài khoản rồi tạo tài khoản mới (tránh chia đôi lịch sử thao tác của cùng một người).*

- **Actor**: Quản lý nhân sự (`quan_ly` không còn làm (chốt 6/11/2026)).
- **Tiền điều kiện**: Tài khoản mục tiêu là `nhan_vien_quay_ve` hoặc `nhan_vien_gui_hang`.
- **Luồng chính**:
  1. Tìm cán bộ cần đổi văn phòng; hệ thống hiển thị văn phòng hiện tại.
  2. Chọn văn phòng mới và nhập **lý do** (bắt buộc, văn bản tự do, 1–200 từ).
  3. Hệ thống kiểm tra văn phòng mới hợp lệ và văn phòng cũ còn đủ người (xem luồng rẽ nhánh), rồi cập nhật văn phòng của cán bộ.
  4. Ghi nhật ký thao tác (văn phòng cũ → văn phòng mới, kèm lý do): `quan_ly_nhan_su` ghi `nhat_ky_quan_ly_nhan_su`, `quan_ly` ghi `nhat_ky_admin`.
- **Luồng rẽ nhánh**:
  - Tại bước 1: tài khoản mục tiêu không phải quầy vé / gửi hàng (các vai trò khác không gắn văn phòng) → chặn, báo "vai trò này không gắn văn phòng" → kết thúc.
  - Tại bước 3: điểm được chọn không phải văn phòng, hoặc trùng văn phòng hiện tại → báo lỗi → chọn lại.
  - Tại bước 1: cán bộ **chưa có văn phòng nào** (tài khoản cũ, tạo trước khi có quy tắc này) → thao tác được xem là gán văn phòng lần đầu, các bước còn lại như nhau (không có văn phòng cũ nên không áp dụng quy tắc "còn đủ người").
  - Tại bước 3: **văn phòng cũ phải còn ít nhất 1 nhân viên cùng vai trò** (quầy vé đếm riêng với quầy vé, gửi hàng đếm riêng với gửi hàng), tài khoản **đang hoạt động**, **không tính người chuyển đi** → nếu không còn ai thì chặn, báo "văn phòng hiện tại chỉ còn mình người này, cần có thêm nhân viên cùng chức vụ trước khi chuyển" → kết thúc. VD: văn phòng có 2 nhân viên gửi hàng thì chỉ 1 trong 2 người được chuyển. Nếu người chuyển đi đang bị khóa tài khoản thì họ vốn không được tính là người đang làm nên không áp dụng quy tắc này. Kiểm tra nằm trong cùng transaction và khóa dòng văn phòng cũ, để hai người cùng chuyển một lúc không làm văn phòng bị trống.
  - Tại bước 2: lý do để trống hoặc dài quá 200 từ → báo lỗi → nhập lại.
- **Hậu điều kiện**: Từ lần đăng nhập / request kế tiếp, cán bộ chỉ thấy và thao tác dữ liệu của văn phòng mới. Các đơn, vé đã xử lý ở văn phòng cũ **giữ nguyên** (thuộc văn phòng, không thuộc cán bộ); thông báo cho văn phòng (đơn mới, hàng tồn, sự cố) gửi tới cán bộ theo văn phòng hiện tại. Lịch sử thao tác của cán bộ vẫn giữ nguyên trên cùng một tài khoản.
- **Ghi chú**: **không chặn** đổi văn phòng khi cán bộ còn đơn đang xử lý (chốt 6/11/2026): quầy vé / gửi hàng không có trạng thái xử lý kéo dài như tài xế / phụ xe (mỗi thao tác xong trong vài giây), và quyền xem đơn tính theo văn phòng chứ không theo người thao tác — đơn đó vẫn do nhân viên còn lại của văn phòng cũ tiếp nhận, nên quy tắc "còn ít nhất 1 người cùng vai trò" ở trên là điều kiện đủ để văn phòng không bị bỏ trống.

### UC-37. Khóa / mở khóa tài khoản *(gộp từ UC-37 + UC-38 cũ)*

*Gộp UC-37 (khóa) và UC-38 (mở khóa) cũ: cùng actor, cùng quy tắc phân quyền, chỉ khác chiều đổi trạng thái.*

- **Actor**: Quản lý (gốc hoặc thường; **chỉ với tài khoản cấp cao**) hoặc Quản lý nhân sự (chỉ 4 vai trò vận hành) — mỗi bậc chỉ khóa / mở khóa được tài khoản **bậc thấp hơn** mình (xem quy tắc bậc ở luồng rẽ nhánh). (chốt 6/11/2026)
- **Luồng chính** (mục 8.7 điểm 5, mục 8.9):
  1. Tìm tài khoản **cán bộ** cần khóa (theo mã nhân viên, họ tên, email hoặc số điện thoại).
  2. Hệ thống kiểm tra actor có quyền khóa đúng tài khoản mục tiêu hay không (xem luồng rẽ nhánh).
  3. Nhập **lý do khóa (bắt buộc)** — chỉ là ô nhập chữ tự do, không chọn từ danh sách, tối đa 500 ký tự.
  4. Đặt `dang_hoat_dong = false`.
- **Luồng rẽ nhánh**:
  - Tại bước 2: tài khoản mục tiêu là **khách hàng** → chặn, báo "chức năng này chỉ áp dụng cho tài khoản cán bộ" → kết thúc (khách do hệ thống tự khóa, mục 9).
  - Tại bước 2: tài khoản mục tiêu là `quan_ly` gốc (`la_tai_khoan_goc = true`) → chặn tuyệt đối, không ai khóa được, kể cả `quan_ly` khác → kết thúc.
  - Tại bước 2: người thao tác chọn đúng tài khoản của chính mình → chặn, báo "không thể tự khóa chính mình" → kết thúc (tránh tự mất quyền truy cập).
  - Tại bước 2: **quy tắc bậc** — bậc từ cao xuống thấp: `quan_ly` gốc > (`quan_ly` thường = `ke_toan`) > `quan_ly_nhan_su` > 4 vai trò vận hành (`phu_xe`, `nhan_vien_quay_ve`, `nhan_vien_gui_hang`, `dieu_do_vien`). Chỉ khóa được tài khoản **bậc thấp hơn** mình; mục tiêu **cùng bậc hoặc cao hơn** → chặn, báo "không đủ quyền" → kết thúc. Cụ thể (chốt 6/11/2026): `quan_ly` gốc khóa được `quan_ly_nhan_su`, `ke_toan` và `quan_ly` khác; `quan_ly` thường chỉ khóa được `quan_ly_nhan_su`, **không** khóa được `quan_ly` khác hay `ke_toan` (cùng bậc); cả hai **không khóa** 4 vai trò vận hành (việc của `quan_ly_nhan_su`); `quan_ly_nhan_su` chỉ khóa được 4 vai trò vận hành, **không** khóa được `ke_toan` hay `quan_ly_nhan_su` khác.
  - Tại bước 2: các trường hợp còn lại → tiếp tục bước 3.
  - Tại bước 3: lý do để trống hoặc chỉ toàn khoảng trắng → báo "vui lòng nhập lý do" → nhập lại.
- **Ghi chú triển khai (23/10/2026)**: lý do khóa lưu vào nhật ký (`ghi_chu`): `quan_ly` (gốc hay thường) ghi vào `nhat_ky_admin`, `quan_ly_nhan_su` ghi vào `nhat_ky_quan_ly_nhan_su`. Khi khóa **điều độ viên** làm một tuyến không còn điều độ viên nào hoạt động, hệ thống sẽ cảnh báo "tuyến X chưa có người phụ trách" — **chưa làm**: bảng `dieu_do_vien_tuyen` đã có (24/10/2026) nhưng cảnh báo này chưa được code.
- **Hậu điều kiện**: Tài khoản không đăng nhập được nữa; lịch sử vẫn được giữ (không xóa cứng).
  Nếu tài khoản bị khóa là `phu_xe` đang thuộc biên chế xe (`xe_nhan_su`), hệ thống hiển thị cảnh báo "xe X thiếu phụ xe" và gửi thông báo (nêu họ tên kèm mã nhân viên) như UC-51 bước 5 — nhưng **không tự đổi biên chế** (khóa tạm thời chưa chắc là nghỉ việc; nếu là nghỉ việc thì dùng UC-51).

#### Nhánh kèm theo — trước đây là UC-38 (Mở khóa tài khoản)

- **Actor**: Quản lý (gốc hoặc thường; **chỉ với tài khoản cấp cao**) hoặc Quản lý nhân sự (chỉ 4 vai trò vận hành) — mỗi bậc chỉ khóa / mở khóa được tài khoản **bậc thấp hơn** mình (xem quy tắc bậc ở luồng rẽ nhánh). (chốt 6/11/2026)
- **Tiền điều kiện**: Tài khoản **cán bộ** đang bị khóa (do UC-37). Tài khoản khách hàng bị hệ thống tự khóa (mục 9) **không** mở lại được.
- **Luồng chính** (mục 8.7 điểm 6, mục 8.9):
  1. Tìm tài khoản cán bộ đang khóa.
  2. Hệ thống kiểm tra actor có quyền mở khóa đúng tài khoản mục tiêu hay không (cùng quy tắc UC-37).
  3. Xem lý do bị khóa trước đó, rồi nhập **lý do mở khóa (bắt buộc, chữ tự do)**.
  4. Đặt lại `dang_hoat_dong = true`.
- **Luồng rẽ nhánh**:
  - Tại bước 2: mục tiêu có bậc **cùng hoặc cao hơn** actor → chặn, báo "không đủ quyền" → kết thúc (cùng quy tắc bậc của UC-37).
  - Tại bước 3: lý do mở khóa để trống → báo lỗi → nhập lại.
- **Hậu điều kiện**: Tài khoản đăng nhập lại được.

### UC-39. Xem thống kê doanh thu/vận hành

- **Actor**: Phụ xe, Nhân viên quầy vé, Nhân viên gửi hàng, Điều độ viên, Quản lý, hoặc Quản lý nhân sự (phạm vi khác nhau).
- **Luồng chính**:
  1. Chọn khoảng thời gian + loại báo cáo muốn xem.
  2. Hệ thống lọc dữ liệu theo phạm vi của vai trò đang đăng nhập.
  3. Hệ thống tính động các chỉ số (doanh thu, tỷ lệ lấp đầy, số chuyến hủy/sự cố...) — không cache sẵn.
  4. Hiển thị báo cáo.
- **Luồng rẽ nhánh** (tại bước 2, theo vai trò):
  - Phụ xe → chỉ chuyến mình.
  - Nhân viên quầy vé → chỉ vé, điểm mình.
  - Nhân viên gửi hàng → chỉ hàng, điểm mình.
    - Trang Thống kê gửi hàng (09/12/2026) gồm 2 khối tách bạch. **Lúc này** (không theo kỳ, bấm ô là mở đúng danh sách đã lọc): chờ xếp xe (kèm số đơn quá 24 giờ), hàng gửi đang trên xe, hàng sắp tới, chưa gọi báo người nhận, chờ người nhận lấy, chờ quá 7 ngày, hàng tồn, **cước sẽ thu khi giao** (cước người nhận trả của hàng đang ở văn phòng). **Trong kỳ** (so với kỳ liền trước; kỳ đang diễn ra chỉ so với đúng số ngày đã qua của kỳ trước): đơn tiếp nhận + kg + kiện, cước phát sinh (đơn tiếp nhận chưa hủy, đã thu hay chưa), tiền mặt thu tại quầy, hàng tới văn phòng, đơn giao xong + % giao trong 7 ngày, thời gian chờ người nhận lấy trung bình (tới nơi → giao), thời gian chờ xếp xe trung bình (tạo → lên xe lần đầu), đơn hủy + đơn phải sửa + báo cáo sự cố hàng. Kèm phân bổ theo văn phòng nhận, loại hàng, lý do hủy và bảng đối soát theo nhân viên (số đơn tiếp nhận / giao + tiền).
  - Điều độ viên → điểm/tuyến mình phụ trách.
  - Quản lý → toàn hệ thống.
  - Quản lý nhân sự → chỉ **thống kê nhân sự** ở trang Tổng quan (quy mô, giấy tờ cần xử lý, biến động vào làm / nghỉ việc 12 tháng, thâm niên / độ tuổi / hạng bằng lái, tài khoản vận hành và biên chế — `tong_quan_nhan_su_service.py`); không có trang thống kê doanh thu / vận hành.
- **Hậu điều kiện**: Không thay đổi dữ liệu, chỉ đọc.

### UC-41. Hủy vé nhận hoàn toàn bộ khi chuyến đang hoãn hoặc gặp sự cố do lỗi nhà xe ⚠ *(gộp từ UC-41 + UC-42 cũ)*

*Gộp UC-41 (chuyến đang hoãn) và UC-42 (chuyến gặp sự cố do lỗi nhà xe) cũ: cùng actor, cùng mục tiêu hủy vé nhận hoàn 100% — chỉ khác điều kiện của chuyến.*

- **Actor**: Nhân viên quầy vé (thao tác thay khi khách gọi hotline/ra quầy yêu cầu — khách **không tự hủy loại này trên ứng dụng**), hoặc Phụ xe (hủy tại chỗ khi chuyến gặp sự cố do lỗi nhà xe và xe đã dừng từ 2 tiếng — `POST /phu-xe/chuyen/{id}/ve/{ve_id}/huy-hoan-tien`; chuyến chưa xuất phát thì phụ xe không có nút này). **Use case ngoại lệ ⚠** — chỉ xảy ra khi chuyến đang trong tình trạng "hoãn" (kết quả nhánh rẽ của UC-20), không phải thao tác thường ngày.
- **Tiền điều kiện**: Vé ở trạng thái `da_thanh_toan`, thuộc 1 chuyến `chua_khoi_hanh` đang gắn cờ "đang hoãn" (mục 3.3 — điều độ viên bấm "Báo hoãn", hoặc hệ thống tự hoãn khi tới giờ khởi hành mà chưa gán xe). **Không có mốc chờ 2 tiếng** — hủy được ngay khi chuyến đang hoãn. Phụ xe mới báo xe hỏng (UC-17) mà điều độ viên chưa báo hoãn thì chưa đủ điều kiện.
- **Luồng chính** (mục 3.3, mục 7):
  1. Khách xem thông báo chuyến đang hoãn kèm lý do (từ UC-20), quyết định không muốn/không thể chờ.
  2. Khách gọi hotline hoặc ra quầy; nhân viên quầy vé (văn phòng bất kỳ) tra vé, chọn "Hủy vé nhận hoàn tiền" trên vé thuộc chuyến đang hoãn.
  3. Hệ thống xác nhận vé đủ điều kiện (đúng `da_thanh_toan`, đúng chuyến đang gắn cờ "đang hoãn").
  4. Vé chuyển `da_huy`, tạo 1 dòng `lich_su_hoan_tien` (`ly_do = 'hoan_truoc_gio_chay'`, `so_tien = gia`, `trang_thai = 'cho_xu_ly'`).
  5. Xử lý hoàn tiền: vé có `ma_giao_dich_cong_thanh_toan` (đã trả qua VNPay) → gọi API hoàn tiền VNPay → thành công thì cập nhật `trang_thai = 'da_hoan_tu_dong'`, về thẳng nguồn khách đã trả; nếu trả tiền mặt hoặc API hoàn tiền thất bại → giữ `trang_thai = 'cho_xu_ly'`, dẫn sang UC-22 để `ke_toan` xử lý.
- **Luồng rẽ nhánh**:
  - Tại bước 3: vé không thuộc chuyến đang hoãn (chuyến đã tìm được xe, hết hoãn) → từ chối, giải thích chuyến đã có xe chạy bình thường → kết thúc.
  - Tại bước 3: chuyến chưa hoãn — kể cả khi phụ xe đã báo xe hỏng trước giờ chạy và đã quá giờ khởi hành → từ chối ("Vé không đủ điều kiện hủy nhận hoàn tiền"); khách chờ điều độ viên xử lý (đổi xe, báo hoãn hoặc xác nhận xe chạy được) → kết thúc.
- **Hậu điều kiện**: Vé kết thúc vòng đời ở `da_huy`, khách nhận đủ 100% giá vé — không bao gồm bồi thường thiệt hại phát sinh khác (mục 7). Chuyến vẫn tiếp tục "đang hoãn" bình thường cho các khách khác chưa hủy.

#### Nhánh kèm theo — trước đây là UC-42 (Hủy vé nhận hoàn toàn bộ khi chuyến gặp sự cố do lỗi nhà xe giữa đường)

- **Actor**: **Phụ xe** (thao tác ngay tại chỗ — chốt 07/12/2026), hoặc Nhân viên quầy vé (thay khách gọi hotline). **Use case ngoại lệ ⚠**.
- **Tiền điều kiện**: Vé đã trả tiền — **chưa lên xe (`da_thanh_toan`, đang chờ ở điểm sau) hoặc đang trên xe (`da_len_xe`)** — thuộc 1 chuyến đang `gap_su_co` với `loai_su_co = 'loi_nha_xe'`, chưa chạy tiếp, và **xe đã dừng từ ≥ 2 tiếng** (tính từ giờ xe dừng phụ xe ghi ở UC-17).
- **Mục đích**: khách chủ động chấm dứt nghĩa vụ phục vụ của nhà xe với vé này — nhận hoàn 100% và **tự thu xếp phương tiện khác**.
- **Luồng chính** (mục 7):
  1. Khách (đang trên xe hoặc gọi điện từ điểm chờ) báo không muốn / không thể chờ thêm.
  2. Phụ xe (hoặc quầy vé) chọn "Hủy vé, hoàn 100%" trên vé đó.
  3. Hệ thống xác nhận vé đủ điều kiện (đúng trạng thái, đúng chuyến lỗi nhà xe đang chờ xử lý, đủ 2 tiếng).
  4. Vé chuyển `da_huy`, tạo 1 dòng `lich_su_hoan_tien` (`ly_do = 'loi_nha_xe_giua_duong'`, `so_tien = gia`, `trang_thai = 'cho_xu_ly'`), ghi diễn biến (ai bấm, lúc nào).
  5. Xử lý hoàn tiền: trả qua VNPay → gọi API hoàn tiền → thành công thì `da_hoan_tu_dong`; tiền mặt hoặc API thất bại → giữ `cho_xu_ly`, dẫn sang UC-22.
- **Luồng rẽ nhánh**:
  - Tại bước 3: **xe dừng chưa đủ 2 tiếng** → từ chối hoàn; khách vẫn nhất quyết tự xuống → phụ xe ghi "khách xuống giữa đường", vé `da_xuong_xe`, **không hoàn**.
  - Tại bước 3: chuyến không còn `gap_su_co` (đã chạy tiếp), hoặc `loai_su_co = 'loi_khach_quan'` → từ chối (sự cố khách quan không có quyền hủy nhận hoàn, mục 7).
- **Hậu điều kiện**: Vé kết thúc ở `da_huy`, khách nhận đủ 100% giá vé, **hết nghĩa vụ phục vụ** (không còn được lên xe này nữa dù sau đó có xe thay thế). Chuyến vẫn tiếp tục xử lý sự cố cho các khách khác.

---

## 13. Việc cần làm tiếp (chưa nằm trong file này)

- ~~`ARCHITECTURE.md` cần viết lại theo domain mới~~ — **đã cập nhật xong** (repository/service/route theo domain nhà xe, thêm cơ chế xử lý hết hạn giữ chỗ/no-show, bỏ Cloudinary).
- ~~`DATABASE.md` cần viết lại theo domain mới~~ — **đã cập nhật xong** (đầy đủ bảng theo mục 2.1, 3–6, 9–10 của file này, kèm sơ đồ quan hệ và các giá trị tính động).
- `ERD.dbml`/`ERD.md` vẫn còn mô tả domain cũ — cần vẽ lại theo đúng các bảng trong `DATABASE.md`.
- `CI_CD_VA_DEPLOY.md` không cần đổi gì (không phụ thuộc domain).
