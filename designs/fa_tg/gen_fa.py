# Sinh layout TG, INV va FA_TG_xs (Full Adder TG) cho SKY130 bang PCell SKY130_FA.
# Quy uoc: met1 doc, met2 ngang; ray VDD/VSS bang met2; kenh di day met2 tren ray VDD va duoi ray VSS.
# Don vi noi bo: nm (dbu = 0.001 um). Chay: python3 gen_fa.py ../../klayout/src/sky130_fa_pcells.py out
import sys, os, runpy
import pya

runpy.run_path(sys.argv[1])
OUT = sys.argv[2]
os.makedirs(OUT, exist_ok=True)

L = 0.26
W_N = 0.42
W_P_TG, W_P_INV = 0.84, 1.80
PITCH = 3000           # buoc dat cell
PB = 1200              # day diff PMOS (diff NMOS: 0..420)
VDD_Y0, VDD_Y1 = 3600, 4080
VSS_Y0, VSS_Y1 = -1080, -600
VDD_C, VSS_C = (VDD_Y0 + VDD_Y1) // 2, (VSS_Y0 + VSS_Y1) // 2
TOP_T0, BOT_T0, TPITCH, TW = 4380, -1380, 500, 320     # kenh: day track dau / dinh track dau
CELL_X0, CELL_X1 = -1000, 2000                          # vung cell (nwell, ray)
COL_HW = 115                                            # nua be rong cot met1 (0.23 um)

LY = {k: v for k, v in dict(nwell=(64, 20), poly=(66, 20), li=(67, 20), met1=(68, 20), met2=(69, 20),
                           l_li=(67, 5), l_m1=(68, 5), l_m2=(69, 5)).items()}

ly = pya.Layout()
ly.dbu = 0.001


def lay(name):
    return ly.layer(*LY[name])


def box(cell, name, x0, y0, x1, y1):
    cell.shapes(lay(name)).insert(pya.Box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)))


def label(cell, name, text, x, y):
    cell.shapes(lay(name)).insert(pya.Text(text, pya.Trans(x, y)))


VIA = {}


def via(cell, kind, x, y):
    if kind not in VIA:
        VIA[kind] = ly.create_cell("via", "SKY130_FA", dict(via=kind, w_bottom=0, h_bottom=0, w_top=0, h_top=0))
    cell.insert(pya.CellInstArray(VIA[kind].cell_index(), pya.Trans(x, y)))


def fet(cell, kind, w, x, y):
    c = ly.create_cell(kind, "SKY130_FA", dict(w=w, l=L, nf=1, gate=0, sd_met1=True, tap=1))
    cell.insert(pya.CellInstArray(c.cell_index(), pya.Trans(x, y)))


def make_core(kind):
    """Cell loi INV_L / TG_L: 2 transistor, tap, poly gate + pad, cot met1 noi, via xuong ray.
    Tra ve (cell, ports) ; ports: ten chan -> (x_cot, y_bat_dau_len, y_bat_dau_xuong)"""
    wp = W_P_INV if kind == "INV" else W_P_TG
    pt = PB + int(round(wp * 1000))                  # dinh diff PMOS
    c = ly.create_cell(kind + "_L")
    fet(c, "nfet_01v8", W_N, 0, 0)
    fet(c, "pfet_01v8", wp, 0, PB)
    g0, g1 = 285, 285 + int(L * 1000)                # ngon gate
    # nwell lien tuc theo hang (cac cell dat sat nhau -> nwell noi lien)
    box(c, "nwell", CELL_X0, PB - 180, CELL_X1, 3180)
    # tap -> ray: cot met1 cua tap (x -590..-360) + VIA1
    box(c, "met1", -590, VSS_C, -360, 200);  via(c, "VIA1", -475, VSS_C)
    box(c, "met1", -590, PB + 100, -360, VDD_C);  via(c, "VIA1", -475, VDD_C)
    # gate PMOS: thanh poly phia tren -> PCON + MCON tai x = 1160
    box(c, "poly", g0, pt + 100, 1325, pt + 430)
    via(c, "PCON", 1160, pt + 265); via(c, "MCON", 1160, pt + 265)
    ports = {}
    if kind == "INV":
        box(c, "poly", g0, 420 + 100, g1, PB - 100)              # noi gate NMOS-PMOS
        box(c, "met1", 30, VSS_C, 260, 200);  via(c, "VIA1", 145, VSS_C)       # S NMOS -> VSS
        box(c, "met1", 30, PB + 100, 260, VDD_C);  via(c, "VIA1", 145, VDD_C)  # S PMOS -> VDD
        box(c, "met1", 570, 150, 800, PB + 150)                  # D NMOS - D PMOS = Y
        ports = {"X": (1160, pt + 265, pt + 265), "Y": (685, PB + 150, 150)}
    else:
        box(c, "poly", g0, -430, 1765, -100)                     # gate NMOS: thanh poly phia duoi
        via(c, "PCON", 1600, -265); via(c, "MCON", 1600, -265)
        box(c, "met1", 30, 150, 260, PB + 150)                   # S NMOS - S PMOS = X
        box(c, "met1", 570, 150, 800, PB + 150)                  # D NMOS - D PMOS = Y
        ports = {"X": (145, PB + 150, 150), "Y": (685, PB + 150, 150),
                 "en": (1160, pt + 265, pt + 265), "enb": (1600, -265, -265)}
    return c, ports


CORE = {k: make_core(k) for k in ("INV", "TG")}


def rails(cell, x0, x1):
    box(cell, "met2", x0, VDD_Y0, x1, VDD_Y1)
    box(cell, "met2", x0, VSS_Y0, x1, VSS_Y1)
    label(cell, "l_m2", "VDD", x0 + 200, VDD_C)
    label(cell, "l_m2", "VSS", x0 + 200, VSS_C)


def standalone(kind, top_name, pins):
    """Cell kiem tra rieng: loi + ray + nhan chan dat tren o met1 nho o cell tren cung."""
    core, ports = CORE[kind]
    top = ly.create_cell(top_name)
    top.insert(pya.CellInstArray(core.cell_index(), pya.Trans(0, 0)))
    rails(top, CELL_X0, CELL_X1)
    for p in pins:
        x, yu, yd = ports[p]
        y = (yu + yd) // 2 if yu != yd else yu
        if p in ("X", "Y") and yu != yd:
            y = 700                                   # giua hai hang transistor
        box(top, "met1", x - COL_HW, y - 100, x + COL_HW, y + 100)
        label(top, "l_m1", p, x, y)
    return top


standalone("INV", "INV", ["X", "Y"])
standalone("TG", "TG", ["X", "Y", "en", "enb"])

# ------------------------------------------------------------------ FA_TG_xs
CELLS = [  # (ten, loai, {chan: net}) theo thu tu dat tu trai sang phai
    ("XI1", "INV", {"X": "A", "Y": "net3"}),
    ("XI2", "INV", {"X": "B", "Y": "net1"}),
    ("XT1", "TG", {"X": "A", "Y": "net2", "en": "B", "enb": "net1"}),
    ("XT2", "TG", {"X": "net3", "Y": "net2", "en": "net1", "enb": "B"}),
    ("XI4", "INV", {"X": "net2", "Y": "net6"}),
    ("XI3", "INV", {"X": "Cin", "Y": "net5"}),
    ("XT3", "TG", {"X": "Cin", "Y": "net7", "en": "net6", "enb": "net2"}),
    ("XT4", "TG", {"X": "net5", "Y": "net7", "en": "net2", "enb": "net6"}),
    ("XI5", "INV", {"X": "net7", "Y": "Sum"}),
    ("XT5", "TG", {"X": "net5", "Y": "net4", "en": "net6", "enb": "net2"}),
    ("XT6", "TG", {"X": "net3", "Y": "net4", "en": "net2", "enb": "net6"}),
    ("XI6", "INV", {"X": "net4", "Y": "Cout"}),
]
EXT = ["A", "B", "Cin", "Sum", "Cout"]

fa = ly.create_cell("FA_TG_xs")
pins_of = {}
for i, (name, kind, conn) in enumerate(CELLS):
    ox = i * PITCH
    core, ports = CORE[kind]
    fa.insert(pya.CellInstArray(core.cell_index(), pya.Trans(ox, 0)))
    for p, net in conn.items():
        x, yu, yd = ports[p]
        pins_of.setdefault(net, []).append((ox + x, yu, yd))

# gan net vao kenh tren / duoi + track (to mau khoang), can bang hai kenh
tracks = {"top": [], "bot": []}      # moi track: x ket thuc cuoi cung
assign = {}
for net in sorted(pins_of, key=lambda n: min(p[0] for p in pins_of[n])):
    xs = [p[0] for p in pins_of[net]]
    lo, hi = min(xs) - 400, max(xs) + 400
    best = None
    for ch in ("top", "bot"):
        for k, end in enumerate(tracks[ch]):
            if end + 300 < lo:
                cand = (k, ch); break
        else:
            cand = (len(tracks[ch]), ch)
        score = (cand[0], 0 if ch == ("top" if len(assign) % 2 == 0 else "bot") else 1)
        if best is None or score < best[0]:
            best = (score, cand)
    k, ch = best[1]
    if k == len(tracks[ch]):
        tracks[ch].append(hi)
    else:
        tracks[ch][k] = hi
    assign[net] = (ch, k, lo, hi)

x_lo, x_hi = CELL_X0, (len(CELLS) - 1) * PITCH + CELL_X1
rails(fa, x_lo, x_hi)
for net, (ch, k, lo, hi) in assign.items():
    if ch == "top":
        y0 = TOP_T0 + k * TPITCH; y1 = y0 + TW
    else:
        y1 = BOT_T0 - k * TPITCH; y0 = y1 - TW
    yc = (y0 + y1) // 2
    box(fa, "met2", lo, y0, hi, y1)
    for (x, yu, yd) in pins_of[net]:
        ys = yu if ch == "top" else yd
        box(fa, "met1", x - COL_HW, min(ys, yc), x + COL_HW, max(ys, yc))
        via(fa, "VIA1", x, yc)
    if net in EXT:
        label(fa, "l_m2", net, lo + 150 if net not in ("Sum", "Cout") else (lo + hi) // 2, yc)

print("Kenh tren: %d track, kenh duoi: %d track" % (len(tracks["top"]), len(tracks["bot"])))
for net, a in sorted(assign.items(), key=lambda t: (t[1][0], t[1][1])):
    print("  %-5s %s track %d  x %.2f..%.2f um  chan=%d" % (net, a[0], a[1], a[2] / 1000, a[3] / 1000, len(pins_of[net])))

for top in ("INV", "TG", "FA_TG_xs"):
    opt = pya.SaveLayoutOptions(); opt.select_cell(ly.cell(top).cell_index())
    ly.write(os.path.join(OUT, top.lower() + ".gds"), opt)
bb = fa.dbbox()
print("FA bbox: %.2f x %.2f um = %.1f um2" % (bb.width(), bb.height(), bb.width() * bb.height()))
