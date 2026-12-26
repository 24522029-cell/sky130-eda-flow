# Hướng dẫn dùng xschem, KLayout, magic, netgen với các cell và PCell trong repo

Tài liệu này nói cách thao tác trên từng công cụ. Quy trình thiết kế một cell từ đầu đến cuối nằm ở [HUONG_DAN_THIET_KE.md](HUONG_DAN_THIET_KE.md).

Trong mọi terminal mới, môi trường đã được nạp sẵn qua `~/.bashrc`. Nếu chưa, chạy:
```bash
source ~/sky130-eda-flow/env/sky130.env
```

| Công cụ | Dùng để | Đầu vào | Đầu ra |
|---|---|---|---|
| xschem | Vẽ schematic, xuất netlist | `.sch`, `.sym` | `.spice` |
| KLayout | Vẽ layout bằng PCell | `.gds` | `.gds` |
| magic | DRC, trích netlist và ký sinh | `.gds` | `.spice` |
| netgen | LVS: so netlist layout với schematic | hai file `.spice` | báo cáo |

`check_cell` chạy tự động phần magic và netgen. Mục 3 và 4 dành cho lúc cần tự xem lỗi.

---

## 1. Những gì có sẵn trong repo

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
| `nfet_g5v0d10v5` | `sky130_fd_pr/nfet_g5v0d10v5.sym` | 0.50 | NMOS 5 V. **Để `tap` = Không**, xem lưu ý dưới |
| `pfet_g5v0d10v5` | `sky130_fd_pr/pfet_g5v0d10v5.sym` | 0.50 | PMOS 5 V |

> **Lưu ý với `nfet_g5v0d10v5`:** khi bật bulk tap, magic báo lỗi DRC `diff/tap.15b` (tap cách diff dưới 0.37 µm). Hãy để `tap` = Không rồi đặt `licon_ptap` riêng, cách diff ít nhất 0.37 µm.

Tham số của mọi PCell transistor:

| Tham số | Ý nghĩa | Mặc định |
|---|---|---|
| `Width W (um)` | Bề rộng của **một** finger | 0.42 |
| `Length L (um)` | Chiều dài kênh | 0.15 |
| `So finger (nf)` | Số finger; tổng bề rộng = W × nf | 1 |
| `Gate contact` | Vị trí tiếp xúc cổng: Không / Trên / Dưới | Trên |
| `Them mcon + met1 tren S/D` | Đưa source/drain lên met1 | Tắt |
| `Bulk tap` | Tiếp xúc thân (bulk): Không / Trái / Phải / hai bên | Không |

> **W khác nhau giữa hai công cụ:** W trong PCell là của một finger, còn W trong symbol xschem là **tổng**. Ví dụ W = 2, nf = 2 trong xschem ứng với W = 1, nf = 2 trong PCell.

### 1.2. PCell via và tiếp xúc: thư viện `SKY130_VIA`

| PCell | Nối | Dùng khi |
|---|---|---|
| `mcon` | li1 ↔ met1 | Đưa source/drain/cổng lên met1 |
| `via`, `via2`, `via3`, `via4` | met1↔met2, met2↔met3, met3↔met4, met4↔met5 | Đổi lớp dây |
| `via_stack` | Lớp `bottom` tới lớp `top` bất kỳ | Đi qua nhiều lớp trong một lần đặt |
| `via_auto` | Tùy loại via | Dùng cho công cụ via tự động của KLayout (phím `O`), không cần đặt tay |
| `licon_ptap` | Đế p ↔ li1 | Nối đế vào **VSS** |
| `licon_ntap` | Giếng n ↔ li1 | Nối nwell vào **VDD** |
| `licon_poly` | Poly ↔ li1 | Tiếp xúc cổng thêm |
| `licon_ndiff`, `licon_pdiff` | Diff ↔ li1 | Tiếp xúc source/drain thêm |

- `nx`, `ny` là số lỗ theo hai chiều. Nhiều lỗ hơn thì điện trở thấp hơn.
- Các PCell `licon_*` có thêm ô `Add mcon + met1` để lên thẳng met1.
- Với `via_stack`, đặt `Pad width` và `Pad height` bằng 0 để lấy kích thước nhỏ nhất.

`SKY130_FA` còn có PCell `via` đời cũ, giữ lại để mở được layout cũ. Với layout mới, dùng `SKY130_VIA`.

### 1.3. Cell mẫu

| Cell | Schematic / netlist | Layout | Kích thước (µm) |
|---|---|---|---|
| `INV` | `designs/inv/INV.sch`, `INV.sym`, `inv_sch.spice` | `designs/inv/inv_fixed.gds` | PMOS 1.8/0.26, NMOS 0.42/0.26 |
| `TG` | `designs/fa_tg/sch/tg.spice` | `designs/fa_tg/tg.gds` | PMOS 0.84/0.26, NMOS 0.42/0.26 |
| `FA_TG_xs` | `designs/fa_tg/sch/fa_tg_xs.spice` | `designs/fa_tg/fa_tg_xs.gds` | 6 inverter + 6 TG |

Ở cell `TG`, chân `en` nối vào cổng **PMOS**, `enb` nối vào cổng **NMOS**. TG dẫn khi `en` = 0 và `enb` = 1.

---

## 2. xschem

### 2.1. Mở
```bash
xschem ~/sky130-eda-flow/designs/inv/INV.sch
```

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

### 2.3. Đặt transistor
1. Nhấn `Shift+I`, vào `sky130_fd_pr`, chọn symbol theo bảng ở mục 1.1.
2. Nhấp để đặt, chọn linh kiện rồi nhấn `Q`, sửa `W`, `L`, `nf`.
3. Nối dây bằng `W`. Đặt chân: `devices/ipin.sym` (vào), `opin.sym` (ra), `iopin.sym` (VDD, VSS).
4. Nối chân thân: PMOS vào VDD, NMOS vào VSS.

### 2.4. Dùng `INV` làm instance trong mạch lớn hơn
1. Trong schematic mới, nhấn `Shift+I`, vào thư mục `designs` của repo, chọn `inv/INV.sym`.
2. Đặt bao nhiêu bản tùy ý, nối các chân `X`, `Y`, `VDD`, `VSS`.
3. Chọn instance rồi nhấn `E` để xem mạch bên trong, `Ctrl+E` để quay ra.

Muốn cell của bạn cũng dùng được như vậy: mở `.sch` của nó, nhấn `A` để tạo `.sym`, rồi đặt cả hai file trong `designs/<cell>/`.

### 2.5. Xuất netlist
```bash
cd ~/sky130-eda-flow/designs/inv
netlist INV.sch /tmp/INV.spice
cat /tmp/INV.spice
```
Bỏ tên file thứ hai thì netlist được ghi cạnh file `.sch`. Netlist đúng có dòng `.subckt INV X Y VDD VSS` và không có chữ `IS MISSING`.

---

## 3. KLayout

### 3.1. Mở
```bash
klayout -e -n sky130 ~/sky130-eda-flow/designs/fa_tg/fa_tg_xs.gds
```
Phải có `-e` (chế độ sửa) và `-n sky130` (công nghệ). Nhấn `*` để hiện mọi tầng phân cấp và `F2` để xem toàn bộ. Nếu chỉ thấy khung rỗng thì thường là chưa nhấn `*`.

### 3.2. Đặt PCell
1. Bấm nút **Instance** trên thanh công cụ.
2. Nhấn `F3` nếu bảng tùy chọn chưa hiện.
3. Ở ô **Library** chọn `SKY130_FA` hoặc `SKY130_VIA`, ở ô **Cell** chọn PCell.
4. Mở thẻ **PCell**, nhập tham số, rồi nhấp vào vùng vẽ để đặt. Nhấn `Esc` để dừng.
5. Sửa sau khi đặt: chọn instance rồi nhấn `Q`.

**Ví dụ inverter 1.8/0.42, L = 0.26:**

| Đặt | Thư viện / PCell | Tham số |
|---|---|---|
| PMOS (trên) | `SKY130_FA` / `pfet_01v8` | W 1.8, L 0.26, nf 1, cổng Dưới, bật met1, tap Trái |
| NMOS (dưới) | `SKY130_FA` / `nfet_01v8` | W 0.42, L 0.26, nf 1, cổng Trên, bật met1, tap Trái |

Sau đó nối hai cổng bằng `li1`, nối hai drain bằng `met1`, nối source và tap của PMOS vào VDD, của NMOS vào VSS.

### 3.3. Vẽ dây và nhãn
- Chọn lớp ở bảng Layers rồi dùng công cụ **Box** hoặc **Path**. Dây dùng lớp `.drawing`.
- Nhãn chân dùng công cụ **Text**, đặt trên lớp `.label` và **nằm đè lên dây**.

| Lớp | Dây | Nhãn | Rộng tối thiểu (µm) |
|---|---|---|---|
| poly | 66/20 | 66/5 | 0.15 |
| li1 | 67/20 | 67/5 | 0.17 |
| met1 | 68/20 | 68/5 | 0.14 |
| met2 | 69/20 | 69/5 | 0.14 |

### 3.4. Dùng lại `INV` hoặc `TG` trong layout khác
1. **File → Import → Other Files Into Current**, chọn `inv_fixed.gds` hoặc `tg.gds`.
2. Bấm **Instance**, để Library là layout hiện tại, chọn cell vừa nhập.
3. Đặt các cell sao cho ray VDD và VSS thẳng hàng.

Khi có nhiều cell trong file, top cell vẫn phải trùng tên với `.subckt`.

### 3.5. Xem lỗi
- **DRC:** **Tools → Marker Browser**, mở `ket_qua/<TEN>/drc_klayout.lyrdb`, bấm từng lỗi để nhảy tới vị trí.
- **LVS:** **Tools → Netlist Browser**, mở `ket_qua/<TEN>/lvs_klayout.lvsdb`.

---

## 4. magic

### 4.1. Mở
```bash
mkdir -p ~/work/inv && cd ~/work/inv
cp ~/sky130-eda-flow/designs/inv/inv_fixed.gds ~/sky130-eda-flow/designs/inv/inv_sch.spice .
magic-sky130 -d X11
```
magic mở hai cửa sổ: cửa sổ vẽ và cửa sổ lệnh (console). Các lệnh dưới đây gõ vào console.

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
gds read inv_fixed.gds
load INV
flatten INV_flat
load INV_flat
select top cell
port makeall
drc style drc(full)
drc check
drc catchup
drc list count total
drc listall why
```
Đạt khi `drc list count total` trả về `0`. Luôn chọn `drc(full)`, vì chế độ mặc định khi vẽ bỏ qua nhiều luật.

Với cell có PCell via, dòng `Cell "via" has the name of its PCell; renamed` là bình thường.

### 4.4. Trích netlist cho LVS
```tcl
extract all
ext2spice lvs
ext2spice subcircuit top on
ext2spice -o inv_magic.spice
```

### 4.5. Trích tụ ký sinh
```tcl
ext2spice lvs
ext2spice cthresh 0
ext2spice subcircuit top on
ext2spice -o inv_pex.spice
quit -noprompt
```
File `inv_pex.spice` có thêm các dòng `C0`, `C1`... là tụ ký sinh; INV mẫu có 6 tụ, tổng khoảng 1.9 fF. Muốn có cả điện trở, dùng `check_cell` vì nó chạy sẵn các bước này.

### 4.6. magic nhận dạng PCell thành linh kiện nào
Mỗi PCell transistor được magic trích thành `sky130_fd_pr__<tên PCell>`, ví dụ `pfet_01v8_hvt` thành `sky130_fd_pr__pfet_01v8_hvt`. PCell có nf = 2 được trích thành hai transistor song song, và netgen tự gộp lại khi so.

---

## 5. netgen

### 5.1. Chạy LVS
Trong thư mục vừa trích ở mục 4:
```bash
netgen -batch lvs "inv_magic.spice INV_flat" "inv_sch.spice INV" \
  $PDK_ROOT/sky130A/libs.tech/netgen/sky130A_setup.tcl lvs.txt
```
Mỗi cặp ngoặc kép gồm **tên file** và **tên cell**: layout trước, schematic sau.

### 5.2. Đọc kết quả
```bash
grep -E "Final result|match|Property errors" lvs.txt
```

| Thấy | Nghĩa là | Cần làm |
|---|---|---|
| `Circuits match uniquely.` và không có `Property errors` | **Đạt** | |
| `Circuits match uniquely.` kèm `Property errors were found.` | **Chưa đạt**: nối đúng nhưng sai W, L | So tham số PCell với symbol |
| `Netlists do not match.` | Sai kết nối hoặc thiếu linh kiện | So số device và số net ở phần `Subcircuit summary` |
| Các chân không khớp | Sai hoặc thiếu nhãn | Kiểm tra lớp nhãn, chữ hoa/thường, vị trí nhãn |

Đừng chỉ tìm dòng `match uniquely`: dòng đó vẫn hiện khi W hoặc L bị sai.

### 5.3. Đoán lỗi từ số net
- Layout **ít net hơn** schematic: có hai net bị chập.
- Layout **nhiều net hơn** schematic: có net bị hở, thường do thiếu `mcon` hoặc via.
- Có net thân riêng, không phải VDD hoặc VSS: thiếu `licon_ntap`, `licon_ptap` hoặc chưa bật `Bulk tap`.

---

## 6. Chạy tất cả bằng một lệnh

```bash
check_cell -f ~/sky130-eda-flow/designs/inv/INV.conf
```
Lệnh này chạy DRC và LVS bằng cả KLayout lẫn magic/netgen, trích ký sinh và mô phỏng. Kết quả nằm trong `designs/inv/ket_qua/INV/summary.txt`.

Cách làm hợp lý: vẽ trong xschem và KLayout, chạy `check_cell`, và chỉ mở magic hoặc netgen bằng tay khi cần tìm nguyên nhân lỗi.

## 7. Lỗi hay gặp với PCell

| Triệu chứng | Nguyên nhân | Cách sửa |
|---|---|---|
| Không thấy `SKY130_FA` / `SKY130_VIA` | Chưa nạp môi trường, hoặc KLayout cũ hơn 0.30 | `source env/sky130.env`, kiểm tra `klayout -v` |
| LVS lệch W đúng nf lần | Nhập W tổng vào PCell | W trong PCell = W tổng / nf |
| LVS báo khác loại linh kiện | Symbol và PCell khác loại | Đối chiếu bảng mục 1.1 |
| magic báo lỗi `LU.2`, `LU.3` hoặc `nwell.4` | Thiếu tap gần transistor | Bật `Bulk tap` hoặc đặt `licon_ptap` / `licon_ntap` |
| magic báo `diff/tap.15b` | `nfet_g5v0d10v5` có bật tap | Xem lưu ý ở mục 1.1 |
| Cửa sổ magic đen | Lỗi đồ họa trên WSLg | Mở bằng `magic-sky130 -d X11` |
| xschem không thấy `inv/INV.sym` | `~/.xschem/xschemrc` là bản cũ | Xóa file đó, chạy `bash install/install_eda.sh --only env` |
