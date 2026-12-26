#!/usr/bin/env python3
"""Wrap klayout/src/<name>.py into klayout/sky130_fa/pymacros/<name>.lym (XML-escaped, autorun, python)."""
import sys, os
from xml.sax.saxutils import escape
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for name, desc in (("sky130_fa_pcells", "SKY130_FA PCells (nfet_01v8, pfet_01v8, via) - pure pya"),
                   ("sky130_via_pcells", "SKY130_VIA: routing vias, stacks, device contacts (pure pya)")):
    src = open(os.path.join(root, "klayout", "src", name + ".py")).read()
    lym = ('<?xml version="1.0" encoding="utf-8"?>\n<klayout-macro>\n <description>%s</description>\n <version/>\n'
           ' <category>pymacros</category>\n <prolog/>\n <epilog/>\n <doc/>\n <autorun>true</autorun>\n'
           ' <autorun-early>false</autorun-early>\n <shortcut/>\n <show-in-menu>false</show-in-menu>\n <group-name/>\n'
           ' <menu-path/>\n <interpreter>python</interpreter>\n <dsl-interpreter-name/>\n <text>%s</text>\n</klayout-macro>\n') % (escape(desc), escape(src))
    out = os.path.join(root, "klayout", "sky130_fa", "pymacros", name + ".lym")
    open(out, "w").write(lym); print("wrote", out)
