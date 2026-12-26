# sky130-eda-flow

Bộ công cụ thiết kế layout SKY130 chạy trên **WSL2 Ubuntu**: vẽ schematic, mô phỏng, vẽ layout, kiểm tra DRC/LVS, trích ký sinh và mô phỏng sau layout. Cài bằng một lệnh, kiểm tra mỗi cell bằng một lệnh.

![Layout full adder transmission gate](docs/fa_tg_xs.png)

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

## Chạy thử

```bash
check_all designs/inv       # inverter
check_all designs/fa_tg     # full adder transmission gate
```
Bốn cột DRC/LVS phải là `PASS`. Số đo nằm trong `designs/<cell>/ket_qua/<TEN>/summary.txt`.

## Lệnh hay dùng

| Việc | Lệnh |
|---|---|
| Mở schematic | `xschem designs/inv/INV.sch` |
| Xuất netlist cho LVS | `netlist designs/inv/INV.sch` |
| Mở layout | `klayout -e -n sky130 designs/fa_tg/fa_tg_xs.gds` |
| Kiểm tra một cell | `check_cell -f designs/inv/INV.conf` |
| Kiểm tra cả thư mục | `check_all designs/inv` |
| Kiểm tra lại bản cài | `bash install/90_verify.sh` |

## Cấu trúc

```
install/    bộ cài theo module; versions.env chốt phiên bản tool
env/        sky130.env: PDK_ROOT, KLAYOUT_PATH, PATH
flow/       netlist, check_cell, check_all
klayout/    thư viện PCell SKY130_FA (transistor) và SKY130_VIA (via, contact)
designs/    mạch mẫu: inv, fa_tg
templates/  file cấu hình mẫu cho cell mới
tests/      kiểm tra PCell và ngspice
tools/      ghi phiên bản tool, chẩn đoán KLayout, đóng gói PCell
docs/       tài liệu
```

## Tài liệu

- [Cài đặt, sử dụng, xử lý sự cố](docs/HUONG_DAN.md)
- [Dùng xschem, KLayout, magic, netgen với PCell và cell mẫu](docs/HUONG_DAN_CONG_CU.md)
- [Thiết kế một cell từ đầu đến cuối](docs/HUONG_DAN_THIET_KE.md)
- [Thư viện PCell](docs/pcell_library.md)

## Đóng góp

Tạo nhánh riêng, đặt mạch vào `designs/<ten_cell>/`, chạy `check_all designs/<ten_cell>` đạt hết rồi mở Pull Request. Không commit PDK, thư mục `ket_qua/` hay file sóng (`.gitignore` đã chặn sẵn).

## Giấy phép

Apache-2.0. Phần mềm bên thứ ba được tải khi cài, không nằm trong repo: xem [THIRD_PARTY.md](THIRD_PARTY.md).
