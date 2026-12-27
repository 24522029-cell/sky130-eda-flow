# Hướng dẫn mô phỏng và kiểm tra: netgen, logic, DC, tỉ lệ Wp/Wn, PVT

Tài liệu này nói về các lệnh `sim_...`, tức các phép thử **dựng sẵn** để khảo sát nhanh. Mạch đo chính là testbench bạn tự vẽ: xem [HUONG_DAN_TESTBENCH.md](HUONG_DAN_TESTBENCH.md).

Dùng chung cho mọi thiết kế. Thay `MYCELL` bằng tên cell của bạn. Chạy các lệnh trong thư mục `designs/MYCELL`.

---

## 0. Biểu đồ và log

netgen **không** vẽ biểu đồ: nó chỉ so netlist và ghi log chữ. Mọi biểu đồ ở đây do **ngspice** mô phỏng và vẽ.

| Lệnh | Biểu đồ (`.svg`) | Log |
|---|---|---|
| `run_tb` | Biểu đồ bạn chọn trong testbench | `tb_MYCELL.log` |
| `sim_logic` | Dạng sóng mọi chân vào, chân ra | `logic.log` |
| `sim_tran` | Dạng sóng mọi chân; ngõ ra ở nhiều góc | `tran.log` |
| `sim_dc` | Đặc tuyến Vout(Vin), độ dốc | `dc.log` |
| `sim_ratio` | Đặc tuyến DC, sóng cạnh lên và xuống, VM, rise/fall time, trễ, PDP theo Wp/Wn | `ratio.log` |
| `sim_pvt` (cần testbench chữ) | Dạng sóng theo góc; từng đại lượng theo nhiệt độ và theo VDD | `pvt.log` |
| `check_cell` | Dạng sóng trước và sau layout, chỉ khi `.conf` có dòng `TB=` | `summary.txt`, `lvs_netgen.out` (netgen) |

Các lệnh `sim_` ghi vào `results/MYCELL_<loại>_<view>/`:

| File | Nội dung |
|---|---|
| `*.svg` | Biểu đồ, mở bằng trình duyệt |
| `*.log` | Bảng kết quả, rồi đến **số liệu gốc ngspice in ra, đủ chữ số**, theo từng điều kiện |
| `*.csv` | Bảng số, mở bằng Excel (mọi lệnh trừ `sim_logic`) |
| `view_*.cir` | Mở lại mọi biểu đồ trong cửa sổ ngspice |
| `details/` | Deck, log và file sóng của từng lần chạy |

Mở thư mục kết quả trên Windows:
```bash
cd results/MYCELL_ratio_pre && explorer.exe .
```
Mở cửa sổ ngspice để phóng to và đọc tọa độ:
```bash
ngspice view_ratio.cir
```
- Kéo **chuột phải** quanh một vùng để phóng to vùng đó.
- Nhấp **chuột trái** vào một điểm: tọa độ `x0`, `y0` hiện ở terminal.
- Gõ `quit` ở terminal để thoát.

**Lấy số từ log, không đo bằng mắt trên biểu đồ.** Biểu đồ dùng để xem xu hướng và phát hiện bất thường. Xem nhanh phần số liệu gốc:
```bash
grep -A20 'RAW NGSPICE' ratio.log
```
Trong log của `sim_dc`: `vm_inv` là ngưỡng của mạch đảo (Vout = Vin), `vm_noninv` là ngưỡng của mạch không đảo (Vout = VDD/2). Trong log của `sim_ratio`: `t_rise`, `t_fall` là số đo trực tiếp; `w_r`, `w_f` là thời điểm ngõ ra qua VDD/2, dùng để tính trễ.

### 0.1. Nhập thông số bằng lệnh `sim`
Cách dễ nhất để chạy mô phỏng: `sim` hỏi từng thông số, tự chạy, vẽ biểu đồ và ghi log.
```bash
sim MYCELL.conf            # chọn loại mô phỏng rồi trả lời câu hỏi
sim MYCELL.conf ratio      # vào thẳng một loại: tb, logic, tran, dc, ratio, pvt
```
Ví dụ (các câu hỏi bằng tiếng Anh):
```
  Wp/Wn ratios, list or start:stop:step [1:4:0.5]: 1:3:0.25
  Load: fo4 = four copies of the cell, or a capacitance in fF like 10 [fo4]: 20
  Input edge time [ps] [100]:
```
- Nhấn `Enter` để giữ giá trị trong ngoặc vuông. Nhập sai thì lệnh báo lý do và hỏi lại.
- Danh sách số viết `1.62,1.8,1.98`, hoặc `đầu:cuối:bước`, ví dụ `1.6:2.0:0.1`.
- Chạy xong, chọn `y` để đổi thông số và chạy lại.

Thông số được nhớ trong file `MYCELL.sim`, lần sau hiện sẵn trong ngoặc. Bạn có thể sửa file này bằng tay rồi chạy thẳng, không cần trả lời:
```bash
sim MYCELL.conf ratio -y        # chạy với thông số đã lưu
sim MYCELL.conf ratio --show    # chỉ xem thông số và lệnh tương ứng
```

| Loại | Thông số chỉnh được |
|---|---|
| `tb` | Mọi dòng `.param` trong testbench xschem của bạn, góc, nhiệt độ, netlist |
| `logic` | Thời gian mỗi dòng, cạnh vào, tải, góc, VDD, nhiệt độ, netlist |
| `tran` | Dạng sóng từng chân vào, độ dài bit, cạnh vào, tải, thời gian và bước mô phỏng, góc, VDD, nhiệt độ, netlist |
| `dc` | Chân vào, chân ra, mức các chân còn lại, bước quét, góc, VDD, nhiệt độ, netlist |
| `ratio` | Chân vào, chân ra, các tỉ lệ Wp/Wn, tải, cạnh vào, nửa chu kỳ, góc, VDD, nhiệt độ |
| `pvt` | Mọi dòng `.param` trong testbench của bạn, góc, VDD, nhiệt độ, netlist |

`sim` chỉ là lớp hỏi đáp; nó in ra lệnh `sim_...` tương ứng trước khi chạy. Các mục sau giải thích từng lệnh đó.

### 0.2. Mô phỏng dạng sóng tùy ý
```bash
sim_tran MYCELL.conf --wave "A=0110,B=clk10" --bit 5 --load 20
```
- Chuỗi bit: mỗi bit giữ `--bit` ns, hết chuỗi thì giữ bit cuối.
- `clk10`: xung vuông chu kỳ 10 ns.
- Không ghi `--wave` thì ngõ vào chạy qua mọi tổ hợp.

Lệnh in thời điểm, trễ và rise/fall time của **từng cạnh** ngõ ra, cùng công suất trung bình. Phù hợp với mạch tuần tự hoặc khi cần xem một chuỗi chuyển đổi cụ thể.

---

## 1. netgen: so layout với schematic (LVS)

netgen so hai netlist: một từ layout do magic trích, một từ schematic do xschem xuất. `run_lvs` và `check_cell` tự chạy bước này và tóm tắt lỗi. Phần dưới dành cho lúc chạy tay.

### 1.1. Cú pháp
```bash
netgen -batch lvs "<file layout> <cell layout>" "<file schematic> <cell schematic>" <file setup> <file báo cáo>
```

| Phần | Ghi gì |
|---|---|
| `-batch lvs` | Chạy so sánh rồi thoát, không mở cửa sổ |
| Cặp ngoặc kép thứ nhất | Netlist **layout** và tên `.subckt` trong đó |
| Cặp ngoặc kép thứ hai | Netlist **schematic** và tên `.subckt` trong đó |
| File setup | Luật so sánh của PDK, luôn dùng `sky130A_setup.tcl` |
| File báo cáo | Nơi ghi kết quả |

### 1.2. Lệnh dùng với cell của bạn
Sau khi chạy `run_lvs`, netlist layout nằm ở `results/MYCELL/magic_lvs.spice` và cell trong đó tên `MYCELL_flat`:
```bash
netgen -batch lvs \
  "results/MYCELL/magic_lvs.spice MYCELL_flat" \
  "MYCELL.spice MYCELL" \
  $PDK_ROOT/sky130A/libs.tech/netgen/sky130A_setup.tcl \
  lvs.txt
```
Nếu tự trích bằng magic, thay file và tên cell thứ nhất cho đúng. Xem tên cell có trong một netlist:
```bash
grep -i '^.subckt' MYCELL.spice
```

### 1.3. Đọc kết quả
```bash
grep -E "Final result|match|Property errors" lvs.txt
```

| Thấy | Nghĩa là | Cần làm |
|---|---|---|
| `Circuits match uniquely.` và không có `Property errors` | **Đạt** | |
| `Circuits match uniquely.` kèm `Property errors were found.` | **Chưa đạt**: nối đúng nhưng sai W hoặc L | So tham số PCell với symbol; nhớ W trong PCell là của một finger |
| `Netlists do not match.` | Sai kết nối hoặc thiếu linh kiện | Xem `Number of devices` và `Number of nets` |
| Chân không khớp | Sai hoặc thiếu nhãn | Kiểm tra lớp nhãn, chữ hoa/thường, vị trí nhãn |

Đừng chỉ tìm dòng `match uniquely`: dòng đó vẫn hiện khi W hoặc L sai.

### 1.4. Tìm lỗi từ số lượng

| So layout với schematic | Khả năng cao là |
|---|---|
| Ít net hơn | Có hai net bị chập |
| Nhiều net hơn | Có net bị hở, thường thiếu `mcon` hoặc via |
| Ít linh kiện hơn | Thiếu PCell, hoặc poly không cắt qua diff |
| Khác loại linh kiện | Symbol và PCell khác loại (thường / lvt / hvt / 5 V) |
| Có net thân riêng | Thiếu `licon_ntap`, `licon_ptap` hoặc chưa bật `Bulk tap` |

Sửa lỗi chập trước, lỗi hở sau, W/L cuối cùng.

---

## 2. Kiểm tra logic

`sim_logic` đưa lần lượt từng dòng của bảng chân trị vào mạch, đo điện áp ngõ ra và so với giá trị mong đợi.

### 2.1. Viết bảng chân trị
File `MYCELL.logic` do `new_cell` tạo sẵn các tổ hợp ngõ vào (khi có tối đa 6 ngõ vào):
```
A B | Y
0 0 | -
0 1 | -
1 0 | -
1 1 | -
```
- Bên trái dấu `|` là chân vào, bên phải là chân ra. Tên chân phải khớp dòng `.subckt`.
- Thay `-` bằng `0` hoặc `1` theo **chức năng bạn muốn thiết kế**.
- Giữ `-` nếu dòng đó không cần kiểm tra, ví dụ khi ngõ ra ở trạng thái trở kháng cao.
- Xóa những dòng không hợp lệ, ví dụ hai chân điều khiển bù nhau mà lại cùng mức.
- Mạch có trạng thái nhớ: thứ tự dòng chính là thứ tự thời gian, có thể lặp lại một tổ hợp nhiều lần.

### 2.2. Chạy
```bash
sim_logic MYCELL.conf                   # tt, 1.8 V, 27 °C
sim_logic MYCELL.conf --pvt             # đủ 45 điều kiện
sim_logic MYCELL.conf --view rc --pvt   # netlist sau layout
sim_logic MYCELL.conf --period 20 --load 50    # giữ mỗi dòng 20 ns, tải 50 fF
```

### 2.3. Đọc kết quả

| Cột `measured` | Nghĩa là | Kiểm tra |
|---|---|---|
| `0` / `1` | Dưới 10% / trên 90% VDD | So với cột `expected` |
| `X` | Điện áp lưng chừng | Mạng kéo lên và kéo xuống cùng dẫn, ngõ ra thả nổi, mất ngưỡng qua transistor truyền, hoặc chưa kịp ổn định |
| `?` | Không mô phỏng được | Xem file `.log` trong thư mục kết quả |

Nếu nghi mạch chỉ chậm chứ không sai, tăng `--period`. Vẫn `X` thì là lỗi thiết kế.

---

## 3. Mô phỏng DC và tìm tỉ lệ Wp/Wn

Làm sau khi `sim_logic` đã PASS và trước khi vẽ layout. PMOS dẫn yếu hơn NMOS cùng kích thước, nên phải chọn Wp lớn hơn Wn bao nhiêu lần cho hợp với mục tiêu của mạch.

### 3.1. Mô phỏng DC
Quét một chân vào từ 0 đến VDD thật chậm và xem ngõ ra. Kết quả là đặc tuyến truyền đạt Vout(Vin).
```bash
sim_dc MYCELL.conf                        # chân vào đầu tiên → chân ra đầu tiên
sim_dc MYCELL.conf --in B --out Y --set A=1
sim_dc MYCELL.conf -c tt,sf,fs            # vẽ chung ba góc
sim_dc MYCELL.conf --pvt                  # đủ 45 điều kiện
sim_dc MYCELL.conf --view rc              # netlist sau layout
```
Các chân vào còn lại phải ở mức làm ngõ ra đổi theo chân đang quét. Lệnh tự chọn mức đó từ bảng chân trị; dùng `--set` khi muốn tự chọn.

| Đại lượng | Ý nghĩa | Mong muốn |
|---|---|---|
| `VM` | Ngưỡng chuyển mạch: với mạch đảo là điểm Vout = Vin, với mạch không đảo là Vin khi Vout = VDD/2 | Gần VDD/2 |
| `VIL`, `VIH` | Hai điểm có độ dốc bằng 1, giới hạn của mức 0 và mức 1 ở ngõ vào | Càng gần nhau càng tốt |
| `VOL`, `VOH` | Điện áp ngõ ra thấp, cao | 0 và VDD |
| `NML`, `NMH` | Biên nhiễu: `NML = VIL − VOL`, `NMH = VOH − VIH` | Lớn và gần bằng nhau |
| `GAIN` | Độ dốc lớn nhất | Càng lớn càng dốc |

`VM` thấp hơn VDD/2 nghĩa là NMOS đang mạnh hơn: tăng Wp. `VM` cao hơn thì ngược lại.

### 3.2. Rise time, fall time và trễ

| Đại lượng | Đo thế nào | Do transistor nào quyết định |
|---|---|---|
| `t_rise` | Ngõ ra đi từ 10% lên 90% VDD | PMOS (kéo lên) |
| `t_fall` | Ngõ ra đi từ 90% xuống 10% VDD | NMOS (kéo xuống) |
| `tpLH` | Từ lúc ngõ vào qua 50% đến lúc ngõ ra **đi lên** qua 50% | Chủ yếu PMOS |
| `tpHL` | Từ lúc ngõ vào qua 50% đến lúc ngõ ra **đi xuống** qua 50% | Chủ yếu NMOS |
| `tpd` | Trung bình của `tpLH` và `tpHL` | Cả hai |

Đừng nhầm rise/fall time với trễ: rise/fall time là độ dốc của **riêng ngõ ra**, còn trễ tính từ **ngõ vào tới ngõ ra**.

### 3.3. Quét tỉ lệ Wp/Wn
```bash
sim_ratio MYCELL.conf                      # tỉ lệ 1 đến 4, bước 0.5
sim_ratio MYCELL.conf -r 1.5,1.75,2,2.25   # quét mịn quanh vùng cần tìm
sim_ratio MYCELL.conf --in B --set A=1     # đường khác
sim_ratio MYCELL.conf --load 10            # tải tụ 10 fF thay cho FO4
sim_ratio MYCELL.conf -c ss -v 1.62 -t=-40 # ở một điều kiện khác
```
Mỗi tỉ lệ được chạy cả DC lẫn quá độ. Lệnh in bảng `VM`, `t_rise`, `t_fall`, `tpLH`, `tpHL`, `tpd`, `PDP`, và tính tỉ lệ mà tại đó từng tiêu chí được cân bằng.

- Wn giữ như trong netlist của bạn. Mọi PMOS được nhân cùng một hệ số, sao cho Wp lớn nhất = tỉ lệ × Wn lớn nhất.
- Tải mặc định là FO4: ngõ ra lái bốn bản sao của chính cell đó, nên tải cũng tăng khi Wp tăng, giống mạch thật.
- Lệnh **không sửa** schematic của bạn. Chọn xong, bạn tự đổi W trong xschem và xuất lại netlist.
- Tỉ lệ làm PMOS hẹp hơn 0.42 µm sẽ bị bỏ qua.

### 3.4. Chọn tỉ lệ nào

| Mục tiêu | Nhìn vào | Dùng khi |
|---|---|---|
| Biên nhiễu cân bằng | `VM` = VDD/2 | Cần chống nhiễu tốt |
| Hai cạnh đối xứng | `t_rise` = `t_fall` | Mạch clock, hoặc cần dạng sóng đều |
| Trễ hai chiều bằng nhau | `tpLH` = `tpHL` | Cần độ rộng xung không đổi qua mạch |
| Nhanh nhất | `tpd` nhỏ nhất | Đường tới hạn |
| Tiết kiệm năng lượng, diện tích | `PDP` nhỏ, Wp nhỏ | Phần lớn cell còn lại |

Các mục tiêu này thường cho **tỉ lệ khác nhau**, nên không có một đáp án đúng cho mọi mạch. Hãy ghi rõ bạn chọn theo tiêu chí nào.

Cách làm:
1. Chạy `sim_ratio` với khoảng rộng mặc định.
2. Quét mịn quanh vùng phù hợp với mục tiêu.
3. Nếu kết quả báo `outside the sweep` hoặc `at the edge of the sweep`, mở rộng khoảng `-r`.
4. Với cell nhiều ngõ vào, làm lại cho **từng** chân vào: transistor mắc nối tiếp làm mỗi đường có trễ khác nhau. Chọn theo đường chậm nhất.
5. Sửa W trong schematic, chạy `netlist`, rồi xác nhận bằng `sim_dc` và testbench của bạn (`run_tb`).
6. Sau layout (đã chạy `run_pex`), chạy lại `sim_dc --view rc` và `run_tb --view pre,c,rc`. Tụ ký sinh có thể làm lệch điểm cân bằng, khi đó chỉnh lại W một lần nữa.

### 3.5. Tự chạy DC bằng ngspice
Khi muốn hiểu lệnh làm gì bên trong, tạo `dc_tay.cir`:
```spice
* DC bang tay
.lib <PDK>/sky130A/libs.tech/combined/sky130.lib.spice tt
.include MYCELL.spice
Vsup vdd 0 1.8
Vin  in  0 0
* cac chan vao con lai noi vao vdd hoac 0; thu tu chan theo dong .subckt
Xdut in vdd out vdd 0 MYCELL
.control
dc Vin 0 1.8 0.005
meas dc vm WHEN v(out)=v(in)
let gain = -deriv(v(out))
meas dc vil WHEN gain=1 CROSS=1
meas dc vih WHEN gain=1 CROSS=2
plot v(out) v(in)
.endc
.end
```
Thay `<PDK>` bằng kết quả của `echo $PDK_ROOT`, rồi chạy `ngspice dc_tay.cir`. File này viết cho mạch đảo.

---

## 4. Kiểm tra PVT

PVT là ba yếu tố thay đổi ngoài ý muốn: quy trình chế tạo (Process), điện áp nguồn (Voltage) và nhiệt độ (Temperature). Mạch phải đúng và đủ nhanh ở mọi tổ hợp.

| Yếu tố | Giá trị mặc định | Ý nghĩa |
|---|---|---|
| Process | `tt` `ss` `ff` `sf` `fs` | Chữ đầu là NMOS, chữ sau là PMOS: t điển hình, s chậm, f nhanh |
| Voltage | 1.62, 1.8, 1.98 V | 1.8 V ± 10% |
| Temperature | −40, 27, 125 °C | |

Với testbench vẽ trong xschem, chạy PVT bằng `run_tb`:
```bash
run_tb tb_MYCELL.sch -c tt,ss,ff,sf,fs -t=-40,27,125 -p VDD=1.62,1.8,1.98
```
Phần còn lại của mục này dành cho `sim_pvt`, dùng testbench viết bằng chữ.

### 4.1. Chuẩn bị testbench
Tạo cell bằng `new_cell --tb ...` để có sẵn `tb_MYCELL.spice`, rồi sửa ba chỗ:
1. **Mức của các chân vào còn lại.** Chúng phải giữ ở mức làm ngõ ra thay đổi theo chân đang đo. Mặc định là 1; đổi `{SUP}` thành `0` nếu cần.
2. **Tải** `CLOAD` (10 fF), **cạnh vào** `TSLEW` (100 ps), **nửa chu kỳ** `THALF` (5 ns). Có thể đổi lúc chạy: `sim_pvt MYCELL.conf -p CLOAD=20f,THALF=10n`.
3. **Thứ tự chân** ở dòng `Xdut`, phải giống dòng `.subckt`.

Muốn đo đường khác, đổi chân vào và chân ra trong các dòng `pulse` và `meas`.

Testbench phải giữ các quy ước sau để `sim_pvt` và `check_cell` dùng được:
- Có dòng `.param SUP=1.8`, và mọi nguồn dùng `{SUP}`.
- Không ghi `.lib`, `.include`, `.temp`; công cụ tự thêm.
- Ngưỡng đo tính từ VDD (`vh = vs/2`), không ghi cứng 0.9.
- Kết quả in bằng `meas` hoặc `print`.

### 4.2. Chạy
```bash
sim_pvt MYCELL.conf                                 # 45 điều kiện
sim_pvt MYCELL.conf -c tt -v 1.8 -t=27              # một điều kiện, để chạy thử
sim_pvt MYCELL.conf -c ss,ff -v 1.62,1.98 -t=-40,125   # chỉ các góc biên
sim_pvt MYCELL.conf --view rc -m tpd,pavg,pdp       # sau layout, chỉ in ba đại lượng
```
Viết `-t=-40` có dấu `=`, vì số âm đứng riêng sẽ bị hiểu là một tùy chọn khác.

45 điều kiện mất vài phút. Hãy chạy thử một điều kiện trước.

### 4.3. Đọc kết quả
Cuối bảng có giá trị nhỏ nhất, lớn nhất của từng đại lượng và điều kiện tương ứng. Bảng đầy đủ nằm ở `pvt.csv`, số liệu gốc ở `pvt.log`, trong `results/MYCELL_pvt_<view>/`.

| Đại lượng | Ý nghĩa |
|---|---|
| `t_inr`, `t_inf` | Trễ khi ngõ vào đi lên, đi xuống (s) |
| `t_rise`, `t_fall` | Thời gian cạnh lên, cạnh xuống của ngõ ra, 10–90% (s) |
| `tpd` | Trung bình của `t_inr` và `t_inf` (s) |
| `pavg` | Công suất trung bình ở chu kỳ 2 × `THALF` (W) |
| `pdp` | `pavg` × `tpd` (J) |

- **Tốc độ:** lấy `tpd` **lớn nhất** làm con số để thiết kế. Thường rơi vào `ss` với điện áp thấp.
- **Công suất:** xem `pavg` lớn nhất, thường ở `ff` với điện áp cao.
- **Nhiệt độ:** đừng đoán. Ở điện áp thấp, mạch có thể chậm hơn khi lạnh thay vì khi nóng.
- **`sf` và `fs`:** nhìn chênh lệch giữa `t_rise` và `t_fall`. Lệch nhiều thì xem lại tỉ lệ Wp/Wn ở mục 3.
- **`ERROR`:** không đo được. Thường do ngõ ra không đổi mức: xem lại mức các chân vào còn lại, hoặc chạy `sim_logic` ở đúng điều kiện đó.

### 4.4. Thứ tự nên làm
1. `sim_logic` ở điều kiện thường.
2. `sim_logic --pvt`. Mạch sai logic ở góc nào thì số đo trễ ở góc đó vô nghĩa.
3. `sim_dc` và `sim_ratio` để chọn tỉ lệ Wp/Wn.
4. `run_tb` với `-c`, `-t`, `-p VDD=...` để đo trễ và công suất với kích thước đã chọn (hoặc `sim_pvt` nếu bạn dùng testbench chữ).
5. Sau khi DRC và LVS sạch, chạy `run_pex`, rồi chạy lại các bước trên với `--view rc`.
