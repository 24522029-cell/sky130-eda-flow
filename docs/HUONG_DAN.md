# Hướng dẫn cài đặt và chạy sky130-eda-flow

Flow thiết kế layout SKY130 trên **WSL2 Ubuntu**: xschem, ngspice, magic, netgen, KLayout, kèm thư viện PCell (linh kiện + via) và script kiểm tra DRC / LVS / mô phỏng sau layout.

Repo: https://github.com/24522029-cell/sky130-eda-flow

---

## 1. Yêu cầu

| Mục | Yêu cầu |
|---|---|
| Hệ điều hành | Windows 11 (hoặc Windows 10 22H2) có WSL2 và WSLg |
| Distro | Ubuntu 22.04 / 24.04 (đã thử trên Ubuntu 26.04) |
| Ổ đĩa | Trống khoảng 15 GB (build PDK chiếm ~10 GB) |
| Thời gian | Khoảng 1 giờ cho lần cài đầy đủ |
| Quyền | Có `sudo` trong WSL, có Internet |

Cài WSL (PowerShell, chạy một lần):
```powershell
wsl --install -d Ubuntu-24.04
wsl -l -v          # cột VERSION phải là 2
```
Nếu ổ C: gần đầy, chuyển distro sang ổ khác bằng `wsl --export` và `wsl --import <tên> D:\WSL\<tên> <file.tar>`.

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

## 5. Sử dụng

### 5.1. Mở KLayout với công nghệ sky130
```bash
bash tools/klayout_gui_diag.sh run xcb designs/fa_tg/fa_tg_xs.gds
```
Tương đương `klayout -e -n sky130 <file.gds>`. Trong menu **Libraries** có hai thư viện:
- **SKY130_FA**: nfet/pfet 1.8 V, bản lvt, hvt và 5 V.
- **SKY130_VIA**: mcon, via, via2, via3, via4, licon, via_stack.

Cách chèn PCell: trong KLayout chọn **Instance** (phím `I`), chọn Library, chọn PCell, nhập tham số (W, L, số finger...).

### 5.2. Kiểm tra một cell (DRC, LVS, mô phỏng)
```bash
flow/check_cell designs/inv/INV.conf
flow/check_all designs/inv
flow/check_all designs/fa_tg
```
Các bước chạy: KLayout DRC → KLayout LVS → magic DRC và trích xuất → netgen LVS → ngspice trước layout → ngspice sau layout.
Kết quả nằm ở `ket_qua/<tên-conf>/summary.txt`.

### 5.3. Kiểm tra cell của bạn
1. Chép `templates/MAU.conf.txt` thành `designs/<cell>/<CELL>.conf`.
2. Sửa các dòng sau (đường dẫn tính từ thư mục chứa file `.conf`):
   ```
   GDS=cell.gds
   TOP=TEN_CELL_TOP
   SCH=cell_sch.spice
   TB=tb_cell.spice
   CORNER=tt
   ```
3. Chạy `flow/check_cell designs/<cell>/<CELL>.conf`.

### 5.4. Sinh lại layout Full Adder (Transmission Gate)
`gen_fa.py` dùng module `pya` và nhận hai tham số: đường dẫn `sky130_fa_pcells.py` và thư mục xuất. Cách chạy (cần module `pya`, ví dụ cài bằng `pip install klayout` trong một virtualenv):
```bash
cd designs/fa_tg
python3 gen_fa.py sky130_fa_pcells.py out/
```
Script xuất `tg.gds`, `inv.gds` và `fa_tg_xs.gds` vào thư mục `out/`. Lệnh này chưa được thử trên máy của bạn; nếu lỗi, dán thông báo lỗi để tôi xem.

### 5.5. Lệnh tắt (Makefile)
```bash
make install      # cài đầy đủ
make verify       # kiểm tra
make test-drc     # test PCell kèm DRC
make check        # chạy check_all cho inv và fa_tg
make snapshot     # ghi lại phiên bản tool đang dùng
```

---

## 6. Cấu trúc repo

```
install/    bộ cài theo module (apt, magic, netgen, xschem, pdk, env, klayout, ...)
env/        sky130.env: nạp PDK_ROOT, KLAYOUT_PATH, PATH
klayout/    thư viện PCell SKY130_FA và SKY130_VIA
flow/       check_cell, check_all
designs/    inv, fa_tg: GDS, netlist, testbench, .conf
templates/  MAU.conf.txt
tests/      test PCell, test hình học, test ngspice
tools/      snapshot_versions.sh, publish.sh, klayout_gui_diag.sh, build_lym.py
windows/    set_klayout_path.ps1 (chỉ khi chạy KLayout trên Windows)
docs/       tài liệu chi tiết
```

---

## 7. Xử lý sự cố

| Triệu chứng | Nguyên nhân | Cách sửa |
|---|---|---|
| Build netgen/magic báo lỗi về `bool` hoặc prototype | GCC mặc định chuẩn C23 | Đã xử lý bằng `gcc -std=gnu17` trong `install/lib.sh`; cài lại module bằng `FORCE=1` |
| KLayout: bảng Cells/Layers nổi, không bấm được | File `~/.klayout/klayoutrc` cũ | `bash tools/klayout_gui_diag.sh reset` rồi `run xcb` |
| KLayout mở lên nhưng khung vẽ trống | Mở nhầm file GDS rỗng | Mở `designs/fa_tg/fa_tg_xs.gds`; kiểm tra bằng `klayout_gui_diag.sh info <file.gds>` |
| Thanh công cụ ghi `(Default)`, không có thư viện sky130 | Mở KLayout không kèm công nghệ | Mở bằng `klayout -e -n sky130` |
| Không thấy SKY130_FA / SKY130_VIA | Chưa nạp `KLAYOUT_PATH` | `source env/sky130.env`, kiểm tra `echo $KLAYOUT_PATH` |
| Không thấy PCell Mabrains | Thiếu gdsfactory (bị bỏ qua im lặng) | `install_eda.sh --only klayout_conda` |
| Ổ C: đầy khi build PDK | WSL nằm trên C: | `wsl --export` rồi `wsl --import` sang ổ D: |
| `gh auth login` không mở được trình duyệt | WSL không có trình duyệt | Mở tay `https://github.com/login/device` trên Windows rồi nhập mã |
| xschem không thấy thư viện sky130 | `xschemrc` chưa thêm đường dẫn PDK | **Chưa sửa**, đang là vấn đề mở |
| xschem báo "Please set netlisting mode" | Chưa chọn chế độ netlist | **Chưa sửa**: vào Options và chọn chế độ netlist spice |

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
- Hai lỗi xschem ở mục 7 chưa được sửa.
- Phần cài đặt trên máy sạch chưa được kiểm chứng đầy đủ; lần cài đầu tiên nên chạy trên một bản WSL mới để phát hiện sai sót.
