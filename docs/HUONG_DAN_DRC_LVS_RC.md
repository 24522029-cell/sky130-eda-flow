# DRC, LVS, đọc lỗi và trích ký sinh RC

Mỗi bước có hai cách: **tự làm trên công cụ** để hiểu và để sửa lỗi, hoặc **chạy bằng lệnh** khi phải lặp lại nhiều lần. Kết quả hai cách như nhau.

| Bước | Trả lời câu hỏi | Lệnh |
|---|---|---|
| DRC | Layout có vẽ đúng luật chế tạo không? | `run_drc` |
| LVS | Layout có đúng là mạch trong schematic không? | `run_lvs` |
| RC | Dây và tiếp xúc thêm bao nhiêu tụ, trở? | `run_pex` |

Làm theo đúng thứ tự này. DRC sạch không có nghĩa là mạch đúng, và trích RC từ layout sai LVS thì số liệu vô nghĩa.

Chạy trong thư mục cell: `cd ~/sky130-eda-flow/designs/MYCELL`. Trước khi chạy, **lưu layout** bằng **File → Save**, vì lệnh đọc file trên đĩa. Trong KLayout, `Ctrl+S` mặc định không phải là lưu.

---

## 1. DRC

### 1.1. Tự chạy trong KLayout
1. `klayout -e -n sky130 MYCELL.gds`
2. **Efabless sky130 → Run DRC (Full)**.
3. Cửa sổ **Marker Browser** tự mở. Cột **Count** bằng 0 là sạch.
4. Mở **By Category**, bấm vào một luật, rồi bấm vào từng dòng ở ô **Markers**: KLayout phóng tới đúng chỗ lỗi.
5. Dùng **Ruler** đo chỗ đó, so với giá trị trong mô tả luật.

### 1.2. Chạy bằng lệnh
```bash
run_drc            # KLayout và magic
run_drc -n         # chỉ KLayout, nhanh hơn, dùng khi đang sửa
```
Cần **cả hai** bộ đều `PASS`: chúng có luật không trùng hết nhau.

### 1.3. Đọc lỗi
```
1. DRC KLayout                     FAIL (8 errors, see drc_klayout_errors.txt)
     li.3: 8   min. li spacing : 0.17um
         at (0.237, 2.032) um
```

| Phần | Nghĩa |
|---|---|
| `li.3` | Tên luật. Trước dấu chấm là **lớp cần nhìn** |
| `8` | Số lần báo. Một chỗ sai thường bị báo nhiều lần, nên 8 không có nghĩa là 8 chỗ |
| `min. li spacing : 0.17um` | Loại luật và giá trị phải đạt |
| `at (0.237, 2.032) um` | Tọa độ tâm chỗ lỗi. Di chuột trong KLayout và nhìn `xy` ở góc dưới phải để tới đó |

| Trong mô tả có | Nghĩa là | Cách sửa |
|---|---|---|
| `spacing` | Hai hình cùng lớp quá gần | Dời ra. Nếu cùng một net thì có thể nối liền chúng |
| `width` | Hình quá hẹp | Vẽ rộng ra |
| `enclosure`, `enclosing` | Lớp ngoài phủ lỗ via hoặc tiếp xúc chưa đủ | Nới lớp ngoài |
| `area` | Miếng kim loại quá nhỏ | Kéo dài miếng đó |
| `overlap`, `extension` | Phần chìa ra chưa đủ, ví dụ poly ra khỏi diff | Kéo dài ra |

| Lớp trong tên luật | Nhìn vào |
|---|---|
| `poly` | Cổng |
| `npc` | Vùng quanh tiếp xúc trên poly |
| `licon` | Lỗ từ diff, tap, poly lên li1 |
| `li`, `m1`, `m2` | Dây li1, met1, met2 |
| `ct` | `mcon`, nối li1 với met1 |
| `nwell`, `difftap` | Giếng n, vùng source/drain và tiếp xúc thân |

Sửa **một** luật rồi chạy lại. Nhiều lỗi biến mất cùng lúc vì có chung nguyên nhân.

### 1.4. Dòng `ERROR`
`ERROR` khác `FAIL`: công cụ chưa chạy được, chưa nói gì về layout.
```bash
grep -i error results/MYCELL/drc_klayout.log
tail -20 results/MYCELL/magic.log
```
Thường do chưa nạp môi trường (`source env/sky130.env`), hoặc top cell trong GDS khác tên `TOP` trong `.conf`.

---

## 2. LVS

### 2.1. Chuẩn bị
1. Xuất lại netlist mỗi khi sửa schematic: `netlist MYCELL.sch`.
2. Mọi chân phải có nhãn trong layout: đúng tên, trên lớp `.label` của **chính lớp dây đó**, và nằm đè lên dây.

### 2.2. Tự chạy trong KLayout
1. Mở layout, chọn **Efabless sky130 → Run LVS**.
2. Chọn file `MYCELL.spice`, giữ nguyên các ô đã đánh dấu, bấm **OK**.
3. **Netlist Browser** tự mở, thẻ **Cross Reference**: màu xanh là khớp, màu đỏ là lệch. Bấm vào một net để tô sáng nó trên layout.

KLayout tạo thêm `MYCELL.lvsdb` và `MYCELL_extracted.cir` cạnh file GDS; xóa được. Cách chạy netgen bằng tay: [HUONG_DAN_KIEM_TRA.md](HUONG_DAN_KIEM_TRA.md), mục 1.

### 2.3. Chạy bằng lệnh
```bash
run_lvs
```
Cần cả KLayout và netgen đều `PASS`. **KLayout không bắt lỗi nhãn chân**: thiếu nhãn, hoặc đặt nhầm nhãn VDD và VSS, KLayout vẫn báo khớp. Chỉ netgen phát hiện.

### 2.4. Đọc lỗi
Các ví dụ dưới là kết quả thật khi cố ý làm sai một mạch hai transistor.

**Thiếu nhãn**
```
4. LVS netgen                      FAIL (circuit matches, pins do not)
     Schematic pin Y has no label in the layout (net a_109_0# = diffusion near (0.545, 0.000) um)
```
Mạch đúng, chỉ thiếu nhãn `Y`. Tọa độ chỉ tới một điểm trên net đó. Đặt nhãn sai lớp cũng ra lỗi này.

**Hở mạch**
```
     Number of nets: layout 5, schematic 4
     Net only in the layout: a_109_440# = diffusion near (0.545, 2.200) um
```
Layout **nhiều** net hơn: một net bị đứt làm hai. Đi từ tọa độ đó theo dây, tìm chỗ hở hoặc thiếu `mcon`, `via`.

**Chập mạch**
```
     Number of nets: layout 3, schematic 4
     Net only in the schematic: VSS
     Pin VSS is on the same net as Y in the layout
```
Layout **ít** net hơn: hai net dính nhau, ở đây là `VSS` và `Y`. Tìm chỗ hai hình cùng lớp chạm nhau.

**Tiếp xúc thân chưa nối**
```
     Net only in the layout: w_n172_404# = well near (-0.860, 2.020) um
     HINT: The open net is an nwell: its body contact (licon_ntap) is missing or not connected to the supply.
```

**Sai kích thước**
```
4. LVS netgen                      FAIL (connections match, W/L or another property differs)
     sky130_fd_pr__pfet_01v8:M1  w: layout 1.8, schematic 1.6
```
Nối đúng, sai W. Nhớ W trong PCell là của **một finger**, còn trong xschem là **tổng**.

**Sai loại transistor**
```
     Device only in the layout: sky130_fd_pr__pfet_01v8 (1)
     Device only in the schematic: sky130_fd_pr__pfet_01v8_hvt (1)
```

**Nhầm nhãn**
```
     Pin VDD of the schematic sits on the net labelled VSS in the layout
     Pin VSS of the schematic sits on the net labelled VDD in the layout
```

Thứ tự sửa: thiếu hoặc sai linh kiện → chập → hở → W/L → nhãn.

### 2.5. Dò net trên layout
Khi biết net nào sai nhưng chưa thấy chỗ sai: trong KLayout chọn **Tools → Trace Net**, bấm nút dò rồi nhấp vào dây. Toàn bộ phần nối với nó sẽ sáng lên. Sáng lan sang net khác là chập; dừng giữa chừng là hở.

### 2.6. Đọc thẳng báo cáo netgen
Phần tóm tắt trên lấy từ `results/MYCELL/lvs_netgen.out`. Cuộn xuống khối `Subcircuit summary` **cuối cùng**: cột trái là layout, cột phải là schematic.
- `(no matching net)` ở cột nào thì cột đó thiếu net ấy.
- Dòng `sky130_fd_pr__nfet_01v8/(1|3) = 2` nghĩa là net này nối với 2 chân source/drain của NMOS. Số chân: 1, 3 là drain và source, 2 là gate, 4 là thân.
- Tên như `a_109_440#` do magic tự đặt: chữ đầu là lớp (`a` diffusion, `w` giếng, `li` li1, `m1` met1), hai số sau là tọa độ nhân 0.005 µm, chữ `n` là dấu âm.

---

## 3. Trích ký sinh RC

### 3.1. Trích bằng lệnh
```bash
run_pex
```
```
3b. Extraction (magic)             OK: C netlist 6 capacitors (total 1.836 fF), RC netlist 8 resistors + 12 capacitors
```

| File trong `results/MYCELL/` | Nội dung |
|---|---|
| `pex_c.spice` | Transistor và tụ ký sinh |
| `pex_rc.spice` | Transistor, tụ và điện trở |

Nếu lệnh cảnh báo LVS chưa sạch, dừng lại và sửa LVS trước.

### 3.2. Tự trích trong magic
```bash
mkdir -p magic && cd magic
magic-sky130 -d X11
```
Gõ vào cửa sổ lệnh:
```tcl
gds read ../MYCELL.gds
load MYCELL
flatten MYCELL_flat
load MYCELL_flat
select top cell
port makeall
extresist threshold 0
extresist mindelay 0
extract do resistance
extract all
ext2spice lvs
ext2spice cthresh 0
ext2spice subcircuit top on
ext2spice extresist on
ext2spice -o MYCELL_rc.spice
quit -noprompt
```

| Lệnh | Vì sao cần |
|---|---|
| `flatten` | Gộp PCell và dây vào một cell, để tính được tụ giữa chúng |
| `port makeall` | Biến nhãn thành chân của `.subckt` |
| `extresist threshold 0`, `mindelay 0` | Lấy điện trở của **mọi** net. Mặc định magic bỏ qua net có trễ dưới 1 ps, tức là bỏ hết điện trở của một cell nhỏ |
| `extract do resistance` | Bật trích điện trở, phải đứng trước `extract all` |
| `cthresh 0` | Giữ cả những tụ rất nhỏ |
| `ext2spice extresist on` | Ghi điện trở ra netlist. Bỏ dòng này thì chỉ có tụ |

### 3.3. Đọc netlist đã trích
```spice
.subckt MYCELL_flat VDD VSS Y A
X0 Y.t0 A.t0 VSS.t1 VSS.t0 sky130_fd_pr__nfet_01v8 l=0.26 w=0.42 ...
R0 Y Y.t0 235.001
C2 A Y 0.09079f
```

| Dòng | Nghĩa |
|---|---|
| `X0` | Transistor. `as`, `ad`, `ps`, `pd` là diện tích và chu vi source/drain đo từ layout |
| `R0 Y Y.t0 235` | 235 Ω từ chân `Y` tới drain của transistor: gồm dây và tiếp xúc |
| `C2 A Y 0.09f` | Tụ ghép giữa hai net `A` và `Y` |
| `Y.t0`, `Y.t1` | Cùng một net `Y`, tại từng chân transistor |

Xem nhanh các giá trị lớn nhất:
```bash
grep '^R' results/MYCELL/pex_rc.spice | sort -k4 -g -r | head
grep '^C' results/MYCELL/pex_c.spice  | sort -k4 -g -r | head
```
Kiểm tra cho chắc trước khi mô phỏng: có dòng `R`, số dòng `X` bằng số transistor (tính cả từng finger), và dòng `.subckt` có đủ chân.

---

## 4. Mô phỏng sau layout

### 4.1. Bằng lệnh, dùng lại testbench đã vẽ
```bash
run_tb tb_MYCELL.sch --view pre,c,rc
```
Cách đọc bảng: [HUONG_DAN_TESTBENCH.md](HUONG_DAN_TESTBENCH.md), mục 5.

### 4.2. Bằng tay
1. Trong xschem, bấm **Netlist** ở testbench, rồi chép netlist ra:
```bash
cp ~/.xschem/simulations/tb_MYCELL.spice tb_post.spice
```
2. Mở `tb_post.spice`, xóa trọn khối từ `.subckt MYCELL ...` đến `.ends`.
3. Thêm dòng `.include results/MYCELL/pex_rc.spice`.
4. Sửa dòng `x1`: tên cell thành `MYCELL_flat`, và **xếp lại các net theo thứ tự chân** ở dòng `.subckt MYCELL_flat`.
5. `ngspice tb_post.spice`

Bước 4 dễ sai nhất: ngspice nối chân theo thứ tự, không theo tên, và không báo lỗi khi sai. `run_tb` ghép chân theo tên nên tránh được lỗi này.

---

## 5. Danh sách kiểm tra

- [ ] `run_drc`: KLayout và magic đều `PASS`.
- [ ] `run_lvs`: KLayout và netgen đều `PASS`.
- [ ] Không sửa layout sau lần `run_lvs` cuối.
- [ ] `run_pex`: có điện trở, không có cảnh báo.
- [ ] `run_tb --view pre,c,rc`: không có `FAILED`.
- [ ] Đã xem trường hợp xấu nhất ở nhiều góc PVT với `--view rc`.

Chạy gộp cả DRC, LVS và RC khi mọi thứ đã ổn: `check_cell -f MYCELL.conf`.
