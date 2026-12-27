# Hướng dẫn cài đặt và chạy sky130-eda-flow

Flow thiết kế layout SKY130 trên **WSL2 Ubuntu**: xschem, ngspice, magic, netgen, KLayout, kèm thư viện PCell (linh kiện + via) và script kiểm tra DRC / LVS / mô phỏng sau layout.

Repo: https://github.com/24522029-cell/sky130-eda-flow

---

## 1. Yêu cầu

| Mục | Yêu cầu |
|---|---|
| Hệ điều hành | Windows 11 (hoặc Windows 10 22H2) có WSL2 và WSLg |
| Distro | Ubuntu 26.04, 24.04 hoặc 22.04. Bộ cài tự tải KLayout chính thức từ klayout.org để có công cụ via tự động |
| Ổ đĩa | Trống khoảng 35 GB (lúc build PDK dùng ~26 GB) |
| Thời gian | Khoảng 1 giờ cho lần cài đầy đủ |
| Quyền | Có `sudo` trong WSL, có Internet |

Cài WSL (PowerShell, chạy một lần):
```powershell
wsl --install -d Ubuntu --location D:\WSL\Ubuntu   # bỏ --location nếu muốn cài trên ổ C:
wsl -l -v          # cột VERSION phải là 2
```
Nếu đã cài trên ổ C: và gần đầy, chuyển distro sang ổ khác bằng `wsl --export` và `wsl --import <tên> D:\WSL\<tên> <file.tar>`.

Kiểm tra giao diện đồ họa (WSLg): trong WSL chạy `xclock`. Cửa sổ đồng hồ hiện lên là đạt.

---

## 2. Lấy mã nguồn

Đặt repo trong ổ Linux của WSL (`~`), **không** đặt trong `/mnt/c/...` vì rất chậm và mất quyền thực thi của file.

```bash
sudo apt update && sudo apt install -y git
git clone https://github.com/24522029-cell/sky130-eda-flow.git ~/sky130-eda-flow
cd ~/sky130-eda-flow
```

---

## 3. Cài đặt

### 3.1. Cài đầy đủ (máy mới)
```bash
bash install/install_eda.sh --all
```
Thứ tự các module: `apt → magic → netgen → xschem → pdk → env → klayout → klayout_pdk → verify`.

- Script hỏi mật khẩu `sudo` một lần ở đầu.
- Log từng module nằm ở `~/eda_tools/logs/<module>.log`.
- Mỗi module chạy lại được nhiều lần; module nào đã cài sẽ được bỏ qua.
- Build lại một module: `FORCE=1 bash install/install_eda.sh --only magic`.

### 3.2. Cài một phần
```bash
bash install/install_eda.sh --list                                   # liệt kê module
bash install/install_eda.sh --only klayout,klayout_pdk,verify        # chỉ phần KLayout
bash install/install_eda.sh --check                                  # chỉ kiểm tra
```
Dùng cách này khi máy đã có magic, xschem và PDK.

### 3.3. Tùy chọn: PCell Mabrains (BJT, tụ MiM, cuộn cảm...)
Các PCell này cần thêm `gdsfactory`:
```bash
bash install/install_eda.sh --only klayout_conda
```
Nếu không cài, các PCell Mabrains bị bỏ qua. Thư viện SKY130_FA và SKY130_VIA vẫn dùng bình thường.

### 3.4. Nạp môi trường
Module `env` đã thêm dòng `source .../env/sky130.env` vào `~/.bashrc`. Mở terminal mới, hoặc nạp ngay:
```bash
source ~/sky130-eda-flow/env/sky130.env
echo $PDK_ROOT $KLAYOUT_PATH      # cả hai phải có giá trị
```
Biến được đặt: `PDK_ROOT`, `PDK=sky130A`, `KLAYOUT_PATH`, `PATH` (có `flow/`), `QT_QPA_PLATFORM=xcb`.

---

## 4. Kiểm tra cài đặt

```bash
bash install/90_verify.sh
bash tests/run_pcell_tests.sh --drc
```

Đạt khi:
- `90_verify.sh` không có dòng `FAIL`.
- `run_pcell_tests.sh --drc` có dòng `negative control: OK` và số cell "DRC not run" bằng 0.

---

## 5. Bắt đầu thiết kế

Repo không kèm mạch làm sẵn. Bạn tự thiết kế cell của mình theo [HUONG_DAN_THIET_KE.md](HUONG_DAN_THIET_KE.md):
```bash
new_cell MYCELL "A B" "Y"      # tạo designs/MYCELL với file cấu hình và bảng chân trị trống
```

Lệnh tắt cho người bảo trì repo:
```bash
make verify       # kiểm tra bản cài
make test-drc     # test PCell kèm DRC
make snapshot     # ghi lại phiên bản tool đang dùng
```

---

## 6. Cấu trúc repo

```
install/    bộ cài theo module; versions.env chốt phiên bản
env/        sky130.env: nạp PDK_ROOT, KLAYOUT_PATH, PATH
flow/       new_cell, netlist, run_tb, run_drc, run_lvs, run_pex, check_cell, check_all, sim, sim_logic, sim_tran, sim_dc, sim_ratio, sim_pvt
klayout/    thư viện PCell SKY130_FA và SKY130_VIA
templates/  file mẫu mà new_cell dùng
designs/    chỗ làm việc của bạn, git bỏ qua nội dung bên trong
tests/      tự kiểm tra bản cài và PCell
tools/      snapshot_versions.sh, klayout_gui_diag.sh, build_lym.py
docs/       tài liệu
```

---

## 7. Xử lý sự cố

| Triệu chứng | Nguyên nhân | Cách sửa |
|---|---|---|
| Build netgen/magic báo lỗi về `bool` hoặc prototype | GCC mặc định chuẩn C23 | Đã xử lý bằng `gcc -std=gnu17` trong `install/lib.sh`; cài lại module bằng `FORCE=1` |
| KLayout: bảng Cells/Layers nổi, không bấm được | File `~/.klayout/klayoutrc` cũ | `bash tools/klayout_gui_diag.sh reset` rồi `run xcb` |
| KLayout mở lên nhưng khung vẽ trống | Chưa hiện tầng phân cấp, hoặc file GDS rỗng | Nhấn `*` rồi `F2`; kiểm tra bằng `klayout_gui_diag.sh info <file.gds>` |
| Thanh công cụ ghi `(Default)`, không có thư viện sky130 | Mở KLayout không kèm công nghệ | Mở bằng `klayout -e -n sky130` |
| Không thấy SKY130_FA / SKY130_VIA | Chưa nạp `KLAYOUT_PATH` | `source env/sky130.env`, kiểm tra `echo $KLAYOUT_PATH` |
| Không thấy PCell Mabrains | Thiếu gdsfactory (bị bỏ qua im lặng) | `install_eda.sh --only klayout_conda` |
| Bấm **Simulate** trong xschem không có gì hiện ra | Thiếu `xterm` | `sudo apt install -y xterm` |
| Ổ C: đầy khi build PDK | WSL nằm trên C: | `wsl --export` rồi `wsl --import` sang ổ D: |
| `gh auth login` không mở được trình duyệt | WSL không có trình duyệt | Mở tay `https://github.com/login/device` trên Windows rồi nhập mã |
| xschem không thấy symbol sky130, hoặc báo "Please set netlisting mode" | `~/.xschem/xschemrc` thiếu hoặc là bản cũ | Xóa file đó rồi chạy `bash install/install_eda.sh --only env` |

---

## 8. Cập nhật và đóng góp

Lấy bản mới: `cd ~/sky130-eda-flow && git pull`.

Ghi lại phiên bản tool đang chạy tốt để người khác cài giống hệt:
```bash
bash tools/snapshot_versions.sh        # dán các dòng *_REF vào install/versions.env
git add install/versions.env && git commit -m "Pin tool versions" && git push
```

---

## 9. Giới hạn đã biết

- PCell chưa có: FET native (nvt), điện trở, tụ MiM/MoM, BJT, diode, varactor, ESD, RF, cuộn cảm (dùng PCell Mabrains qua `klayout_conda`).
- PCell mới được kiểm tra bằng quy tắc hình học riêng; DRC thật cần chạy `run_pcell_tests.sh --drc`.
- Bộ cài đã chạy đủ các bước build trên Ubuntu 24.04; Ubuntu mới hơn có thể khác tên gói apt. Nếu lỗi, xem log trong `~/eda_tools/logs/`.
