# Quy trình thiết kế một cell

Dùng chung cho mọi cell, từ cổng logic đơn giản đến khối nhiều tầng.

**Bạn thiết kế, công cụ chỉ làm bớt việc tay chân.** Mạch, kích thước, symbol, testbench và layout do bạn tự vẽ trên từng công cụ. Các lệnh trong repo chỉ xuất netlist, chạy kiểm tra, gom lỗi, vẽ biểu đồ và lập bảng. Chúng không biết mạch của bạn cần đạt gì: bạn phải tự quyết định cần kiểm tra và đo những gì.

| Bước | Bạn tự làm | Công cụ | Lệnh giúp bớt việc | Đạt khi |
|---|---|---|---|---|
| 1 | Xác định chức năng, chân, yêu cầu | Giấy | `new_cell` | Bảng chân trị đã điền |
| 2 | Vẽ schematic | xschem | `netlist` | Có `.subckt MYCELL` đủ chân |
| 3 | Vẽ symbol và testbench, chọn phép đo | xschem | `run_tb` | Đúng logic, đo được mọi thứ cần đo |
| 4 | Chọn W, L | xschem, ngspice | `run_tb -p ...`, `sim_ratio` | Đạt yêu cầu của bạn |
| 5 | Vẽ layout | KLayout | | Đủ dây, nhãn, tiếp xúc thân |
| 6 | Sửa lỗi DRC | KLayout, magic | `run_drc` | Cả hai bộ PASS |
| 7 | Sửa lỗi LVS | KLayout, netgen | `run_lvs` | Cả hai bộ PASS |
| 8 | Trích ký sinh | magic | `run_pex` | Có tụ và điện trở |
| 9 | So trước và sau layout | ngspice | `run_tb --view pre,c,rc` | Vẫn đạt yêu cầu ở mọi góc |

Khi một bước không đạt, sửa rồi chạy lại từ bước đó. Trong các lệnh, thay `MYCELL`, `A`, `B`, `Y` bằng tên cell và tên chân của bạn.

---

## 1. Tạo thư mục cell

Trước khi vẽ, viết ra giấy: chức năng logic, các chân, sơ đồ transistor dự kiến.

```bash
new_cell MYCELL "A B" "Y"
cd ~/sky130-eda-flow/designs/MYCELL
```

| File được tạo | Dùng để |
|---|---|
| `MYCELL.conf` | Khai báo tên file, tên cell, tên chân nguồn |
| `MYCELL.logic` | Bảng chân trị; **bạn phải điền cột ngõ ra** |

Các file còn lại do bạn tạo: `MYCELL.sch`, `MYCELL.sym`, `tb_MYCELL.sch`, `MYCELL.gds`.

**Quy ước tên, sai chỗ này LVS sẽ không khớp:**
- Tên file `.sch` = tên `.subckt` = top cell trong GDS = `TOP` trong `.conf`.
- Tên chân giống nhau ở schematic, layout và bảng chân trị.
- Chân nguồn mặc định là `VDD` và `VSS`. Nếu dùng tên khác, ví dụ `GND`, sửa dòng `VSS=` trong `.conf`.

## 2. Schematic

```bash
xschem MYCELL.sch
netlist MYCELL.sch
cat MYCELL.spice
```
Cách vẽ: xem [HUONG_DAN_CONG_CU.md](HUONG_DAN_CONG_CU.md), mục 2.

Kiểm tra dòng `.subckt` có đủ mọi chân, kể cả nguồn. Thiếu `VDD` hoặc `VSS` thường do dùng `vdd.sym`, `gnd.sym` thay cho `iopin.sym`.

## 3. Symbol và testbench

1. Trong schematic của cell, nhấn `A` để tạo symbol.
2. Vẽ `tb_MYCELL.sch`: đặt symbol, nguồn cấp, nguồn xung, tụ tải, điện trở nếu cần.
3. Tự viết danh sách cần đo, rồi viết mỗi mục thành một dòng `.meas`. Bảng gợi ý ở [HUONG_DAN_TESTBENCH.md](HUONG_DAN_TESTBENCH.md), mục 2.3.
4. Chạy bằng nút **Netlist**, **Simulate** trong xschem, hoặc:
```bash
run_tb tb_MYCELL.sch
```
5. Đối chiếu dạng sóng với bảng chân trị. Logic chưa đúng thì các số đo trễ, công suất không có ý nghĩa.

Muốn đối chiếu lại nhanh cả bảng chân trị sau khi đã tự kiểm tra: điền `MYCELL.logic` theo chức năng bạn muốn, **không** chép từ kết quả mô phỏng, rồi chạy `sim_logic MYCELL.conf`.

## 4. Chọn kích thước

1. Bắt đầu với Wn nhỏ và L nhỏ nhất cho phép của loại transistor đã chọn.
2. Với các transistor mắc nối tiếp, tăng W để bù điện trở kênh.
3. Xem đặc tuyến DC, rồi quét tỉ lệ Wp/Wn:
```bash
sim_dc MYCELL.conf
sim_ratio MYCELL.conf
```
4. Chọn tỉ lệ theo mục tiêu của bạn (biên nhiễu, cạnh đối xứng, tốc độ hoặc năng lượng). Cách chọn: [HUONG_DAN_KIEM_TRA.md](HUONG_DAN_KIEM_TRA.md), mục 3.
5. Đổi W trong schematic, chạy lại `netlist` và `run_tb`.
6. Nếu cần nhanh hơn với tải lớn, tăng Wn và Wp cùng lúc, giữ nguyên tỉ lệ.
7. Chạy đủ PVT cho kích thước đã chọn:
```bash
run_tb tb_MYCELL.sch -c tt,ss,ff,sf,fs -t=-40,27,125 -p VDD=1.62,1.8,1.98
```

`sim_dc` và `sim_ratio` tự dựng mạch đo đơn giản để tìm vùng kích thước. Con số cuối cùng nên lấy từ testbench của bạn.

## 5. Layout

Cách thao tác: xem [HUONG_DAN_CONG_CU.md](HUONG_DAN_CONG_CU.md), mục 3.

1. Tạo layout mới với top cell `MYCELL`, lưu thành `MYCELL.gds`.
2. Đặt PCell transistor đúng loại, W, L, nf như schematic. W trong PCell là của **một finger**.
3. Gom PMOS về phía VDD, NMOS về phía VSS. Transistor chung net thì đặt cạnh nhau để dây ngắn.
4. Nối dây bằng `li1`, `met1`, `met2`; đang vẽ dây thì nhấn `U` / `L` để lên / xuống một lớp, via được đặt tự động.
5. Thêm tiếp xúc thân: đế p vào VSS, nwell vào VDD.
6. Đặt nhãn cho **mọi** chân, trên lớp `.label` và nằm đè lên dây.

Nên quy ước một chiều dây cho mỗi lớp (ví dụ met1 dọc, met2 ngang) và giữ cùng chiều cao ray nguồn giữa các cell, để sau này ghép cell dễ hơn.

## 6. DRC, LVS và ký sinh

Lưu layout bằng **File → Save**, rồi làm lần lượt:
```bash
run_drc        # sửa đến khi cả hai bộ PASS
run_lvs        # sửa đến khi cả hai bộ PASS
run_pex        # chỉ chạy khi LVS đã sạch
```
Cách tự chạy từng bước trên KLayout, magic, netgen và cách đọc lỗi: [HUONG_DAN_DRC_LVS_RC.md](HUONG_DAN_DRC_LVS_RC.md).

## 7. Kiểm tra sau layout

Dùng lại đúng testbench ở bước 3:
```bash
run_tb tb_MYCELL.sch --view pre,c,rc
run_tb tb_MYCELL.sch --view rc -c tt,ss,ff,sf,fs -t=-40,27,125 -p VDD=1.62,1.8,1.98
```
- `c` chỉ gồm tụ ký sinh, `rc` gồm cả điện trở.
- Nếu số đo tăng quá nhiều, rút ngắn dây ở các net bận nhất trước.
- Mỗi lần sửa layout phải chạy lại cả ba lệnh ở mục 6.

## 8. Ghép thành mạch lớn hơn

1. Làm xong từng cell con theo bảy bước trên.
2. Tạo symbol cho cell con (nhấn `A` trong xschem) và đặt vào schematic của mạch lớn.
3. Ở KLayout, nhập GDS của cell con rồi đặt instance.
4. Chạy lại quy trình cho mạch lớn như một cell bình thường.

## Danh sách kiểm tra trước khi coi là xong

- [ ] Đã viết ra yêu cầu và danh sách đại lượng cần đo trước khi mô phỏng.
- [ ] Testbench đi qua đủ mọi tổ hợp ngõ vào hợp lệ, ngõ ra đúng bảng chân trị.
- [ ] Đã đo trễ của từng đường vào → ra, không chỉ một đường.
- [ ] `run_drc` và `run_lvs`: cả bốn mục PASS.
- [ ] `run_pex` sau lần sửa layout cuối cùng, có điện trở.
- [ ] `run_tb --view rc` ở đủ các góc: không có `FAILED`, và trường hợp xấu nhất vẫn đạt yêu cầu.
- [ ] Kết quả ghi kèm điều kiện đo: góc, VDD, nhiệt độ, tải, cạnh vào.
- [ ] Đã sao lưu thư mục `designs/MYCELL`, vì git không lưu thư mục này.
