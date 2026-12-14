# Sơ đồ Use Case theo Tác nhân & Sơ đồ hoạt động (PlantUML)

> File này gồm 3 phần, đều dùng cú pháp **PlantUML** (dán vào [plantuml.com/plantuml](http://www.plantuml.com/plantuml) hoặc extension PlantUML trong VSCode để xem trước):
>
> 1. **Sơ đồ use case tách riêng theo từng tác nhân** — thay vì 1 sơ đồ toàn hệ thống to khó nhìn (bản gộp ở `USE_CASE.puml`).
> 2. **Sơ đồ hoạt động (activity diagram) cho từng use case** — chuyển thể từ đặc tả ở `NGHIEP_VU.md` mục 12.
> 3. **Sơ đồ lớp (class diagram) mức phân tích** — mục 3 cuối file, 4 sơ đồ theo nhóm nghiệp vụ (khác ERD ở `ERD.dbml`: có kế thừa và phương thức).
>
> **Toàn bộ sơ đồ dùng lời nói thường** — không dùng tên bảng/cột trong cơ sở dữ liệu, không dùng hàm hay ký hiệu kỹ thuật — để người đọc không cần biết code vẫn hiểu được. Chi tiết kỹ thuật (tên trạng thái, tên bảng, công thức) xem `NGHIEP_VU.md` và `DATABASE.md`.
>
> Mỗi use case chỉ làm đúng 1 việc có mục đích hoàn chỉnh; các nhánh rẽ bên trong (ví dụ chọn cách trả tiền) nằm chung trong 1 sơ đồ, không tách thành use case riêng.
>
> **Đánh số use case (dùng cho báo cáo):** file này đánh số **liên tục UC01 – UC40** (viết liền, không gạch ngang). `USE_CASE.puml` (sơ đồ toàn hệ thống) cũng dùng số mới; `NGHIEP_VU.md` và mã nguồn vẫn dùng **mã cũ dạng `UC-xx`** (có số bị nhảy do một số use case đã gộp hoặc bỏ trong quá trình làm). Tên sơ đồ hoạt động theo số mới, ví dụ `AD_UC06_...` là sơ đồ của UC06 (mã cũ UC-08). Bảng đối chiếu:
>
> | Số trong file này | Mã trong `NGHIEP_VU.md` / code | Tên use case | Gồm cả mã cũ đã gộp |
> |---|---|---|---|
> | UC01 | UC-01 | Đăng ký tài khoản |  |
> | UC02 | UC-02 | Đăng nhập |  |
> | UC03 | UC-03 | Quên mật khẩu |  |
> | UC04 | UC-04 | Tra cứu chuyến xe |  |
> | UC05 | UC-05 | Đặt vé online (chọn ghế, giữ chỗ, trả tiền) | UC-06, UC-07 |
> | UC06 | UC-08 | Hủy vé chưa thanh toán |  |
> | UC07 | UC-09 | Bán vé trực tiếp cho khách (tại quầy hoặc qua điện thoại) | UC-10 |
> | UC08 | UC-11 | In vé giấy cho khách đặt online hoặc qua điện thoại |  |
> | UC09 | UC-12 | Xác nhận khách lên xe | UC-14 |
> | UC10 | UC-13 | Xác nhận khách xuống xe |  |
> | UC11 | UC-15 | Cập nhật hành trình chuyến (xuất phát, đến điểm) | UC-16 |
> | UC12 | UC-17 | Báo xe gặp sự cố dọc đường |  |
> | UC13 | UC-18 | Thiết lập lịch chạy định kỳ |  |
> | UC14 | UC-19 | Xử lý khi xe gặp sự cố dọc đường (ngoại lệ) | UC-21, UC-43 (đã bỏ) |
> | UC15 | UC-20 | Đổi xe trước giờ khởi hành và gán lại xe gốc (ngoại lệ) | UC-40 |
> | UC16 | UC-22 | Kế toán chuyển khoản hoàn tiền |  |
> | UC17 | UC-23 | Nhận hàng gửi tại quầy và tính tiền cước |  |
> | UC18 | UC-24 | Giao hàng cho người nhận và thu tiền cước |  |
> | UC19 | UC-25 | Xử lý hàng chờ quá lâu tại điểm nhận | UC-46 |
> | UC20 | UC-26 | Xác nhận đã chất hàng lên xe |  |
> | UC21 | UC-27 | Xác nhận đã dỡ hàng khỏi xe |  |
> | UC22 | UC-29 | Quản lý khu vực (điểm đi, điểm đến) |  |
> | UC23 | UC-30 | Quản lý điểm đón, điểm trả |  |
> | UC24 | UC-31 | Tạo tuyến đường |  |
> | UC25 | UC-32 | Quản lý loại xe |  |
> | UC26 | UC-33 | Đặt giá vé cho từng cặp điểm |  |
> | UC27 | UC-34 | Quản lý xe |  |
> | UC28 | UC-35 | Phân tài xế và phụ xe cố định cho từng xe |  |
> | UC29 | UC-36 | Tạo tài khoản cho nhân viên/quản lý khác |  |
> | UC30 | UC-37 | Khóa / mở khóa tài khoản | UC-38 |
> | UC31 | UC-39 | Xem thống kê |  |
> | UC32 | UC-41 | Hủy vé nhận hoàn toàn bộ tiền khi chuyến đang hoãn hoặc gặp sự cố do lỗi nhà xe (ngoại lệ) | UC-42 |
> | UC33 | UC-44 | Gán xe cho chuyến | UC-45 |
> | UC34 | UC-47 | Sinh chuyến từ lịch chạy định kỳ |  |
> | UC35 | UC-48 | Quản lý chuyến đã sinh (xem, sửa giờ, xóa) |  |
> | UC36 | UC-49 | Quản lý hồ sơ nhân sự vận hành (tài xế, phụ xe) | UC-50 |
> | UC37 | UC-51 | Cho nghỉ việc nhân sự vận hành |  |
> | UC38 | UC-52 | Xem nhật ký thao tác |  |
> | UC39 | UC-53 | Xem và sửa thông tin cá nhân |  |
> | UC40 | UC-54 | Hủy đơn gửi hàng (hoàn cước trả trước tại quầy) |  |
>
> UC-28 (báo thất lạc / hư hỏng hàng) đã bỏ ngày 12/12/2026, không có trong bảng.

---

## 1. Sơ đồ Use Case theo từng tác nhân

> **Quan hệ giữa các use case** (nhãn viết bằng dấu « », vì một số trình xem coi `<<...>>` là thẻ HTML và chỉ hiện "<>"):
> - **«include» — bắt buộc**: use case chính luôn phải thực hiện use case được bao gồm. Mũi tên nét đứt **từ use case chính sang use case được bao gồm**. Ở đây mọi use case cần đăng nhập đều «include» **Đăng nhập** (UC02).
> - **«extend» — có thể có hoặc không**: use case gốc vẫn chạy bình thường khi không có phần mở rộng. Mũi tên nét đứt **từ use case mở rộng về use case gốc**. Các sơ đồ hiện chưa dùng quan hệ này.
> - **Tác nhân phụ "Cổng thanh toán" (VNPay)** — hệ thống bên ngoài, không tự bắt đầu use case: đường nối đi **từ use case sang cổng thanh toán**. Nối với UC05 (thu tiền đặt vé) và các use case có hoàn tiền tự động qua VNPay: UC14, UC15 (nhánh hủy chuyến trước giờ chạy), UC16 (thử hoàn lại qua VNPay), UC32.

### 1.1. Khách hàng

```plantuml
@startuml UseCase_KhachHang
left to right direction
actor "Khách hàng" as KH
actor "Cổng thanh toán" as CTT

rectangle "Hệ thống" {
  usecase "Đăng ký tài khoản" as UC01
  usecase "Đăng nhập" as UC02
  usecase "Quên mật khẩu" as UC03
  usecase "Tra cứu chuyến xe" as UC04
  usecase "Xem và sửa thông tin cá nhân" as UC39
  usecase "Đặt vé online\n(chọn ghế, giữ chỗ, trả tiền)" as UC05
  usecase "Hủy vé chưa thanh toán" as UC06
}

KH --> UC01
KH --> UC02
KH --> UC03
KH --> UC04
KH --> UC39
KH --> UC05
KH --> UC06

' Cổng thanh toán (VNPay) là tác nhân phụ: mũi tên đi từ use case sang, hệ thống gọi VNPay để thu tiền / hoàn tiền
UC05 --> CTT

UC05 ..> UC02 : «include»
UC06 ..> UC02 : «include»
UC39 ..> UC02 : «include»
@enduml
```

### 1.2. Phụ xe

```plantuml
@startuml UseCase_PhuXe
left to right direction
actor "Phụ xe" as PX
actor "Cổng thanh toán" as CTT
note right of PX
  Tài xế không có việc gì làm trên hệ thống
  (không có tài khoản) — chỉ nói miệng cho
  phụ xe biết khi xe gặp sự cố.
end note

rectangle "Hệ thống" {
  usecase "Đăng nhập" as UC02
  usecase "Quên mật khẩu" as UC03
  usecase "Xác nhận khách lên xe" as UC09
  usecase "Xác nhận khách xuống xe" as UC10
  usecase "Cập nhật hành trình chuyến\n(xuất phát, đến điểm)" as UC11
  usecase "Báo xe gặp sự cố\ndọc đường" as UC12
  usecase "Hủy vé nhận hoàn toàn bộ tiền tại chỗ\n(xe dừng do lỗi nhà xe từ 2 tiếng)" as UC32
  usecase "Xác nhận đã chất\nhàng lên xe" as UC20
  usecase "Xác nhận đã dỡ\nhàng khỏi xe" as UC21
  usecase "Xem thống kê\ncác chuyến của mình" as UC31
}

PX --> UC02
PX --> UC03
PX --> UC09
PX --> UC10
PX --> UC11
PX --> UC12
PX --> UC32
PX --> UC20
PX --> UC21
PX --> UC31
' Cổng thanh toán (VNPay) là tác nhân phụ: mũi tên đi từ use case sang, hệ thống gọi VNPay để thu tiền / hoàn tiền
UC32 --> CTT

UC09 ..> UC02 : «include»
UC10 ..> UC02 : «include»
UC11 ..> UC02 : «include»
UC12 ..> UC02 : «include»
UC32 ..> UC02 : «include»
UC20 ..> UC02 : «include»
UC21 ..> UC02 : «include»
UC31 ..> UC02 : «include»
@enduml
```

### 1.3. Nhân viên quầy vé

```plantuml
@startuml UseCase_NhanVienQuayVe
left to right direction
actor "Nhân viên quầy vé" as NVQV
actor "Cổng thanh toán" as CTT

rectangle "Hệ thống" {
  usecase "Đăng nhập" as UC02
  usecase "Quên mật khẩu" as UC03
  usecase "Hủy vé chưa thanh toán\ncho khách đặt qua điện thoại" as UC06
  usecase "Bán vé trực tiếp\n(tại quầy hoặc qua điện thoại)" as UC07
  usecase "In vé giấy cho khách\nđặt online hoặc qua điện thoại" as UC08
  usecase "Hủy vé nhận hoàn toàn bộ tiền khi chuyến\nđang hoãn hoặc gặp sự cố do lỗi nhà xe (ngoại lệ)" as UC32
  usecase "Xem thống kê vé\ncủa văn phòng mình" as UC31
}

NVQV --> UC02
NVQV --> UC03
NVQV --> UC06
NVQV --> UC07
NVQV --> UC08
NVQV --> UC32
NVQV --> UC31
' Cổng thanh toán (VNPay) là tác nhân phụ: mũi tên đi từ use case sang, hệ thống gọi VNPay để thu tiền / hoàn tiền
UC32 --> CTT

UC06 ..> UC02 : «include»
UC07 ..> UC02 : «include»
UC32 ..> UC02 : «include»
UC08 ..> UC02 : «include»
UC31 ..> UC02 : «include»
@enduml
```

### 1.4. Nhân viên gửi hàng

```plantuml
@startuml UseCase_NhanVienGuiHang
left to right direction
actor "Nhân viên gửi hàng" as NVGH

rectangle "Hệ thống" {
  usecase "Đăng nhập" as UC02
  usecase "Quên mật khẩu" as UC03
  usecase "Nhận hàng gửi tại quầy\nvà tính tiền cước" as UC17
  usecase "Giao hàng cho người nhận\nvà thu tiền cước" as UC18
  usecase "Xử lý hàng để quá lâu\nkhông ai tới lấy" as UC19
  usecase "Hủy đơn gửi hàng\n(hoàn cước trả trước tại quầy)" as UC40
  usecase "Xem thống kê hàng\ncủa văn phòng mình" as UC31
}

NVGH --> UC02
NVGH --> UC03
NVGH --> UC17
NVGH --> UC18
NVGH --> UC19
NVGH --> UC40
NVGH --> UC31

UC17 ..> UC02 : «include»
UC18 ..> UC02 : «include»
UC19 ..> UC02 : «include»
UC40 ..> UC02 : «include»
UC31 ..> UC02 : «include»
@enduml
```

### 1.5. Điều độ viên

```plantuml
@startuml UseCase_DieuDoVien
left to right direction
actor "Điều độ viên" as DDV
actor "Cổng thanh toán" as CTT
note right of DDV
  Ba việc "xử lý sự cố", "đổi xe" và
  "gán lại xe gốc" chỉ xảy ra khi có
  sự cố bất thường, không phải việc
  làm hằng ngày.
end note

rectangle "Hệ thống" {
  usecase "Gán xe cho chuyến" as UC33
  usecase "Đăng nhập" as UC02
  usecase "Quên mật khẩu" as UC03
  usecase "Xử lý khi xe gặp sự cố\ndọc đường (ngoại lệ)" as UC14
  usecase "Đổi xe chạy thay khi xe hỏng\nvà gán lại xe gốc (ngoại lệ)" as UC15
  usecase "Xem thống kê điểm\nvà tuyến mình phụ trách" as UC31
}

DDV --> UC02
DDV --> UC03
DDV --> UC33
DDV --> UC14
DDV --> UC15
DDV --> UC31
' Cổng thanh toán (VNPay) là tác nhân phụ: mũi tên đi từ use case sang, hệ thống gọi VNPay để thu tiền / hoàn tiền
UC14 --> CTT
UC15 --> CTT

UC33 ..> UC02 : «include»
UC14 ..> UC02 : «include»
UC15 ..> UC02 : «include»
UC31 ..> UC02 : «include»
@enduml
```

### 1.6. Quản lý

```plantuml
@startuml UseCase_QuanLy
left to right direction
actor "Quản lý" as QL
note right of QL
  Riêng việc tạo tài khoản quản lý mới
  hoặc quản lý nhân sự mới: chỉ tài khoản
  quản lý gốc (khởi tạo hệ thống) làm được.
  Cũng chỉ tài khoản gốc mới không thể
  bị khóa bởi bất kỳ ai.
end note

rectangle "Hệ thống" {
  usecase "Đăng nhập" as UC02
  usecase "Quên mật khẩu" as UC03
  usecase "Quản lý khu vực\n(điểm đi, điểm đến)" as UC22
  usecase "Quản lý điểm đón, điểm trả" as UC23
  usecase "Tạo tuyến đường" as UC24
  usecase "Quản lý loại xe\n(sơ đồ ghế, sức chứa)" as UC25
  usecase "Đặt giá vé cho\ntừng cặp điểm" as UC26
  usecase "Thiết lập lịch chạy định kỳ\n(cặp chiều đi + chiều về)" as UC13
  usecase "Sinh chuyến từ lịch chạy\n(cả cặp, chọn khoảng ngày)" as UC34
  usecase "Quản lý chuyến đã sinh\n(xem, sửa giờ, xóa)" as UC35
  usecase "Quản lý xe" as UC27
  usecase "Phân tài xế và phụ xe\ncố định cho từng xe" as UC28
  usecase "Xem nhật ký thao tác" as UC38
  usecase "Tạo tài khoản\ncho kế toán, quản lý,\nquản lý nhân sự" as UC29
  usecase "Khóa / mở khóa tài khoản\n(kế toán, quản lý, quản lý nhân sự)" as UC30
  usecase "Xem thống kê\ntoàn hệ thống" as UC31
}

QL --> UC02
QL --> UC03
QL --> UC22
QL --> UC23
QL --> UC24
QL --> UC25
QL --> UC26
QL --> UC13
QL --> UC34
QL --> UC35
QL --> UC27
QL --> UC28
QL --> UC38
QL --> UC29
QL --> UC30
QL --> UC31

UC22 ..> UC02 : «include»
UC23 ..> UC02 : «include»
UC24 ..> UC02 : «include»
UC25 ..> UC02 : «include»
UC26 ..> UC02 : «include»
UC13 ..> UC02 : «include»
UC34 ..> UC02 : «include»
UC35 ..> UC02 : «include»
UC27 ..> UC02 : «include»
UC28 ..> UC02 : «include»
UC38 ..> UC02 : «include»
UC29 ..> UC02 : «include»
UC30 ..> UC02 : «include»
UC31 ..> UC02 : «include»
@enduml
```

### 1.7. Kế toán

*Chỉ xử lý hoàn tiền cho phần không tự động được qua cổng thanh toán (khách trả tiền mặt) — không gắn văn phòng nào, thấy toàn bộ hệ thống.*

```plantuml
@startuml UseCase_KeToan
left to right direction
actor "Kế toán" as KT
actor "Cổng thanh toán" as CTT

rectangle "Hệ thống" {
  usecase "Đăng nhập" as UC02
  usecase "Quên mật khẩu" as UC03
  usecase "Chuyển khoản hoàn tiền\ncho khách" as UC16
}

KT --> UC02
KT --> UC03
KT --> UC16
' Cổng thanh toán (VNPay) là tác nhân phụ: mũi tên đi từ use case sang, hệ thống gọi VNPay để thu tiền / hoàn tiền
UC16 --> CTT

UC16 ..> UC02 : «include»
@enduml
```

### 1.8. Quản lý nhân sự

*Tạo/khóa/mở khóa tài khoản và quản lý hồ sơ (kèm giấy tờ) của nhân viên vận hành; không đụng tới tài khoản kế toán hay quản lý, không có quyền nghiệp vụ nào khác. Hệ thống tự nhắc khi giấy tờ sắp hết hạn.*

```plantuml
@startuml UseCase_QuanLyNhanSu
left to right direction
actor "Quản lý nhân sự" as QLNS

rectangle "Hệ thống" {
  usecase "Đăng nhập" as UC02
  usecase "Quên mật khẩu" as UC03
  usecase "Tạo tài khoản\ncho nhân viên vận hành" as UC29
  usecase "Khóa / mở khóa tài khoản\nnhân viên vận hành" as UC30
  usecase "Quản lý hồ sơ nhân sự vận hành\n(tài xế, phụ xe, giấy tờ)" as UC36
  usecase "Cho nghỉ việc nhân sự vận hành" as UC37
  usecase "Xem nhật ký thao tác\n(của chính mình)" as UC38
  usecase "Xem thống kê\ntoàn hệ thống" as UC31
}

QLNS --> UC02
QLNS --> UC03
QLNS --> UC29
QLNS --> UC30
QLNS --> UC36
QLNS --> UC37
QLNS --> UC38
QLNS --> UC31

UC29 ..> UC02 : «include»
UC30 ..> UC02 : «include»
UC36 ..> UC02 : «include»
UC37 ..> UC02 : «include»
UC38 ..> UC02 : «include»
UC31 ..> UC02 : «include»
@enduml
```

---

## 2. Sơ đồ hoạt động (Activity Diagram) theo use case

> **Quy ước vẽ:** chia làn (swimlane) theo người thực hiện — tác nhân, Hệ thống, Cổng thanh toán; việc làm ngoài hệ thống (tới quầy, chất hàng, chuyển khoản ngân hàng) nằm ở làn của người làm. Hình thoi để trống, nhãn mỗi nhánh ghi trong `[...]` và các nhãn loại trừ nhau; nhánh nào cũng có nhãn. Mỗi ô hành động là một việc, bắt đầu bằng động từ. Vòng lặp vẽ bằng hình thoi gộp, ô báo lỗi nằm trên đường quay lại. Không đặt ghi chú (note) trong hình để sơ đồ không bị kéo ngang — phần giải thích quy tắc nằm ở mục *Ghi chú* ngay dưới mỗi sơ đồ, ghi theo tên ô hành động; ghi chú không chứa luồng rẽ nhánh. Chữ trong ô và nhãn nhánh xuống dòng khoảng 30 ký tự.

### UC01. Đăng ký tài khoản

```plantuml
@startuml AD_UC01_DangKy
|Khách hàng|
start
:Nhập email, mật khẩu, họ\ntên, số điện thoại;
:Bấm "Đăng ký";
|Hệ thống|
if () then ([Email đã có tài khoản đang dùng])
  :Báo email đã được sử dụng;
  stop
else ([Email chưa được dùng])
endif
:Tạo tài khoản chưa kích hoạt;
repeat
  |Hệ thống|
  :Sinh mã xác nhận 6 số,\nhiệu lực 1 phút;
  :Gửi mã vào email của khách;
  |Khách hàng|
  :Nhập mã xác nhận;
  |Hệ thống|
  if () then ([Mã đúng và còn hạn])
    :Kích hoạt tài khoản;
    stop
  else ([Mã sai hoặc hết hạn])
    :Báo mã không hợp lệ;
  endif
  |Khách hàng|
repeat while () is ([Bấm gửi lại mã]) not ([Không gửi lại])
:Rời trang đăng ký;
stop
@enduml
```

*Ghi chú:*
- **Rời trang đăng ký:** Tài khoản vẫn chưa kích hoạt

### UC02. Đăng nhập

```plantuml
@startuml AD_UC02_DangNhap
|Người dùng|
start
:Nhập email, mật khẩu;
:Bấm "Đăng nhập";
|Hệ thống|
if () then ([Email chưa có tài khoản])
  :Báo "Sai email hoặc mật khẩu";
  stop
else ([Email đã có tài khoản])
endif
if () then ([Chưa xác nhận email])
  :Báo "Tài khoản chưa xác nhận";
  stop
else ([Đã xác nhận email])
endif
if () then ([Tài khoản bị khóa])
  :Báo "Tài khoản đã bị khóa";
  stop
else ([Tài khoản hoạt động])
endif
if () then ([Mật khẩu sai])
  :Báo "Sai email hoặc mật khẩu";
  stop
else ([Mật khẩu đúng])
endif
:Khởi tạo phiên đăng nhập;
:Chuyển vào trang theo vai trò;
stop
@enduml
```

### UC03. Quên mật khẩu

```plantuml
@startuml AD_UC03_QuenMatKhau
|Người dùng|
start
repeat
  |Người dùng|
  :Nhập email;
  :Bấm "Gửi mã";
  |Hệ thống|
  if () then ([Email có tài khoản])
    :Gửi mã xác nhận vào email;
  else ([Email không tồn tại])
  endif
  :Báo "Đã gửi mã nếu email có tồn tại";
  |Người dùng|
  :Nhập mã xác nhận;
  |Hệ thống|
backward :Báo mã không hợp lệ hoặc hết hạn;
repeat while () is ([Mã sai hoặc hết hạn]) not ([Mã hợp lệ])
|Người dùng|
:Nhập mật khẩu mới;
|Hệ thống|
:Cập nhật mật khẩu mới;
stop
@enduml
```

*Ghi chú:*
- **Báo "Đã gửi mã nếu email có tồn tại":** Câu báo giống nhau để không lộ email nào đã đăng ký

### UC04. Tra cứu chuyến xe

*Không cần đăng nhập — đây là trang chủ của hệ thống.*

```plantuml
@startuml AD_UC04_TraCuu
|Khách hàng|
start
:Chọn điểm đi, điểm đến;
:Chọn ngày đi;
:Bấm "Tìm chuyến";
|Hệ thống|
:Tìm chuyến chưa khởi hành, đúng\nngày, đi qua điểm đi rồi tới điểm\nđến theo chiều chạy;
:Loại các chuyến chưa có giá vé;
if () then ([Không có chuyến phù hợp])
  :Báo không tìm thấy chuyến;
  stop
else ([Có chuyến phù hợp])
endif
:Hiển thị danh sách chuyến kèm\nloại xe, giá vé, số ghế trống,\ngiờ đón và giờ đến dự kiến;
|Khách hàng|
:Chọn một chuyến;
|Hệ thống|
:Hiển thị sơ đồ ghế của chuyến;
stop
@enduml
```

*Ghi chú:*
- **Chọn điểm đi, điểm đến:** Chọn tỉnh trước, rồi khu vực
- **Hiển thị sơ đồ ghế của chuyến:** Chỉ cho biết ghế trống hay đã có người, không lộ thông tin người đặt

### UC05. Đặt vé online (chọn ghế, giữ chỗ, trả tiền)

*Một use case duy nhất vì chỉ khi trả tiền xong (hoặc cam kết trả tại quầy) thì khách mới thật sự đặt được vé — dừng ở bước giữ ghế thì chưa có giá trị gì.*

```plantuml
@startuml AD_UC05_DatVeOnline
|Khách hàng|
start
:Chọn ghế trên sơ đồ;
:Chọn điểm đón, điểm trả;
:Bấm "Tiếp tục";
|Hệ thống|
if () then ([Chưa đăng nhập])
  :Chuyển sang trang đăng nhập;
  |Khách hàng|
  :Đăng nhập;
  |Hệ thống|
  :Đưa khách về bước đang\nđặt với ghế đã chọn;
else ([Đã đăng nhập])
endif
|Hệ thống|
if () then ([Ghế đã có người bấm\n"Tiếp tục" trước])
  :Báo ghế đã có người chọn;
  :Làm mới sơ đồ ghế;
  stop
else ([Ghế còn trống])
endif
:Khóa ghế trên đoạn đã\nchọn trong 10 phút;
:Thêm lượt đặt vào giỏ hàng;
if () then ([Khách đang bị cấm trả tại quầy])
  :Hiển thị riêng hình thức VNPay;
else ([Không bị cấm])
  :Hiển thị hình thức VNPay\nvà trả tại quầy;
endif
|Khách hàng|
:Tích các ghế muốn thanh toán;
:Chọn hình thức thanh toán;
:Bấm "Thanh toán";
|Hệ thống|
:Nhả các ghế không được tích;
if () then ([Trả tại quầy])
  if () then ([Từ 2 vé và tổng tiền\ntrên 600.000đ])
    :Yêu cầu đặt cọc một nửa số vé\nqua VNPay trong 5 phút;
    |Cổng thanh toán|
    :Xử lý giao dịch đặt cọc;
    |Hệ thống|
    if () then ([Không trả cọc xong trong 5 phút])
      :Hủy toàn bộ vé của lượt đặt;
      :Mở lại ghế cho người khác;
      stop
    else ([Đã trả cọc])
    endif
  else ([1 vé hoặc tổng tiền\nkhông quá 600.000đ])
  endif
  |Hệ thống|
  :Báo đặt vé thành công;
  :Giữ vé tới khi xe rời điểm đón;
  |Khách hàng|
  if () then ([Ra quầy trước khi xe\nrời điểm đón])
    :Trả tiền, nhận vé giấy tại quầy;
    stop
  else ([Không ra quầy])
    |Phụ xe|
    :Xác nhận khách không đến;
    |Hệ thống|
    :Ghi nhận một lần bỏ vé;
    stop
  endif
else ([VNPay])
  |Hệ thống|
  :Báo chờ thanh toán trong 5 phút;
  |Khách hàng|
  :Bấm "Thanh toán VNPay";
  |Hệ thống|
  :Chuyển khách sang trang\nCổng thanh toán;
  |Cổng thanh toán|
  :Xử lý giao dịch quét QR\nhoặc nhập thẻ;
  :Trả kết quả giao dịch;
  |Hệ thống|
  if () then ([Thanh toán thành công])
    :Xác nhận vé đã thanh toán;
    stop
  else ([Thất bại, khách hủy\nhoặc quá 5 phút])
    :Hủy giữ ghế;
    :Mở lại ghế cho người khác;
    stop
  endif
endif
@enduml
```

*Ghi chú:*
- **Chọn ghế trên sơ đồ:** Chưa khóa gì — nhiều khách có thể cùng chọn một ghế
- **Thêm lượt đặt vào giỏ hàng:** Khách thoát giữa chừng thì ghế vẫn giữ trong giỏ hàng, bấm "Tiếp tục" trong giỏ để quay lại bước đang dở. Hết 10 phút chưa xong thì ghế tự nhả.
- **Hiển thị riêng hình thức VNPay:** Bị cấm khi bỏ vé 3 lần trong 30 ngày
- **Tích các ghế muốn thanh toán:** Bấm X để bỏ hẳn một ghế — ghế mở lại ngay
- **Giữ vé tới khi xe rời điểm đón:** Kể cả khi xe trễ hay hoãn
- **Trả tiền, nhận vé giấy tại quầy:** Xem UC08
- **Bấm "Thanh toán VNPay":** Có thể thoát rồi quay lại từ giỏ hàng miễn còn trong 5 phút

### UC06. Hủy vé chưa thanh toán

*Vé đã trả tiền rồi thì không hủy được qua use case này — trừ 2 ngoại lệ (chuyến đang hoãn, hoặc gặp sự cố do lỗi nhà xe mà xe đã dừng từ 2 tiếng), xem UC32. Khách tự hủy trên trang vé của mình, hoặc nhân viên quầy vé hủy thay khi khách gọi hotline.*

```plantuml
@startuml AD_UC06_HuyVe
|Khách hàng|
start
if () then ([Tự hủy trên trang vé của mình])
  :Bấm hủy vé giữ chỗ;
  |Hệ thống|
  if () then ([Vé đã trả tiền])
    :Báo vé đã thanh toán không hủy được;
    stop
  else ([Vé chưa trả tiền])
  endif
  if () then ([Lượt do quầy vé lập, chờ\nquét QR tại quầy])
    :Báo lượt này do quầy vé xử lý;
    stop
  else ([Lượt khách tự đặt])
  endif
  if () then ([Vé đang thanh toán VNPay\ntrong giỏ hàng])
    :Báo phải hủy cả lượt trong giỏ hàng;
    stop
  else ([Vé không đang thanh toán])
  endif
else ([Gọi hotline nhờ hủy])
  |Khách hàng|
  :Gọi hotline yêu cầu hủy;
  |Nhân viên quầy vé|
  :Tra lượt đặt chỗ;
  :Chọn các vé giữ chỗ cần hủy;
  |Hệ thống|
  if () then ([Lượt có vé đặt cọc hoặc\nđang chờ thanh toán QR])
    :Báo không hủy được;
    stop
  else ([Lượt hủy được])
  endif
endif
|Hệ thống|
if () then ([Đã qua giờ đón dự\nkiến trừ 5 phút])
  :Báo đã quá hạn hủy vé;
  stop
else ([Chưa qua mốc chốt])
endif
:Hủy các vé giữ chỗ;
:Mở lại ghế cho người khác;
stop
@enduml
```

*Ghi chú:*
- **Báo vé đã thanh toán không hủy được:** Trừ trường hợp ở UC32
- **Chọn các vé giữ chỗ cần hủy:** Bỏ trống = mọi vé hủy được của lượt
- **Báo không hủy được:** Lượt QR tự hết hạn nếu khách không trả
- **Hủy các vé giữ chỗ:** Vé đã trả tiền trong cùng lượt giữ nguyên

### UC07. Bán vé trực tiếp cho khách (tại quầy hoặc qua điện thoại)

*Nhân viên quầy vé bán vé cho khách đến trực tiếp hoặc gọi hotline — cùng một mục tiêu, chỉ khác điểm đón và cách trả tiền: tại quầy thu tiền ngay, hotline chỉ giữ chỗ.*

```plantuml
@startuml AD_UC07_BanVeTrucTiep
|Khách hàng|
start
if () then ([Tới quầy])
  :Hỏi mua vé tại quầy;
  |Nhân viên quầy vé|
  :Tìm chuyến đi từ khu vực\ncủa văn phòng mình;
else ([Gọi hotline])
  |Khách hàng|
  :Gọi hotline đặt vé;
  |Nhân viên quầy vé|
  :Tìm chuyến theo điểm đi,\nđiểm đến, ngày;
  :Chọn văn phòng đón trong\nkhu vực điểm đi;
endif
|Nhân viên quầy vé|
:Chọn điểm trả trong khu vực điểm đến;
:Chọn chuyến và ghế;
:Nhập số điện thoại khách;
|Hệ thống|
if () then ([Số đã có tài khoản\nhoặc từng mua vé])
  :Tự điền họ tên đã lưu;
else ([Khách mới])
  |Nhân viên quầy vé|
  :Nhập họ tên khách;
endif
|Nhân viên quầy vé|
if () then ([Khách mua tại quầy])
  if () then ([Trả tiền mặt])
    :Thu tiền mặt;
  else ([Chuyển khoản])
    |Khách hàng|
    :Quét mã QR tài khoản nhà xe;
    |Nhân viên quầy vé|
    :Kiểm tra đã nhận tiền;
  endif
  |Nhân viên quầy vé|
  :Bấm xác nhận đã thu tiền;
  |Hệ thống|
  :Ghi nhận vé đã thanh toán;
  |Nhân viên quầy vé|
  :In vé giấy cho khách;
  stop
else ([Khách đặt qua hotline])
  |Hệ thống|
  :Tạo vé giữ chỗ, chưa thu tiền;
  |Nhân viên quầy vé|
  :Báo mã đặt chỗ cho khách;
  :Hẹn khách tới văn phòng\nđón trả tiền, lấy vé;
  stop
endif
@enduml
```

*Ghi chú:*
- **Tìm chuyến đi từ khu vực của văn phòng mình:** Điểm đón là chính văn phòng này
- **Chọn chuyến và ghế:** Tối đa 8 ghế một lượt
- **Hẹn khách tới văn phòng đón trả tiền, lấy vé:** Xe rời điểm đón mà khách chưa tới thì phụ xe xác nhận khách không đến

### UC08. In vé giấy cho khách đặt online hoặc qua điện thoại

```plantuml
@startuml AD_UC08_InVeGiay
|Khách hàng|
start
:Đọc mã đặt chỗ hoặc số điện thoại;
|Nhân viên quầy vé|
:Tra vé của khách;
|Hệ thống|
if () then ([Không tìm thấy vé])
  :Báo không tìm thấy vé;
  |Nhân viên quầy vé|
  :Hỏi lại thông tin khách;
  stop
else ([Tìm thấy vé])
endif
|Nhân viên quầy vé|
:Đối chiếu tên và số điện thoại;
|Hệ thống|
if () then ([Điểm đón không phải\nvăn phòng này])
  |Nhân viên quầy vé|
  :Hướng dẫn khách tới\nđúng văn phòng đón;
  stop
else ([Điểm đón là văn phòng này])
endif
|Hệ thống|
switch ()
case ([Đã hủy / hết hạn / không đến])
  :Báo vé không còn dùng được;
  stop
case ([Giữ chỗ, trả tại quầy])
  |Hệ thống|
  if () then ([Còn vé cọc chưa trả hoặc đang\ntrả VNPay trực tuyến])
    :Báo phải hoàn tất thanh\ntoán trực tuyến trước;
    stop
  else ([Không vướng thanh\ntoán trực tuyến])
  endif
  if () then ([Hết hạn giữ chỗ hoặc chuyến\nđã kết thúc / đã hủy])
    :Báo không thu tiền được;
    stop
  else ([Vé còn hiệu lực])
  endif
  |Nhân viên quầy vé|
  switch ()
  case ([Tiền mặt])
    :Thu tiền mặt;
  case ([Chuyển khoản])
    :Kiểm tra đã nhận chuyển khoản;
  case ([Quét mã VNPay tại quầy])
    |Hệ thống|
    :Tạo mã thanh toán VNPay cho cả lượt;
    |Cổng thanh toán|
    :Xử lý giao dịch, trả kết quả;
    |Hệ thống|
    if () then ([Giao dịch thất bại])
      :Báo thanh toán không thành công;
      stop
    else ([Giao dịch thành công])
    endif
  endswitch
  |Hệ thống|
  :Ghi nhận các vé giữ chỗ của\nlượt đã thanh toán;
case ([Đã trả tiền])
  |Hệ thống|
endswitch
|Nhân viên quầy vé|
:In vé giấy cho khách;
stop
@enduml
```

*Ghi chú:*
- **Hướng dẫn khách tới đúng văn phòng đón:** Hoặc đổi điểm đón nếu khách muốn (nhánh kèm theo bên dưới)
- **Ghi nhận các vé giữ chỗ của lượt đã thanh toán:** Không chặn theo giờ trên lịch: xe trễ hay hoãn khách vẫn trả được tới khi xe rời điểm đón

#### Nhánh kèm theo — Đổi điểm đón / điểm trả của vé

*Nhân viên quầy vé đổi giúp khách điểm đón hoặc điểm trả của 1 vé, trong cùng khu vực nên giá vé giữ nguyên.*

```plantuml
@startuml AD_UC08_DoiDiemDonTra
|Khách hàng|
start
:Yêu cầu đổi điểm đón hoặc\nđiểm trả của vé;
|Nhân viên quầy vé|
:Tra vé;
:Bấm "Đổi điểm" trên vé;
|Hệ thống|
if () then ([Vé giữ chỗ hoặc đã trả tiền,\nchuyến chưa khởi hành])
else ([Vé không còn hiệu lực hoặc\nchuyến đã khởi hành])
  :Báo không đổi được;
  stop
endif
if () then ([Khách đang tự đặt vé\ntrực tuyến dở dang])
  :Báo chờ khách đặt xong;
  stop
else ([Không có lượt đặt dở dang])
endif
repeat
  |Nhân viên quầy vé|
  :Chọn điểm đón mới, điểm trả mới;
  :Bấm "Lưu";
  |Hệ thống|
backward :Báo lỗi điểm hoặc ghế;
repeat while () is ([Sai thứ tự lộ trình\nhoặc ghế đã có khách\ntrên đoạn mới]) not ([Hợp lệ])
:Cập nhật điểm đón, điểm trả của vé;
:Ghi lịch sử đổi điểm;
if () then ([Vé đã trả tiền])
  |Nhân viên quầy vé|
  :In lại vé giấy với điểm mới;
else ([Vé giữ chỗ])
endif
stop
@enduml
```

*Ghi chú:*
- **Yêu cầu đổi điểm đón hoặc điểm trả của vé:** Tại quầy hoặc gọi hotline
- **Chọn điểm đón mới, điểm trả mới:** Cùng khu vực với điểm cũ nên giá vé giữ nguyên
- **Cập nhật điểm đón, điểm trả của vé:** Các vé khác cùng lượt giữ nguyên

### UC09. Xác nhận khách lên xe

```plantuml
@startuml AD_UC09_LenXe
|Phụ xe|
start
:Mở danh sách khách cần lên\ntại điểm đang đứng;
repeat
  |Khách hàng|
  :Đưa vé cho phụ xe;
  |Phụ xe|
  :Bấm xác nhận khách lên xe;
  |Hệ thống|
  if () then ([Vé đúng chuyến, đã trả\ntiền, đón tại điểm này])
    :Ghi nhận khách đã lên xe;
  else ([Vé không hợp lệ])
    :Từ chối xác nhận;
  endif
  |Phụ xe|
repeat while () is ([Còn khách đang lên]) not ([Xong việc tại điểm])
:Bấm "Bắt đầu di chuyển";
|Hệ thống|
if () then ([Còn khách phải xuống\nhoặc hàng phải dỡ])
  :Chặn rời điểm;
  stop
else ([Đã xuống, dỡ đủ])
endif
if () then ([Còn khách chưa lên hoặc\nhàng chưa chất])
  if () then ([Khách chưa lên ở điểm\nđón dọc đường, chưa\ntới giờ đón])
    :Chặn rời điểm;
    |Phụ xe|
    :Tiếp tục đợi khách;
    stop
  else ([Đã tới giờ đón hoặc là\nđiểm xuất phát])
  endif
  |Hệ thống|
  :Hiển thị cảnh báo khách chưa\nlên, hàng chưa chất;
  |Phụ xe|
  if () then ([Ở lại xử lý tiếp])
    :Tiếp tục đợi tại điểm;
    stop
  else ([Tích xác nhận từng khách,\ntừng đơn rồi rời đi])
    |Hệ thống|
    :Ghi nhận khách chưa lên\nlà "không đến";
    :Tính vi phạm cho khách có\ntài khoản và báo khách;
    :Giữ hàng chưa chất chờ chuyến sau;
  endif
else ([Mọi khách đã lên, hàng đã chất])
endif
|Hệ thống|
:Cho xe rời điểm;
stop
@enduml
```

*Ghi chú:*
- **Mở danh sách khách cần lên tại điểm đang đứng:** Điểm xuất phát: bến mở từ 15 phút trước giờ chạy
- **Ghi nhận khách đã lên xe:** Bấm nhầm thì hoàn tác được khi xe còn đứng ở điểm này
- **Từ chối xác nhận:** Vé chưa trả tiền thì khách ra quầy trả trước
- **Bấm "Bắt đầu di chuyển":** Ở điểm xuất phát, nút này cũng là xác nhận xuất phát (UC11)
- **Tính vi phạm cho khách có tài khoản và báo khách:** Đủ 3 lần không đến trong 30 ngày thì bị khóa hình thức trả tại quầy. Tích nhầm hoặc khách đuổi kịp xe trước điểm kế tiếp (vé đã trả tiền) thì phụ xe hoàn tác: gỡ vi phạm, báo lại khách.
- **Cho xe rời điểm:** Hệ thống không tự đánh dấu "không đến" theo giờ

### UC10. Xác nhận khách xuống xe

```plantuml
@startuml AD_UC10_XuongXe
|Phụ xe|
start
:Mở danh sách khách cần xuống\ntại điểm đang đứng;
|Khách hàng|
:Xuống xe tại điểm trả;
|Phụ xe|
:Bấm xác nhận khách đã xuống;
|Hệ thống|
if () then ([Vé đã lên xe, xe đang ở\nđiểm trả của vé])
  :Ghi nhận khách đã xuống xe;
  stop
else ([Vé chưa lên xe hoặc xe\nkhông ở điểm trả])
  :Báo không xác nhận được;
  stop
endif
@enduml
```

*Ghi chú:*
- **Mở danh sách khách cần xuống tại điểm đang đứng:** Xe đã được xác nhận tới điểm (UC11)
- **Ghi nhận khách đã xuống xe:** Bấm nhầm thì hoàn tác được khi xe còn ở điểm trả (trừ điểm cuối khi chuyến đã hoàn thành). Ở điểm cuối vẫn xác nhận được dù chuyến vừa chuyển sang hoàn thành.
- **Báo không xác nhận được:** Xe đã rời điểm trả thì báo điều độ viên

### UC11. Cập nhật hành trình chuyến (xuất phát, đến điểm)

*Phụ xe báo mốc chạy của chuyến: xuất phát ở bến đầu tuyến, rồi mỗi lần xe tới một điểm dừng.*

```plantuml
@startuml AD_UC11_HanhTrinh
|Phụ xe|
start
if () then ([Xuất phát ở bến đầu tuyến])
  :Bấm "Bắt đầu di chuyển"\ntại điểm xuất phát;
  |Hệ thống|
  if () then ([Chuyến đang hoãn, xe còn\nbận chuyến khác hoặc còn\nbáo xe hỏng])
    :Chặn xuất phát, chờ\nđiều độ viên xử lý;
    stop
  else ([Xe sẵn sàng])
  endif
  if () then ([Chưa tới giờ khởi hành])
    :Chặn xuất phát sớm;
    stop
  else ([Đã tới giờ khởi hành])
  endif
  :Kiểm tra điều kiện rời điểm như UC09;
  :Chuyển chuyến sang đang chạy;
  stop
else ([Xe tới một điểm dừng])
  |Phụ xe|
  :Bấm xác nhận xe đã tới điểm;
  |Hệ thống|
  if () then ([Chưa rời điểm trước hoặc\nkhông phải điểm kế tiếp])
    :Báo phải xác nhận lần lượt từng điểm;
    stop
  else ([Đúng điểm kế tiếp])
  endif
  :Ghi giờ tới thực tế;
  :Báo giờ dự kiến mới cho\nkhách ở các điểm sau;
  :Mở danh sách khách lên / xuống,\nhàng chất / dỡ tại điểm;
  if () then ([Điểm cuối tuyến])
    :Chuyển chuyến sang hoàn thành;
    if () then ([Xe chạy thay, không còn\nchuyến được gán])
      :Đưa xe về văn phòng gốc;
    else ([Xe gốc hoặc còn chuyến được gán])
    endif
    stop
  else ([Chưa phải điểm cuối])
    |Phụ xe|
    :Bấm "Bắt đầu di chuyển" khi\nxong việc tại điểm;
    stop
  endif
endif
@enduml
```

*Ghi chú:*
- **Bấm "Bắt đầu di chuyển" tại điểm xuất phát:** Bến mở 15 phút trước giờ chạy; không có nút "Xuất phát" riêng
- **Chặn xuất phát, chờ điều độ viên xử lý:** Xe sửa xong thì phụ xe bấm "Xe đã sửa xong"
- **Mở danh sách khách lên / xuống, hàng chất / dỡ tại điểm:** Tới điểm không đánh dấu ai là không đến
- **Chuyển chuyến sang hoàn thành:** Phụ xe vẫn xác nhận nốt khách xuống, hàng dỡ
- **Đưa xe về văn phòng gốc:** Ghi giờ dự kiến tới nơi
- **Bấm "Bắt đầu di chuyển" khi xong việc tại điểm:** Quy tắc rời điểm như UC09

### UC12. Báo xe gặp sự cố dọc đường

```plantuml
@startuml AD_UC12_BaoSuCo
|Phụ xe|
start
:Nhận tin xe gặp vấn đề từ tài xế;
if () then ([Chuyến chưa xuất phát,\nxe hỏng ở bến])
  :Bấm "Báo xe hỏng, chưa chạy được";
  :Mô tả tình trạng xe;
  |Hệ thống|
  :Ghi nhận báo xe hỏng, chặn xuất phát;
  :Báo điều độ viên phụ trách tuyến;
  |Phụ xe|
  if () then ([Sửa xong ngay])
    :Bấm "Xe đã sửa xong";
    |Hệ thống|
    :Báo điều độ viên;
  else ([Chưa sửa được])
    |Điều độ viên|
    :Xử lý xe hỏng trước giờ chạy;
  endif
  |Phụ xe|
  :Xem quyết định ở "Diễn biến xử lý";
  stop
else ([Xe đang chạy trên đường])
  |Phụ xe|
  if () then ([Tự sửa được tại chỗ])
    :Sửa xe rồi đi tiếp;
    if () then ([Trễ đáng kể])
      :Bấm "Báo trễ", chọn thời gian trễ;
      |Hệ thống|
      :Báo khách trên chuyến\nvà điều độ viên;
    else ([Không trễ đáng kể])
    endif
    stop
  else ([Xe không đi tiếp được])
    |Phụ xe|
    :Bấm "Xe không đi tiếp được";
    repeat
      |Phụ xe|
      :Mô tả sự cố, nhập giờ xe dừng;
      :Chọn nguyên nhân: do nhà\nxe hay khách quan;
      :Bấm "Gửi";
      |Hệ thống|
    backward :Báo giờ dừng không hợp lệ;
    repeat while () is ([Giờ dừng ở tương lai hoặc\ntrước lúc xe xuất phát]) not ([Hợp lệ])
    :Chuyển chuyến sang gặp sự cố;
    :Tạm khóa lên / xuống xe;
    :Báo khách trên chuyến,\ncảnh báo điều độ viên;
    |Phụ xe|
    :Gửi thêm tình hình hiện\ntrường khi có tin mới;
    stop
  endif
endif
@enduml
```

*Ghi chú:*
- **Mô tả tình trạng xe:** Tối đa 300 ký tự
- **Báo điều độ viên phụ trách tuyến:** Không tự hoãn. Chưa hoãn thì khách chưa được hủy nhận hoàn (chỉ khi điều độ viên báo hoãn)
- **Xử lý xe hỏng trước giờ chạy:** Cho xe khác chạy thay, báo hoãn hoặc xác nhận xe vẫn chạy được (UC15)
- **Sửa xe rồi đi tiếp:** Không báo sự cố
- **Báo khách trên chuyến và điều độ viên:** Chuyến vẫn chạy bình thường
- **Báo khách trên chuyến, cảnh báo điều độ viên:** Xem UC14

### UC13. Thiết lập lịch chạy định kỳ

*Khách đặt được vé cho chuyến tận nhiều tuần/tháng sau, nhưng biển số xe cụ thể chỉ xuất hiện gần ngày chạy (giống cách các app đặt vé xe khách thật hoạt động) — vì vậy quản lý chỉ cần quyết định tuyến/giờ/loại xe từ trước, còn xe cụ thể do điều độ viên gán sau (xem use case riêng). Lịch chạy chỉ là "khuôn mẫu"; chuyến thật được sinh ra ở use case kế tiếp. Lịch luôn đi theo cặp chiều đi + chiều về nên không bao giờ có chuyến một chiều mà thiếu chiều còn lại.*

```plantuml
@startuml AD_UC13_LichDinhKy
|Quản lý|
start
switch ()
case ([Tạo cặp lịch mới])
  |Quản lý|
  :Chọn tuyến;
  |Hệ thống|
  if () then ([Tuyến chưa có thời gian\nchạy giữa các điểm])
    :Báo cần nhập thời gian\nchạy cho tuyến;
    stop
  else ([Tuyến đã có thời gian chạy])
  endif
  |Quản lý|
  :Chọn loại xe dùng chung\ncho hai chiều;
  :Nhập giờ khởi hành chiều\nđi và chiều về;
  :Nhập hệ số giá của cặp lịch;
  :Bấm "Lưu";
  |Hệ thống|
  :Tính giờ tới nơi của chiều đi;
  if () then ([Chiều đi kết thúc trong ngày\nmà chiều về khởi hành trước\ngiờ tới + 30 phút])
    :Báo chiều về phải khởi hành\nmuộn hơn ít nhất 30 phút;
    stop
  else ([Giờ chiều về hợp lệ])
  endif
  :Tính số ngày lệch của chiều về;
  if () then ([Đã có lịch y hệt: cùng\ntuyến, giờ, loại xe])
    :Báo trùng lịch, không lưu;
    stop
  else ([Không trùng lịch])
  endif
  :Lưu cặp lịch chiều đi và chiều về;
case ([Ngừng áp dụng cặp lịch])
  |Quản lý|
  :Bấm "Ngừng áp dụng";
  |Hệ thống|
  :Ngừng tạo chuyến mới\ncho cả hai chiều;
case ([Đổi hệ số giá])
  |Quản lý|
  :Nhập hệ số giá mới;
  |Hệ thống|
  :Lưu hệ số giá mới;
case ([Sửa hoặc xóa cặp lịch])
  |Hệ thống|
  if () then ([Cặp lịch đã từng tạo chuyến])
    :Báo không sửa, xóa được — hãy\nngừng cặp lịch rồi lập cặp mới;
  else ([Chưa tạo chuyến])
    |Quản lý|
    :Sửa giờ, loại xe hoặc xóa cả cặp;
    |Hệ thống|
    :Lưu thay đổi;
  endif
endswitch
stop
@enduml
```

*Ghi chú:*
- **Nhập hệ số giá của cặp lịch:** Mặc định 1
- **Tính số ngày lệch của chiều về:** Ví dụ tuyến chạy 6 tiếng: đi 23h00 thì tới 5h00 hôm sau, chiều về 7h00 chạy sau chuyến đi 1 ngày.
- **Lưu cặp lịch chiều đi và chiều về:** Chưa tạo chuyến nào. Lập lịch không cần bộ giá vé — thiếu giá chỉ chặn bước sinh chuyến
- **Ngừng tạo chuyến mới cho cả hai chiều:** Chuyến đã tạo, có thể đã bán vé, giữ nguyên
- **Lưu hệ số giá mới:** Chỉ áp dụng cho chuyến sinh sau; chuyến đã sinh giữ hệ số đã chốt

### UC14. Xử lý khi xe gặp sự cố dọc đường (ngoại lệ)

*Nguyên tắc: chuyến không bao giờ bị bỏ dở giữa đường vì lỗi nhà xe — luôn tìm xe thay. Chỉ sự cố khách quan (thiên tai, sạt lở, bão lũ...) mới có thể phải hủy chuyến; khi đó xe quay về theo lộ trình, trả khách về đúng điểm đã lên và trả hàng về đúng văn phòng gửi. Lỗi nhà xe: khách chỉ được hủy nhận hoàn tiền khi xe đã dừng từ 2 tiếng trở lên; khách chờ tiếp thì không hoàn. Phụ xe chỉ báo sự cố khi xe không tự đi tiếp được.*

```plantuml
@startuml AD_UC14_XuLySuCo
|Điều độ viên|
start
:Nhận cảnh báo xe không đi tiếp được;
:Gọi phụ xe, tài xế nắm tình hình;
if () then ([Phụ xe chọn nhầm nguyên nhân])
  :Đổi nguyên nhân sự cố;
else ([Nguyên nhân đúng])
endif
|Điều độ viên|
:Gửi tình hình, giờ dự kiến chạy lại;
|Hệ thống|
:Báo khách và phụ xe;
|Điều độ viên|
if () then ([Do nhà xe])
  repeat
    |Điều độ viên|
    :Chọn xe tới thay;
    |Hệ thống|
  backward :Báo lý do chặn;
  repeat while () is ([Xe không hoạt động, đang ở\nchuyến khác, trùng lịch hoặc\nkhông nằm trên tuyến]) not ([Xe hợp lệ])
  :Chuyển xe hỏng sang bảo trì;
  :Giao các chuyến chưa chạy của\nxe hỏng cho xe thay;
  :Báo khách và phụ xe;
  |Điều độ viên|
  if () then ([Xe thay hỏng trên đường tới])
    :Bấm "Xe thay hỏng trên đường";
    |Hệ thống|
    :Chuyển xe thay sang bảo trì;
    |Điều độ viên|
    :Điều xe khác tới thay;
  else ([Xe thay tới bình thường])
  endif
  |Phụ xe|
  if () then ([Khách muốn bỏ chuyến\ntrong lúc chờ])
    if () then ([Xe đã dừng từ 2 tiếng])
      :Hủy vé, hoàn 100% tiền vé;
    else ([Xe dừng chưa đủ 2 tiếng])
      :Ghi nhận khách xuống giữa\nđường, không hoàn;
    endif
  else ([Khách chờ tiếp])
  endif
  |Phụ xe|
  :Chuyển khách và hàng sang xe thay;
  :Bấm "Chạy tiếp" khi xe thay tới;
  |Hệ thống|
  :Chuyển chuyến về đang chạy;
  stop
else ([Khách quan: thiên tai,\nsạt lở, bão lũ])
  |Điều độ viên|
  if () then ([Còn đi tiếp được, chờ\nđường thông])
    |Phụ xe|
    :Chờ tại chỗ cùng khách;
    :Bấm "Chạy tiếp" khi đường thông;
    |Hệ thống|
    :Chuyển chuyến về đang chạy;
    stop
  else ([Không thể đi tiếp])
    |Điều độ viên|
    :Bấm "Hủy chuyến, xe quay\nvề", nhập lý do;
    |Hệ thống|
    :Hủy chuyến và các vé chưa lên xe;
    :Ghi nhận hoàn 100% các\nvé chưa tới nơi;
    if () then ([Vé có giao dịch VNPay riêng])
      :Gửi yêu cầu hoàn tiền;
      |Cổng thanh toán|
      :Xử lý yêu cầu hoàn tiền;
      |Hệ thống|
      if () then ([Hoàn thành công])
        :Ghi nhận đã hoàn tự động;
      else ([Cổng báo lỗi])
        :Chuyển vào danh sách chờ kế toán;
      endif
    else ([Tiền mặt, chuyển khoản hoặc\nVNPay chung nhiều vé])
      |Hệ thống|
      :Chuyển vào danh sách chờ kế toán;
    endif
    |Hệ thống|
    :Báo khách, phụ xe, quầy vé,\nquản lý, kế toán, văn phòng\ngửi và nhận hàng;
    |Phụ xe|
    repeat
      :Đưa xe quay về điểm đã\nđi qua gần nhất;
      :Trả khách về đúng điểm đã lên;
      :Trả hàng về văn phòng\ngửi của từng đơn;
    repeat while () is ([Còn khách hoặc hàng chưa trả về]) not ([Đã trả hết])
    :Bấm "Đã quay về xong";
    stop
  endif
endif
@enduml
```

*Ghi chú:*
- **Nhận cảnh báo xe không đi tiếp được:** Kèm nguyên nhân và giờ xe dừng
- **Đổi nguyên nhân sự cố:** Chỉ khi chưa hoàn tiền cho khách nào
- **Báo khách và phụ xe:** Gửi lại được mỗi khi có tin mới
- **Chọn xe tới thay:** Mỗi sự cố điều 1 lần; khác loại hoặc thiếu nhân sự chỉ cảnh báo
- **Điều xe khác tới thay:** Cùng quy tắc chọn xe thay như trên
- **Hủy vé, hoàn 100% tiền vé:** Xem UC32
- **Chuyển khách và hàng sang xe thay:** Khách chờ tiếp không được hoàn, vẫn được chở tới nơi
- **Bấm "Chạy tiếp" khi xe thay tới:** Điều độ viên cũng bấm được
- **Chờ tại chỗ cùng khách:** Bất khả kháng nên không hoàn tiền; khách tự xuống thì phụ xe ghi nhận, không hoàn
- **Ghi nhận hoàn 100% các vé chưa tới nơi:** Khách đã xuống là đã được phục vụ xong
- **Báo khách, phụ xe, quầy vé, quản lý, kế toán, văn phòng gửi và nhận hàng:** Quầy vé gọi cho khách không có tài khoản
- **Trả hàng về văn phòng gửi của từng đơn:** Đơn quay lại chờ vận chuyển, gỡ khỏi chuyến

### UC15. Đổi xe trước giờ khởi hành và gán lại xe gốc (ngoại lệ)

*Điều độ viên quản lý xe chạy thay: cho xe khác chạy thay khi xe gốc không chạy được chuyến sắp tới (xe hỏng, hoặc còn kẹt ở chuyến trước gặp sự cố), và trả chu trình về xe gốc khi xe đó đã sửa xong. Chỉ đổi "xe đang thực sự lăn bánh", không đổi xe gốc của chuyến nên tài xế và phụ xe vẫn là người của xe gốc. Chưa có xe thay thì báo hoãn, giữ nguyên giờ chạy; chuyến chỉ bị hủy trước giờ chạy khi bất khả kháng (nhánh kèm theo bên dưới).*

```plantuml
@startuml AD_UC15_DoiXe
|Điều độ viên|
start
switch ()
case ([Xe gốc không chạy được\nchuyến sắp tới])
  |Hệ thống|
  :Hiện thẻ chu trình ở\n"Cần xử lý ngay";
  |Điều độ viên|
  if () then ([Lỗi nhẹ đã khắc phục,\nxe vẫn chạy được])
    :Bấm "Xe vẫn chạy được";
    |Hệ thống|
    :Đóng báo xe hỏng, cho phép xuất phát;
    stop
  else ([Xe gốc không chạy được])
  endif
  |Hệ thống|
  :Liệt kê xe chạy thay đủ điều kiện;
  if () then ([Có xe đủ điều kiện])
    |Điều độ viên|
    :Chọn xe chạy thay, ghi lý do;
    |Hệ thống|
    :Gán xe chạy thay cho các chuyến\nchưa khởi hành của chu trình;
    :Tắt hoãn, đóng báo xe hỏng;
    :Báo khách biển số xe mới, báo phụ xe;
    :Ghi diễn biến và nhật ký điều độ;
    stop
  else ([Chưa có xe])
    |Điều độ viên|
    :Bấm "Báo hoãn", nhập lý do;
    |Hệ thống|
    :Đánh dấu chuyến đang hoãn,\ngiữ nguyên giờ chạy;
    :Báo khách và phụ xe;
    |Điều độ viên|
    :Tiếp tục tìm xe chạy thay;
    stop
  endif
case ([Xe gốc đã sửa xong])
  |Quản lý|
  :Chuyển xe gốc sang hoạt động;
  |Hệ thống|
  :Ghi xe có mặt ở văn phòng gốc;
  :Nhắc điều độ viên;
  |Điều độ viên|
  :Chọn chu trình đang chạy thay;
  :Bấm "Trả về xe gốc";
  |Hệ thống|
  :Hiển thị xem trước các\nchu trình sẽ trả;
  if () then ([Chu trình được chọn bị chặn])
    :Báo lý do, không trả chu trình nào;
    stop
  else ([Trả được])
  endif
  |Điều độ viên|
  :Xác nhận trả về xe gốc;
  |Hệ thống|
  :Trả lần lượt các chu trình trả được;
  :Báo khách biển số xe;
  :Ghi diễn biến và nhật ký điều độ;
  if () then ([Xe chạy thay còn chuyến được gán])
    :Giữ xe chạy thay ở lại;
  else ([Không còn chuyến])
    :Đưa xe chạy thay về văn phòng gốc;
  endif
  stop
endswitch
@enduml
```

*Ghi chú:*
- **Hiện thẻ chu trình ở "Cần xử lý ngay":** Phụ xe báo xe hỏng, xe gốc đang bảo trì, hoặc xe còn kẹt ở chuyến trước
- **Liệt kê xe chạy thay đủ điều kiện:** Cùng quy tắc gán xe (UC33); khác loại chỉ cảnh báo
- **Gán xe chạy thay cho các chuyến chưa khởi hành của chu trình:** Xe gốc giữ nguyên nên tài xế, phụ xe vẫn là người của xe gốc
- **Báo khách và phụ xe:** Khách đã trả tiền được hủy nhận hoàn 100% (UC32)
- **Tiếp tục tìm xe chạy thay:** Có xe thì cho chạy thay (tự hết hoãn); xe gốc sửa xong nhanh thì "Bỏ hoãn"
- **Hiển thị xem trước các chu trình sẽ trả:** Lý do chặn / cảnh báo, tổ lái xe gốc, xe chạy thay đi đâu — chưa đổi gì
- **Báo lý do, không trả chu trình nào:** Xe gốc chưa sửa xong, sai vị trí, trùng lịch hoặc thiếu nhân sự
- **Trả lần lượt các chu trình trả được:** Chu trình sau bị chặn thì giữ xe chạy thay

#### Nhánh kèm theo — Hủy chuyến trước giờ chạy do bất khả kháng

```plantuml
@startuml AD_UC15_HuyTruocGioChay
|Điều độ viên|
start
:Bấm "Hủy chuyến" trên\nchuyến không thể chạy;
:Nhập lý do hủy;
|Hệ thống|
if () then ([Chuyến đã khởi hành])
  :Từ chối hủy;
  stop
else ([Chuyến chưa khởi hành])
endif
:Lưu ảnh chụp vé, đơn hàng\nvào nhật ký điều độ;
:Hủy chuyến và các vé\ngiữ chỗ chưa trả;
:Ghi nhận hoàn 100% các\nvé đã trả tiền;
:Trả đơn hàng đã chất về\nvăn phòng gửi;
if () then ([Vé có giao dịch VNPay riêng])
  :Gửi yêu cầu hoàn tiền;
  |Cổng thanh toán|
  :Xử lý yêu cầu hoàn tiền;
  |Hệ thống|
  if () then ([Hoàn thành công])
    :Ghi nhận đã hoàn tự động;
  else ([Cổng báo lỗi])
    :Chuyển vào danh sách chờ kế toán;
  endif
else ([Tiền mặt, chuyển khoản hoặc\nVNPay chung nhiều vé])
  |Hệ thống|
  :Chuyển vào danh sách chờ kế toán;
endif
|Hệ thống|
:Báo khách, phụ xe, văn\nphòng gửi hàng, quầy vé,\nquản lý, kế toán;
stop
@enduml
```

*Ghi chú:*
- **Bấm "Hủy chuyến" trên chuyến không thể chạy:** Bất khả kháng, VD sạt lở đèo, thiên tai chặn đường
- **Từ chối hủy:** Chuyến đang chạy gặp sự cố thì dùng "Hủy chuyến, xe quay về" (UC14)
- **Báo khách, phụ xe, văn phòng gửi hàng, quầy vé, quản lý, kế toán:** Không tự hủy dây chuyền chuyến khác — chuyến nào không chạy được thì hủy từng chuyến

### UC16. Kế toán chuyển khoản hoàn tiền

*Chỉ xử lý phần không tự động hoàn được qua cổng thanh toán (khách trả tiền mặt, hoặc cổng báo lỗi) — vì tiền mặt không có giao dịch điện tử nào để đảo ngược tự động. Kế toán xem được danh sách chờ xử lý của toàn hệ thống, không giới hạn theo văn phòng.*

```plantuml
@startuml AD_UC16_KeToanHoanTien
|Kế toán|
start
:Mở danh sách hoàn tiền đang chờ;
:Chọn một khoản, xem chi tiết;
if () then ([Khách đã trả qua VNPay])
  :Bấm "Thử hoàn lại qua VNPay";
  |Hệ thống|
  :Gửi yêu cầu hoàn tiền;
  |Cổng thanh toán|
  :Xử lý yêu cầu hoàn tiền;
  |Hệ thống|
  if () then ([Cổng chấp nhận])
    :Cập nhật khoản thành\n"đã hoàn tự động";
    stop
  else ([Cổng từ chối])
    :Hiển thị lý do từ chối;
  endif
else ([Tiền mặt hoặc chuyển\nkhoản tại quầy])
endif
|Kế toán|
:Gọi khách theo số điện thoại đã lưu;
:Ghi kết quả cuộc gọi;
if () then ([Chưa lấy được tài\nkhoản ngân hàng])
  :Ghi hẹn gọi lại;
  stop
else ([Lấy được tài khoản ngân hàng])
endif
:Lưu tài khoản nhận tiền;
:Bấm "Bắt đầu chuyển khoản";
|Hệ thống|
:Ghi nhận người đang chuyển;
|Kế toán|
:Chuyển khoản qua ứng dụng\nngân hàng của công ty;
if () then ([Chưa chuyển được])
  :Bấm "Thôi, chưa chuyển";
  stop
else ([Đã chuyển xong])
endif
:Nhập mã giao dịch, xác\nnhận đã chuyển;
|Hệ thống|
:Cập nhật khoản thành "đã hoàn\nchuyển khoản thủ công";
:Ghi người xử lý và thời điểm;
stop
@enduml
```

*Ghi chú:*
- **Mở danh sách hoàn tiền đang chờ:** Toàn hệ thống; khoản tới giờ hẹn gọi lại lên đầu, rồi khoản chờ lâu nhất
- **Cập nhật khoản thành "đã hoàn tự động":** Lưu mã hoàn, người bấm
- **Gọi khách theo số điện thoại đã lưu:** Không xử lý theo cuộc gọi đến tự xưng là khách
- **Ghi hẹn gọi lại:** Giờ hẹn phải ở tương lai
- **Lưu tài khoản nhận tiền:** Sửa được tới khi bắt đầu chuyển
- **Ghi nhận người đang chuyển:** Kế toán khác chỉ "Nhận chuyển thay" sau khi hỏi lại

### UC17. Nhận hàng gửi tại quầy và tính tiền cước

*Chỉ chọn được tuyến muốn gửi qua, không chọn chuyến cụ thể nào — bất kỳ xe nào chạy đúng tuyến này sau đó đều có thể chở hàng (xem use case xác nhận chất hàng lên xe).*

```plantuml
@startuml AD_UC17_NhanHangGui
|Người gửi|
start
:Mang hàng tới quầy văn phòng gửi;
|Nhân viên gửi hàng|
:Nhập số điện thoại, tên\nngười gửi và người nhận;
:Chọn văn phòng nhận;
|Hệ thống|
if () then ([Văn phòng nhận cùng\nkhu vực văn phòng gửi])
  :Báo chỉ nhận gửi tới khu vực khác;
  stop
else ([Khác khu vực])
endif
:Liệt kê tuyến đi qua cả\nhai văn phòng;
if () then ([Không có tuyến phù hợp])
  :Báo không gửi được hàng tuyến này;
  stop
else ([Có tuyến phù hợp])
endif
|Nhân viên gửi hàng|
:Chọn tuyến;
:Nhập loại hàng, mô tả, số\nkiện, cân nặng, kích thước;
if () then ([Hàng cấm gửi])
  :Từ chối nhận hàng;
  stop
else ([Hàng được gửi])
endif
:Tính và nhập tiền cước;
:Báo giá cho người gửi;
|Người gửi|
if () then ([Người gửi trả trước])
  :Trả tiền cước;
  |Nhân viên gửi hàng|
  :Tích "đã thu";
else ([Người nhận trả khi lấy hàng])
endif
|Nhân viên gửi hàng|
:Bấm "Lưu đơn";
|Hệ thống|
:Tạo đơn chờ vận chuyển,\nsinh mã vận đơn;
|Nhân viên gửi hàng|
:In biên nhận cho người gửi;
stop
@enduml
```

*Ghi chú:*
- **Nhập số điện thoại, tên người gửi và người nhận:** Gợi ý tên từ các đơn cũ
- **Chọn tuyến:** Không chọn chuyến cụ thể
- **Tạo đơn chờ vận chuyển, sinh mã vận đơn:** Chưa gắn chuyến cụ thể; bấm lưu 2 lần không tạo trùng đơn
- **In biên nhận cho người gửi:** Kèm mã QR tra cứu đơn và số điện thoại văn phòng

### UC18. Giao hàng cho người nhận và thu tiền cước

```plantuml
@startuml AD_UC18_GiaoHang
|Hệ thống|
start
:Nhắc văn phòng nhận gọi\nbáo người nhận;
|Nhân viên gửi hàng|
:Gọi báo người nhận;
:Ghi kết quả cuộc gọi;
|Người nhận|
:Tới quầy, đọc mã vận đơn\nhoặc số điện thoại;
|Nhân viên gửi hàng|
:Tra đơn;
|Hệ thống|
if () then ([Không thấy đơn của\nvăn phòng mình])
  |Nhân viên gửi hàng|
  :Hỏi lại thông tin người nhận;
  stop
else ([Tìm thấy đơn])
endif
|Hệ thống|
if () then ([Đơn chưa tới, đã giao\nhoặc đã hủy])
  :Báo trạng thái đơn;
  stop
else ([Đơn đang chờ lấy hoặc\nlà hàng tồn])
endif
if () then ([Cước chưa trả])
  |Người nhận|
  :Trả tiền cước;
  |Nhân viên gửi hàng|
  :Tích "đã thu đủ";
else ([Người gửi đã trả trước])
endif
|Nhân viên gửi hàng|
:Giao hàng cho người nhận;
:Bấm xác nhận đã giao;
|Hệ thống|
:Ghi nhận đơn đã giao;
stop
@enduml
```

*Ghi chú:*
- **Ghi kết quả cuộc gọi:** Quá 24 giờ chưa báo được người nhận thì hệ thống nhắc gọi lại một lần

### UC19. Xử lý hàng chờ quá lâu tại điểm nhận

*Hệ thống tự rà soát hàng chờ lấy: quá 24 giờ chưa báo được người nhận thì nhắc gọi lại, 7 ngày bật cảnh báo, 14 ngày mới coi là "hàng tồn" chính thức — các mốc đều không tự hủy hàng, chỉ nhắc nhân viên.*

```plantuml
@startuml AD_UC19_HangQuaHan
|Hệ thống|
start
:Rà soát định kỳ hàng chờ lấy\ntại văn phòng nhận;
:Gửi cảnh báo cho văn phòng nhận;
|Nhân viên gửi hàng|
if () then ([Đã từng báo được người nhận])
  :Gọi lại người nhận;
else ([Chưa từng báo được])
  :Gọi người gửi hỏi hướng xử lý;
endif
|Nhân viên gửi hàng|
:Ghi kết quả cuộc gọi vào\nlịch sử liên hệ;
if () then ([Liên lạc được])
  :Xử lý theo thỏa thuận;
  stop
else ([Không liên lạc được ai])
  :Bấm "Báo quản lý";
  |Quản lý|
  :Xử lý đơn thủ công;
  stop
endif
@enduml
```

*Ghi chú:*
- **Rà soát định kỳ hàng chờ lấy tại văn phòng nhận:** Quá 24 giờ chưa báo được người nhận: nhắc gọi lại; đủ 7 ngày: cảnh báo chờ lâu; đủ 14 ngày: "hàng tồn". Các mốc chỉ nhắc, không tự hủy hàng.
- **Xử lý theo thỏa thuận:** Người nhận tới lấy (UC18), sửa số điện thoại người nhận (bắt buộc ghi lý do), hoặc giữ tiếp
- **Bấm "Báo quản lý":** Chỉ với đơn chờ từ 7 ngày hoặc là hàng tồn

### UC20. Xác nhận đã chất hàng lên xe

*Việc bê hàng lên xe là làm tay chân ngoài thực tế — trên hệ thống chỉ bấm xác nhận sau khi đã chất xong. Đây cũng là lúc duy nhất xác định đơn hàng đi đúng chuyến nào — trước đó đơn chỉ biết đi tuyến nào, chưa biết xe nào chở. Việc xe còn chỗ hay không hoàn toàn do phụ xe tự nhìn thực tế mà quyết định, hệ thống không tính toán hộ.*

```plantuml
@startuml AD_UC20_ChatHang
|Phụ xe|
start
:Mở danh sách đơn chờ tại\nđiểm đang đứng;
repeat
  |Phụ xe|
  :Chọn đơn tiếp theo phù\nhợp khoang hàng;
  :Chất hàng lên xe;
  :Bấm xác nhận đơn đã lên xe;
  |Hệ thống|
  :Gắn đơn vào chuyến hiện tại;
  |Phụ xe|
repeat while () is ([Còn đơn muốn chất,\nkhoang còn chỗ]) not ([Hết chỗ hoặc hết đơn])
|Hệ thống|
:Giữ các đơn chưa chất chờ chuyến sau;
stop
@enduml
```

*Ghi chú:*
- **Mở danh sách đơn chờ tại điểm đang đứng:** Cùng tuyến, cùng chiều; hàng gửi trước ở trên. Điểm xuất phát: bến mở 15 phút trước giờ chạy
- **Chọn đơn tiếp theo phù hợp khoang hàng:** Được bỏ qua đơn quá cồng kềnh
- **Gắn đơn vào chuyến hiện tại:** Bấm nhầm thì hoàn tác được khi xe còn đứng ở điểm này
- **Giữ các đơn chưa chất chờ chuyến sau:** Khi bấm "Bắt đầu di chuyển" phụ xe chỉ được nhắc, không bị chặn

### UC21. Xác nhận đã dỡ hàng khỏi xe

```plantuml
@startuml AD_UC21_DoHang
|Phụ xe|
start
:Mở danh sách đơn cần dỡ tại điểm;
:Dỡ hàng khỏi xe;
:Bấm xác nhận đã dỡ đơn;
|Hệ thống|
if () then ([Xe không ở văn phòng\nnhận của đơn])
  :Báo xe chưa tới điểm nhận của đơn;
  stop
else ([Đúng văn phòng nhận])
endif
:Chuyển đơn sang chờ người nhận lấy;
:Nhắc văn phòng nhận gọi\nbáo người nhận;
stop
@enduml
```

*Ghi chú:*
- **Nhắc văn phòng nhận gọi báo người nhận:** Còn đơn chưa dỡ thì xe không được rời điểm. Bấm nhầm thì hoàn tác được khi xe còn đứng ở điểm và văn phòng chưa gọi báo người nhận.

### UC22. Quản lý khu vực (điểm đi, điểm đến)

```plantuml
@startuml AD_UC22_QuanLyKhuVuc
|Quản lý|
start
if () then ([Thêm hoặc sửa])
  :Nhập tên khu vực, tỉnh thành;
  :Bấm "Lưu";
  |Hệ thống|
  :Lưu khu vực;
else ([Xóa])
  |Quản lý|
  :Bấm "Xóa" khu vực;
  |Hệ thống|
  if () then ([Còn điểm đón / trả thuộc khu vực])
    :Từ chối xóa;
    stop
  else ([Không còn điểm nào])
  endif
  :Xóa khu vực;
endif
stop
@enduml
```

### UC23. Quản lý điểm đón, điểm trả

```plantuml
@startuml AD_UC23_QuanLyDiemDonTra
|Quản lý|
start
if () then ([Xóa])
  :Bấm "Xóa" điểm;
  |Hệ thống|
  if () then ([Điểm đang dùng trong tuyến,\nxe, đơn hàng hoặc vé])
    :Từ chối xóa;
  else ([Điểm chưa được dùng])
    :Xóa điểm;
  endif
  stop
else ([Thêm hoặc sửa])
  if () then ([Thêm mới])
    :Chọn khu vực của điểm;
    :Nhập tên, địa chỉ cụ thể;
  else ([Sửa])
    :Sửa tên, địa chỉ;
  endif
endif
:Chọn loại điểm: văn phòng hay\nđiểm dừng dọc đường;
:Bấm "Lưu";
|Hệ thống|
if () then ([Văn phòng thiếu hotline\nhoặc hotline không gồm\n8–11 chữ số])
  :Báo văn phòng phải có hotline hợp lệ;
  stop
else ([Hotline hợp lệ hoặc là điểm dừng])
endif
:Lưu điểm, tự đặt mã điểm;
stop
@enduml
```

*Ghi chú:*
- **Sửa tên, địa chỉ:** Khu vực của điểm đã tạo không đổi được (mã điểm gắn với khu vực). Muốn điểm ở khu vực khác: tạo điểm mới rồi xóa điểm cũ.
- **Lưu điểm, tự đặt mã điểm:** Theo mã khu vực, VD KV001-DT001

### UC24. Tạo tuyến đường

```plantuml
@startuml AD_UC24_TaoTuyen
|Quản lý|
start
:Tạo tuyến mới hoặc chọn\ntuyến cần sửa;
:Đặt tên tuyến theo hành trình;
repeat
  |Quản lý|
  repeat
    :Thêm điểm dừng theo chiều\nđi kèm thứ tự và thời gian\ndự kiến tới điểm;
  repeat while () is ([Còn điểm cần thêm]) not ([Đủ điểm dừng])
  :Bấm "Lưu";
  |Hệ thống|
backward :Báo lỗi danh sách điểm dừng;
repeat while () is ([Điểm bị lặp, điểm đầu / cuối\nkhông phải văn phòng,\nđiểm cùng khu vực không liền\nnhau, hoặc một tỉnh\nqua nhiều khu vực]) not ([Danh sách hợp lệ])
:Lưu tuyến;
stop
@enduml
```

*Ghi chú:*
- **Đặt tên tuyến theo hành trình:** VD "Hà Nội – Sapa" — tuyến chạy được cả 2 chiều
- **Thêm điểm dừng theo chiều đi kèm thứ tự và thời gian dự kiến tới điểm:** Chiều về dùng chung danh sách này (đọc ngược lại), không nhập riêng
- **Lưu tuyến:** Xóa tuyến bị chặn khi tuyến đã có chuyến xe hoặc đơn hàng gửi

### UC25. Quản lý loại xe

*Mọi xe cùng loại phải giống hệt nhau — cùng sơ đồ ghế — chỉ khác biển số. Nhờ vậy khi 1 xe hỏng, đổi sang xe khác cùng loại luôn an toàn tuyệt đối, không ai bị ảnh hưởng.*

```plantuml
@startuml AD_UC25_QuanLyLoaiXe
|Quản lý|
start
:Chọn thêm mới hoặc sửa loại xe;
:Nhập tên loại xe;
|Hệ thống|
if () then ([Loại xe đã có xe hoặc\nchuyến dùng])
  :Khóa sơ đồ ghế;
  |Quản lý|
  :Sửa hệ số giá ghế;
else ([Loại xe mới hoặc chưa được dùng])
  |Quản lý|
  :Nhập sơ đồ ghế dùng chung\ncho mọi xe thuộc loại;
  :Nhập hệ số giá từng ghế;
endif
|Quản lý|
:Bấm "Lưu";
|Hệ thống|
if () then ([Tên trùng loại khác, mã\nghế trùng hoặc hệ số giá\nkhông hợp lệ])
  :Báo lỗi dữ liệu;
  stop
else ([Dữ liệu hợp lệ])
endif
if () then ([Người khác vừa sửa loại xe này])
  :Báo tải lại rồi sửa lại;
  stop
else ([Phiên bản chưa đổi])
endif
:Lưu loại xe;
stop
@enduml
```

*Ghi chú:*
- **Nhập tên loại xe:** Ghế ngồi, giường đơn, cabin đôi...
- **Báo lỗi dữ liệu:** Hệ số lớn hơn 0, tối đa 2 chữ số thập phân; mặc định 1
- **Lưu loại xe:** Xóa loại xe bị chặn khi đã có xe thuộc loại này

### UC26. Đặt giá vé cho từng cặp điểm

```plantuml
@startuml AD_UC26_DatGiaVe
|Quản lý|
start
switch ()
case ([Tạo bộ giá mới])
  |Quản lý|
  :Chọn tuyến, bấm "Tạo bộ giá mới";
  |Hệ thống|
  if () then ([Tuyến chưa có bộ giá])
    |Quản lý|
    :Chọn ngày bắt đầu;
  else ([Tuyến đã có bộ giá])
    |Hệ thống|
    :Đặt ngày bắt đầu liền\nsau bộ giá cuối;
  endif
  |Quản lý|
  :Chọn ngày kết thúc;
  repeat
    |Quản lý|
    :Nhập giá từng chặng;
    :Bấm "Xem trước";
    |Hệ thống|
  backward :Báo chặng còn thiếu giá;
  repeat while () is ([Còn chặng thiếu giá]) not ([Đủ giá mọi chặng])
  :Hiển thị xem trước và cảnh\nbáo giá bất thường;
  |Quản lý|
  if () then ([Không đồng ý với giá đang nhập])
    :Đóng xem trước, không lưu;
    stop
  else ([Đồng ý lưu])
  endif
  :Bấm "Lưu";
  |Hệ thống|
  :Lưu bộ giá nối liền sau bộ cuối;
case ([Sửa hoặc xóa bộ giá])
  |Quản lý|
  :Chọn bộ giá cần sửa hoặc xóa;
  |Hệ thống|
  if () then ([Đã có chuyến sinh trong\nkhoảng ngày của bộ])
    :Khóa sửa giá và xóa;
  else ([Chưa có chuyến])
    |Quản lý|
    :Sửa giá các chặng;
    |Hệ thống|
    :Lưu thay đổi;
  endif
endswitch
stop
@enduml
```

*Ghi chú:*
- **Chọn ngày bắt đầu:** Mặc định ngày mai
- **Nhập giá từng chặng:** Điền sẵn từ bộ đang áp dụng
- **Hiển thị xem trước và cảnh báo giá bất thường:** Quá thấp / quá cao, lệch nhiều so với bộ trước, chặng ngắn đắt hơn chặng dài
- **Lưu bộ giá nối liền sau bộ cuối:** Vé đã đặt giữ giá lúc khách giữ ghế. Chuyến chưa ai đặt nằm trong khoảng bộ mới sẽ dùng giá mới. Sinh chuyến chỉ được trong khoảng các bộ giá.
- **Khóa sửa giá và xóa:** Riêng bộ cuối vẫn kéo dài hoặc rút ngắn ngày kết thúc được (gia hạn)
- **Sửa giá các chặng:** Đổi ngày kết thúc và xóa chỉ áp dụng cho bộ cuối — bộ giữa đổi ngày sẽ làm hở hoặc chồng bộ bên cạnh

### UC27. Quản lý xe

```plantuml
@startuml AD_UC27_QuanLyXe
|Quản lý|
start
:Chọn thêm mới hoặc sửa xe;
:Nhập biển số, loại xe,\nvăn phòng gốc, tuyến cố\nđịnh, trạng thái;
:Bấm "Lưu";
|Hệ thống|
if () then ([Biển số trùng hoặc văn\nphòng gốc không phải\nvăn phòng])
  :Báo lỗi, yêu cầu chọn lại;
  stop
else ([Thông tin hợp lệ])
endif
if () then ([Đổi loại xe khi xe còn\nchuyến chưa hoàn thành])
  :Từ chối đổi loại xe;
  stop
else ([Không vướng chuyến\nchưa hoàn thành])
endif
:Lưu xe;
if () then ([Xe vừa chuyển sang hoạt động])
  :Ghi xe có mặt ở văn phòng gốc;
  if () then ([Xe có chuyến đang do xe\nkhác chạy thay])
    :Báo điều độ viên trả về xe gốc;
  else ([Không có chuyến chạy thay])
  endif
else ([Trạng thái không đổi\nsang hoạt động])
endif
stop
@enduml
```

*Ghi chú:*
- **Nhập biển số, loại xe, văn phòng gốc, tuyến cố định, trạng thái:** Bỏ trống tuyến = xe dự phòng; trạng thái: hoạt động / bảo trì / ngừng sử dụng
- **Lưu xe:** Xe không hoạt động thì không gán được chuyến mới
- **Báo điều độ viên trả về xe gốc:** Chỉ nhắc, không tự đổi

### UC28. Phân tài xế và phụ xe cố định cho từng xe

```plantuml
@startuml AD_UC28_PhanNhanSu
|Quản lý|
start
:Chọn xe, xem biên chế\ncố định hiện tại;
if () then ([Gán người])
  :Chọn nhân sự đưa vào biên chế;
  |Hệ thống|
  if () then ([Người đã nghỉ việc])
    :Từ chối, chỉ gán nhân\nsự đang làm việc;
    stop
  else ([Đang làm việc])
  endif
  if () then ([Phụ xe chưa có tài\nkhoản đăng nhập])
    :Từ chối, yêu cầu tạo tài khoản trước;
    stop
  else ([Tài xế hoặc phụ xe đã\ncó tài khoản])
  endif
  if () then ([Đang thuộc biên chế xe khác])
    :Từ chối, yêu cầu gỡ khỏi xe đó trước;
    stop
  else ([Chưa thuộc xe nào])
  endif
  if () then ([Tài xế mà xe đã đủ 2 tài xế])
    :Từ chối, báo xe đã đủ tài xế;
    stop
  else ([Biên chế còn chỗ])
  endif
  :Thêm vào biên chế cố định;
else ([Gỡ người])
  |Quản lý|
  :Chọn người cần gỡ;
  |Hệ thống|
  :Gỡ khỏi biên chế cố định;
endif
|Hệ thống|
:Áp dụng biên chế mới cho\nmọi chuyến của xe;
stop
@enduml
```

*Ghi chú:*
- **Chọn nhân sự đưa vào biên chế:** Xem được toàn bộ hồ sơ: giấy tờ, ảnh, xe hiện tại
- **Gỡ khỏi biên chế cố định:** Biên chế tạm thời không gỡ ở đây
- **Áp dụng biên chế mới cho mọi chuyến của xe:** Xe chưa đủ 2 tài xế và ít nhất 1 phụ xe thì điều độ viên không gán được chuyến cho xe

### UC29. Tạo tài khoản cho nhân viên/quản lý khác

*Chia hai bên (chốt 6/11/2026): quản lý nhân sự tạo 4 vai trò vận hành; quản lý tạo kế toán (quản lý và quản lý nhân sự chỉ quản lý gốc tạo được). Bên này không tạo vai trò của bên kia — xem nhánh rẽ.*

```plantuml
@startuml AD_UC29_TaoTaiKhoanNhanVien
|Quản lý / Quản lý nhân sự|
start
:Chọn vai trò muốn tạo;
|Hệ thống|
if () then ([Người tạo là quản lý nhân sự])
  if () then ([Vai trò là kế toán, quản lý\nhoặc quản lý nhân sự])
    :Từ chối, báo không đủ quyền;
    stop
  else ([Phụ xe, quầy vé, gửi hàng\nhoặc điều độ viên])
  endif
else ([Người tạo là quản lý])
  if () then ([Vai trò là phụ xe,\nquầy vé, gửi hàng hoặc\nđiều độ viên])
    :Từ chối, báo không đủ quyền;
    stop
  else ([Kế toán, quản lý hoặc\nquản lý nhân sự])
  endif
  if () then ([Tạo quản lý / quản lý\nnhân sự mà không phải\nquản lý gốc])
    :Từ chối, báo chỉ quản\nlý gốc tạo được;
    stop
  else ([Được phép tạo])
  endif
endif
|Quản lý / Quản lý nhân sự|
if () then ([Vai trò phụ xe])
  :Chọn hồ sơ phụ xe đang làm,\nchưa có tài khoản;
else ([Vai trò khác])
  :Nhập họ tên, số điện thoại;
endif
:Nhập email;
if () then ([Nhân viên quầy vé hoặc gửi hàng])
  :Chọn văn phòng phụ trách;
else ([Vai trò khác])
endif
:Bấm "Tạo tài khoản";
|Hệ thống|
if () then ([Email đã có tài khoản])
  :Báo email đã tồn tại;
  stop
else ([Email chưa được dùng])
endif
:Tạo tài khoản đã xác nhận;
:Cấp mã nhân viên theo vai trò;
:Đặt mật khẩu ban đầu mặc định;
:Ghi nhật ký;
|Quản lý / Quản lý nhân sự|
:Báo mã nhân viên và mật khẩu\nban đầu cho cán bộ;
|Cán bộ|
:Đăng nhập bằng mật khẩu ban đầu;
:Đổi mật khẩu;
stop
@enduml
```

*Ghi chú:*
- **Chọn vai trò muốn tạo:** Chỉ hiện vai trò mình được tạo
- **Từ chối, báo không đủ quyền:** Việc của quản lý nhân sự
- **Chọn hồ sơ phụ xe đang làm, chưa có tài khoản:** Họ tên và số điện thoại lấy từ hồ sơ
- **Đặt mật khẩu ban đầu mặc định:** Không gửi email

#### Nhánh kèm theo — Đổi văn phòng của cán bộ

```plantuml
@startuml AD_UC29_DoiVanPhongCanBo
|Quản lý / Quản lý nhân sự|
start
:Tìm cán bộ cần đổi văn phòng;
|Hệ thống|
if () then ([Không phải nhân viên quầy\nvé hoặc gửi hàng])
  :Từ chối, vai trò này\nkhông gắn văn phòng;
  stop
else ([Nhân viên quầy vé hoặc gửi hàng])
endif
:Hiển thị văn phòng hiện tại;
repeat
  |Quản lý / Quản lý nhân sự|
  :Chọn văn phòng mới;
  :Nhập lý do;
  :Bấm "Lưu";
  |Hệ thống|
backward :Báo lỗi, yêu cầu nhập lại;
repeat while () is ([Lý do không 1–200 từ, điểm\nkhông phải văn phòng hoặc\ntrùng văn phòng hiện tại]) not ([Hợp lệ])
if () then ([Có văn phòng cũ và người\nnày đang hoạt động])
  if () then ([Văn phòng cũ không còn\nai khác cùng vai trò\nđang hoạt động])
    :Từ chối, cần thêm nhân viên\ncùng chức vụ trước;
    stop
  else ([Văn phòng cũ còn người\ncùng vai trò])
  endif
else ([Gán lần đầu hoặc tài\nkhoản không hoạt động])
endif
|Hệ thống|
:Cập nhật văn phòng của cán bộ;
:Ghi nhật ký đổi văn phòng kèm lý do;
stop
@enduml
```

*Ghi chú:*
- **Hiển thị văn phòng hiện tại:** Chưa có thì xem như gán lần đầu
- **Ghi nhật ký đổi văn phòng kèm lý do:** Quản lý nhân sự: nhật ký riêng; quản lý: nhật ký admin. Từ đây cán bộ chỉ thấy dữ liệu của văn phòng mới

### UC30. Khóa / mở khóa tài khoản

*Chia hai bên (chốt 6/11/2026): quản lý (gốc hoặc thường) chỉ khóa / mở khóa tài khoản cấp cao theo bậc; quản lý nhân sự lo 4 vai trò vận hành — xem nhánh rẽ. Chỉ áp dụng cho tài khoản **cán bộ**: khách hàng do hệ thống tự khóa khi vi phạm (mục 9), không ai khóa hay mở khóa được.*

```plantuml
@startuml AD_UC30_KhoaMoKhoa
|Quản lý / Quản lý nhân sự|
start
if () then ([Khóa])
  :Tìm tài khoản cán bộ cần khóa;
  |Hệ thống|
  if () then ([Tài khoản quản lý gốc])
    :Từ chối, không ai khóa\nđược tài khoản này;
    stop
  else ([Không phải quản lý gốc])
  endif
  if () then ([Tài khoản của chính mình])
    :Từ chối tự khóa chính mình;
    stop
  else ([Tài khoản người khác])
  endif
  if () then ([Không đủ quyền theo bậc])
    :Từ chối, báo không đủ quyền;
    stop
  else ([Đủ quyền])
  endif
  |Quản lý / Quản lý nhân sự|
  :Nhập lý do khóa;
  |Hệ thống|
  :Khóa tài khoản;
  if () then ([Phụ xe đang thuộc\nbiên chế một xe])
    :Cảnh báo xe thiếu phụ xe, báo\nquản lý và điều độ viên;
  else ([Không thuộc biên chế xe nào])
  endif
else ([Mở khóa])
  |Quản lý / Quản lý nhân sự|
  :Tìm tài khoản cán bộ đang bị khóa;
  |Hệ thống|
  if () then ([Không đủ quyền theo bậc])
    :Từ chối, báo không đủ quyền;
    stop
  else ([Đủ quyền])
  endif
  :Hiển thị lý do bị khóa trước đó;
  |Quản lý / Quản lý nhân sự|
  :Nhập lý do mở khóa;
  |Hệ thống|
  :Mở khóa tài khoản;
endif
stop
@enduml
```

*Ghi chú:*
- **Từ chối, báo không đủ quyền:** Gốc > quản lý thường = kế toán > quản lý nhân sự > vận hành. Chỉ quản lý gốc khóa được kế toán; quản lý không khóa vai trò vận hành; quản lý nhân sự không khóa vai trò cấp cao.
- **Khóa tài khoản:** Không đăng nhập được nữa, dữ liệu cũ giữ nguyên
- **Cảnh báo xe thiếu phụ xe, báo quản lý và điều độ viên:** Không tự đổi biên chế

### UC31. Xem thống kê

```plantuml
@startuml AD_UC31_ThongKe
|Người dùng|
start
:Mở trang Thống kê;
:Chọn khoảng thời gian, loại báo cáo;
|Hệ thống|
switch ()
case ([Phụ xe])
  :Tính thống kê các chuyến của phụ xe;
case ([Nhân viên quầy vé])
  :Tính vé bán, tiền thu của văn phòng;
case ([Nhân viên gửi hàng])
  :Tính hàng gửi / nhận, đối\nsoát cước của văn phòng;
case ([Điều độ viên])
  :Tính gán xe, việc cần chú ý, đội\nxe của tuyến phụ trách;
case ([Quản lý nhân sự])
  :Tính quy mô, giấy tờ cần xử lý,\nbiến động, cơ cấu nhân sự;
case ([Quản lý])
  :Tính số liệu toàn hệ\nthống theo 7 nhóm;
endswitch
:Hiển thị số liệu và biểu đồ;
stop
@enduml
```

*Ghi chú:*
- **Tính số liệu toàn hệ thống theo 7 nhóm:** Tổng quan, doanh thu, chuyến, vé, gửi hàng, hoàn tiền, xe và nhân sự

### UC32. Hủy vé nhận hoàn toàn bộ tiền khi chuyến đang hoãn hoặc gặp sự cố do lỗi nhà xe (ngoại lệ)

*Ngoại lệ cho phép hủy 1 vé đã trả tiền — chỉ khi chuyến chưa xuất phát và đang hoãn (điều độ viên đã báo hoãn, hoặc hệ thống tự hoãn vì tới giờ chưa có xe; hủy được ngay, không chờ 2 tiếng — phụ xe mới báo xe hỏng mà chưa hoãn thì chưa được), hoặc đang gặp sự cố do lỗi nhà xe mà xe đã dừng từ 2 tiếng trở lên (áp dụng cả khách đang trên xe lẫn khách chờ ở điểm sau). Khách không tự hủy trên ứng dụng: nhân viên quầy vé làm thay khi khách gọi hotline hoặc ra quầy, phụ xe làm ngay tại chỗ khi chuyến gặp sự cố. Sự cố khách quan thì khách không có quyền đòi hoàn. Khách chủ động bỏ chuyến nên nhà xe hết nghĩa vụ chở khách này.*

```plantuml
@startuml AD_UC32_HuyVeNhanHoan
|Khách hàng|
start
:Báo không muốn chờ, yêu\ncầu hủy vé nhận hoàn;
if () then ([Gọi hotline hoặc tới quầy vé])
  |Nhân viên quầy vé|
  :Tra vé;
  :Bấm "Hủy vé nhận hoàn tiền";
else ([Nói với phụ xe khi chuyến\ngặp sự cố giữa đường])
  |Phụ xe|
  :Bấm "Khách hủy, hoàn 100%" trên vé;
endif
|Hệ thống|
switch ()
case ([Chuyến chưa xuất phát, đang\nhoãn, vé đã trả tiền])
  :Hủy vé ngay;
case ([Chuyến gặp sự cố do lỗi\nnhà xe, chưa chạy tiếp,\nvé đã trả tiền])
  if () then ([Xe đã dừng từ 2 tiếng])
    :Hủy vé;
  else ([Xe dừng chưa đủ 2 tiếng])
    :Báo chưa đủ 2 tiếng, không được hoàn;
    stop
  endif
case ([Trường hợp khác])
  :Báo vé không đủ điều\nkiện hủy nhận hoàn;
  stop
endswitch
:Ghi nhận hoàn 100% tiền vé;
if () then ([Vé có giao dịch VNPay riêng])
  :Gửi yêu cầu hoàn tiền;
  |Cổng thanh toán|
  :Xử lý yêu cầu hoàn tiền;
  |Hệ thống|
  if () then ([Hoàn thành công])
    :Ghi nhận đã hoàn tự động;
  else ([Cổng báo lỗi])
    :Chuyển vào danh sách chờ kế toán;
  endif
else ([Tiền mặt, chuyển khoản hoặc\nVNPay chung nhiều vé])
  |Hệ thống|
  :Chuyển vào danh sách chờ kế toán;
endif
stop
@enduml
```

*Ghi chú:*
- **Báo không muốn chờ, yêu cầu hủy vé nhận hoàn:** Khách không tự hủy loại này trên ứng dụng
- **Hủy vé ngay:** Không chờ 2 tiếng. Hoãn do điều độ viên báo hoặc tự hoãn vì tới giờ chưa có xe
- **Hủy vé:** Áp dụng cả khách trên xe lẫn khách chờ ở điểm sau; nhà xe hết nghĩa vụ chở khách này
- **Báo chưa đủ 2 tiếng, không được hoàn:** Khách vẫn xuống thì phụ xe ghi nhận khách xuống giữa đường, không hoàn
- **Báo vé không đủ điều kiện hủy nhận hoàn:** Đã chạy tiếp, sự cố khách quan, hoặc chuyến chưa xuất phát mà chưa hoãn (kể cả phụ xe đã báo xe hỏng)
- **Ghi nhận hoàn 100% tiền vé:** Không hoàn thêm chi phí phát sinh nào khác
- **Chuyển vào danh sách chờ kế toán:** Xem UC16

### UC33. Gán xe cho chuyến

*Điều độ viên gán xe theo chu trình (chuyến đi + chuyến về của cùng một chu kỳ) và chỉ chọn xe — tài xế và phụ xe đi theo biên chế cố định của xe, không phải chọn người. Xe khác loại đã cam kết khi lập lịch chỉ bị cảnh báo, điều độ viên tự quyết. Nếu tới đúng giờ chạy mà vẫn chưa gán được, hệ thống tự chuyển chuyến sang trạng thái đang hoãn (xem ghi chú trong sơ đồ) — vẫn tiếp tục gán xe qua use case này bình thường cho tới khi có.*

```plantuml
@startuml AD_UC33_GanXe
|Điều độ viên|
start
:Xem danh sách chu trình của\ncác tuyến phụ trách;
:Tìm, lọc và chọn một chu trình;
|Hệ thống|
if () then ([Chu trình không còn\nchuyến chưa khởi hành])
  :Báo không gán được;
  stop
else ([Còn chuyến chưa khởi hành])
endif
:Liệt kê mọi xe, xe không gán\nđược hiện mờ kèm lý do;
|Điều độ viên|
:Chọn một xe;
|Hệ thống|
if () then ([Xe khác loại đã cam kết])
  :Hỏi lại có gán xe khác loại không;
  |Điều độ viên|
  if () then ([Không gán])
    :Hủy thao tác gán;
    stop
  else ([Vẫn gán])
  endif
else ([Đúng loại đã cam kết])
endif
|Hệ thống|
if () then ([Chu trình đang có xe chạy thay])
  :Báo trả về xe gốc trước;
  stop
else ([Không có xe chạy thay])
endif
:Gán xe cho mọi chuyến chưa\nkhởi hành của chu trình;
:Ghi diễn biến;
:Báo phụ xe của các xe liên quan;
if () then ([Chuyến đang hoãn vì chưa có xe])
  :Tắt trạng thái hoãn;
else ([Chuyến không hoãn])
endif
stop
@enduml
```

*Ghi chú:*
- **Xem danh sách chu trình của các tuyến phụ trách:** Hệ thống nhắc chu trình còn ≤ 48 tiếng chưa gán xe, nhắc khẩn khi còn ≤ 6 tiếng. Tới giờ chạy chưa có xe thì tự đánh dấu "đang hoãn" (giữ nguyên giờ chạy), báo khách, điều độ viên và quản lý.
- **Liệt kê mọi xe, xe không gán được hiện mờ kèm lý do:** Chặn: xe không hoạt động; chưa đủ biên chế (2 tài xế + ít nhất 1 phụ xe); chạy cố định tuyến khác; trùng lịch (kể cả nghỉ tối thiểu 30 phút giữa 2 chuyến); không có mặt ở điểm xuất phát lúc khởi hành; làm hỏng chuyến kế tiếp của xe. Chỉ cảnh báo: khác loại xe đã cam kết.
- **Gán xe cho mọi chuyến chưa khởi hành của chu trình:** Trong một giao dịch; tài xế, phụ xe theo biên chế cố định của xe; biển số hiện cho khách đã đặt vé
- **Báo phụ xe của các xe liên quan:** Gán nhầm thì bấm "Gỡ xe" (không gỡ được khi có xe chạy thay); chuyến đã quá giờ chuyển ngay "đang hoãn"
- **Tắt trạng thái hoãn:** Giờ chạy giữ nguyên

### UC34. Sinh chuyến từ lịch chạy định kỳ

*Không có công việc chạy nền tự tạo chuyến: quản lý tự quyết định mở bán tới ngày nào bằng cách chọn hẳn khoảng ngày. Mỗi cặp lịch được sinh trọn cả hai chiều. Bấm lại cho khoảng ngày chồng lên lần trước vẫn an toàn — chuyến nào đã có thì bỏ qua.*

```plantuml
@startuml AD_UC34_SinhChuyen
|Quản lý|
start
:Chọn tuyến, bấm "Sinh chuyến";
:Tích các cặp lịch cần sinh;
:Chọn ngày bắt đầu, ngày kết thúc;
:Bấm "Sinh";
|Hệ thống|
if () then ([Chưa chọn cặp nào, có ngày đã\nqua hoặc quá 180 ngày])
  :Báo lỗi, yêu cầu chọn lại;
  stop
else ([Lựa chọn hợp lệ])
endif
if () then ([Có cặp đã ngừng áp dụng])
  :Báo bật lại cặp lịch trước khi sinh;
  stop
else ([Các cặp đang áp dụng])
endif
if () then ([Có ngày chạy nằm ngoài\ncác bộ giá vé])
  :Báo ngày sinh được hoặc\nngày còn thiếu giá;
  stop
else ([Mọi ngày chạy đều có giá])
endif
repeat
  :Lấy ngày tiếp theo trong khoảng;
  if () then ([Chuyến chiều đi của\nngày đã quá giờ])
    :Bỏ qua cả ngày;
  else ([Chưa quá giờ])
    :Xác định chuyến đi và\nchuyến về của từng cặp;
    if () then ([Chuyến đã tồn tại])
      :Bỏ qua chuyến đó;
    else ([Chuyến chưa có])
      :Tạo chuyến, chốt hệ số\ngiá của cặp lịch;
    endif
  endif
repeat while () is ([Còn ngày trong khoảng]) not ([Hết khoảng ngày])
:Báo số chuyến tạo mới và\nsố chuyến bỏ qua;
stop
@enduml
```

*Ghi chú:*
- **Báo ngày sinh được hoặc ngày còn thiếu giá:** Không trước ngày bộ giá đầu tiên; chuyến đi tối đa = ngày cuối bộ giá mới nhất trừ số ngày lệch của chuyến về. Không tạo chuyến nào.
- **Bỏ qua cả ngày:** Không tạo chuyến đi lẫn chuyến về đi kèm, để không thừa chuyến về lẻ
- **Xác định chuyến đi và chuyến về của từng cặp:** Chuyến về chạy sau đúng số ngày lệch của cặp
- **Tạo chuyến, chốt hệ số giá của cặp lịch:** Chưa gán xe, có mã chuyến riêng
- **Báo số chuyến tạo mới và số chuyến bỏ qua:** Làm trong một lượt: có lỗi thì không chuyến nào được tạo. Chuyến mới cho khách tìm và đặt vé ngay

### UC35. Quản lý chuyến đã sinh (xem, sửa giờ, xóa)

*Quản lý chỉ động vào được chuyến còn "sạch" — chưa gán xe, chưa tới giờ chạy, chưa có khách đặt vé. Chuyến đã gán xe hay đã có khách thuộc về điều độ viên và quy trình hoàn tiền, không sửa ở đây.*

```plantuml
@startuml AD_UC35_QuanLyChuyen
|Quản lý|
start
:Lọc danh sách chuyến;
:Chọn chuyến, xem chi tiết;
switch ()
case ([Nhắc điều độ viên])
  |Hệ thống|
  if () then ([Chuyến đã hoàn thành hoặc đã hủy])
    :Báo không cần nhắc;
    stop
  else ([Chuyến chưa kết thúc])
  endif
  if () then ([Tuyến chưa có điều độ\nviên phụ trách])
    :Báo phân công điều độ\nviên cho tuyến trước;
    stop
  else ([Tuyến đã có điều độ viên])
  endif
  |Quản lý|
  :Nhập ghi chú, bấm "Gửi nhắc";
  |Hệ thống|
  :Báo điều độ viên phụ trách kèm lý do;
  :Ghi nhật ký thao tác;
  stop
case ([Sửa giờ hoặc xóa])
  |Hệ thống|
  if () then ([Chuyến đã gán xe, đã\nchạy hoặc đã có vé])
    :Báo lý do không sửa, xóa được;
    stop
  else ([Chuyến còn "sạch"])
  endif
  |Quản lý|
  if () then ([Sửa giờ])
    :Nhập giờ mới;
    |Hệ thống|
    if () then ([Giờ đã qua hoặc trùng chuyến\ncùng loại xe trong ngày])
      :Báo lỗi giờ chạy;
      stop
    else ([Giờ hợp lệ])
    endif
    :Lưu giờ mới, đổi mã chuyến theo giờ;
  else ([Xóa])
    |Quản lý|
    :Xác nhận xóa;
    |Hệ thống|
    :Xóa chuyến;
  endif
  stop
endswitch
@enduml
```

*Ghi chú:*
- **Lọc danh sách chuyến:** Theo tuyến, chiều, khoảng ngày, tình trạng hoặc mã chuyến
- **Báo điều độ viên phụ trách kèm lý do:** Chưa gán xe / đang hoãn / gặp sự cố. Quản lý chỉ giám sát, không gán xe thay
- **Nhập giờ mới:** Chỉ đổi giờ, ngày giữ nguyên
- **Lưu giờ mới, đổi mã chuyến theo giờ:** Muốn sang ngày khác: xóa chuyến rồi sinh lại từ lịch chạy

### UC36. Quản lý hồ sơ nhân sự vận hành (tài xế, phụ xe)

*Chỉ quản lý nhân sự làm (quản lý không làm — chốt 6/11/2026). Tài xế không có tài khoản nên hồ sơ này là nơi duy nhất lưu thông tin của họ.*

```plantuml
@startuml AD_UC36_HoSoNhanSu
|Quản lý nhân sự|
start
:Chọn "Thêm hồ sơ" hoặc hồ sơ cần sửa;
:Nhập họ tên, số điện thoại,\nchức danh, CCCD, ngày sinh,\nngày vào làm;
:Nhập bằng lái, giấy khám sức khỏe;
:Bấm "Lưu";
|Hệ thống|
if () then ([CCCD hoặc số điện thoại\ntrùng hồ sơ khác])
  :Báo trùng với hồ sơ của ai;
  stop
else ([Không trùng])
endif
if () then ([Tài xế chưa có bằng lái])
  :Từ chối, yêu cầu nhập bằng lái;
  stop
else ([Đủ giấy tờ bắt buộc])
endif
if () then ([Gia hạn giấy tờ đã có])
  :Đặt lại trạng thái "đã nhắc";
else ([Không gia hạn])
endif
:Lưu hồ sơ;
:Ghi nhật ký thao tác;
|Quản lý nhân sự|
if () then ([Cần tải ảnh])
  :Tải ảnh chân dung, ảnh giấy tờ;
else ([Không tải ảnh])
endif
stop
@enduml
```

*Ghi chú:*
- **Nhập họ tên, số điện thoại, chức danh, CCCD, ngày sinh, ngày vào làm:** Chức danh tài xế / phụ xe không đổi được sau khi tạo
- **Nhập bằng lái, giấy khám sức khỏe:** Số, hạng, ngày cấp, ngày hết hạn
- **Báo trùng với hồ sơ của ai:** Kể cả hồ sơ đã nghỉ việc
- **Đặt lại trạng thái "đã nhắc":** Chu kỳ nhắc hết hạn bắt đầu lại
- **Lưu hồ sơ:** Tài xế được tự cấp mã nhân viên TX… Mỗi ngày hệ thống rà soát giấy tờ còn ≤ 30 ngày hoặc đã quá hạn để nhắc quản lý nhân sự (không còn ai thì nhắc quản lý). Chỉ nhắc.
- **Tải ảnh chân dung, ảnh giấy tờ:** JPEG / PNG / WebP, tối đa 5MB; ảnh mới thay ảnh cũ

### UC37. Cho nghỉ việc nhân sự vận hành

```plantuml
@startuml AD_UC37_ChoNghiViec
|Quản lý nhân sự|
start
:Chọn hồ sơ cần cho nghỉ việc;
|Hệ thống|
:Hiển thị xem trước biên\nchế, xe sẽ thiếu người,\nviệc khóa tài khoản;
if () then ([Xe của người này đang\nchạy hoặc gặp sự cố])
  :Từ chối, chờ chuyến kết thúc\nhoặc xử lý xong sự cố;
  stop
else ([Xe không có chuyến đang chạy])
endif
repeat
  |Quản lý nhân sự|
  :Nhập ngày nghỉ, lý do;
  :Bấm "Cho nghỉ việc";
  |Hệ thống|
backward :Báo ngày nghỉ không hợp lệ;
repeat while () is ([Ngày nghỉ ở tương lai hoặc\ntrước ngày vào làm]) not ([Ngày hợp lệ])
if () then ([Người này thuộc biên chế xe])
  :Cảnh báo các xe sẽ thiếu người;
else ([Không thuộc biên chế xe])
endif
|Quản lý nhân sự|
:Xác nhận cho nghỉ việc;
|Hệ thống|
:Đóng hồ sơ, giữ lịch sử;
if () then ([Phụ xe có tài khoản])
  :Khóa tài khoản;
else ([Tài xế hoặc chưa có tài khoản])
endif
|Hệ thống|
:Chuyển người này sang "tạm\nnghỉ" trong biên chế;
:Ghi nhật ký thao tác;
if () then ([Có xe thiếu người])
  :Báo quản lý và điều độ viên;
else ([Không xe nào thiếu người])
endif
stop
@enduml
```

*Ghi chú:*
- **Hiển thị xem trước biên chế, xe sẽ thiếu người, việc khóa tài khoản:** Chưa ghi gì
- **Nhập ngày nghỉ, lý do:** Ngày nghỉ mặc định hôm nay
- **Chuyển người này sang "tạm nghỉ" trong biên chế:** Các bước trên làm trong cùng một lượt; ngừng gán chuyến cho người này
- **Báo quản lý và điều độ viên:** Chỉ nhắc, không tự đổi biên chế

### UC38. Xem nhật ký thao tác

```plantuml
@startuml AD_UC38_NhatKy
|Quản lý / Quản lý nhân sự|
start
:Mở màn hình nhật ký;
|Hệ thống|
if () then ([Người xem là quản lý nhân sự])
  :Lấy thao tác do chính\nngười xem thực hiện;
else ([Người xem là quản lý])
  :Lấy thao tác của mọi người;
endif
|Quản lý / Quản lý nhân sự|
:Lọc theo thời gian, loại\nthao tác, đối tượng;
|Hệ thống|
:Hiển thị danh sách, thao\ntác mới nhất ở trên;
stop
@enduml
```

*Ghi chú:*
- **Lọc theo thời gian, loại thao tác, đối tượng:** Quản lý lọc thêm được theo người thực hiện
- **Hiển thị danh sách, thao tác mới nhất ở trên:** Chỉ xem — không sửa hay xóa được dòng nào

### UC39. Xem và sửa thông tin cá nhân

```plantuml
@startuml AD_UC39_ThongTinCaNhan
|Người dùng|
start
:Mở "Tài khoản của tôi";
|Hệ thống|
:Hiển thị họ tên, số điện\nthoại, email, vai trò,\nngày tham gia;
if () then ([Người dùng là phụ xe])
  :Ẩn nút sửa, chỉ cho xem;
  stop
else ([Vai trò khác])
endif
repeat
  |Người dùng|
  :Bấm biểu tượng bút, nhập giá trị mới;
  :Bấm "Lưu";
  |Hệ thống|
  if () then ([Sửa số điện thoại])
    :Chuẩn hóa số điện thoại;
  else ([Sửa họ tên])
  endif
backward :Báo lỗi, yêu cầu nhập lại;
repeat while () is ([Họ tên trống hoặc số\nkhông phải di động 10 số\n/ số bàn 11 số]) not ([Hợp lệ])
:Lưu thông tin mới;
stop
@enduml
```

*Ghi chú:*
- **Ẩn nút sửa, chỉ cho xem:** Họ tên, số điện thoại do quản lý nhân sự sửa ở hồ sơ, tự cập nhật sang tài khoản
- **Chuẩn hóa số điện thoại:** Bỏ khoảng trắng, dấu chấm, gạch ngang; đổi đầu +84 hoặc 84 thành 0
- **Lưu thông tin mới:** Email và vai trò không sửa được

### UC40. Hủy đơn gửi hàng (hoàn cước trả trước tại quầy)

*Chỉ hủy được khi hàng còn nằm ở văn phòng gửi (đơn chờ vận chuyển, chưa lên xe nào). Không thu phí hủy; cước trả trước đã thu thì hoàn đủ bằng tiền mặt, COD hoặc chưa thu thì không hoàn.*

```plantuml
@startuml AD_UC40_HuyDonGuiHang
|Người gửi|
start
:Tới quầy văn phòng gửi,\nyêu cầu hủy đơn;
|Nhân viên gửi hàng|
if () then ([Có biên nhận hoặc nhớ mã vận đơn])
  :Tra đơn theo mã vận đơn;
else ([Mất biên nhận])
  :Tra theo số điện thoại người gửi;
  :Xác minh họ tên người gửi;
endif
|Hệ thống|
if () then ([Đơn đã bị hủy])
  :Báo đơn đã hủy;
  stop
else ([Đơn chưa hủy])
endif
if () then ([Đơn đã lên xe hoặc không\nthuộc văn phòng gửi này])
  :Từ chối hủy;
  stop
else ([Đơn chờ vận chuyển tại\nvăn phòng này])
endif
repeat
  |Nhân viên gửi hàng|
  :Chọn lý do hủy;
  |Hệ thống|
backward :Yêu cầu ghi chú cho lý do "khác";
repeat while () is ([Chọn "khác" mà chưa ghi chú]) not ([Lý do hợp lệ])
if () then ([Cước trả trước đã thu])
  :Hiển thị số tiền hoàn\nbằng toàn bộ cước;
else ([COD hoặc chưa thu])
  :Hiển thị không hoàn tiền;
endif
|Nhân viên gửi hàng|
:Gỡ nhãn khỏi kiện hàng;
:Thu lại biên nhận;
:Trả kiện hàng cho người gửi;
:Tích "đã trả hàng", bấm xác nhận hủy;
|Hệ thống|
if () then ([Đơn vừa bị người khác thay đổi])
  :Báo "đơn đã thay đổi", không hủy;
  stop
else ([Đơn không đổi])
endif
:Chuyển đơn sang "đã hủy";
:Ghi lý do, người hủy, thời\nđiểm, số tiền hoàn;
if () then ([Có hoàn tiền])
  |Nhân viên gửi hàng|
  :In phiếu hủy đơn cho người gửi ký;
else ([Không hoàn tiền])
endif
|Nhân viên gửi hàng|
if () then ([Hủy vì nhập sai thông tin])
  :Tạo đơn mới với thông tin điền sẵn;
else ([Lý do khác])
endif
stop
@enduml
```

*Ghi chú:*
- **Từ chối hủy:** Đơn đã rời văn phòng gửi thì xử lý ở văn phòng nhận
- **Chọn lý do hủy:** Khách đổi ý / nhập sai thông tin / hàng không đủ điều kiện / khác
- **Hiển thị số tiền hoàn bằng toàn bộ cước:** Hoàn bằng tiền mặt, không thu phí hủy
- **Trả kiện hàng cho người gửi:** Kèm tiền hoàn nếu có
- **Báo "đơn đã thay đổi", không hủy:** Phụ xe vừa chất lên xe hoặc vừa có người hủy
- **Tạo đơn mới với thông tin điền sẵn:** Xem UC17; thu tiền đơn mới riêng

---

## 3. Sơ đồ lớp (Class Diagram) — mức phân tích

> Sơ đồ lớp **mức phân tích**: mỗi lớp ứng với một khái niệm nghiệp vụ (phần lớn trùng một bảng trong `DATABASE.md`), thuộc tính là dữ liệu cần lưu, **phương thức là các việc nghiệp vụ lấy từ use case** (mục 12 `NGHIEP_VU.md`) — không phải hàm trong code. Khác ERD (`ERD.dbml`): ERD chỉ có bảng/cột/khóa, sơ đồ lớp thêm **kế thừa** và **phương thức**. Tên dùng dạng `camelCase` tiếng Việt cho dễ đọc; khóa chính/khóa ngoại không vẽ ra (thay bằng đường quan hệ có bội số).
>
> Chia 4 sơ đồ theo nhóm nghiệp vụ; lớp xuất hiện ở nhiều sơ đồ chỉ vẽ các thành phần cần thiết cho nhóm đó.

### 3.1. Người dùng và nhân sự vận hành

*Kế thừa: mọi vai trò có tài khoản đều là một **Người dùng** (đúng kiểu bảng cha – bảng con). Tài xế không có tài khoản nên chỉ nằm trong **Nhân sự vận hành**; chỉ phụ xe mới gắn với tài khoản.*

```plantuml
@startuml LOP_NguoiDung_NhanSu
skinparam classAttributeIconSize 0
hide empty members

abstract class NguoiDung {
  - email : String
  - matKhau : String
  - hoTen : String
  - maNhanVien : String
  - soDienThoai : String
  - dangHoatDong : Boolean
  - ngayTao : DateTime
  + dangNhap()
  + quenMatKhau()
  + doiMatKhau()
}

class KhachHang {
  - khoaThanhToanTaiQuay : Boolean
  - biKhoa : Boolean
  - lyDoKhoa : String
  + dangKy()
  + suaThongTinCaNhan()
  + traCuuChuyen()
  + datVeOnline()
  + huyGiuCho()
  + huyVeNhanHoan()
}

class NhanVienQuayVe {
  + banVeTrucTiep()
  + inVeCung()
}

class NhanVienGuiHang {
  + nhanHangGui()
  + giaoHangChoNguoiNhan()
  + xuLyHangQuaHan()
}

class DieuDoVien {
  + ganXeChoChuyen()
  + doiXeChayThay()
  + xuLySuCoGiuaDuong()
  + huyChuyenQuayVe()
}

class PhuXe {
  + xacNhanKhachLenXuongXe()
  + capNhatHanhTrinhChuyen()
  + baoSuCo()
  + ghiNhanKhachXuongGiuaDuong()
  + huyVeHoanTienTaiCho()
  + traKhachHangKhiQuayVe()
  + chatDoHang()
  + baoHangThatLacHuHong()
}

class KeToan {
  + chuyenKhoanHoanTien()
}

class QuanLyNhanSu {
  + taoTaiKhoanVanHanh()
  + khoaMoKhoaTaiKhoan()
  + quanLyHoSoNhanSu()
  + choNghiViec()
  + xemNhatKyCuaMinh()
}

class QuanLy {
  - laTaiKhoanGoc : Boolean
  + quanLyDanhMuc()
  + sinhVaQuanLyChuyen()
  + quanLyBienChe()
  + taoKhoaMoKhoaTaiKhoan()
  + xemThongKe()
}

class DiemDonTra {
  - ten : String
  - diaChi : String
}

class NhanSuVanHanh {
  - maTaiXe : String
  - hoTen : String
  - soDienThoai : String
  - chucDanh : ChucDanh
  - soCCCD : String
  - ngaySinh : Date
  - ngayVaoLam : Date
  - trangThai : TrangThaiNhanSu
  + choNghiViec()
}

class GiayToNhanSu {
  - loai : LoaiGiayTo
  - soGiayTo : String
  - hang : String
  - ngayCap : Date
  - ngayHetHan : Date
  + giaHan()
  + sapHetHan() : Boolean
}

class BienChe {
  - loai : LoaiBienChe
  - trangThai : TrangThaiBienChe
  - ngayBatDau : DateTime
  - ngayKetThuc : DateTime
}

class Xe {
  - bienSo : String
  - trangThai : TrangThaiXe
}

class NhatKyThaoTac {
  - hanhDong : String
  - doiTuongBiTacDong : String
  - ghiChu : String
  - thoiGian : DateTime
}

enum ChucDanh {
  taiXe
  phuXe
}
enum TrangThaiNhanSu {
  dangLam
  daNghiViec
}
enum LoaiGiayTo {
  bangLai
  giayKhamSucKhoe
}
enum LoaiBienChe {
  coDinh
  tamThoi
}
enum TrangThaiBienChe {
  dangHoatDong
  tamNghi
}

NguoiDung <|-- KhachHang
NguoiDung <|-- NhanVienQuayVe
NguoiDung <|-- NhanVienGuiHang
NguoiDung <|-- DieuDoVien
NguoiDung <|-- PhuXe
NguoiDung <|-- KeToan
NguoiDung <|-- QuanLyNhanSu
NguoiDung <|-- QuanLy

NhanVienQuayVe "*" --> "1" DiemDonTra : phụ trách văn phòng
NhanVienGuiHang "*" --> "1" DiemDonTra : phụ trách văn phòng
DieuDoVien "*" --> "*" Tuyen : phụ trách tuyến

PhuXe "0..1" -- "1" NhanSuVanHanh : có hồ sơ
NhanSuVanHanh "1" *-- "0..2" GiayToNhanSu : có giấy tờ
NhanSuVanHanh "1" -- "*" BienChe
Xe "1" -- "*" BienChe
NhanSuVanHanh --> ChucDanh
NhanSuVanHanh --> TrangThaiNhanSu
GiayToNhanSu --> LoaiGiayTo
BienChe --> LoaiBienChe
BienChe --> TrangThaiBienChe

QuanLyNhanSu "1" ..> "*" NhatKyThaoTac : ghi
QuanLy "1" ..> "*" NhatKyThaoTac : ghi
@enduml
```

### 3.2. Địa điểm, tuyến, xe và chuyến

*Một **Tuyến** là một hành trình vật lý chạy được cả 2 chiều; mỗi lần chạy là một **Chuyến xe** có chiều xuôi hoặc ngược. Chuyến chỉ cam kết loại xe, xe cụ thể (có thể chưa có) được điều độ viên gán sau.*

```plantuml
@startuml LOP_Tuyen_Xe_Chuyen
skinparam classAttributeIconSize 0
hide empty members

class KhuVuc {
  - ma : String
  - ten : String
  - tinhThanh : String
}

class DiemDonTra {
  - ma : String
  - ten : String
  - diaChi : String
  - loai : LoaiDiem
}

class Tuyen {
  - ma : String
  - ten : String
  + themDiemDung(diem, thuTu, thoiGianDuKien)
  + chayDuocHaiChieu()
}

class DiemTrenTuyen {
  - thuTu : Integer
  - thoiGianDuKienPhut : Integer
}

class GiaVe {
  - giaGoc : Money
  - apDungTu : Date
  - apDungDen : Date
  + tinhGiaThucTe(loaiXe) : Money
}

class LoaiXe {
  - ma : String
  - ten : String
  - heSoGia : Decimal
  - soDoGhe : SoDoGhe
  + tongSoGhe() : Integer
}

class Xe {
  - bienSo : String
  - trangThai : TrangThaiXe
  + dangRanh(thoiDiem) : Boolean
  + viTriDuKien(thoiDiem) : DiemDonTra
}

class LichChayDinhKy {
  - chieu : Chieu
  - gioKhoiHanh : Time
  - dangApDung : Boolean
  + sinhChuyen(tuNgay, denNgay)
  + ngungApDung()
}

class ChuyenXe {
  - ma : String
  - chieu : Chieu
  - gioKhoiHanh : DateTime
  - trangThai : TrangThaiChuyen
  - dangHoan : Boolean
  - loaiSuCo : LoaiSuCo
  - lyDoSuCo : String
  - coCanhBaoXungDotViTri : Boolean
  + ganXe(xe)
  + doiXeChayThay(xeThayThe)
  + xacNhanXuatPhat()
  + xacNhanToiDiem(diem)
  + baoSuCo(loai, lyDo)
  + huy()
  + suaGio(gioMoi)
  + soGheTrong(diemDon, diemTra) : Integer
}

class LichSuDiemDung {
  - gioThucTe : DateTime
}

enum LoaiDiem {
  vanPhong
  diemDung
}
enum Chieu {
  xuoi
  nguoc
}
enum TrangThaiXe {
  hoatDong
  baoTri
  ngungSuDung
}
enum TrangThaiChuyen {
  chuaKhoiHanh
  dangChay
  gapSuCo
  hoanThanh
  daHuy
}
enum LoaiSuCo {
  loiNhaXe
  loiKhachQuan
}

KhuVuc "1" *-- "*" DiemDonTra : gồm
Tuyen "1" *-- "*" DiemTrenTuyen : đi qua
DiemTrenTuyen "*" --> "1" DiemDonTra
Tuyen "1" -- "*" GiaVe : định giá
GiaVe "*" --> "1" KhuVuc : điểm đi
GiaVe "*" --> "1" KhuVuc : điểm đến

LoaiXe "1" -- "*" Xe : thuộc loại
Xe "*" --> "1" DiemDonTra : vị trí gốc (văn phòng)
Xe "*" --> "0..1" Tuyen : cố định tuyến

Tuyen "1" -- "*" LichChayDinhKy
LoaiXe "1" -- "*" LichChayDinhKy : loại xe dự kiến
LichChayDinhKy "0..1" -- "*" ChuyenXe : sinh ra

Tuyen "1" -- "*" ChuyenXe
LoaiXe "1" -- "*" ChuyenXe : loại xe cam kết
Xe "0..1" -- "*" ChuyenXe : xe gốc
Xe "0..1" -- "*" ChuyenXe : xe chạy thay
ChuyenXe "1" *-- "*" LichSuDiemDung : ghi nhận
LichSuDiemDung "*" --> "1" DiemDonTra

DiemDonTra --> LoaiDiem
ChuyenXe --> TrangThaiChuyen
ChuyenXe --> LoaiSuCo
ChuyenXe --> Chieu
LichChayDinhKy --> Chieu
Xe --> TrangThaiXe
@enduml
```

### 3.3. Vé, thanh toán và hoàn tiền

*Một ghế trên một chuyến có thể có nhiều vé nếu các chặng không giao nhau, vì vậy **Vé** gắn với điểm đón và điểm trả. Các vé cùng một lần đặt dùng chung một mã đặt chỗ. Mỗi vé hoàn tiền tối đa một lần.*

```plantuml
@startuml LOP_Ve_HoanTien
skinparam classAttributeIconSize 0
hide empty members

class KhachHang {
  - hoTen : String
  - soDienThoai : String
}

class ChuyenXe {
  - ma : String
  - gioKhoiHanh : DateTime
  - trangThai : TrangThaiChuyen
}

class DiemDonTra {
  - ten : String
}

class Ve {
  - soGhe : String
  - gia : Money
  - maDatCho : String
  - laVeDatCoc : Boolean
  - loaiHinhThanhToan : LoaiHinhThanhToan
  - phuongThucThanhToan : PhuongThucThanhToan
  - tenKhachVangLai : String
  - sdtKhachVangLai : String
  - trangThai : TrangThaiVe
  - hanGiuChoDen : DateTime
  - gioThanhToan : DateTime
  + giuCho()
  + chonDiemDonTra(diemDon, diemTra)
  + thanhToan()
  + huyGiuCho()
  + huyNhanHoan()
  + lenXe()
  + xuongXe()
  + danhDauKhongDen()
  + conTuHuyDuoc() : Boolean
}

class HoanTien {
  - lyDo : LyDoHoanTien
  - soTien : Money
  - trangThai : TrangThaiHoanTien
  - maGiaoDichHoanTien : String
  - soTaiKhoanNhan : String
  - tenNganHangNhan : String
  - tenChuTaiKhoanNhan : String
  - thoiGianXacDinh : DateTime
  - thoiGianHoanXong : DateTime
  + hoanQuaCong()
  + xacNhanChuyenKhoanThuCong()
}

class KeToan {
}

class ThongBao {
  - noiDung : String
  - daDoc : Boolean
  - ngayTao : DateTime
}

enum TrangThaiVe {
  giuCho
  hetHan
  daThanhToan
  daLenXe
  daXuongXe
  khongDen
  daHuy
}
enum LoaiHinhThanhToan {
  thanhToanNgay
  thanhToanTaiQuay
}
enum PhuongThucThanhToan {
  tienMat
  chuyenKhoan
}
enum LyDoHoanTien {
  batKhaKhangKhongHoanThanh
  loiNhaXeGiuaDuong
  hoanTruocGioChay
}
enum TrangThaiHoanTien {
  choXuLy
  daHoanTuDong
  daHoanChuyenKhoanThuCong
}

KhachHang "0..1" -- "*" Ve : đặt (trống nếu khách vãng lai)
ChuyenXe "1" -- "*" Ve
Ve "*" --> "1" DiemDonTra : điểm đón
Ve "*" --> "1" DiemDonTra : điểm trả
Ve "1" -- "0..1" HoanTien : được hoàn
KeToan "0..1" -- "*" HoanTien : xử lý thủ công
ThongBao "*" --> "0..1" Ve : liên quan
KhachHang "1" -- "*" ThongBao : nhận

Ve --> TrangThaiVe
Ve --> LoaiHinhThanhToan
Ve --> PhuongThucThanhToan
HoanTien --> LyDoHoanTien
HoanTien --> TrangThaiHoanTien
@enduml
```

### 3.4. Gửi hàng

*Đơn hàng chọn **tuyến** lúc nhận hàng, chưa gắn với chuyến nào; chỉ khi phụ xe xếp hàng lên xe thì đơn mới gắn với một chuyến cụ thể.*

```plantuml
@startuml LOP_GuiHang
skinparam classAttributeIconSize 0
hide empty members

class NhanVienGuiHang {
}

class PhuXe {
}

class Tuyen {
  - ten : String
}

class ChuyenXe {
  - ma : String
}

class DiemDonTra {
  - ten : String
}

class LoaiHang {
  - ten : String
  - laHangCam : Boolean
}

class DonHang {
  - maVanDon : String
  - canNangKg : Decimal
  - giaCuoc : Money
  - tenNguoiGui : String
  - sdtNguoiGui : String
  - tenNguoiNhan : String
  - sdtNguoiNhan : String
  - phuongThucThanhToan : PhuongThucThanhToanHang
  - trangThai : TrangThaiDonHang
  - thoiGianDenDiemNhan : DateTime
  - daThongBaoNguoiNhan : Boolean
  - coCanhBaoChoLau : Boolean
  - moTaHang : String
  - soKien : Integer
  - lyDoHuy : String
  - soTienHoan : Money
  + taoDon()
  + xepLenChuyen(chuyen)
  + xacNhanDoHang()
  + giaoChoNguoiNhan()
  + danhDauHangTon()
  + huyDon(lyDo)
}

class KhieuNaiDonHang {
  - soBienBan : String
  - loai : String
  - moTa : String
  - tenNguoiKhieuNai : String
  - tienHoanCuoc : Money
  - tienDenBu : Money
  - trangThai : TrangThaiKhieuNai
  + lapBienBan()
  + xacNhanDaChi(maGiaoDich)
}

class KeToan {
}

enum TrangThaiDonHang {
  choVanChuyen
  daLenXe
  choLay
  daGiao
  quaHanLuuKho
  daHuy
}
enum TrangThaiKhieuNai {
  choChi
  hoanTat
}
enum PhuongThucThanhToanHang {
  nguoiGuiTraTruoc
  codNguoiNhanTra
}

NhanVienGuiHang "1" -- "*" DonHang : tạo
NhanVienGuiHang "0..1" -- "*" DonHang : giao cho người nhận
Tuyen "1" -- "*" DonHang : chọn tuyến
ChuyenXe "0..1" -- "*" DonHang : xếp lên chuyến
DiemDonTra "1" -- "*" DonHang : điểm gửi
DiemDonTra "1" -- "*" DonHang : điểm nhận
LoaiHang "1" -- "*" DonHang
PhuXe "*" -- "*" ChuyenXe : chất / dỡ hàng
NhanVienGuiHang "0..1" -- "*" DonHang : hủy đơn
DonHang "1" -- "0..1" KhieuNaiDonHang
NhanVienGuiHang "1" -- "*" KhieuNaiDonHang : lập biên bản
KeToan "0..1" -- "*" KhieuNaiDonHang : chuyển khoản
KhieuNaiDonHang --> TrangThaiKhieuNai

DonHang --> TrangThaiDonHang
DonHang --> PhuongThucThanhToanHang
@enduml
```
