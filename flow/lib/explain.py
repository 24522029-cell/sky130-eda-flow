#!/usr/bin/env python3
"""Turn the raw DRC / LVS reports into a short readable summary. Used by check_cell.

  explain.py drc-klayout <report.lyrdb> <top> <out.txt>
  explain.py drc-magic   <magic_drc_raw.txt> <out.txt>
  explain.py lvs-netgen  <lvs_netgen.out> <scale um per unit or -> <out.txt>
  explain.py wrap        <schematic.spice> <top> <pex.spice> <out.spice>
The first printed line is the verdict (PASS ..., FAIL ..., ERROR ...), the next lines are details.
"""
import os, re, sys
import xml.etree.ElementTree as ET
from collections import OrderedDict
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import simlib as S

SHOW = 5      # positions printed per rule; the .txt file has all of them


def near(p, lst):
    return any(abs(p[0] - q[0]) < .01 and abs(p[1] - q[1]) < .01 for q in lst)


def report(out, verdict, blocks):
    """blocks: [(headline, [positions])]"""
    with open(out, "w", encoding="utf-8") as f:
        for h, pos in blocks:
            f.write(h + "\n" + "".join("    at (%.3f, %.3f) um\n" % p for p in pos))
    print(verdict)
    for h, pos in blocks[:10]:
        print(h)
        for p in pos[:SHOW]:
            print("    at (%.3f, %.3f) um" % p)
        if len(pos) > SHOW:
            print("    ... %d more in %s" % (len(pos) - SHOW, os.path.basename(out)))
    if len(blocks) > 10:
        print("... %d more rule(s) in %s" % (len(blocks) - 10, os.path.basename(out)))


def drc_klayout(lyrdb, top, out):
    root = ET.parse(lyrdb).getroot()
    desc = {}
    for c in root.iter("category"):
        if c.find("name") is not None:
            desc[c.find("name").text.strip("'")] = (c.findtext("description") or "").strip()
    cnt, pos = OrderedDict(), {}
    for i in root.find("items") if root.find("items") is not None else []:
        rule, cell = i.findtext("category").strip("'"), i.findtext("cell")
        cnt[rule] = cnt.get(rule, 0) + 1
        xy = [(float(a), float(b)) for v in i.iter("value") for a, b in re.findall(r"(-?[\d.]+(?:e-?\d+)?),(-?[\d.]+(?:e-?\d+)?)", v.text or "")]
        if xy and cell == top:      # items of sub-cells use the coordinates of that sub-cell
            p = tuple(round((min(k) + max(k)) / 2, 3) for k in zip(*xy))
            if not near(p, pos.setdefault(rule, [])):
                pos[rule].append(p)
    n = sum(cnt.values())
    if not n:
        open(out, "w").close(); print("PASS (0 errors)"); return
    blocks = []
    for r, k in sorted(cnt.items(), key=lambda x: -x[1]):
        d = re.sub(r"^%s\s*:\s*" % re.escape(r), "", desc.get(r, ""))
        blocks.append(("%s: %d   %s" % (r, k, d), pos.get(r, [])))
    report(out, "FAIL (%d errors, see %s)" % (n, os.path.basename(out)), blocks)


def drc_magic(raw, out):
    n, blocks = None, []
    for l in open(raw, encoding="utf-8", errors="replace"):
        w = l.rstrip("\n").split("\t")
        if w[0] == "TOTAL":
            n = int(w[1])
        elif w[0] == "RULE":
            blocks.append([w[1], [], 0])
        elif w[0] == "BOX" and blocks:
            a = [float(x) for x in w[1:5]]
            p = (round((a[0] + a[2]) / 2, 3), round((a[1] + a[3]) / 2, 3))
            blocks[-1][2] += 1
            if not near(p, blocks[-1][1]):
                blocks[-1][1].append(p)
    if n is None:
        print("ERROR (see magic.log)"); return
    if n == 0 and not blocks:
        open(out, "w").close(); print("PASS (0 errors)"); return
    report(out, "FAIL (%d errors, see %s)" % (n, os.path.basename(out)), [("%s : %d place(s)" % (r, k), p) for r, p, k in blocks])


def lvs_netgen(path, scale, out):
    txt = open(path, encoding="utf-8", errors="replace").read()
    fin = re.search(r"Final result:\s*(.*)", txt, re.S)
    if not fin:
        print("ERROR (no final result, see lvs_netgen.log)"); return
    fin = fin.group(1)
    top = txt[txt.rfind("Subcircuit summary:"):]
    rows = [[c.strip() for c in l.split("|", 1)] for l in top.splitlines() if "|" in l and not l.startswith("---")]
    um = lambda name: ""
    if scale != "-":
        def um(name):
            m = re.match(r"(a|m\d|li|w|via\d?)_(n?\d+)_(n?\d+)#$", name)
            if not m:
                return ""
            x, y = (float(v.replace("n", "-")) * float(scale) for v in m.group(2, 3))
            layer = {"a": "diffusion", "w": "well", "li": "li1"}.get(m.group(1), m.group(1).replace("m", "met"))
            return "%s near (%.3f, %.3f) um" % (layer, x, y)
    cut = lambda x: re.sub(r"\s*\*\*Mismatch\*\*", "", x).strip()
    det, hint, left, pins = [], [], [], []
    num = {}
    for a, b in rows:
        m, k = re.match(r"Number of (devices|nets):\s*(\d+)", a), re.match(r"Number of (devices|nets):\s*(\d+)", b)
        if m and k:
            num[m.group(1)] = (int(m.group(2)), int(k.group(2)))
            if m.group(2) != k.group(2):
                det.append("Number of %s: layout %s, schematic %s" % (m.group(1), m.group(2), k.group(2)))
        elif b == "(no matching element)":
            det.append("Device only in the layout: " + a)
        elif a == "(no matching element)":
            det.append("Device only in the schematic: " + b)
        elif b == "(no matching net)":
            n = a.replace("Net:", "").strip(); left.append(n)
            det.append("Net only in the layout: %s%s" % (n, " = " + um(n) if um(n) else ""))
        elif a == "(no matching net)":
            det.append("Net only in the schematic: " + b.replace("Net:", "").strip())
        elif a.startswith("(no pin, node is"):
            n = a[len("(no pin, node is"):].strip(" )")
            pins.append((cut(b), n))
        elif b == "(no matching pin)":
            det.append("Layout label without a schematic pin: " + cut(a))
        elif "**Mismatch**" in b and not m and not re.search(r"\(\d+\)", b):
            det.append("Pin %s of the schematic sits on the net labelled %s in the layout" % (cut(b), cut(a)))
    prop = re.findall(r"^(\S+ vs\. \S+):\s*\n((?:[ \t]+\S+ circuit1:.*\n)+)", top, re.M)
    for dev, vals in prop:
        for p, x, y in re.findall(r"(\S+) circuit1:\s*(\S+)\s+circuit2:\s*(\S+)", vals):
            det.append("%s  %s: layout %s, schematic %s" % (dev.split(" vs. ")[1], p, x, y))
    dn, nn = num.get("devices", (0, 0)), num.get("nets", (0, 0))
    for p, n in pins:
        if "#" in n or n == "":
            det.append("Schematic pin %s has no label in the layout%s" % (p, " (net %s = %s)" % (n, um(n)) if um(n) else ""))
        elif dn[0] == dn[1] and nn[0] < nn[1]:
            det.append("Pin %s is on the same net as %s in the layout" % (p, n))
        else:
            det.append("Schematic pin %s was not found in the layout" % p)
    ok = fin.startswith("Circuits match uniquely") and "roperty errors" not in fin and "port errors" not in fin
    if ok:
        verdict = "PASS (Circuits match uniquely)"
    elif fin.startswith("Circuits match uniquely") and "roperty errors" in fin:
        verdict = "FAIL (connections match, W/L or another property differs)"
        hint.append("Fix the W/L/nf of the device in the PCell or in the schematic. PCell W is per finger, xschem W is the total.")
    elif "failed pin matching" in fin or "port errors" in fin:
        verdict = "FAIL (circuit matches, pins do not)"
        hint.append("Check the pin labels: same text as the schematic pin, on the .label layer of the wire, touching the wire.")
    else:
        verdict = "FAIL (netlists do not match)"
        if any(x.startswith("Device only") for x in det) or dn[0] != dn[1]:
            hint.append("Fix the devices first: missing PCell, or symbol and PCell of different type (01v8 / lvt / hvt / 5V).")
        elif nn[0] > nn[1]:
            hint.append("More nets in the layout: something is OPEN. Check mcon/via and gaps in the wires of the net above.")
        elif nn[0] < nn[1]:
            hint.append("Fewer nets in the layout: two nets are SHORTED. Look for shapes of the same layer that touch.")
        else:
            hint.append("Same counts, wrong connections: two wires go to the wrong terminal.")
        if any(x.startswith("w_") for x in left):
            hint.append("The open net is an nwell: its body contact (licon_ntap) is missing or not connected to the supply.")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join([verdict] + det + ["HINT: " + h for h in hint]) + "\n")
    print(verdict)
    if not ok:
        print("\n".join(det[:14] + (["... more in " + os.path.basename(out)] if len(det) > 14 else []) + ["HINT: " + h for h in hint]))


def main():
    a = sys.argv[1:]
    if a[0] == "drc-klayout":
        drc_klayout(*a[1:4])
    elif a[0] == "drc-magic":
        drc_magic(*a[1:3])
    elif a[0] == "lvs-netgen":
        lvs_netgen(*a[1:4])
    elif a[0] == "wrap":
        for l in S.pex_wrapper(S.subckt_ports(a[1], a[2]), a[2], a[3], a[4]):
            print(l)


main()
