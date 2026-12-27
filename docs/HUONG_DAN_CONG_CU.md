# Hướng dẫn dùng xschem, KLayout, magic

Tài liệu này nói cách thao tác trên từng công cụ, dùng cho mọi thiết kế. Trong các lệnh, thay `MYCELL` bằng tên cell của bạn.

- Quy trình từ đầu đến cuối: [HUONG_DAN_THIET_KE.md](HUONG_DAN_THIET_KE.md)
- Vẽ symbol, testbench và mô phỏng: [HUONG_DAN_TESTBENCH.md](HUONG_DAN_TESTBENCH.md)
- DRC, LVS, đọc lỗi, trích RC: [HUONG_DAN_DRC_LVS_RC.md](HUONG_DAN_DRC_LVS_RC.md)
- netgen, kiểm tra logic, DC, tỉ lệ Wp/Wn và PVT: [HUONG_DAN_KIEM_TRA.md](HUONG_DAN_KIEM_TRA.md)

Mỗi terminal mới đã tự nạp môi trường qua `~/.bashrc`. Nếu chưa, chạy `source ~/sky130-eda-flow/env/sky130.env`.

---

## 1. Thư viện PCell cho KLayout

### 1.1. PCell transistor: thư viện `SKY130_FA`

![Các PCell trong repo](pcell_gallery.png)

Chọn đúng cặp: PCell trong KLayout và symbol trong xschem phải cùng loại, nếu không LVS sẽ báo lệch.

| PCell (KLayout) | Symbol (xschem) | L nhỏ nhất (µm) | Ghi chú |
|---|---|---|---|
| `nfet_01v8` | `sky130_fd_pr/nfet_01v8.sym` | 0.15 | NMOS 1.8 V, dùng mặc định |
| `pfet_01v8` | `sky130_fd_pr/pfet_01v8.sym` | 0.15 | PMOS 1.8 V, dùng mặc định |
| `nfet_01v8_lvt` | `sky130_fd_pr/nfet_01v8_lvt.sym` | 0.15 | Ngưỡng thấp: nhanh hơn, rò nhiều hơn |
| `pfet_01v8_lvt` | `sky130_fd_pr/pfet_01v8_lvt.sym` | **0.35** | PCell không tự chặn L < 0.35: phải tự nhập |
| `pfet_01v8_hvt` | `sky130_fd_pr/pfet_01v8_hvt.sym` | 0.15 | Ngưỡng cao: rò ít, chậm hơn |
| `nfet_g5v0d10v5` | `sky130_fd_pr/nfet_g5v0d10v5.sym` | 0.50 | NMOS 5 V. **Để `Bulk tap` = None**, xem lưu ý dưới |
| `pfet_g5v0d10v5` | `sky130_fd_pr/pfet_g5v0d10v5.sym` | 0.50 | PMOS 5 V |

> **Lưu ý với `nfet_g5v0d10v5`:** khi bật bulk tap, magic báo lỗi DRC `diff/tap.15b` (tap cách diff dưới 0.37 µm). Hãy để `Bulk tap` = `None` rồi đặt `licon_ptap` riêng, cách diff ít nhất 0.37 µm.

Tham số của mọi PCell transistor:

| Tham số | Ý nghĩa | Mặc định |
|---|---|---|
| `Width W (um)` | Bề rộng của **một** finger | 0.42 |
| `Length L (um)` | Chiều dài kênh | 0.15 |
| `Number of fingers (nf)` | Số finger; tổng bề rộng = W × nf | 1 |
| `Gate contact` | Vị trí tiếp xúc cổng: `None` (không), `Top` (trên), `Bottom` (dưới) | `Top` |
| `Add mcon + met1 on S/D` | Đưa source/drain lên met1 | Tắt |
| `Bulk tap` | Tiếp xúc thân (bulk): `None`, `Left`, `Right`, `Both` | `None` |

> **W khác nhau giữa hai công cụ:** W trong PCell là của một finger, còn W trong symbol xschem là **tổng**. Ví dụ W = 2, nf = 2 trong xschem ứng với W = 1, nf = 2 trong PCell.

### 1.2. PCell via và tiếp xúc: thư viện `SKY130_VIA`

| PCell | Nối | Dùng khi |
|---|---|---|
| `mcon` | li1 ↔ met1 | Đưa source/drain/cổng lên met1 |
| `via`, `via2`, `via3`, `via4` | met1↔met2, met2↔met3, met3↔met4, met4↔met5 | Đổi lớp dây |
| `via_stack` | Lớp `bottom` tới lớp `top` bất kỳ | Đi qua nhiều lớp trong một lần đặt |
| `via_auto` | Tùy loại via | Dùng cho công cụ via tự động (mục 3.4), không cần đặt tay |
| `licon_ptap` | Đế p ↔ li1 | Nối đế vào **VSS** |
| `licon_ntap` | Giếng n ↔ li1 | Nối nwell vào **VDD** |
| `licon_poly` | Poly ↔ li1 | Tiếp xúc cổng thêm |
| `licon_ndiff`, `licon_pdiff` | Diff ↔ li1 | Tiếp xúc source/drain thêm |

- `nx`, `ny` là số lỗ theo hai chiều. Nhiều lỗ hơn thì điện trở thấp hơn.
- Các PCell `licon_*` có thêm ô `Add mcon + met1` để lên thẳng met1.
- Với `via_stack`, đặt `Pad width` và `Pad height` bằng 0 để lấy kích thước nhỏ nhất.

`SKY130_FA` còn có PCell `via` đời cũ, giữ lại để mở được layout cũ. Với layout mới, dùng `SKY130_VIA`.

---

## 2. xschem

### 2.1. Mở
```bash
cd ~/sky130-eda-flow/designs/MYCELL
xschem MYCELL.sch
```
Nếu file chưa có, xschem mở trang trống và tạo file khi bạn lưu.

### 2.2. Phím hay dùng

| Phím | Việc | Phím | Việc |
|---|---|---|---|
| `Shift+I` | Chèn symbol | `Q` | Sửa thuộc tính (W, L, tên) |
| `W` | Vẽ dây | `Alt+L` | Đặt nhãn net |
| `M` / `C` | Di chuyển / chép | `Shift+R` / `Shift+F` | Xoay / lật ngang |
| `U` / `Shift+U` | Hoàn tác / làm lại | `Delete` | Xóa |
| `F` | Xem toàn bộ | `Esc` | Hủy lệnh |
| `Ctrl+P` / `Ctrl+Shift+P` | Đặt chân vào / chân ra | `A` | Tạo symbol từ schematic |
| `E` / `Ctrl+E` | Vào cell con / quay ra | `Ctrl+S` | Lưu |

Chữ in hoa trong bảng chỉ là tên phím; chỉ giữ Shift khi bảng ghi `Shift`. Nhấn `?` để xem toàn bộ phím.

### 2.3. Vẽ schematic
1. Nhấn `Shift+I`, vào `sky130_fd_pr`, chọn transistor theo bảng ở mục 1.1.
2. Nhấp để đặt. Chọn linh kiện, nhấn `Q` để sửa `W`, `L`, `nf`.
3. Nối dây bằng `W`. Đặt chân: `devices/ipin.sym` (vào), `opin.sym` (ra), `iopin.sym` (VDD, VSS).
4. Nối chân thân của mọi transistor: PMOS vào VDD, NMOS vào VSS.
5. Lưu với tên trùng tên cell: `MYCELL.sch`.

### 2.4. Dùng cell của bạn làm instance trong mạch lớn hơn
1. Mở `.sch` của cell con, nhấn `A` để tạo symbol `.sym`.
2. Để `.sch` và `.sym` cùng trong `designs/<cell con>/`.
3. Ở mạch lớn, nhấn `Shift+I`, vào thư mục `designs`, chọn symbol đó. Đặt bao nhiêu bản tùy ý.
4. Chọn một instance rồi nhấn `E` để xem bên trong, `Ctrl+E` để quay ra.

### 2.5. Xuất netlist
```bash
netlist MYCELL.sch
```
Lệnh tạo `MYCELL.spice` cạnh file `.sch`. Netlist đúng có dòng `.subckt MYCELL <các chân>`. Lệnh tự báo lỗi nếu thiếu symbol. Netlist này dùng cho LVS; testbench được xuất riêng, xem [HUONG_DAN_TESTBENCH.md](HUONG_DAN_TESTBENCH.md).

---

## 3. KLayout

### 3.1. Mở
```bash
klayout -e -n sky130                 # tạo layout mới
klayout -e -n sky130 MYCELL.gds      # mở layout đã có
```
Phải có `-e` (chế độ sửa) và `-n sky130` (công nghệ). Nhấn `*` để hiện mọi tầng phân cấp, `F2` để xem toàn bộ.

Tạo mới bằng **File → New Layout**: Technology `sky130`, Top cell `MYCELL`, dbu `0.001`. Lưu thành `designs/MYCELL/MYCELL.gds`.

### 3.2. Đặt PCell
1. Bấm nút **Instance** trên thanh công cụ. Nhấn `F3` nếu bảng tùy chọn chưa hiện.
2. Ở ô **Library** chọn `SKY130_FA` hoặc `SKY130_VIA`, ở ô **Cell** chọn PCell.
3. Mở thẻ **PCell**, nhập tham số theo schematic, nhấp vào vùng vẽ để đặt. Nhấn `Esc` để dừng.
4. Sửa sau khi đặt: chọn instance rồi nhấn `Q`.

### 3.3. Vẽ dây và nhãn
- Chọn lớp ở bảng Layers rồi dùng công cụ **Box** hoặc **Path**. Dây dùng lớp `.drawing`.
- Nhãn chân dùng công cụ **Text**, đặt trên lớp `.label` và **nằm đè lên dây**.

| Lớp | Dây | Nhãn | Rộng tối thiểu (µm) |
|---|---|---|---|
| poly | 66/20 | 66/5 | 0.15 |
| li1 | 67/20 | 67/5 | 0.17 |
| met1 | 68/20 | 68/5 | 0.14 |
| met2 | 69/20 | 69/5 | 0.14 |

### 3.4. Đặt via tự động
Khi đang vẽ dây, bạn đổi lớp bằng một phím: KLayout tự đặt đúng via và chuyển sang lớp mới để vẽ tiếp.

1. Bấm nút **Path**, chọn lớp bắt đầu ở bảng Layers (ví dụ `met1.drawing`).
2. Ở **Tool Options**, đặt **Width** không nhỏ hơn bề rộng tối thiểu của các lớp sẽ đi qua (xem bảng mục 3.3). Bề rộng này giữ nguyên khi đổi lớp.
3. Nhấp điểm đầu, kéo chuột tới chỗ muốn đổi lớp rồi nhấn phím:

| Phím | Việc |
|---|---|
| `U` | Lên một lớp: poly → li1 → met1 → met2 → met3 → met4 → met5 |
| `L` | Xuống một lớp |
| `O` | Hỏi muốn đi lên hay xuống |

4. Kéo tiếp trên lớp mới. Nhấn `Enter` hoặc nhấp đúp để kết thúc, `Esc` để hủy.

- Phím chỉ có tác dụng khi con trỏ nằm trong vùng vẽ. Tắt Caps Lock.
- Nếu chỉ thấy khung rỗng ở chỗ via, nhấn `*` để hiện mọi tầng phân cấp.
- Muốn nhiều lỗ via: chọn via, nhấn `Q`, tăng `nx`, `ny`.
- Đi từ diff hoặc tap lên li1 không có trong công cụ này: dùng `licon_*` trong `SKY130_VIA`.
- Đổi phím: **File → Setup → Customize Menu**, tìm `via_up`, `via_down`.
- Cần KLayout 0.30.4 trở lên; bộ cài tự cài bản phù hợp cho Ubuntu 22.04, 24.04 và 26.04.

### 3.5. Dùng cell đã vẽ trong layout khác
1. **File → Import → Other Files Into Current**, chọn file `.gds` của cell con.
2. Bấm **Instance**, để Library là layout hiện tại, chọn cell vừa nhập.
3. Đặt sao cho các ray VDD và VSS thẳng hàng. Top cell vẫn phải trùng tên với `.subckt` của mạch lớn.

### 3.6. Chạy và xem lỗi DRC, LVS
- Chạy thẳng trong KLayout: menu **Efabless sky130 → Run DRC (Full)** hoặc **Run LVS**.
- Xem lại kết quả của `run_drc`, `run_lvs`, `check_cell`:
  - **DRC:** **Tools → Marker Browser**, mở `results/MYCELL/drc_klayout.lyrdb`, bấm từng lỗi để nhảy tới vị trí.
  - **LVS:** **Tools → Netlist Browser**, mở `results/MYCELL/lvs_klayout.lvsdb`.

---

## 4. magic

`run_drc`, `run_lvs`, `run_pex` đã tự chạy magic. Mở magic bằng tay khi cần tìm nguyên nhân lỗi.

### 4.1. Mở
```bash
cd ~/sky130-eda-flow/designs/MYCELL
mkdir -p magic && cd magic
magic-sky130 -d X11
```
magic mở cửa sổ vẽ và cửa sổ lệnh (console). Các lệnh dưới đây gõ vào console.

### 4.2. Thao tác trong cửa sổ vẽ

| Phím / chuột | Việc |
|---|---|
| Chuột trái / phải | Đặt góc dưới trái / góc trên phải của khung chọn (box) |
| `v` | Xem toàn bộ |
| `z` / `Z` | Phóng to / thu nhỏ |
| `x` / `X` | Mở / đóng cell con trong khung |
| `s` | Chọn hình dưới con trỏ (nhấn thêm để chọn cả net) |
| `?` | Giải thích lỗi DRC trong khung |
| `u` / `U` | Hoàn tác / làm lại |

### 4.3. Nạp layout và kiểm tra DRC
```tcl
gds read ../MYCELL.gds
load MYCELL
flatten MYCELL_flat
load MYCELL_flat
select top cell
port makeall
drc style drc(full)
drc check
drc catchup
drc list count total
drc listall why
```
Đạt khi `drc list count total` trả về `0`. Luôn chọn `drc(full)`, vì chế độ mặc định khi vẽ bỏ qua nhiều luật. Dòng `Cell "..." has the name of its PCell; renamed` là bình thường.

### 4.4. Trích netlist cho LVS
```tcl
extract all
ext2spice lvs
ext2spice subcircuit top on
ext2spice -o MYCELL_layout.spice
```

### 4.5. Trích tụ ký sinh
Làm tiếp ngay sau mục 4.4:
```tcl
ext2spice lvs
ext2spice cthresh 0
ext2spice subcircuit top on
ext2spice -o MYCELL_pex.spice
quit -noprompt
```
Các dòng `C0`, `C1`... trong file là tụ ký sinh. Muốn có cả điện trở, dùng `run_pex`, hoặc làm tay theo [HUONG_DAN_DRC_LVS_RC.md](HUONG_DAN_DRC_LVS_RC.md), mục 3.2.

---

## 5. Lỗi hay gặp

| Triệu chứng | Nguyên nhân | Cách sửa |
|---|---|---|
| Nhấn `U`, `L`, `O` không có gì xảy ra | KLayout cũ hơn 0.30.4, đang bật Caps Lock, hoặc chưa ở chế độ Path | Kiểm tra `klayout -v`; nâng cấp: `bash install/install_eda.sh --only klayout` |
| Không thấy `SKY130_FA` / `SKY130_VIA` | Chưa nạp môi trường | `source env/sky130.env`, kiểm tra `klayout -v` |
| KLayout chỉ hiện khung rỗng | Chưa hiện các tầng dưới | Nhấn `*` rồi `F2` |
| magic báo `LU.2`, `LU.3` hoặc `nwell.4` | Thiếu tiếp xúc thân gần transistor | Bật `Bulk tap` hoặc đặt `licon_ptap` / `licon_ntap` |
| magic báo `poly.1b` | `pfet_01v8_lvt` có L < 0.35 | Tăng L lên 0.35 trở lên |
| magic báo `diff/tap.15b` | `nfet_g5v0d10v5` có bật tap | Xem lưu ý ở mục 1.1 |
| Cửa sổ magic đen | Lỗi đồ họa trên WSLg | Mở bằng `magic-sky130 -d X11` |
| xschem không thấy symbol của cell bạn | Cell không nằm trong `designs/`, hoặc `~/.xschem/xschemrc` là bản cũ | Chuyển cell vào `designs/`; hoặc xóa file đó rồi chạy `bash install/install_eda.sh --only env` |
