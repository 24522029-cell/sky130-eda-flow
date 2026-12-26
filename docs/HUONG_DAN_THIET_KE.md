# Quy trình thiết kế một cell

Dùng chung cho mọi cell, từ cổng logic đơn giản đến khối nhiều tầng. Repo chỉ cung cấp công cụ; mạch, kích thước và layout do bạn tự thiết kế. Mọi mô phỏng ở bước 3, 4 và 7 có thể chạy bằng `sim MYCELL.conf`, lệnh này hỏi từng thông số. Trong các lệnh, thay `MYCELL`, `A`, `B`, `Y` bằng tên cell và tên chân của bạn.

| Bước | Việc | Công cụ | Đạt khi |
|---|---|---|---|
| 1 | Xác định chức năng, tạo thư mục | `new_cell` | Bảng chân trị đã điền |
| 2 | Vẽ schematic, xuất netlist | xschem, `netlist` | Có `.subckt MYCELL` |
| 3 | Kiểm tra logic | `sim_logic` | Mọi dòng PASS |
| 4 | Chọn tỉ lệ Wp/Wn, đo trễ và công suất | `sim_dc`, `sim_ratio`, `sim_pvt` | Đạt yêu cầu của bạn |
| 5 | Vẽ layout | KLayout | Đủ dây, nhãn, tiếp xúc thân |
| 6 | DRC, LVS, trích ký sinh | `check_cell` | 4 mục DRC/LVS đều PASS |
| 7 | Kiểm tra lại sau layout | `sim_logic`, `sim_pvt` với `--view rc` | Logic PASS, số đo vẫn đạt |

Khi một bước không đạt, sửa rồi chạy lại từ bước đó.

---

## 1. Tạo thư mục cell

Trước khi vẽ, viết ra giấy: chức năng logic, các chân, sơ đồ transistor dự kiến.

```bash
new_cell MYCELL "A B" "Y"
cd ~/sky130-eda-flow/designs/MYCELL
```

| File được tạo | Dùng để |
|---|---|
| `MYCELL.conf` | Khai báo các file cho công cụ kiểm tra |
| `MYCELL.logic` | Bảng chân trị; **bạn phải điền cột ngõ ra** |
| `tb_MYCELL.spice` | Testbench đo trễ và công suất; sửa cho đúng mạch của bạn |

**Quy ước tên, sai chỗ này LVS sẽ không khớp:**
- Tên file `.sch` = tên `.subckt` = top cell trong GDS = `TOP` trong `.conf`.
- Tên chân giống nhau ở schematic, layout và bảng chân trị.
- Chân nguồn tên `VDD` và `VSS`.

## 2. Schematic

```bash
xschem MYCELL.sch
netlist MYCELL.sch
cat MYCELL.spice
```
Cách vẽ: xem [HUONG_DAN_CONG_CU.md](HUONG_DAN_CONG_CU.md), mục 2.

Đối chiếu thứ tự chân ở dòng `.subckt` với dòng `Xdut` trong `tb_MYCELL.spice`. Nếu khác, sửa dòng `Xdut` theo `.subckt`. ngspice nối chân theo **thứ tự**, không theo tên, nên sai thứ tự sẽ cho kết quả sai mà không báo lỗi.

## 3. Kiểm tra logic

Điền `MYCELL.logic` theo chức năng bạn muốn, **không** chép từ kết quả mô phỏng, rồi chạy:
```bash
sim_logic MYCELL.conf
```
Chi tiết: [HUONG_DAN_KIEM_TRA.md](HUONG_DAN_KIEM_TRA.md), mục 2.

## 4. Chọn kích thước

1. Bắt đầu với Wn nhỏ và L nhỏ nhất cho phép của loại transistor đã chọn.
2. Với các transistor mắc nối tiếp, tăng W để bù điện trở kênh.
3. Xem đặc tuyến DC, rồi quét tỉ lệ Wp/Wn:
```bash
sim_dc MYCELL.conf
sim_ratio MYCELL.conf
```
4. Chọn tỉ lệ theo mục tiêu của bạn (biên nhiễu, cạnh đối xứng, tốc độ hoặc năng lượng). Cách chọn: [HUONG_DAN_KIEM_TRA.md](HUONG_DAN_KIEM_TRA.md), mục 3.
5. Đổi W trong schematic, chạy lại `netlist` và `sim_logic`.
6. Nếu cần nhanh hơn với tải lớn, tăng Wn và Wp cùng lúc, giữ nguyên tỉ lệ.
7. Chạy đủ PVT cho kích thước đã chọn: `sim_pvt MYCELL.conf`.

## 5. Layout

Cách thao tác: xem [HUONG_DAN_CONG_CU.md](HUONG_DAN_CONG_CU.md), mục 3.

1. Tạo layout mới với top cell `MYCELL`, lưu thành `MYCELL.gds`.
2. Đặt PCell transistor đúng loại, W, L, nf như schematic. W trong PCell là của **một finger**.
3. Gom PMOS về phía VDD, NMOS về phía VSS. Transistor chung net thì đặt cạnh nhau để dây ngắn.
4. Nối dây bằng `li1`, `met1`, `met2`; đổi lớp bằng PCell trong `SKY130_VIA`.
5. Thêm tiếp xúc thân: đế p vào VSS, nwell vào VDD.
6. Đặt nhãn cho **mọi** chân, trên lớp `.label` và nằm đè lên dây.

Nên quy ước một chiều dây cho mỗi lớp (ví dụ met1 dọc, met2 ngang) và giữ cùng chiều cao ray nguồn giữa các cell, để sau này ghép cell dễ hơn.

## 6. DRC, LVS và ký sinh

```bash
check_cell -f MYCELL.conf
```
Thêm `-n` để chạy nhanh, chỉ DRC và LVS của KLayout, trong lúc còn đang sửa layout.

Kết quả nằm ở `results/MYCELL/summary.txt`. Cần **cả bốn** mục DRC KLayout, LVS KLayout, DRC magic, LVS netgen đều PASS. Hai bộ DRC có luật khác nhau, nên chỉ một bộ sạch là chưa đủ.

Sửa DRC trước, LVS sau. Cách đọc lỗi LVS: [HUONG_DAN_KIEM_TRA.md](HUONG_DAN_KIEM_TRA.md), mục 1.

## 7. Kiểm tra sau layout

```bash
sim_logic MYCELL.conf --view rc
sim_dc    MYCELL.conf --view rc
sim_pvt   MYCELL.conf --view rc
```
- `--view c` chỉ gồm tụ ký sinh, `--view rc` gồm cả điện trở.
- Trễ sau layout luôn lớn hơn trước layout. Nếu tăng quá nhiều, rút ngắn dây ở các net bận nhất trước.
- Mỗi lần sửa layout phải chạy lại `check_cell` trước, vì `--view` đọc netlist do lệnh đó tạo ra.

## 8. Ghép thành mạch lớn hơn

1. Làm xong từng cell con theo bảy bước trên.
2. Tạo symbol cho cell con (nhấn `A` trong xschem) và đặt vào schematic của mạch lớn.
3. Ở KLayout, nhập GDS của cell con rồi đặt instance.
4. Chạy lại quy trình cho mạch lớn như một cell bình thường.

## Danh sách kiểm tra trước khi coi là xong

- [ ] Bảng chân trị điền từ yêu cầu, đủ mọi tổ hợp hợp lệ.
- [ ] `sim_logic --pvt` PASS ở cả 45 điều kiện.
- [ ] DRC KLayout, DRC magic, LVS KLayout, LVS netgen đều PASS.
- [ ] `sim_logic --view rc --pvt` PASS.
- [ ] `sim_pvt --view rc` không có ô `ERROR`, và trường hợp xấu nhất vẫn đạt yêu cầu.
- [ ] Đã sao lưu thư mục `designs/MYCELL`, vì git không lưu thư mục này.
