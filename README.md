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

Bạn tự vẽ trên từng công cụ. Các lệnh chỉ làm phần lặp lại, còn cần đo gì là do bạn quyết định trong testbench.

```bash
new_cell MYCELL "A B" "Y"              # tạo thư mục designs/MYCELL
cd designs/MYCELL

xschem MYCELL.sch                      # vẽ schematic, nhấn A để tạo symbol
netlist MYCELL.sch                     # xuất netlist cho LVS
xschem tb_MYCELL.sch                   # vẽ testbench: symbol, vpulse, tụ, trở, các dòng .meas
run_tb tb_MYCELL.sch                   # chạy, vẽ biểu đồ, lập bảng những gì bạn đo

klayout -e -n sky130                   # vẽ layout, lưu thành MYCELL.gds
run_drc                                # luật vẽ, kèm tọa độ từng lỗi
run_lvs                                # so với schematic, kèm giải thích
run_pex                                # trích tụ và điện trở ký sinh
run_tb tb_MYCELL.sch --view pre,c,rc   # cùng testbench đó, trước và sau layout
```
Khảo sát nhanh khi chọn kích thước: `sim_logic`, `sim_dc`, `sim_ratio`, `sim_tran`. Muốn lệnh hỏi từng thông số: `sim MYCELL.conf`. Biểu đồ do ngspice vẽ, số liệu nằm trong `results/`. Thêm `-h` để xem tùy chọn.

## Tài liệu

| Tài liệu | Nội dung |
|---|---|
| [HUONG_DAN.md](docs/HUONG_DAN.md) | Cài đặt, xử lý sự cố |
| [HUONG_DAN_THIET_KE.md](docs/HUONG_DAN_THIET_KE.md) | Quy trình 9 bước cho mọi cell |
| [HUONG_DAN_TESTBENCH.md](docs/HUONG_DAN_TESTBENCH.md) | Vẽ symbol, vẽ testbench, chọn phép đo, mô phỏng trước và sau layout |
| [HUONG_DAN_DRC_LVS_RC.md](docs/HUONG_DAN_DRC_LVS_RC.md) | DRC, LVS, đọc log lỗi, trích RC |
| [HUONG_DAN_CONG_CU.md](docs/HUONG_DAN_CONG_CU.md) | Cách dùng PCell, xschem, KLayout, magic |
| [HUONG_DAN_KIEM_TRA.md](docs/HUONG_DAN_KIEM_TRA.md) | Lệnh netgen, kiểm tra logic, DC và tỉ lệ Wp/Wn, PVT |
| [pcell_library.md](docs/pcell_library.md) | Chi tiết kỹ thuật của thư viện PCell |

## Đóng góp

Repo nhận cải tiến cho bộ cài, công cụ, PCell và tài liệu, qua Pull Request. Không gửi mạch cá nhân: thư mục `designs/` đã được git bỏ qua.

## Giấy phép

Apache-2.0. Phần mềm bên thứ ba được tải khi cài, không nằm trong repo: xem [THIRD_PARTY.md](THIRD_PARTY.md).
