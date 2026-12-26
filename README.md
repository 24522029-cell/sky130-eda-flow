# sky130-eda-flow

Bộ phần mềm và thiết lập để thiết kế mạch SKY130 trên **WSL2 Ubuntu**. Một lệnh cài xschem, ngspice, KLayout, magic, netgen và PDK SKY130A, kèm thư viện PCell và các lệnh kiểm tra.

Repo **không chứa mạch làm sẵn**. Bạn tự thiết kế cell của mình theo hướng dẫn chung.

![Thư viện PCell cho KLayout](docs/pcell_gallery.png)

## Cài đặt

Cần Windows 11 (hoặc Windows 10 22H2) có WSL2, ổ đĩa trống khoảng **35 GB**, và chừng 1 giờ.

PowerShell, chạy một lần (đổi ổ đĩa nếu cần):
```powershell
wsl --install -d Ubuntu --location D:\WSL\Ubuntu
```
Trong Ubuntu:
```bash
sudo apt update && sudo apt install -y git
git clone https://github.com/24522029-cell/sky130-eda-flow.git ~/sky130-eda-flow
cd ~/sky130-eda-flow
bash install/install_eda.sh --all
source env/sky130.env
```
Bước cuối của bộ cài tự kiểm tra. Đạt khi có dòng `all modules OK` và không có dòng `FAIL`.

## Thiết kế một cell

```bash
new_cell MYCELL "A B" "Y"          # 1. tạo thư mục designs/MYCELL
cd designs/MYCELL
xschem MYCELL.sch                  # 2. vẽ schematic
netlist MYCELL.sch                 #    xuất netlist
sim MYCELL.conf                    # 3-4. nhập thông số, tự chạy ra biểu đồ và log
                                   #    hoặc gọi thẳng từng lệnh:
sim_logic MYCELL.conf              # 3. kiểm tra logic (điền bảng chân trị trước)
sim_dc MYCELL.conf                 # 4. đặc tuyến DC, ngưỡng, biên nhiễu
sim_ratio MYCELL.conf              #    quét Wp/Wn: DC, rise/fall time, trễ
sim_pvt MYCELL.conf                #    đo trễ, công suất ở 45 điều kiện PVT
klayout -e -n sky130               # 5. vẽ layout, lưu thành MYCELL.gds
check_cell -f MYCELL.conf          # 6. DRC, LVS, trích ký sinh
sim_logic MYCELL.conf --view rc    # 7. kiểm tra lại sau layout
sim_pvt MYCELL.conf --view rc
```
Các lệnh `sim_...` vẽ biểu đồ bằng ngspice (`.svg`) và ghi số liệu vào `.log` trong `results/`. Thêm `-h` sau các lệnh `sim_...` để xem mọi tùy chọn.

## Tài liệu

| Tài liệu | Nội dung |
|---|---|
| [HUONG_DAN.md](docs/HUONG_DAN.md) | Cài đặt, xử lý sự cố |
| [HUONG_DAN_THIET_KE.md](docs/HUONG_DAN_THIET_KE.md) | Quy trình 7 bước cho mọi cell |
| [HUONG_DAN_CONG_CU.md](docs/HUONG_DAN_CONG_CU.md) | Cách dùng PCell, xschem, KLayout, magic |
| [HUONG_DAN_KIEM_TRA.md](docs/HUONG_DAN_KIEM_TRA.md) | Lệnh netgen, kiểm tra logic, DC và tỉ lệ Wp/Wn, PVT |
| [pcell_library.md](docs/pcell_library.md) | Chi tiết kỹ thuật của thư viện PCell |

## Đóng góp

Repo nhận cải tiến cho bộ cài, công cụ, PCell và tài liệu, qua Pull Request. Không gửi mạch cá nhân: thư mục `designs/` đã được git bỏ qua.

## Giấy phép

Apache-2.0. Phần mềm bên thứ ba được tải khi cài, không nằm trong repo: xem [THIRD_PARTY.md](THIRD_PARTY.md).
