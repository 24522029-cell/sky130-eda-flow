# Quy trình thiết kế một cell: schematic → mô phỏng → layout → kiểm tra → mô phỏng sau layout

Áp dụng sau khi đã cài xong repo (xem `HUONG_DAN.md`). Ví dụ xuyên suốt: cổng **NAND2** (Wn = 0.84, Wp = 1.0, L = 0.15 µm), dùng lại được cho INV, TG, Full Adder.

```
 xschem            ngspice           KLayout            check_cell                  check_cell
 schematic  ──►  mô phỏng trước ──►  layout (PCell) ──►  DRC + LVS (+ PEX)  ──►  mô phỏng sau layout
 (.sch/.spice)   layout (SPICE)      (.gds)              sửa lỗi, lặp lại          so sánh tpd, công suất
```

## 0. Chuẩn bị thư mục làm việc

```bash
source ~/sky130-eda-flow/env/sky130.env
mkdir -p ~/sky130-eda-flow/designs/nand2 && cd ~/sky130-eda-flow/designs/nand2
```
Mỗi cell một thư mục `designs/<cell>/` chứa: `<cell>.sch` (xschem), `<cell>.spice` (netlist), `tb_<cell>.spice`, `<cell>.gds`, `<CELL>.conf`.

**Quy ước tên (rất quan trọng, sai chỗ này LVS sẽ không chạy):**
- Tên top cell trong GDS = tên `.subckt` trong netlist = `TOP` trong file `.conf` (ví dụ `NAND2`).
- Thứ tự chân của `.subckt` phải khớp với thứ tự chân khi testbench gọi cell. Ví dụ `.subckt NAND2 A B Y VDD VSS`.
- Tên chân và tên net dùng chữ in hoa, không dấu cách.

---

## 1. Vẽ schematic bằng xschem

### 1.1. Mở xschem với thư viện sky130
```bash
cd ~/sky130-eda-flow/designs/nand2
xschem --rcfile "$PDK_ROOT/sky130A/libs.tech/xschem/xschemrc" nand2.sch
```
Lệnh `--rcfile` nạp file cấu hình của PDK để xschem thấy thư viện `sky130_fd_pr`.
> Lưu ý: lỗi "xschem không thấy thư viện sky130" vẫn là vấn đề mở của dự án. Cách `--rcfile` ở trên là cách thông thường nhưng **chưa được kiểm chứng trên máy của bạn**. Nếu không thấy symbol, dán thông báo lỗi cho tôi.

### 1.2. Đặt linh kiện
1. Nhấn phím `Insert` để mở bảng chọn symbol.
2. Chọn `sky130_fd_pr/nfet_01v8.sym` và `sky130_fd_pr/pfet_01v8.sym` (loại 4 chân đã nối sẵn body trong symbol thư viện; dùng đúng loại này cho cả dự án).
3. Nhấp đúp từng linh kiện, đặt tham số:

| Linh kiện | W | L | nf | m |
|---|---|---|---|---|
| NMOS (2 cái, nối tiếp) | 0.84 | 0.15 | 1 | 1 |
| PMOS (2 cái, song song) | 1.0 | 0.15 | 1 | 1 |

4. Nối dây bằng phím `W`: PMOS song song giữa VDD và Y, hai NMOS nối tiếp giữa Y và VSS. Cực cổng: A và B.
5. Đặt chân vào/ra: `devices/ipin.sym` cho A, B; `opin.sym` cho Y; `iopin.sym` cho VDD, VSS. Đặt tên chân bằng cách nhấp đúp và sửa `lab`.
6. Lưu bằng `Ctrl+S`.

### 1.3. Xuất netlist cho LVS (dùng cho layout)
1. Menu **Options**: chọn chế độ netlist là **SPICE** (nếu xschem báo `Please set netlisting mode`, đây là chỗ cần chọn; mục này ghi trong dự án là "Options → Netlist format").
2. Bật **LVS netlist: top level is a .subckt** (trong menu Options). Việc này làm netlist có dạng `.subckt NAND2 ...` thay vì chương trình chính.
3. Nhấn `N` (Netlist). Ghi nhớ thư mục xuất, thường hiện trong thanh trạng thái. Chép file kết quả về thư mục cell:
```bash
cp <duong_dan_netlist>/nand2.spice ~/sky130-eda-flow/designs/nand2/nand2.spice
cat nand2.spice
```
Kết quả mong đợi (thứ tự chân tùy xschem, tên và tham số phải đúng):
```
.subckt NAND2 A B Y VDD VSS
XM1 Y A VDD VDD sky130_fd_pr__pfet_01v8 L=0.15 W=1.0 nf=1 m=1
XM2 Y B VDD VDD sky130_fd_pr__pfet_01v8 L=0.15 W=1.0 nf=1 m=1
XM3 Y A n1 VSS sky130_fd_pr__nfet_01v8 L=0.15 W=0.84 nf=1 m=1
XM4 n1 B VSS VSS sky130_fd_pr__nfet_01v8 L=0.15 W=0.84 nf=1 m=1
.ends
```
Cách nhanh hơn nếu chưa muốn vẽ: tự gõ file `.spice` đúng như trên rồi bỏ qua mục 1.1 và 1.2. Layout chỉ cần netlist này.

---

## 2. Mô phỏng trước layout (pre-layout) bằng ngspice

### 2.1. Viết testbench `tb_nand2.spice`
Theo quy ước của `check_cell` (xem mẫu `designs/inv/tb_inv.spice`):
- **Không** ghi `.lib` mô hình và **không** `.include` netlist DUT; script tự thêm.
- Gọi DUT dạng `Xdut <net theo thứ tự chân .subckt> NAND2`.
- Kết quả đo bằng `meas` và `print` trong khối `.control`.

```spice
* Testbench NAND2: driver INV -> DUT (đo đường A->Y, B giữ ở VDD) -> tải FO4
.param SUP=1.8
.subckt DRV A Y VDD VSS
XMp Y A VDD VDD sky130_fd_pr__pfet_01v8 L=0.15 W=0.84 nf=1
XMn Y A VSS VSS sky130_fd_pr__nfet_01v8 L=0.15 W=0.42 nf=1
.ends
Vdd  vdd  0 {SUP}
Vdut vdut 0 {SUP}
Vin  in   0 pulse(0 {SUP} 1n 100p 100p 4.9n 10n)
Xd   in a vdd 0 DRV
Xdut a vdut y vdut 0 NAND2
Xl1  y l1 vdd 0 DRV
Xl2  y l2 vdd 0 DRV
Xl3  y l3 vdd 0 DRV
Xl4  y l4 vdd 0 DRV
.tran 2p 22n
.control
run
meas tran tphl TRIG v(a) VAL=0.9 RISE=2 TARG v(y) VAL=0.9 FALL=2
meas tran tplh TRIG v(a) VAL=0.9 FALL=2 TARG v(y) VAL=0.9 RISE=2
meas tran iavg AVG i(vdut) FROM=11n TO=21n
let tpd = (tphl+tplh)/2
let pavg = -iavg*1.8
let pdp = pavg*tpd
print tpd pavg pdp
.endc
.end
```
Trong dòng `Xdut a vdut y vdut 0 NAND2`, chân thứ hai (B) nối vào `vdut` để NAND2 hoạt động như một cổng đảo trên đường A→Y; thứ tự `A B Y VDD VSS` phải khớp `.subckt`.

### 2.2. Chạy
`check_cell` chưa có layout nên chưa dùng được ở bước này. Chạy ngspice trực tiếp, ghép thêm `.lib` và netlist DUT vào đầu testbench:
```bash
( echo ".lib $PDK_ROOT/sky130A/libs.tech/combined/sky130.lib.spice tt"
  echo ".include nand2.spice"
  cat tb_nand2.spice ) > run_pre.cir
ngspice -b run_pre.cir | tee run_pre.log
grep -E "tpd|pavg|pdp" run_pre.log
```
Đọc kết quả: `tpd` (trễ truyền trung bình, giây), `pavg` (công suất trung bình, W), `pdp` (tích công suất × trễ, J).

### 2.3. Thay đổi kích thước và các góc công nghệ
- Đổi W/L: sửa trong `nand2.spice` (hoặc sửa schematic và xuất lại), chạy lại. Ghi bảng `Wp/Wn → tpd, pdp` để chọn tỷ lệ tối ưu.
- Đổi góc: thay `tt` trong dòng `.lib` bằng `ss`, `ff`, `sf` hoặc `fs`.
- Đổi nhiệt độ: thêm dòng `.temp 125` trước `.tran`. Đổi nguồn: sửa `.param SUP=1.62` (hoặc 1.98).

Chỉ chuyển sang layout khi kết quả pre-layout đã đúng chức năng và đạt yêu cầu.

---

## 3. Vẽ layout trong KLayout

### 3.1. Mở KLayout với công nghệ sky130
```bash
cd ~/sky130-eda-flow/designs/nand2
klayout -e -n sky130 &
```
`-n sky130` chọn công nghệ (nếu quên, thanh công cụ sẽ ghi `(Default)` và thiếu lớp/thư viện).

### 3.2. Tạo layout mới
1. **File → New Layout**.
2. Technology: `sky130`; Top cell: **`NAND2`** (đúng tên `.subckt`); chọn dbu 0.001 µm.
3. **File → Save As**: `designs/nand2/nand2.gds`.

### 3.3. Chèn linh kiện bằng PCell
1. Nhấn `I` (Instance). Ở ô Library chọn **SKY130_FA**, PCell `nfet_01v8` hoặc `pfet_01v8`.
2. Đặt tham số khớp schematic (W = 0.84 cho NMOS, W = 1.0 cho PMOS, L = 0.15, số finger = 1).
3. Đặt 2 PMOS cạnh nhau (chung nguồn nối VDD) phía trên, 2 NMOS nối tiếp phía dưới.
4. PCell có sẵn tiếp xúc nguồn/máng/cổng ở lớp `li1`. Nối các cực cùng net bằng hình chữ nhật ở `li1` hoặc `met1`.
5. Chuyển lớp dây bằng PCell trong thư viện **SKY130_VIA**: `mcon` (li1↔met1), `via` (met1↔met2), `via2`, `via3`, `via4`. Có thể dùng `via_stack` để dựng nhanh cả chồng.

### 3.4. Các thành phần bắt buộc để LVS qua
| Thành phần | Cách làm |
|---|---|
| Giếng N (nwell) bao quanh PMOS | PCell PMOS đã tạo sẵn nwell; hai PMOS gần nhau thì để nwell liền nhau |
| Tiếp xúc giếng (ntap) nối VDD | PCell `licon_ntap` trong SKY130_VIA, đặt trong nwell, nối lên rail VDD |
| Tiếp xúc đế (ptap) nối VSS | PCell `licon_ptap`, đặt ngoài nwell, nối lên rail VSS |
| Rail VDD và VSS | Hình chữ nhật `met1` nằm ngang, trên và dưới cell |
| Nhãn chân | Dùng công cụ Text (phím `Q` rồi chọn Text), đặt tên `A`, `B`, `Y`, `VDD`, `VSS` trên lớp nhãn tương ứng với lớp dây tại điểm đó (ví dụ `li1.label` hoặc `met1.label`) |

Nhãn phải nằm **chồng lên đúng hình dây** của net đó và trên đúng lớp nhãn; thiếu hoặc lệch nhãn là nguyên nhân LVS lỗi phổ biến nhất.

### 3.5. Quy tắc thiết kế tối thiểu cần nhớ (nm)
Rộng tối thiểu: `li1` 170, `met1` 140, `met2` 140, `met3` 300. Khoảng cách tối thiểu và bao (enclosure) có trong `docs/pcell_library.md`. Dùng đúng PCell thì phần lớn quy tắc trong linh kiện và via tự thỏa; lỗi thường gặp nằm ở dây nối tay (rộng/khoảng cách/diện tích tối thiểu).

### 3.6. Lưu
`Ctrl+S`. Đảm bảo top cell là `NAND2`, không để cell thừa.

---

## 4. Kiểm tra DRC, LVS và trích ký sinh

### 4.1. Tạo file cấu hình `NAND2.conf`
```bash
cp ~/sky130-eda-flow/templates/MAU.conf.txt NAND2.conf
```
Nội dung (đường dẫn tính từ thư mục chứa file `.conf`):
```
GDS=nand2.gds
TOP=NAND2
SCH=nand2.spice
TB=tb_nand2.spice
CORNER=tt
```
Để trống `TB=` nếu chỉ muốn DRC và LVS.

### 4.2. Chạy
```bash
check_cell -f NAND2.conf
cat ket_qua/NAND2/summary.txt
```
Nếu chỉ muốn chạy nhanh DRC + LVS KLayout và mô phỏng trước layout (bỏ magic/netgen/ký sinh), thêm cờ `-n`: `check_cell -n -f NAND2.conf`.

`check_cell` làm tuần tự:
1. DRC KLayout (`sky130A.lydrc`).
2. LVS KLayout (`sky130.lvs`).
3. DRC, trích netlist và điện dung/điện trở ký sinh bằng magic.
4. LVS bằng netgen trên netlist của magic.
5. Mô phỏng ngspice: trước layout, sau layout chỉ có C, sau layout có R+C (khi có testbench).

### 4.3. Đọc kết quả và sửa lỗi
- **DRC lỗi**: mở file báo cáo `.lyrdb` trong thư mục `ket_qua/NAND2/` bằng KLayout: **Tools → Marker Browser → Open**, chọn file; bấm từng lỗi để nhảy tới vị trí. Sửa hình, lưu GDS, chạy lại.
- **LVS lỗi**: xem `lvs_klayout.log` và báo cáo netgen trong cùng thư mục. Kiểm tra theo thứ tự:
  1. Tên top cell và `.subckt` có trùng nhau không.
  2. Nhãn chân có đủ, đúng lớp, nằm trên dây không.
  3. W/L trong layout có khớp schematic không (so lại PCell).
  4. Có ntap/ptap và đã nối rail chưa; hai net bị chập hoặc hở.
- Lặp lại: sửa layout → lưu → `check_cell` cho đến khi DRC sạch và LVS ghi nhận khớp.

---

## 5. So sánh trước và sau layout

Khi DRC và LVS sạch, `summary.txt` có các giá trị `tpd`, `pavg`, `pdp` của ba trường hợp: **pre**, **post_c** (chỉ điện dung ký sinh), **post_rc** (điện dung và điện trở ký sinh).

Cách đọc:
- `tpd` sau layout lớn hơn trước layout, thường vài chục phần trăm với cell nhỏ; mức tăng cho biết ảnh hưởng của dây.
- Nếu `post_rc` lệch nhiều so với `post_c`, điện trở dây (đặc biệt `li1`) đang đáng kể: xem lại độ dài hoặc đổi sang `met1`.
- Ghi lại bảng (Wp/Wn, tpd, pavg, pdp, diện tích, số transistor) cho báo cáo so sánh Static CMOS với Transmission Gate.

Diện tích: lấy kích thước hộp bao của top cell bằng một script KLayout nhỏ (dùng Ruby có sẵn trong KLayout):
```bash
cat > /tmp/bbox.rb <<'RB'
ly = RBA::Layout.new
ly.read(ARGV[0] || "nand2.gds")
b = ly.top_cell.bbox
puts "%.3f x %.3f um  (area %.3f um2)" % [b.width*ly.dbu, b.height*ly.dbu, b.width*ly.dbu*b.height*ly.dbu]
RB
klayout -b -r /tmp/bbox.rb -rd dummy=1
```
Lệnh trên đọc `nand2.gds` trong thư mục hiện tại (script chưa được thử trên máy bạn; nếu lỗi, đo bằng thước trong KLayout: phím `R`).

---

## 6. Mở rộng lên Full Adder

1. Dựng và kiểm tra từng cell nhỏ trước (INV, NAND2, TG) theo mục 1 đến 5, mỗi cell một thư mục.
2. Viết netlist FA ở dạng phân cấp: `.subckt FA A B CIN SUM COUT VDD VSS`, bên trong gọi các cell con.
3. Layout FA: đặt các cell con bằng **Instance** (chọn cell trong chính file GDS) hoặc sinh bằng script như `designs/fa_tg/gen_fa.py`; nối các cell bằng `met1`/`met2`.
4. Chạy `check_cell -f FA.conf`. Với layout phân cấp, đảm bảo mọi cell con đều có mặt trong file GDS và top cell là `FA`.
5. Chạy ba tổ hợp đầu vào quan trọng (đường Cin→Cout cho chuỗi RCA 4 bit) và các góc PVT: sửa `CORNER=` trong `.conf` (tt, ss, ff, sf, fs), thêm `.temp` và đổi `SUP` trong testbench.

---

## 7. Danh sách kiểm tra nhanh trước khi chạy `check_cell`

- [ ] `source env/sky130.env` đã chạy trong terminal này.
- [ ] Tên top cell trong GDS = `.subckt` = `TOP` trong `.conf`.
- [ ] Thứ tự chân `.subckt` khớp lệnh gọi trong testbench.
- [ ] Testbench không có `.lib` và không `.include` DUT.
- [ ] Layout có ntap, ptap, rail VDD/VSS, nhãn chân đủ.
- [ ] Đã lưu GDS; đường dẫn trong `.conf` đúng (tính từ thư mục chứa `.conf`).

## 8. Lỗi thường gặp

| Triệu chứng | Nguyên nhân | Cách xử lý |
|---|---|---|
| `Khong tim thay file: ...` | Đường dẫn trong `.conf` sai | Sửa lại đường dẫn tương đối từ thư mục chứa `.conf` |
| LVS báo thiếu/thừa thiết bị | W/L hoặc `nf`/`m` khác schematic, hoặc thiếu PCell | So lại tham số từng linh kiện |
| LVS báo net không khớp tên | Nhãn chân sai lớp hoặc không chồng lên dây | Đặt lại nhãn đúng lớp, đúng vị trí |
| Mô phỏng báo không thấy mô hình | Quên nạp môi trường | `source env/sky130.env`, kiểm tra `echo $PDK_ROOT` |
| ngspice báo không có `.subckt NAND2` | Chưa `.include` netlist (chạy tay) | Dùng lệnh ghép ở mục 2.2 |
| KLayout không có thư viện SKY130_FA / SKY130_VIA | Mở không kèm `-n sky130` hoặc `KLAYOUT_PATH` rỗng | `klayout -e -n sky130`, `echo $KLAYOUT_PATH` |
| xschem không thấy symbol sky130 | Vấn đề mở (xschemrc) | Thử `--rcfile` như mục 1.1 và báo lại |

## 9. Điều chưa được kiểm chứng trong tài liệu này

- Cách mở xschem bằng `--rcfile` và các tên menu xschem (Options) lấy theo ghi nhận của dự án, chưa thử trên máy của bạn.
- Các bước vẽ layout bằng tay trong KLayout (3.2 đến 3.4) mô tả quy trình chung; tên lớp nhãn chính xác cần đối chiếu với bảng lớp của công nghệ sky130 trong KLayout.
- Ví dụ NAND2 chưa được chạy qua `check_cell` (dự án mới có INV và FA_TG chạy qua flow).
