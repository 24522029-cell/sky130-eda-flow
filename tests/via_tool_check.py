# klayout -b -r via_tool_check.py : every sky130 via must be offered exactly once to KLayout's via tool (keys O, U, L).
import os
import sys
import xml.etree.ElementTree as ET

import pya

WANT = {"PCON": ((66, 20), (67, 20)), "MCON": ((67, 20), (68, 20)), "VIA1": ((68, 20), (69, 20)),
        "VIA2": ((69, 20), (70, 20)), "VIA3": ((70, 20), (71, 20)), "VIA4": ((71, 20), (72, 20))}
if not hasattr(pya, "ViaType"):
    print("this KLayout has no via tool (needs 0.30.4 or newer): %s" % pya.__version__)
    sys.exit(1)
# batch mode does not run the library macros by itself
here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "klayout", "sky130_fa", "pymacros")
for n in ("sky130_fa_pcells", "sky130_via_pcells"):
    f = os.path.join(here, n + ".lym")
    exec(compile(ET.parse(f).getroot().find("text").text, f, "exec"), {"__name__": "__lym__"})
got = []
for lib_name in ("SKY130_FA", "SKY130_VIA"):
    lib = pya.Library.library_by_name(lib_name)
    if lib is None:
        print("library %s could not be loaded" % lib_name)
        sys.exit(1)
    for p in lib.layout().pcell_names():
        d = lib.layout().pcell_declaration(p)
        for t in (d.via_types() if type(d).__name__ in ("via_auto", "sky130_via") else []):
            got.append((t.name, ((t.bottom.layer, t.bottom.datatype), (t.top.layer, t.top.datatype))))
ok = sorted(got) == sorted(WANT.items())
print("via types: %s -> %s" % (" ".join(sorted(n for n, _ in got)), "OK" if ok else "WRONG"))
sys.exit(0 if ok else 1)
