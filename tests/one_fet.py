# klayout -b -r one_fet.py -rd out=<dir> : one 2-finger nfet_01v8 PCell with pins D G S, plus its schematic netlist.
import os, pya
import xml.etree.ElementTree as ET
if "SKY130_FA" not in pya.Library.library_names():
    for d in os.environ.get("KLAYOUT_PATH", "").split(":"):
        f = os.path.join(d, "pymacros", "sky130_fa_pcells.lym")
        if os.path.isfile(f):
            exec(compile(ET.parse(f).getroot().find("text").text, f, "exec"), {"__name__": "__lym__"}); break
out = globals().get("out") or os.environ["OUT"]
ly = pya.Layout(); ly.dbu = 0.001
top = ly.create_cell("ONEFET")
c = ly.create_cell("nfet_01v8", "SKY130_FA", {"w": 1.0, "l": 0.15, "nf": 2, "gate": 1, "sd_met1": True, "tap": 1})
top.insert(pya.CellInstArray(c.cell_index(), pya.Trans()))
m1, m1l, li, lil = (ly.layer(*x) for x in ((68, 20), (68, 5), (67, 20), (67, 5)))
def boxes(l): return [p.bbox() for p in pya.Region(c.begin_shapes_rec(l)).merged().each()]
tap, s1, d, s2 = sorted(boxes(m1), key=lambda b: b.left)
for b in (tap, s1, s2): top.shapes(m1).insert(pya.Box(b.left, -600, b.right, b.top))
top.shapes(m1).insert(pya.Box(tap.left, -800, s2.right, -500))
g = max(boxes(li), key=lambda b: b.top)
for l, t, x, y in ((m1l, "S", s1.center().x, -650), (m1l, "D", d.center().x, d.center().y), (lil, "G", g.center().x, g.center().y)):
    top.shapes(l).insert(pya.Text(t, pya.Trans(x, y)))
ly.write(os.path.join(out, "ONEFET.gds"))
open(os.path.join(out, "ONEFET.spice"), "w").write(".subckt ONEFET D G S\nXM1 D G S S sky130_fd_pr__nfet_01v8 L=0.15 W=2 nf=2\n.ends\n")
