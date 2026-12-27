# Vẽ symbol, vẽ testbench và mô phỏng bằng xschem

Bạn tự vẽ mạch đo: chọn nguồn, tải, kiểu mô phỏng và đại lượng cần đo. Lệnh `run_tb` chỉ làm phần lặp lại: xuất netlist, nạp model, thay netlist sau layout, chạy ngspice, vẽ biểu đồ và lập bảng. **Lệnh không tự thêm phép đo nào**: testbench thiếu gì thì kết quả thiếu nấy.

Thay `MYCELL`, `A`, `B`, `Y` bằng tên của bạn. Mọi file nằm trong `designs/MYCELL/`.

---

## 1. Vẽ symbol

1. Mở schematic đã vẽ xong: `xschem MYCELL.sch`. Mọi chân, **kể cả VDD và VSS**, phải là `ipin`, `opin` hoặc `iopin`.
2. Nhấn `A`, chọn **OK**. xschem tạo `MYCELL.sym` hình chữ nhật với đủ chân.
3. Muốn sửa hình: `xschem MYCELL.sym`, vẽ lại đường nét rồi `Ctrl+S`. Không đổi tên chân.

| Quy tắc | Nếu sai |
|---|---|
| `.sym` và `.sch` cùng tên, cùng thư mục | xschem báo `IS MISSING`, hoặc cell bên trong rỗng |
| Tên chân trong `.sym` giống hệt `.sch` | Chân bị hở |
| Thêm, bớt hoặc đổi tên chân ở `.sch` thì tạo lại `.sym` | Netlist vẫn theo chân cũ, vì thứ tự chân lấy từ `.sym` |
| Đổi hình `.sym` làm chân dời chỗ thì nối lại dây ở testbench | xschem báo `open net` |

---

## 2. Vẽ testbench

Tạo file `tb_MYCELL.sch` cạnh cell: `xschem tb_MYCELL.sch`.

![Testbench vẽ trong xschem](testbench_xschem.png)

### 2.1. Các khối cần đặt
Nhấn `Shift+I` để chèn. Chọn linh kiện rồi nhấn `Q` để sửa giá trị.

| Khối | Symbol | Giá trị ví dụ |
|---|---|---|
| Cell cần đo | `designs/MYCELL/MYCELL.sym` | |
| Nguồn cấp | `devices/vsource.sym` | `name=Vsup value={VDD}` |
| Nguồn xung (vpulse) | `devices/vsource.sym` | `value="pulse(0 {VDD} 1n 100p 100p 4.9n 10n)"` |
| Chân vào giữ cố định | `devices/vsource.sym` | `value={VDD}` hoặc `value=0` |
| Tụ tải | `devices/capa.sym` | `value={CL}` |
| Điện trở, nếu cần | `devices/res.sym` | `value=1k` |
| Đất | `devices/gnd.sym` | `lab=0` |
| Tên net | `devices/lab_pin.sym` | `lab=A` |
| Model transistor | `sky130_fd_pr/corner.sym` | `corner=tt` |
| Lệnh mô phỏng | `devices/code_shown.sym` | Mục 2.2 |

- xschem không có symbol tên `vpulse`: dùng `vsource` với giá trị `pulse(...)`.
- Chân VSS của cell nối vào `gnd` (net `0`).
- **Đặt tên cho mọi net sẽ đo.** Net không có tên sẽ thành `net1`, `net2`.
- Muốn cạnh vào giống thực tế hơn, cho nguồn xung đi qua một cell đệm trước khi vào cell cần đo.

Ý nghĩa của `pulse(V1 V2 TD TR TF PW PER)`:

| V1 | V2 | TD | TR | TF | PW | PER |
|---|---|---|---|---|---|---|
| Mức thấp | Mức cao | Chờ trước xung đầu | Thời gian lên | Thời gian xuống | Thời gian giữ mức cao | Chu kỳ |

Muốn mức cao và mức thấp dài bằng nhau: `PW = PER/2 − TR`.

### 2.2. Khối lệnh mô phỏng
Trong `code_shown.sym`, giá trị `value` là các dòng SPICE:
```spice
.param VDD=1.8
.param CL=10f
.tran 5p 21n
.meas tran tphl TRIG v(A) VAL='VDD/2' RISE=1 TARG v(Y) VAL='VDD/2' FALL=1
```
- Đưa mọi giá trị muốn thay đổi vào `.param`, rồi dùng `{TEN}` ở linh kiện. Nhờ vậy `run_tb` mới quét được.
- Mỗi testbench chỉ một kiểu phân tích: `.tran`, `.dc` hoặc `.ac`. Cần nhiều kiểu thì vẽ nhiều file `tb_...`.
- Dùng nháy đơn trong biểu thức, vì nháy kép đã bao cả khối.

### 2.3. Bạn cần đo những gì?
Đây là phần bạn phải tự quyết định. Bảng dưới là các câu hỏi thường gặp và cách viết phép đo; `X→Y` là đường bạn chọn.

| Muốn biết | Cần kích thích | Phép đo |
|---|---|---|
| Logic có đúng không | Cho các chân vào đi qua **mọi** tổ hợp (mỗi chân một `pulse`, chu kỳ gấp đôi nhau) | Nhìn dạng sóng, hoặc `.meas tran y1 FIND v(Y) AT=5n` ở giữa mỗi tổ hợp |
| Trễ khi ngõ ra xuống | Chỉ một chân đổi, các chân khác ở mức làm ngõ ra đổi theo | `TRIG v(X) VAL='VDD/2' RISE=1 TARG v(Y) VAL='VDD/2' FALL=1` |
| Trễ khi ngõ ra lên | Như trên, cạnh ngược lại | `TRIG v(X) VAL='VDD/2' FALL=1 TARG v(Y) VAL='VDD/2' RISE=1` |
| Rise time | Ngõ ra có cạnh lên | `TRIG v(Y) VAL='0.1*VDD' RISE=1 TARG v(Y) VAL='0.9*VDD' RISE=1` |
| Fall time | Ngõ ra có cạnh xuống | `TRIG v(Y) VAL='0.9*VDD' FALL=1 TARG v(Y) VAL='0.1*VDD' FALL=1` |
| Công suất trung bình | Trọn **một chu kỳ** | `.meas tran iavg AVG i(Vsup) FROM=1n TO=11n` rồi `.meas tran pavg PARAM='-iavg*VDD'` |
| Dòng rò | Mọi chân vào đứng yên, đo lúc đã ổn định | `.meas tran ileak FIND i(Vsup) AT=20n` |
| Ngưỡng chuyển mạch | `.dc Va 0 1.8 5m` | `.meas dc vm WHEN v(Y)=v(A)` (mạch đảo) |
| PDP | Đã có trễ và công suất | `.meas tran pdp PARAM='pavg*tpd'` |

- Dạng đầy đủ: `.meas tran <tên> <phép đo ở cột phải>`.
- Mạch **không** đảo: cạnh vào lên thì ngõ ra lên, nên `RISE` đi với `RISE`.
- `i(Vsup)` mang dấu âm khi nguồn đang cấp dòng, nên phải đổi dấu.
- Cell nhiều chân vào: mỗi đường có trễ khác nhau, đo từng đường.

---

## 3. Chạy ngay trong xschem

1. `Ctrl+S` để lưu.
2. Bấm **Netlist** (góc trên phải). Nếu hiện cửa sổ báo lỗi, đọc trước khi chạy tiếp:

| xschem báo | Nghĩa là |
|---|---|
| `open net: ...` | Đầu dây không chạm vào chân nào |
| `undriven node` | Chân vào của cell không có nguồn nào |
| `IS MISSING` (trong netlist) | Không tìm thấy symbol |

3. Bấm **Simulate**. ngspice mở trong cửa sổ riêng, in kết quả các dòng `.meas`.
4. Vẽ dạng sóng, gõ trong cửa sổ đó:
```
plot v(A) v(Y)
plot i(Vsup)
quit
```
Chuột phải kéo quanh một vùng để phóng to; chuột trái nhấp vào một điểm để đọc tọa độ.

Netlist nằm ở `~/.xschem/simulations/tb_MYCELL.spice`. Nếu bấm Simulate mà không có gì hiện ra, cài thêm: `sudo apt install -y xterm`.

---

## 4. Chạy bằng `run_tb`

Dùng khi cần lặp lại nhiều lần: nhiều góc, nhiều giá trị, hoặc so trước và sau layout.
```bash
cd ~/sky130-eda-flow/designs/MYCELL
run_tb tb_MYCELL.sch                                   # đúng như bản vẽ
run_tb tb_MYCELL.sch -p CL=5f,10f,20f                  # quét tải
run_tb tb_MYCELL.sch -c tt,ss,ff                       # quét góc
run_tb tb_MYCELL.sch -c tt,ss,ff,sf,fs -t=-40,27,125 -p VDD=1.62,1.8,1.98   # đủ 45 điều kiện PVT
run_tb tb_MYCELL.sch --plot "v(A) v(Y)" --plot "i(Vsup)"                    # chọn biểu đồ
```
Hoặc để lệnh hỏi từng thông số: `sim MYCELL.conf tb`.

- `-p` chỉ đổi được những tên có dòng `.param` trong bản vẽ. Nguồn ghi cứng `1.8` thì không quét được VDD.
- Không ghi `-c`, `-t` thì dùng góc và nhiệt độ có trong bản vẽ.
- Muốn dùng khối `.control`: viết `run`, rồi `meas`, `plot`, `print` như trong ngspice. Mỗi dòng `plot` được đổi thành một biểu đồ. Trong khối này dùng `meas` (không có dấu chấm) nếu cần tính tiếp bằng `let`.

### 4.1. Đọc kết quả
```
Connections of MYCELL in the testbench (pin=net):
  x1     A=A  B=B  VDD=VDD  Y=Y  VSS=0

measure                pre
tphl                108.9p
```
**Xem phần `Connections` trước, bảng số sau.** Mỗi chân phải nối đúng net bạn định nối.

Trong `results/tb_MYCELL/`:

| File | Nội dung |
|---|---|
| `wave*.svg` | Biểu đồ, mở bằng trình duyệt |
| `tb_MYCELL.csv` | Bảng số đủ chữ số, mở bằng Excel |
| `tb_MYCELL.log` | Mọi thứ đã in, kèm số liệu gốc của ngspice |
| `view_tb_MYCELL.cir` | Mở lại biểu đồ trong ngspice: `ngspice view_tb_MYCELL.cir` |
| `details/<lần chạy>.cir`, `.log` | Đúng những gì ngspice đã nhận và đã in |

### 4.2. Khi có lỗi
Lệnh gom lỗi vào phần `PROBLEMS`, kèm dòng gợi ý `->`. `FAILED` nghĩa là **không tìm thấy** sự kiện cần đo, không phải bằng 0.

| Thấy | Nguyên nhân thường gặp | Cách tìm |
|---|---|---|
| `out of interval` | Sai số thứ tự `RISE`/`FALL`, ngõ ra không đổi mức, hoặc `.tran` quá ngắn | Mở biểu đồ, đếm cạnh |
| `no such vector as v(...)` | Tên net trong `.meas` khác tên trên bản vẽ | So với phần `Connections` |
| `Undefined parameter` | Thiếu `.param`, hoặc phép đo mà nó dùng đã hỏng | Sửa lỗi đứng **trước** nó |
| `singular matrix: check node ...` | Net thả nổi, không có đường DC xuống đất | Tìm đúng net được nêu tên |
| `Timestep too small` | Thường đi kèm net thả nổi | Sửa `singular matrix` trước |
| `unknown subckt` | Thiếu model hoặc thiếu `.sch` của một symbol | Kiểm tra `corner.sym`, tên file |
| `net(s) with only one connection` | Dây chưa chạm chân, hoặc một tên viết hai kiểu | Phóng to chỗ đó trong xschem |
| Dòng nguồn cỡ mA khi mạch đứng yên | Nối nhầm chân, ngắn mạch nguồn | Xem lại `Connections` |

Nguyên tắc: **sửa lỗi đầu tiên rồi chạy lại**. Các lỗi sau thường là hệ quả.

---

## 5. Mô phỏng sau layout

Sau khi DRC, LVS sạch và đã trích ký sinh ([HUONG_DAN_DRC_LVS_RC.md](HUONG_DAN_DRC_LVS_RC.md)), dùng **lại đúng testbench cũ**:
```bash
run_tb tb_MYCELL.sch --view pre,c,rc
```

| Cột | Netlist của cell |
|---|---|
| `pre` | Từ schematic, chưa có dây |
| `c` | Từ layout, thêm tụ ký sinh |
| `rc` | Từ layout, thêm tụ và điện trở |
| `change` | Cột cuối so với cột đầu |

Cách đọc:
- `c` khác `pre` nhiều: tụ dây lớn. Rút ngắn dây, tránh chạy song song.
- `rc` khác `c` nhiều: điện trở lớn. Thêm lỗ tiếp xúc, thay đoạn poly hoặc li1 dài bằng met1.
- `pre` ở đây đã có tụ diffusion **ước lượng** do xschem tự tính, nên có thể khác `pre` của `sim_pvt` vài phần trăm.
- Đổi layout thì phải chạy lại `run_lvs` và `run_pex`. Lệnh cảnh báo khi GDS mới hơn netlist đã trích.

Báo cáo kết quả nên dùng cột `rc`, kèm rõ điều kiện: góc, VDD, nhiệt độ, tải, cạnh vào.
