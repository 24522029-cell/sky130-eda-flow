# Independent geometric rule check of SKY130_VIA PCells against the sky130A_mr.drc numbers.
# Not a replacement for the real DRC deck: it checks only the rules listed below.
#   klayout -b -r tests/via_geom_check.py     or     python3 tests/via_geom_check.py  (pip klayout)
import os, sys, itertools
import pya

KP = os.environ.get("KLAYOUT_PATH", "")
def _find(rel):
    for p in KP.split(":"):
        f = os.path.join(p, rel)
        if p and os.path.isfile(f): return f
if "SKY130_VIA" not in pya.Library.library_names():
    import xml.etree.ElementTree as ET
    f = _find("pymacros/sky130_via_pcells.lym") or os.path.join(os.path.dirname(os.path.abspath(__file__ if "__file__" in globals() else ".")), "..", "klayout", "src", "sky130_via_pcells.py")
    code = ET.parse(f).getroot().find("text").text if f.endswith(".lym") else open(f).read()
    exec(compile(code, f, "exec"), {"__name__": "__lym__"})
src = {}
for p in (KP.split(":") if KP else []):
    pass
# rule tables (nm) -- copied from the deck, kept separate from the generator on purpose
CUT = {"mcon": ((67, 44), 170, 190), "via": ((68, 44), 150, 170), "via2": ((69, 44), 200, 200), "via3": ((70, 44), 200, 200), "via4": ((71, 44), 800, 800)}
MET = {"li1": ((67, 20), 170, 56100), "met1": ((68, 20), 140, 83000), "met2": ((69, 20), 140, 67600),
       "met3": ((70, 20), 300, 240000), "met4": ((71, 20), 300, 240000), "met5": ((72, 20), 1600, 4000000)}
# (cut, metal, min enclosure on the two x sides, min enclosure on the y sides)
ENC = [("mcon", "met1", 60, 30), ("via", "met1", 85, 55), ("via", "met2", 85, 55), ("via2", "met2", 40, 40),
       ("via2", "met3", 85, 65), ("via3", "met3", 90, 60), ("via3", "met4", 65, 65), ("via4", "met4", 190, 190), ("via4", "met5", 310, 310)]
L = dict(nwell=(64, 20), diff=(65, 20), tap=(65, 44), poly=(66, 20), licon=(66, 44), npc=(95, 20), li=(67, 20), mcon=(67, 44),
         met1=(68, 20), nsdm=(93, 44), psdm=(94, 20))

fails, checks = [], 0
def chk(ok, msg):
    global checks
    checks += 1
    if not ok: fails.append(msg)

def region(ly, cell, lay):
    li = ly.find_layer(lay[0], lay[1])
    return pya.Region(cell.begin_shapes_rec(li)) if li is not None else pya.Region()

def bbox_nm(r):
    b = r.bbox(); return (b.left, b.bottom, b.right, b.top)

def check_cell(tag, ly, cell):
    for li in ly.layer_indexes():
        for poly in pya.Region(cell.begin_shapes_rec(li)).each():
            for pt in poly.each_point_hull():
                if pt.x % 5 or pt.y % 5:
                    chk(False, "%s: off 5nm grid %s" % (tag, pt)); return
    chk(True, "")
    for cn, (lay, size, sp) in CUT.items():
        r = region(ly, cell, lay)
        if r.is_empty(): continue
        chk(all(p.bbox().width() == size and p.bbox().height() == size and p.is_box() for p in r.each()), "%s: %s not %dx%d squares" % (tag, cn, size, size))
        chk(r.space_check(sp).is_empty(), "%s: %s spacing < %d" % (tag, cn, sp))
    for mn, (lay, mw, ma) in MET.items():
        r = region(ly, cell, lay).merged()
        if r.is_empty(): continue
        chk(r.width_check(mw).is_empty(), "%s: %s width < %d" % (tag, mn, mw))
        chk(all(p.area() >= ma for p in r.each()), "%s: %s area < %d nm2" % (tag, mn, ma))
    for cn, mn, ex, ey in ENC:
        c = region(ly, cell, CUT[cn][0]); m = region(ly, cell, MET[mn][0]).merged()
        if c.is_empty() or m.is_empty(): continue
        cb, mb = bbox_nm(c), bbox_nm(m)
        chk(mb[0] <= cb[0] and mb[1] <= cb[1] and mb[2] >= cb[2] and mb[3] >= cb[3], "%s: %s not inside %s" % (tag, cn, mn))
        chk(cb[0] - mb[0] >= ex and mb[2] - cb[2] >= ex, "%s: %s x-enclosure by %s < %d" % (tag, cn, mn, ex))
        chk(cb[1] - mb[1] >= ey and mb[3] - cb[3] >= ey, "%s: %s y-enclosure by %s < %d" % (tag, cn, mn, ey))

def enc(tag, ly, cell, inner, outer, ex, ey=None):
    ey = ex if ey is None else ey
    a, b = bbox_nm(region(ly, cell, L[inner]).merged()), bbox_nm(region(ly, cell, L[outer]).merged())
    ok = a[0] - b[0] >= ex and b[2] - a[2] >= ex and a[1] - b[1] >= ey and b[3] - a[3] >= ey
    chk(ok, "%s: %s enclosure by %s below (%d,%d): inner %s outer %s" % (tag, inner, outer, ex, ey, a, b))

lib = pya.Library.library_by_name("SKY130_VIA")
n_cells = 0
def mk(name, params):
    global n_cells
    ly = pya.Layout(); ly.dbu = 0.001
    c = ly.create_cell(name, "SKY130_VIA", params); n_cells += 1
    return ly, c
for name in ("mcon", "via", "via2", "via3", "via4"):
    for nx, ny in itertools.product((1, 2, 3, 5), (1, 2, 4)):
        ly, c = mk(name, {"nx": nx, "ny": ny}); check_cell("%s %dx%d" % (name, nx, ny), ly, c)
        cl = region(ly, c, CUT[name][0]); chk(cl.count() == nx * ny, "%s %dx%d: %d cuts" % (name, nx, ny, cl.count()))
names = ["li1", "met1", "met2", "met3", "met4", "met5"]
for i, j in itertools.combinations(range(6), 2):
    for w, h in ((0, 0), (1.0, 1.0), (3.0, 0.5), (5.0, 5.0)):
        ly, c = mk("via_stack", {"bottom": names[i], "top": names[j], "w": w, "h": h}); check_cell("stack %s-%s %gx%g" % (names[i], names[j], w, h), ly, c)
for v, j in (("MCON", 0), ("VIA1", 1), ("VIA2", 2), ("VIA3", 3), ("VIA4", 4)):
    for wb in (0.0, 0.9, 2.1):
        ly, c = mk("via_auto", {"via": v, "w_bottom": wb, "h_bottom": wb, "w_top": wb + 0.2, "h_top": wb + 0.2}); check_cell("auto %s %g" % (v, wb), ly, c)
for kind in ("ndiff", "pdiff", "ptap", "ntap", "poly"):
    for nx, ny, m1 in itertools.product((1, 2, 4), (1, 3), (False, True)):
        tag = "licon_%s %dx%d m1=%s" % (kind, nx, ny, m1)
        ly, c = mk("licon_" + kind, {"nx": nx, "ny": ny, "met1": m1}); check_cell(tag, ly, c)
        lic = region(ly, c, L["licon"]); chk(lic.count() == nx * ny, tag + ": licon count")
        chk(lic.space_check(170).is_empty() and all(p.bbox().width() == 170 and p.bbox().height() == 170 for p in lic.each()), tag + ": licon size/space")
        if kind in ("ndiff", "pdiff"):
            enc(tag, ly, c, "licon", "diff", 60, 40); enc(tag, ly, c, "diff", "nsdm" if kind == "ndiff" else "psdm", 125)
            if kind == "pdiff":
                enc(tag, ly, c, "diff", "nwell", 180); w = bbox_nm(region(ly, c, L["nwell"])); chk(min(w[2] - w[0], w[3] - w[1]) >= 840, tag + ": nwell < 840")
        if kind in ("ptap", "ntap"):
            enc(tag, ly, c, "licon", "tap", 120); enc(tag, ly, c, "tap", "psdm" if kind == "ptap" else "nsdm", 125)
            if kind == "ntap":
                enc(tag, ly, c, "tap", "nwell", 180); w = bbox_nm(region(ly, c, L["nwell"])); chk(min(w[2] - w[0], w[3] - w[1]) >= 840, tag + ": nwell < 840")
        if kind == "poly":
            enc(tag, ly, c, "licon", "poly", 80, 50); enc(tag, ly, c, "licon", "npc", 100)
            n = bbox_nm(region(ly, c, L["npc"])); chk(min(n[2] - n[0], n[3] - n[1]) >= 270, tag + ": npc width < 270")
        enc(tag, ly, c, "licon", "li", 85, 0)
        if m1:
            enc(tag, ly, c, "mcon", "met1", 60, 30); enc(tag, ly, c, "mcon", "li", 0, 0)
print("cells built: %d, checks: %d, failures: %d" % (n_cells, checks, len(fails)))
for f in fails[:40]: print("FAIL", f)
print("RESULT", "PASS" if not fails else "FAIL")
sys.exit(1 if fails else 0)
