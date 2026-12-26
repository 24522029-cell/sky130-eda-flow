# Check marker layers of the FET variants against how sky130.lvs recognises devices:
#   pgate_1p8v_lvt = lvtn, no hvtp, no hvi | pgate_1p8v_hvt = hvtp, no lvtn | *_g5v0d10v5 = hvi, no lvtn/hvtp
#   klayout -b -r tests/fet_variants_check.py      or      python3 tests/fet_variants_check.py (pip klayout)
import os, sys, itertools
import xml.etree.ElementTree as ET
import pya
KP = os.environ.get("KLAYOUT_PATH", "")
if "SKY130_FA" not in pya.Library.library_names():
    f = next((os.path.join(p, "pymacros", "sky130_fa_pcells.lym") for p in KP.split(":") if p and os.path.isfile(os.path.join(p, "pymacros", "sky130_fa_pcells.lym"))), None)
    exec(compile(ET.parse(f).getroot().find("text").text, f, "exec"), {"__name__": "__lym__"})
MK = {"lvtn": (125, 44), "hvtp": (78, 44), "hvi": (75, 20)}
EXPECT = {  # variant: (is_p, markers present, min L)
    "nfet_01v8": (False, set(), 0.15), "pfet_01v8": (True, set(), 0.15),
    "nfet_01v8_lvt": (False, {"lvtn"}, 0.15), "pfet_01v8_lvt": (True, {"lvtn"}, 0.15), "pfet_01v8_hvt": (True, {"hvtp"}, 0.15),
    "nfet_g5v0d10v5": (False, {"hvi"}, 0.50), "pfet_g5v0d10v5": (True, {"hvi"}, 0.50)}
fails, n = [], 0
def bb(r):
    b = r.bbox(); return (b.left, b.bottom, b.right, b.top)
for v, (isp, marks, minl) in EXPECT.items():
    for w, l, nf, tap, gate in itertools.product((0.42, 0.84, 2.0), (0.15, 0.3, 0.5, 1.0), (1, 2), (0, 3), (0, 1)):
        ly = pya.Layout(); ly.dbu = 0.001
        c = ly.create_cell(v, "SKY130_FA", {"w": w, "l": l, "nf": nf, "tap": tap, "gate": gate}); n += 1
        R = lambda lay: pya.Region(c.begin_shapes_rec(ly.layer(*lay)))
        tag = "%s w=%g l=%g nf=%d tap=%d gate=%d" % (v, w, l, nf, tap, gate)
        for name, lay in MK.items():
            has = not R(lay).is_empty()
            if has != (name in marks): fails.append("%s: marker %s %s" % (tag, name, "present" if has else "missing"))
        diff, poly = R((65, 20)), R((66, 20))
        gates = diff & poly
        if gates.is_empty(): fails.append(tag + ": no gate (diff & poly empty)")
        for name in marks:
            m = R(MK[name]); b = bb(m)
            ref = bb(diff) if name != "hvi" else bb(pya.Region(c.begin_shapes_rec(0)).merged() if False else R((65, 20)) + R((65, 44)) + R((64, 20)) + R((93, 44)) + R((94, 20)))
            margin = 180 if name != "hvi" else 330
            if not (ref[0] - b[0] >= margin and b[2] - ref[2] >= margin and ref[1] - b[1] >= margin and b[3] - ref[3] >= margin):
                fails.append("%s: %s margin below %d (marker %s, ref %s)" % (tag, name, margin, b, ref))
            if not (m.merged().count() == 1): fails.append(tag + ": %s not a single polygon" % name)
        # L actually drawn = gate width in x for the first finger
        gl = min(p.bbox().width() for p in gates.each()) if not gates.is_empty() else 0
        if gl < int(round(minl * 1000)): fails.append("%s: drawn L %d < %g" % (tag, gl, minl))
        if v == "pfet_g5v0d10v5":
            nw, d = bb(R((64, 20))), bb(diff)
            if d[0] - nw[0] < 430: fails.append(tag + ": nwell enclosure < 430")
        if isp != (not R((64, 20)).is_empty()): fails.append(tag + ": nwell presence wrong")
print("variant cells %d, failures %d" % (n, len(fails)))
for f in fails[:20]: print("FAIL", f)
print("RESULT", "PASS" if not fails else "FAIL"); sys.exit(1 if fails else 0)
