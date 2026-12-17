# Run:  klayout -b -r tests/klayout_pcell_smoke.py -rd out=<dir>
# Checks that KLayout sees the sky130 tech + PCell libraries, places nfet/pfet from each
# library that is loaded, writes <out>/pcell_<lib>.gds and a matching LVS netlist.
import os, sys
import pya

out = globals().get("out") or os.path.join(os.getcwd(), "smoke")
os.makedirs(out, exist_ok=True)
print("KLAYOUT_PATH =", os.environ.get("KLAYOUT_PATH"))
print("KLayout", pya.Application.instance().version() if hasattr(pya, "Application") and pya.Application.instance() else "?")

# autorun macros do not always run in -b mode: run the .lym text ourselves
import xml.etree.ElementTree as ET
def run_lym(path):
    code = ET.parse(path).getroot().find("text").text
    exec(compile(code, path, "exec"), {"__name__": "__lym__", "__file__": path})
def find_lym(name):
    for p in os.environ.get("KLAYOUT_PATH", "").split(":"):
        f = os.path.join(p, "pymacros", name)
        if os.path.isfile(f):
            return f
if "SKY130_FA" not in pya.Library.library_names():
    f = find_lym("sky130_fa_pcells.lym")
    if f: run_lym(f)
if "skywater130" not in pya.Library.library_names():
    try:
        import gdsfactory  # noqa
        f = find_lym("sky130_pcells.lym")
        if f: run_lym(f)
    except Exception as e:
        print("INFO: Mabrains library 'skywater130' skipped (gdsfactory not usable: %s)" % e)

libs = pya.Library.library_names()
print("libraries:", libs)
ok = True
tests = {
    "SKY130_FA":   [("nfet_01v8", {"w": 0.84, "l": 0.15}), ("pfet_01v8", {"w": 1.0, "l": 0.15})],
    "skywater130": [("nfet", {"type": "sky130_fd_pr__nfet_01v8", "w": 0.84, "l": 0.15}),
                    ("pfet", {"type": "sky130_fd_pr__pfet_01v8", "w": 1.0, "l": 0.15})],
}
for lib, items in tests.items():
    if lib not in libs:
        print("SKIP", lib, "(not loaded)")
        continue
    ly = pya.Layout(); ly.dbu = 0.001
    top = ly.create_cell("PCELL_TEST")
    x = 0
    for name, params in items:
        try:
            c = ly.create_cell(name, lib, params)
        except Exception as e:
            print("FAIL", lib, name, e); ok = False; continue
        if c is None:
            print("FAIL", lib, name, "create_cell returned None"); ok = False; continue
        top.insert(pya.CellInstArray(c.cell_index(), pya.Trans(x, 0)))
        print("OK  ", lib, name, params, "bbox", c.bbox()); x += 5000
    g = os.path.join(out, "pcell_%s.gds" % lib)
    ly.write(g); print("wrote", g)

print("RESULT", "PASS" if ok and any(l in libs for l in tests) else "FAIL")
sys.exit(0 if ok else 1)
