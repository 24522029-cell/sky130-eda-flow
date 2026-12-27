# SKY130_VIA: routing vias + device contacts, pure pya (no gdsfactory).
# Rules taken from the PDK's sky130A_mr.drc (via sizes/spacing/enclosure, metal width/area) and from
# the verified contact constants of SKY130_FA. All geometry in nm on the 5 nm grid, origin = lower-left.
import math
import pya

LIB_NAME = "SKY130_VIA"
G = 5


def _c5(v):
    return int(math.ceil(v / float(G) - 1e-9)) * G


# name, layer, min width, min area (nm^2)
METALS = [
    ("li1", (67, 20), 170, 56100),
    ("met1", (68, 20), 140, 83000),
    ("met2", (69, 20), 140, 67600),
    ("met3", (70, 20), 300, 240000),
    ("met4", (71, 20), 300, 240000),
    ("met5", (72, 20), 1600, 4000000),
]
# cut j sits between METALS[j] and METALS[j+1]:
# name, layer, size, spacing, enclosure by lower metal (x, y), enclosure by upper metal (x, y)
# x-enclosure carries the larger "two adjacent edges" value, y the base value.
CUTS = [
    ("mcon", (67, 44), 170, 190, (0, 0), (60, 30)),       # m1.4a / m1.5
    ("via", (68, 44), 150, 170, (85, 55), (85, 55)),     # via.4a/5a, m2.4/5
    ("via2", (69, 44), 200, 200, (40, 40), (85, 65)),    # via2.4, m3.4 / via2.5
    ("via3", (70, 44), 200, 200, (90, 60), (65, 65)),    # via3.4/5, m4.3
    ("via4", (71, 44), 800, 800, (190, 190), (310, 310)),  # via4.4, m5.3
]
LB = dict(nwell=(64, 20), diff=(65, 20), tap=(65, 44), poly=(66, 20), licon=(66, 44), npc=(95, 20),
          li=(67, 20), mcon=(67, 44), met1=(68, 20), nsdm=(93, 44), psdm=(94, 20))
NAMES = [m[0] for m in METALS]


def _margin(j):
    c = CUTS[j]
    return max(c[4][0], c[5][0]), max(c[4][1], c[5][1])


def _min_dims(i0, i1):
    w = h = area = 0
    for i in range(i0, i1 + 1):
        w, h, area = max(w, METALS[i][2]), max(h, METALS[i][2]), max(area, METALS[i][3])
    for j in range(i0, i1):
        mx, my = _margin(j)
        w, h = max(w, CUTS[j][2] + 2 * mx), max(h, CUTS[j][2] + 2 * my)
    return _c5(w), _c5(h), area


def _fit(w, h, area):
    w, h = _c5(w), _c5(h)
    if w * h < area:
        if h <= w:
            h = _c5(area / float(w))
        else:
            w = _c5(area / float(h))
    return w, h


def _n_fit(avail, size, sp):
    return max(1, int((avail + sp) // (size + sp)))


def _cut_array(x_lo, y_lo, W, H, size, sp, nx, ny, layer):
    tx, ty = nx * size + (nx - 1) * sp, ny * size + (ny - 1) * sp
    x0 = x_lo + ((W - tx) // 2) // G * G
    y0 = y_lo + ((H - ty) // 2) // G * G
    return [(layer, (x0 + i * (size + sp), y0 + k * (size + sp), x0 + i * (size + sp) + size, y0 + k * (size + sp) + size))
            for i in range(nx) for k in range(ny)]


def stack_shapes(i0, i1, W, H, nover=None):
    """Metals i0..i1 as W x H pads at the origin plus a via array in every cut level."""
    sh = [(METALS[i][1], (0, 0, W, H)) for i in range(i0, i1 + 1)]
    for j in range(i0, i1):
        c = CUTS[j]
        mx, my = _margin(j)
        nx, ny = _n_fit(W - 2 * mx, c[2], c[3]), _n_fit(H - 2 * my, c[2], c[3])
        if nover is not None and nover[0] == j:
            nx, ny = nover[1], nover[2]
        sh += _cut_array(0, 0, W, H, c[2], c[3], nx, ny, c[1])
    return sh


def _emit(helper, shapes, dx=0, dy=0):
    ly, cell = helper.layout, helper.cell
    sc = 0.001 / ly.dbu
    for layer, (x0, y0, x1, y1) in shapes:
        cell.shapes(ly.layer(pya.LayerInfo(*layer))).insert(
            pya.Box(int(round((x0 + dx) * sc)), int(round((y0 + dy) * sc)), int(round((x1 + dx) * sc)), int(round((y1 + dy) * sc))))


def _um(v):
    return _c5(v * 1000.0)


# ---------------------------------------------------------------- multi-level stack
class via_stack(pya.PCellDeclarationHelper):
    def __init__(self):
        super(via_stack, self).__init__()
        p = self.param("bottom", self.TypeString, "Bottom layer", default="li1")
        for n in NAMES[:-1]:
            p.add_choice(n, n)
        p = self.param("top", self.TypeString, "Top layer", default="met3")
        for n in NAMES[1:]:
            p.add_choice(n, n)
        self.param("w", self.TypeDouble, "Pad width (um, 0 = minimum)", default=0.0)
        self.param("h", self.TypeDouble, "Pad height (um, 0 = minimum)", default=0.0)

    def display_text_impl(self):
        return "via_stack %s-%s" % (self.bottom, self.top)

    def coerce_parameters_impl(self):
        if self.bottom not in NAMES[:-1]:
            self.bottom = "li1"
        if self.top not in NAMES[1:] or NAMES.index(self.top) <= NAMES.index(self.bottom):
            self.top = NAMES[NAMES.index(self.bottom) + 1]

    def can_create_from_shape_impl(self):
        return False

    def produce_impl(self):
        i0, i1 = NAMES.index(self.bottom), NAMES.index(self.top)
        wm, hm, area = _min_dims(i0, i1)
        W, H = _fit(max(wm, _um(self.w)), max(hm, _um(self.h)), area)
        _emit(self, stack_shapes(i0, i1, W, H))


# ---------------------------------------------------------------- single cut levels (nx x ny array)
class _Single(pya.PCellDeclarationHelper):
    J = 0

    def __init__(self):
        super(_Single, self).__init__()
        self.param("nx", self.TypeInt, "nx", default=1)
        self.param("ny", self.TypeInt, "ny", default=1)

    def display_text_impl(self):
        return "%s %dx%d" % (CUTS[self.J][0], self.nx, self.ny)

    def coerce_parameters_impl(self):
        self.nx, self.ny = max(1, int(self.nx)), max(1, int(self.ny))

    def can_create_from_shape_impl(self):
        return False

    def produce_impl(self):
        j = self.J
        c = CUTS[j]
        mx, my = _margin(j)
        W0 = self.nx * c[2] + (self.nx - 1) * c[3] + 2 * mx
        H0 = self.ny * c[2] + (self.ny - 1) * c[3] + 2 * my
        wm, hm, area = _min_dims(j, j + 1)
        W, H = _fit(max(W0, wm), max(H0, hm), area)
        _emit(self, stack_shapes(j, j + 1, W, H, nover=(j, self.nx, self.ny)))


class mcon(_Single):
    J = 0


class via(_Single):
    J = 1


class via2(_Single):
    J = 2


class via3(_Single):
    J = 3


class via4(_Single):
    J = 4


# ---------------------------------------------------------------- KLayout automatic via tool (key "O")
class via_auto(pya.PCellDeclarationHelper):
    def __init__(self):
        super(via_auto, self).__init__()
        self.param("via", self.TypeString, "Via type", default="VIA1")
        for n in ("w_bottom", "h_bottom", "w_top", "h_top"):
            self.param(n, self.TypeDouble, n, default=0.0)
        self.param("nx", self.TypeInt, "nx (0 = auto)", default=0)
        self.param("ny", self.TypeInt, "ny (0 = auto)", default=0)
        self._types = []
        for j, nm in ((0, "MCON"), (1, "VIA1"), (2, "VIA2"), (3, "VIA3"), (4, "VIA4")):
            if not hasattr(pya, "ViaType"):  # KLayout < 0.30.4 has no via tool; the PCell itself still works
                break
            vt = pya.ViaType(nm, "%s-%s-%s" % (NAMES[j], CUTS[j][0], NAMES[j + 1]))
            vt.bottom = pya.LayerInfo(*METALS[j][1])
            vt.cut = pya.LayerInfo(*CUTS[j][1])
            vt.top = pya.LayerInfo(*METALS[j + 1][1])
            vt.wbmin = vt.hbmin = _min_dims(j, j + 1)[0] / 1000.0
            vt.wtmin = vt.htmin = _min_dims(j, j + 1)[0] / 1000.0
            vt.bottom_grid = 0.01
            vt.top_grid = 0.01
            self._types.append(vt)

    def via_types(self):
        return self._types

    def display_text_impl(self):
        return "via_auto(%s)" % self.via

    def coerce_parameters_impl(self):
        if self.via not in ("MCON", "VIA1", "VIA2", "VIA3", "VIA4"):
            self.via = "VIA1"

    def can_create_from_shape_impl(self):
        return False

    def transformation_from_shape_impl(self):
        return pya.Trans()

    def produce_impl(self):
        j = ("MCON", "VIA1", "VIA2", "VIA3", "VIA4").index(self.via)
        c = CUTS[j]
        size, sp = c[2], c[3]
        elo, eup = c[4], c[5]
        wm, hm, area = _min_dims(j, j + 1)

        def pad(w, h):
            return _fit(max(wm, _um(w)), max(hm, _um(h)), area)

        def even(v):
            return (v + 9) // 10 * 10
        wb, hb = pad(self.w_bottom, self.h_bottom)
        wt, ht = pad(self.w_top, self.h_top)
        wb, hb, wt, ht = even(wb), even(hb), even(wt), even(ht)
        avx = min(wb - 2 * elo[0], wt - 2 * eup[0])
        avy = min(hb - 2 * elo[1], ht - 2 * eup[1])
        nx = self.nx if self.nx > 0 else _n_fit(avx, size, sp)
        ny = self.ny if self.ny > 0 else _n_fit(avy, size, sp)
        sh = [(METALS[j][1], (-wb // 2, -hb // 2, wb // 2, hb // 2)), (METALS[j + 1][1], (-wt // 2, -ht // 2, wt // 2, ht // 2))]
        sh += _cut_array(-max(wb, wt) // 2, -max(hb, ht) // 2, max(wb, wt), max(hb, ht), size, sp, nx, ny, c[1])
        _emit(self, sh)


# ---------------------------------------------------------------- device contacts (diff / tap / poly -> li1 [-> met1])
LICON, LSP = 170, 170


class _DevContact(pya.PCellDeclarationHelper):
    KIND = "ndiff"

    def __init__(self):
        super(_DevContact, self).__init__()
        self.param("nx", self.TypeInt, "nx", default=1)
        self.param("ny", self.TypeInt, "ny", default=1)
        self.param("met1", self.TypeBoolean, "Add mcon + met1", default=False)

    def display_text_impl(self):
        return "licon_%s %dx%d" % (self.KIND, self.nx, self.ny)

    def coerce_parameters_impl(self):
        self.nx, self.ny = max(1, int(self.nx)), max(1, int(self.ny))

    def can_create_from_shape_impl(self):
        return False

    def produce_impl(self):
        nx, ny, k = self.nx, self.ny, self.KIND
        wc, hc = nx * LICON + (nx - 1) * LSP, ny * LICON + (ny - 1) * LSP
        sh = _cut_array(0, 0, wc, hc, LICON, LSP, nx, ny, LB["licon"])

        def grow(x0, y0, x1, y1, ex, ey=None):
            ey = ex if ey is None else ey
            return (x0 - ex, y0 - ey, x1 + ex, y1 + ey)

        def well(box):
            x0, y0, x1, y1 = box
            w, h = x1 - x0, y1 - y0
            ex = max(0, _c5((840 - w) / 2.0)) if w < 840 else 0
            ey = max(0, _c5((840 - h) / 2.0)) if h < 840 else 0
            return (x0 - ex, y0 - ey, x1 + ex, y1 + ey)
        if k in ("ndiff", "pdiff"):
            d = (-60, -40, wc + 60, hc + 40)
            sh.append((LB["diff"], d))
            sh.append((LB["nsdm" if k == "ndiff" else "psdm"], grow(*d, ex=125)))
            if k == "pdiff":
                sh.append((LB["nwell"], well(grow(*d, ex=180))))
        elif k in ("ptap", "ntap"):
            d = (-120, -120, wc + 120, hc + 120)
            sh.append((LB["tap"], d))
            sh.append((LB["psdm" if k == "ptap" else "nsdm"], grow(*d, ex=125)))
            if k == "ntap":
                sh.append((LB["nwell"], well(grow(*d, ex=180))))
        elif k == "poly":
            sh.append((LB["poly"], (-80, -50, wc + 80, hc + 50)))
            sh.append((LB["npc"], grow(0, 0, wc, hc, ex=100)))
        lo = (-85, 0, wc + 85, hc)
        sh.append((LB["li"], lo))
        if self.met1:
            lw, lh = lo[2] - lo[0], lo[3] - lo[1]
            mnx, mny = _n_fit(lw, 170, 190), _n_fit(lh, 170, 190)
            ms = _cut_array(lo[0], lo[1], lw, lh, 170, 190, mnx, mny, LB["mcon"])
            xs = [b[1][0] for b in ms] + [b[1][2] for b in ms]
            ys = [b[1][1] for b in ms] + [b[1][3] for b in ms]
            mw, mh = _fit(max(xs) - min(xs) + 120, max(ys) - min(ys) + 60, 83000)
            cx, cy = (min(xs) + max(xs)) // 2, (min(ys) + max(ys)) // 2
            x0, y0 = (cx - mw // 2) // G * G, (cy - mh // 2) // G * G
            sh += ms + [(LB["met1"], (x0, y0, x0 + mw, y0 + mh))]
        _emit(self, sh)


class licon_ndiff(_DevContact):
    KIND = "ndiff"


class licon_pdiff(_DevContact):
    KIND = "pdiff"


class licon_ptap(_DevContact):
    KIND = "ptap"


class licon_ntap(_DevContact):
    KIND = "ntap"


class licon_poly(_DevContact):
    KIND = "poly"


class SKY130_VIA_Lib(pya.Library):
    def __init__(self):
        self.description = "SKY130 routing vias (mcon..via4), via stacks and device contacts (pure pya)"
        lay = self.layout()
        for name, cls in (("via_stack", via_stack), ("mcon", mcon), ("via", via), ("via2", via2), ("via3", via3), ("via4", via4),
                          ("via_auto", via_auto), ("licon_ndiff", licon_ndiff), ("licon_pdiff", licon_pdiff),
                          ("licon_ptap", licon_ptap), ("licon_ntap", licon_ntap), ("licon_poly", licon_poly)):
            lay.register_pcell(name, cls())
        self.register(LIB_NAME)



def _bind_via_keys():
    """Via tool keys: U = one layer up, L = one layer down (never ask), next to KLayout's own O. Keys set by the user win."""
    try:
        menu = pya.Application.instance().main_window().menu()
        for path, key in (("@secrets.via_up", "U"), ("@secrets.via_down", "L")):
            if menu.is_valid(path) and not menu.action(path).effective_shortcut():
                menu.action(path).default_shortcut = key
    except AttributeError:
        pass        # no GUI (batch mode, Python module) or KLayout without the via tool


SKY130_VIA_Lib()
_bind_via_keys()
