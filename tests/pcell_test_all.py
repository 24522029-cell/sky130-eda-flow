# Test every PCell in the sky130 libraries and write a report.
#   klayout -b -r tests/pcell_test_all.py -rd out=<dir> [-rd drc=1] [-rd drc_max=40]
# Also runs under plain python with the pip 'klayout' module (no DRC deck there).
# Per case: create (default params + sweeps) -> geometry sanity -> 5 nm grid check -> optional DRC.
# Outputs: <out>/report.md, <out>/results.csv, <out>/<lib>_<pcell>.gds (+ _drc.lyrdb when drc=1)
import os, sys, csv, time, shutil, subprocess, traceback, itertools
import xml.etree.ElementTree as ET
import pya

G = globals()
out = G.get("out") or os.path.join(os.getcwd(), "pcell_report")
do_drc = str(G.get("drc", "0")) in ("1", "true", "True")
drc_max = int(G.get("drc_max", 300))      # total cap
drc_per = int(G.get("drc_per", 6))        # DRC cases per PCell, spread evenly over its sweep
os.makedirs(out, exist_ok=True)
KP = os.environ.get("KLAYOUT_PATH", "")

def _run_lym(path):
    code = ET.parse(path).getroot().find("text").text
    exec(compile(code, path, "exec"), {"__name__": "__lym__", "__file__": path})
def _find(rel):
    for p in KP.split(":"):
        f = os.path.join(p, rel)
        if p and os.path.isfile(f):
            return f
notes = []
if "SKY130_FA" not in pya.Library.library_names():
    f = _find("pymacros/sky130_fa_pcells.lym")
    if f: _run_lym(f)
if "skywater130" not in pya.Library.library_names():
    try:
        import gdsfactory  # noqa
        f = _find("pymacros/sky130_pcells.lym")
        if f: _run_lym(f)
    except Exception as e:
        notes.append("Mabrains library 'skywater130' not tested: gdsfactory not usable (%s)" % e)
if "SKY130_VIA" not in pya.Library.library_names():
    f = _find("pymacros/sky130_via_pcells.lym")
    if f: _run_lym(f)
LIBS = [l for l in ("SKY130_FA", "SKY130_VIA", "skywater130") if l in pya.Library.library_names()]

def sweep_cases(lib, name, decl):
    """(label, params) list: defaults + sweeps for FET-like cells + a few option variants."""
    names = [p.name for p in decl.get_parameters()]
    cases = [("default", {})]
    if "fet" in name.lower() and "w" in names and "l" in names:
        typ = {}
        if lib == "skywater130" and "type" in names:
            typ = {"type": "sky130_fd_pr__%s_01v8" % ("nfet" if name == "nfet" else "pfet")}
        for w, l, nf in itertools.product((0.42, 0.84, 1.0, 2.0), (0.15, 0.30), (1, 2, 4)):
            p = dict(typ, w=w, l=l)
            if "nf" in names: p["nf"] = nf
            elif nf != 1: continue
            cases.append(("w%g_l%g_nf%d" % (w, l, nf), p))
        if lib == "SKY130_FA":
            cases += [("gate_top_sd_m1_tap3", {"w": 0.84, "l": 0.15, "gate": 1, "sd_met1": True, "tap": 3}),
                      ("gate_bot_nf2",        {"w": 1.0, "l": 0.15, "nf": 2, "gate": 2}),
                      ("gate_none",           {"w": 0.84, "l": 0.15, "gate": 0})]
    if lib == "SKY130_VIA":
        if name in ("mcon", "via", "via2", "via3", "via4"):
            cases += [("%dx%d" % (a, b), {"nx": a, "ny": b}) for a, b in ((1, 1), (2, 2), (3, 1), (4, 3))]
        elif name.startswith("licon_"):
            cases += [("%dx%d_m1%s" % (a, b, "on" if m else "off"), {"nx": a, "ny": b, "met1": m}) for a, b, m in ((1, 1, False), (1, 1, True), (2, 3, False), (3, 2, True))]
        elif name == "via_stack":
            M = ["li1", "met1", "met2", "met3", "met4", "met5"]
            for i, j in ((0, 1), (0, 2), (0, 3), (0, 5), (1, 2), (1, 4), (2, 4), (3, 5), (4, 5)):
                cases.append(("%s_%s" % (M[i], M[j]), {"bottom": M[i], "top": M[j]}))
                cases.append(("%s_%s_2x1um" % (M[i], M[j]), {"bottom": M[i], "top": M[j], "w": 2.0, "h": 1.0}))
        elif name == "via_auto":
            cases += [(v, {"via": v, "w_bottom": 0.9, "h_bottom": 0.9, "w_top": 1.1, "h_top": 1.1}) for v in ("MCON", "VIA1", "VIA2", "VIA3", "VIA4")]
    return cases

def geometry(ly, cell):
    layers, tot, offgrid = {}, 0, 0
    for li in ly.layer_indexes():
        info = ly.get_info(li)
        r = pya.Region(cell.begin_shapes_rec(li))
        n = r.count()
        if not n: continue
        layers["%d/%d" % (info.layer, info.datatype)] = n; tot += n
        for poly in r.each():
            for pt in poly.each_point_hull():
                if pt.x % 5 or pt.y % 5: offgrid += 1
    bb = cell.dbbox()
    return layers, tot, offgrid, bb

def drc_count(gds, top, tag):
    deck = _find("drc/sky130A_mr.drc")
    exe = shutil.which("klayout")
    if not deck or not exe: return None, "no klayout binary or deck"
    rdb = os.path.join(out, tag + "_drc.lyrdb")
    cmd = [exe, "-b", "-r", deck, "-rd", "input=" + gds, "-rd", "top_cell=" + top, "-rd", "report=" + rdb,
           "-rd", "feol=true", "-rd", "beol=true", "-rd", "thr=2"]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    except Exception as e:
        return None, str(e)
    if not os.path.isfile(rdb): return None, "no report (rc=%s) %s" % (p.returncode, p.stderr[-200:])
    cats = {}
    for it in ET.parse(rdb).getroot().iter("item"):
        c = (it.findtext("category") or "?").strip("'\" ")
        cats[c] = cats.get(c, 0) + 1
    return cats, ""

rows, t0, drc_done = [], time.time(), 0
control = None   # negative control result
if do_drc:
    # Negative control: met1 0.10 um wide (min 0.14) and poly 0.10 wide (min 0.15) MUST be flagged
    lyc = pya.Layout(); lyc.dbu = 0.001; tc = lyc.create_cell("DUT")
    tc.shapes(lyc.layer(68, 20)).insert(pya.Box(0, 0, 100, 2000))
    tc.shapes(lyc.layer(66, 20)).insert(pya.Box(1000, 0, 1100, 2000))
    gc = os.path.join(out, "control_bad.gds"); lyc.write(gc)
    cc, why = drc_count(gc, "DUT", "control_bad")
    control = ("OK (%d violations: %s)" % (sum(cc.values()), ", ".join(sorted(cc)[:4]))) if cc else ("FAILED - deck reported nothing (%s)" % (why or "0 violations"))
    if not cc: notes.append("DRC NEGATIVE CONTROL FAILED: the deck did not flag a 0.10 um met1/poly. DRC results below are NOT trustworthy.")
for lib in LIBS:
    L = pya.Library.library_by_name(lib)
    for name in sorted(L.layout().pcell_names()):
        decl = L.layout().pcell_declaration(name)
        ly = pya.Layout(); ly.dbu = 0.001
        top = ly.create_cell("T_%s_%s" % (lib, name))
        x = 0
        all_cases = sweep_cases(lib, name, decl)
        step = max(1, len(all_cases) // drc_per)
        drc_pick = set(range(0, len(all_cases), step))
        for idx, (label, params) in enumerate(all_cases):
            r = dict(lib=lib, pcell=name, case=label, params=str(params), status="PASS", detail="",
                     w_um="", h_um="", shapes="", layers="", offgrid="", drc="", drc_detail="")
            try:
                c = ly.create_cell(name, lib, params)
                if c is None: raise RuntimeError("create_cell returned None")
                layers, tot, off, bb = geometry(ly, c)
                r.update(w_um="%.3f" % bb.width(), h_um="%.3f" % bb.height(), shapes=tot,
                         layers=" ".join("%s:%d" % kv for kv in sorted(layers.items())), offgrid=off)
                if tot == 0 or bb.empty(): r["status"], r["detail"] = "FAIL", "empty layout"
                elif off: r["status"], r["detail"] = "WARN", "%d off-grid (5 nm) points" % off
                bw = max(bb.width(), 1.0)
                top.insert(pya.CellInstArray(c.cell_index(), pya.Trans(x - int(bb.left * 1000), -int(bb.bottom * 1000))))
                x += int(bw * 1000) + 5000
                if do_drc and drc_done < drc_max and tot and idx in drc_pick:       # one clean top per case
                    ly1 = pya.Layout(); ly1.dbu = 0.001
                    t1 = ly1.create_cell("DUT"); c1 = ly1.create_cell(name, lib, params)
                    t1.insert(pya.CellInstArray(c1.cell_index(), pya.Trans(0, 0)))
                    tag = "%s_%s_%s" % (lib, name, label); g1 = os.path.join(out, tag + ".gds"); ly1.write(g1)
                    cats, why = drc_count(g1, "DUT", tag); drc_done += 1
                    if cats is None:
                        r["drc"], r["drc_detail"] = "n/a", why
                        if r["status"] == "PASS": r["status"] = "DRC?"     # DRC did not run: not a pass
                    else:
                        r["drc"] = sum(cats.values()); r["drc_detail"] = ", ".join("%s:%d" % kv for kv in sorted(cats.items()))
                        if r["drc"] and r["status"] == "PASS": r["status"] = "DRC"
            except Exception as e:
                r["status"], r["detail"] = "FAIL", "%s: %s" % (type(e).__name__, str(e).splitlines()[0][:160] if str(e) else "")
            rows.append(r)
        ly.write(os.path.join(out, "%s_%s.gds" % (lib, name)))

# ---- outputs ----
cols = ["lib", "pcell", "case", "status", "detail", "w_um", "h_um", "shapes", "offgrid", "drc", "drc_detail", "layers", "params"]
with open(os.path.join(out, "results.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); [w.writerow({k: r[k] for k in cols}) for r in rows]
from collections import OrderedDict
summ = OrderedDict()
for r in rows:
    s = summ.setdefault((r["lib"], r["pcell"]), {"PASS": 0, "WARN": 0, "FAIL": 0, "DRC": 0, "DRC?": 0, "n": 0, "first_fail": ""})
    s[r["status"]] += 1; s["n"] += 1
    if r["status"] == "FAIL" and not s["first_fail"]: s["first_fail"] = r["case"] + ": " + r["detail"]
md = ["# sky130 PCell test report", "", "Generated %s, %.1f s, KLAYOUT_PATH=`%s`" % (time.strftime("%Y-%m-%d %H:%M"), time.time() - t0, KP), ""]
md += ["Libraries tested: %s" % (", ".join(LIBS) or "none"), ""] + ["- NOTE: " + n for n in notes] + [""]
ran = sum(1 for r in rows if r["drc"] not in ("", "n/a"))
md += ["DRC: %s" % ("on, sky130A_mr.drc feol+beol, ran on %d of %d cases (%d per PCell, cap %d); negative control: %s" % (ran, len(rows), drc_per, drc_max, control) if do_drc else "off (run with -rd drc=1)"), ""]
md += ["| lib | pcell | cases | PASS | WARN | DRC viol. | DRC not run | FAIL | first failure |", "|---|---|---|---|---|---|---|---|---|"]
for (lib, name), s in summ.items():
    md.append("| %s | %s | %d | %d | %d | %d | %d | %d | %s |" % (lib, name, s["n"], s["PASS"], s["WARN"], s["DRC"], s["DRC?"], s["FAIL"], s["first_fail"].replace("|", "/")))
bad = [r for r in rows if r["status"] != "PASS"]
if bad:
    md += ["", "## Non-passing cases", "", "| lib | pcell | case | status | detail |", "|---|---|---|---|---|"]
    md += ["| %s | %s | %s | %s | %s |" % (r["lib"], r["pcell"], r["case"], r["status"], (r["detail"] or r["drc_detail"]).replace("|", "/")) for r in bad[:200]]
tot = len(rows); npass = sum(r["status"] == "PASS" for r in rows)
md += ["", "**Total: %d cases, %d PASS, %d not PASS.** Details: results.csv" % (tot, npass, tot - npass)]
open(os.path.join(out, "report.md"), "w").write("\n".join(md) + "\n")
print("\n".join(md[:8 + len(summ) + 8]))
print("REPORT", os.path.join(out, "report.md"))
sys.exit(0 if not any(r["status"] in ("FAIL", "DRC?") for r in rows) and not (do_drc and not control.startswith("OK")) else 1)
