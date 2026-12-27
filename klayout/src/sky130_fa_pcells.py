# SKY130_FA: nfet / pfet PCell library for SKY130, written in pure pya
# (no gdsfactory / numpy needed), so it also runs in KLayout for Windows.
#
# Geometry conventions:
#   - Diff is horizontal, gates (poly) are vertical. Origin = lower-left corner of the diff.
#   - S/D contacts: licon + li1 on every S/D region (optionally mcon + met1).
#   - Gate contact: poly bar joining all fingers + licon + npc + li1 (top / bottom / none).
#   - Optional bulk tap (left / right / both), 0.27 um from the diff.
# All coordinates are in nm (dbu = 0.001 um) on the 5 nm grid.

import pya

LIB_NAME = "SKY130_FA"

LAYERS = {
    "nwell": (64, 20), "diff": (65, 20), "tap": (65, 44), "poly": (66, 20),
    "licon": (66, 44), "npc": (95, 20), "li": (67, 20), "mcon": (67, 44),
    "met1": (68, 20), "nsdm": (93, 44), "psdm": (94, 20),
    "lvtn": (125, 44), "hvtp": (78, 44), "hvi": (75, 20),
}

GRID = 5
# Design rules (nm)
CO = 170            # licon / mcon size
CO_SP = 170         # licon spacing
DIFF_ENC_CO = 40    # diff enclosure of licon (parallel to the gate)
DIFF_ENC_CO_E = 60  # diff enclosure of licon (across the gate, licon.5c)
CO_GATE = 55        # licon on diff to gate
ENDCAP = 130        # poly extension past diff (poly.8)
BAR_GAP = 140       # poly bar to diff (>= 0.075 poly.4)
POLY_ENC_CO = 50    # poly enclosure of licon
POLY_ENC_CO_E = 80  # poly enclosure of licon, two opposite edges
CO_POLY_DIFF = 235  # licon on poly to diff (>= 0.235 for pdiff: licon.9 + psdm.5a)
NPC_ENC = 100       # npc enclosure of licon on poly
LI_ENC_E = 85       # li enclosure of licon, two opposite edges (>= 0.08 li.5)
MCON_SP = 190       # mcon spacing (ct.2)
M1_ENC = 30         # met1 enclosure of mcon
M1_ENC_E = 60       # met1 enclosure of mcon, two opposite edges (m1.5)
M1_MIN_LEN = 370    # keeps the met1 area >= 0.083 um2 at 0.23 width
SDM_ENC = 125       # nsdm/psdm enclosure of diff/tap
NWELL_ENC = 180     # nwell enclosure of pdiff / ntap
NWELL_MIN_W = 840   # nwell.1
TAP_GAP = 270       # tap to diff (difftap.3)
TAP_ENC_CO = 120    # tap enclosure of licon (licon.7)


def _snap(v):
    return int(v // GRID) * GRID


def _um2nm(v):
    return int(round(v * 1000.0 / GRID)) * GRID


def _co_array(y0, y1, size, space):
    """Start coordinates of a contact array centred in [y0, y1]."""
    span = y1 - y0
    n = max(1, (span + space) // (size + space))
    total = n * size + (n - 1) * space
    start = y0 + _snap((span - total) // 2)
    return [start + i * (size + space) for i in range(n)]


class _Fet(pya.PCellDeclarationHelper):
    IS_P = False
    MODEL = ""
    MIN_W = 0.42
    MIN_L = 0.15
    MARKERS = ()          # (layer, "dev" = around diff / "all" = around everything, margin nm)
    NWELL_ENC_HV = 0      # larger nwell enclosure for 5 V devices (0 = default)

    def __init__(self):
        super(_Fet, self).__init__()
        self.param("w", self.TypeDouble, "Width W (um)", default=0.42)
        self.param("l", self.TypeDouble, "Length L (um)", default=0.15)
        self.param("nf", self.TypeInt, "Number of fingers (nf)", default=1)
        p = self.param("gate", self.TypeInt, "Gate contact", default=1)
        p.add_choice("None", 0)
        p.add_choice("Top", 1)
        p.add_choice("Bottom", 2)
        self.param("sd_met1", self.TypeBoolean, "Add mcon + met1 on S/D", default=False)
        t = self.param("tap", self.TypeInt, "Bulk tap", default=0)
        t.add_choice("None", 0)
        t.add_choice("Left", 1)
        t.add_choice("Right", 2)
        t.add_choice("Both", 3)

    def display_text_impl(self):
        return "%s W=%.3g L=%.3g nf=%d" % (self.MODEL, self.w, self.l, self.nf)

    def coerce_parameters_impl(self):
        if self.w < self.MIN_W:
            self.w = self.MIN_W
        if self.l < self.MIN_L:
            self.l = self.MIN_L
        if self.nf < 1:
            self.nf = 1
        self.w = _um2nm(self.w) / 1000.0
        self.l = _um2nm(self.l) / 1000.0

    def can_create_from_shape_impl(self):
        return False

    def _markers(self, box, sc):
        if not self.MARKERS:
            return
        ly = self.layout
        db = self.cell.bbox_per_layer(ly.layer(pya.LayerInfo(*LAYERS["diff"])))
        ab = self.cell.bbox()
        for name, mode, m in self.MARKERS:
            b = db if mode == "dev" else ab
            box(name, b.left / sc - m, b.bottom / sc - m, b.right / sc + m, b.top / sc + m)

    def produce_impl(self):
        ly = self.layout
        dbu = ly.dbu
        sc = 0.001 / dbu  # nm -> dbu
        cell = self.cell

        def box(name, x0, y0, x1, y1):
            li = ly.layer(pya.LayerInfo(*LAYERS[name]))
            cell.shapes(li).insert(pya.Box(int(round(min(x0, x1) * sc)), int(round(min(y0, y1) * sc)),
                                           int(round(max(x0, x1) * sc)), int(round(max(y0, y1) * sc))))

        w = _um2nm(max(self.w, self.MIN_W))
        l = _um2nm(max(self.l, self.MIN_L))
        nf = max(1, int(self.nf))
        sd_end = CO_GATE + CO + DIFF_ENC_CO_E     # 285
        sd_mid = CO_GATE + CO + CO_GATE           # 280

        gate_x = [sd_end + i * (l + sd_mid) for i in range(nf)]
        dx1 = gate_x[-1] + l + sd_end

        # ---- diff + implant ----
        box("diff", 0, 0, dx1, w)

        # ---- contact S/D ----
        co_y = _co_array(DIFF_ENC_CO, w - DIFF_ENC_CO, CO, CO_SP)
        sd_x = [DIFF_ENC_CO_E] + [g + l + CO_GATE for g in gate_x]

        def contact_column(x, ylist):
            for y in ylist:
                box("licon", x, y, x + CO, y + CO)
            ly0 = ylist[0] - LI_ENC_E
            ly1 = ylist[-1] + CO + LI_ENC_E
            box("li", x, ly0, x + CO, ly1)
            if self.sd_met1:
                for my in _co_array(ly0, ly1, CO, MCON_SP):
                    box("mcon", x, my, x + CO, my + CO)
                ms = _co_array(ly0, ly1, CO, MCON_SP)
                m0 = ms[0] - M1_ENC_E
                m1 = ms[-1] + CO + M1_ENC_E
                if m1 - m0 < M1_MIN_LEN:
                    ext = _snap((M1_MIN_LEN - (m1 - m0) + GRID) // 2 + GRID)
                    m0 -= ext
                    m1 += ext
                box("met1", x - M1_ENC, m0, x + CO + M1_ENC, m1)

        for x in sd_x:
            contact_column(x, co_y)

        # ---- poly gate ----
        gate_mode = int(self.gate)
        top = w + ENDCAP
        if gate_mode != 0:
            co_py0 = w + CO_POLY_DIFF
            co_py1 = co_py0 + CO
            bar_y0 = min(co_py0 - POLY_ENC_CO_E, w + BAR_GAP)
            bar_y1 = co_py1 + POLY_ENC_CO_E
            centers = [g + l // 2 for g in gate_x]
            pco_x = [_snap(c - CO // 2) for c in centers]
            bx0 = min(gate_x[0], pco_x[0] - POLY_ENC_CO)
            bx1 = max(gate_x[-1] + l, pco_x[-1] + CO + POLY_ENC_CO)
            box("poly", bx0, bar_y0, bx1, bar_y1)
            for x in pco_x:
                box("licon", x, co_py0, x + CO, co_py1)
            box("npc", pco_x[0] - NPC_ENC, co_py0 - NPC_ENC, pco_x[-1] + CO + NPC_ENC, co_py1 + NPC_ENC)
            box("li", pco_x[0] - LI_ENC_E, co_py0, pco_x[-1] + CO + LI_ENC_E, co_py1)
            top = bar_y1
        for g in gate_x:
            box("poly", g, -ENDCAP, g + l, top)

        # ---- bulk tap ----
        tap_w = CO + 2 * TAP_ENC_CO
        taps = []
        tmode = int(self.tap)
        if tmode in (1, 3):
            taps.append(-TAP_GAP - tap_w)
        if tmode in (2, 3):
            taps.append(dx1 + TAP_GAP)
        for tx in taps:
            box("tap", tx, 0, tx + tap_w, w)
            contact_column(tx + TAP_ENC_CO, co_y)

        # ---- implant: S/D by device type, tap opposite; the diff-tap gap is split in half ----
        half = TAP_GAP // 2  # 135 >= 125
        sd_imp = "psdm" if self.IS_P else "nsdm"
        tap_imp = "nsdm" if self.IS_P else "psdm"
        ix0 = -half if tmode in (1, 3) else -SDM_ENC
        ix1 = dx1 + half if tmode in (2, 3) else dx1 + SDM_ENC
        box(sd_imp, ix0, -SDM_ENC, ix1, w + SDM_ENC)
        for tx in taps:
            if tx < 0:
                box(tap_imp, tx - SDM_ENC, -SDM_ENC, -half, w + SDM_ENC)
            else:
                box(tap_imp, dx1 + half, -SDM_ENC, tx + tap_w + SDM_ENC, w + SDM_ENC)

        # ---- nwell for pfet ----
        if self.IS_P:
            _ne = self.NWELL_ENC_HV or NWELL_ENC
            nx0 = (min(taps) if taps and min(taps) < 0 else 0) - _ne
            nx1 = (max(taps) + tap_w if taps and max(taps) > 0 else dx1) + _ne
            ny0, ny1 = -_ne, w + _ne
            if ny1 - ny0 < NWELL_MIN_W:
                d = _snap((NWELL_MIN_W - (ny1 - ny0)) // 2 + GRID)
                ny0 -= d
                ny1 += d
            box("nwell", nx0, ny0, nx1, ny1)

        self._markers(box, sc)

        # ---- bottom gate contact: mirrored about the diff centre line ----
        if gate_mode == 2:
            t = pya.Trans(pya.Trans.M0, 0, int(round(w * sc)))
            for li in ly.layer_indexes():
                cell.shapes(li).transform(t)


class nfet_01v8(_Fet):
    IS_P = False
    MODEL = "nfet_01v8"


class pfet_01v8(_Fet):
    IS_P = True
    MODEL = "pfet_01v8"


# Variants recognised by the PDK LVS deck through marker layers:
#   *_lvt : lvtn (125/44)      pfet_01v8_hvt : hvtp (78/44)      *_g5v0d10v5 : hvi (75/20), L >= 0.5
class nfet_01v8_lvt(_Fet):
    IS_P = False
    MODEL = "nfet_01v8_lvt"
    MARKERS = (("lvtn", "dev", 180),)


class pfet_01v8_lvt(_Fet):
    IS_P = True
    MODEL = "pfet_01v8_lvt"
    MARKERS = (("lvtn", "dev", 180),)


class pfet_01v8_hvt(_Fet):
    IS_P = True
    MODEL = "pfet_01v8_hvt"
    MARKERS = (("hvtp", "dev", 180),)


class nfet_g5v0d10v5(_Fet):
    IS_P = False
    MODEL = "nfet_g5v0d10v5"
    MIN_L = 0.50
    MARKERS = (("hvi", "all", 330),)


class pfet_g5v0d10v5(_Fet):
    IS_P = True
    MODEL = "pfet_g5v0d10v5"
    MIN_L = 0.50
    NWELL_ENC_HV = 430
    MARKERS = (("hvi", "all", 330),)


# ---------------------------------------------------------------------------
# Via PCell: for the automatic via tool of KLayout (>= 0.30.4, key "O")
# All sizes in um, shapes centred on (0,0).
# ---------------------------------------------------------------------------
# name: (description, bottom, cut, top, cut, cut spacing, enc bottom, enc top,
#        min bottom, min top, extra layer (npc) + enc)
VIA_DEFS = [
    ("PCON", "poly-licon-li1 (contact gate)", (66, 20), (66, 44), (67, 20),
     0.17, 0.17, 0.08, 0.08, 0.33, 0.33, ((95, 20), 0.10)),
    ("MCON", "li1-mcon-met1", (67, 20), (67, 44), (68, 20),
     0.17, 0.19, 0.035, 0.06, 0.24, 0.29, None),
    ("VIA1", "met1-via-met2", (68, 20), (68, 44), (69, 20),
     0.15, 0.17, 0.085, 0.085, 0.32, 0.32, None),
]


def _gsnap_up(v, g=0.01):
    # round up to a multiple of g (keeps half sizes on the 5 nm grid)
    import math
    return math.ceil(v / g - 1e-9) * g


class sky130_via(pya.PCellDeclarationHelper):

    def __init__(self):
        super(sky130_via, self).__init__()
        self.param("via", self.TypeString, "Via type", default="VIA1")
        self.param("w_bottom", self.TypeDouble, "Bottom width", default=0.0)
        self.param("h_bottom", self.TypeDouble, "Bottom height", default=0.0)
        self.param("w_top", self.TypeDouble, "Top width", default=0.0)
        self.param("h_top", self.TypeDouble, "Top height", default=0.0)
        self.param("nx", self.TypeInt, "nx (0 = auto)", default=0)
        self.param("ny", self.TypeInt, "ny (0 = auto)", default=0)
        self._defs = {}
        self._types = []
        for d in VIA_DEFS:
            self._defs[d[0]] = d
            if d[0] != "PCON":
                continue        # MCON and up are offered by SKY130_VIA; offering them twice makes KLayout ask every time
            if not hasattr(pya, "ViaType"):  # KLayout < 0.30.4 has no via tool; the PCell itself still works
                continue
            vt = pya.ViaType(d[0], d[1])
            vt.bottom = pya.LayerInfo(*d[2])
            vt.cut = pya.LayerInfo(*d[3])
            vt.top = pya.LayerInfo(*d[4])
            vt.wbmin = vt.hbmin = d[9]
            vt.wtmin = vt.htmin = d[10]
            vt.bottom_grid = 0.01
            vt.top_grid = 0.01
            self._types.append(vt)

    def via_types(self):
        return self._types

    def display_text_impl(self):
        return "Via(%s)" % self.via

    def coerce_parameters_impl(self):
        if self.via not in self._defs:
            self.via = "VIA1"

    def can_create_from_shape_impl(self):
        return False

    def transformation_from_shape_impl(self):
        return pya.Trans()

    def produce_impl(self):
        d = self._defs.get(self.via)
        if d is None:
            return
        _, _, lb, lc, lt, cw, cs, eb, et, mb, mt, extra = d
        pitch = cw + cs

        def avail(a, b):
            v = []
            if a > 1e-9:
                v.append(a - 2 * eb)
            if b > 1e-9:
                v.append(b - 2 * et)
            return min(v) if v else 0.0

        def ncut(n_par, space):
            if n_par > 0:
                return n_par
            return max(1, int((space + cs) / pitch + 1e-9))

        nx = ncut(self.nx, avail(self.w_bottom, self.w_top))
        ny = ncut(self.ny, avail(self.h_bottom, self.h_top))
        wc = nx * cw + (nx - 1) * cs
        hc = ny * cw + (ny - 1) * cs

        ly = self.layout
        cell = self.cell

        def dbox(layer, w, h):
            cell.shapes(ly.layer(pya.LayerInfo(*layer))).insert(pya.DBox(-w / 2, -h / 2, w / 2, h / 2))

        dbox(lb, _gsnap_up(max(self.w_bottom, mb, wc + 2 * eb)), _gsnap_up(max(self.h_bottom, mb, hc + 2 * eb)))
        dbox(lt, _gsnap_up(max(self.w_top, mt, wc + 2 * et)), _gsnap_up(max(self.h_top, mt, hc + 2 * et)))
        if extra is not None:
            dbox(extra[0], wc + 2 * extra[1], hc + 2 * extra[1])
        lcut = ly.layer(pya.LayerInfo(*lc))
        for ix in range(nx):
            x = (ix - 0.5 * (nx - 1)) * pitch
            for iy in range(ny):
                y = (iy - 0.5 * (ny - 1)) * pitch
                cell.shapes(lcut).insert(pya.DBox(x - cw / 2, y - cw / 2, x + cw / 2, y + cw / 2))


class SKY130_FA_Lib(pya.Library):
    def __init__(self):
        self.description = "SKY130 nfet/pfet 1.8V (+lvt/hvt/5V variants) + via (pure pya, no gdsfactory needed)"
        self.layout().register_pcell("nfet_01v8", nfet_01v8())
        self.layout().register_pcell("pfet_01v8", pfet_01v8())
        for _n, _c in (("nfet_01v8_lvt", nfet_01v8_lvt), ("pfet_01v8_lvt", pfet_01v8_lvt), ("pfet_01v8_hvt", pfet_01v8_hvt),
                       ("nfet_g5v0d10v5", nfet_g5v0d10v5), ("pfet_g5v0d10v5", pfet_g5v0d10v5)):
            self.layout().register_pcell(_n, _c())
        self.layout().register_pcell("via", sky130_via())
        self.register(LIB_NAME)


SKY130_FA_Lib()
