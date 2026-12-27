"""Shared helpers of the sim_* commands: read .subckt, run ngspice over PVT points, draw charts, write logs."""
import datetime, os, re, signal, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

if hasattr(signal, "SIGPIPE"):
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)      # allow piping into head, less

CORNERS = ["tt", "ss", "ff", "sf", "fs"]
NUM = r"[-+]?[0-9.]+(?:[eE][-+]?[0-9]+)?"


def die(msg):
    sys.exit("ERROR: " + msg)


def model_lib():
    root = os.environ.get("PDK_ROOT") or os.path.expanduser("~/eda_tools/pdk/share/pdk")
    p = os.path.join(root, "sky130A/libs.tech/combined/sky130.lib.spice")
    if not os.path.isfile(p):
        die("model library not found: %s (did you 'source env/sky130.env'?)" % p)
    return p


def read_conf(path):
    """Read a .conf file (NAME=value) into a dict with absolute paths."""
    if not os.path.isfile(path):
        die("file not found: " + path)
    d, base = {}, os.path.dirname(os.path.abspath(path))
    for line in open(path, encoding="utf-8"):
        m = re.match(r"\s*([A-Z_]+)=([^#]*)", line)
        if m:
            d[m.group(1)] = m.group(2).strip().strip("\"'")
    for k in ("SCH", "TB", "LOGIC", "GDS"):
        if d.get(k):
            d[k] = os.path.normpath(os.path.join(base, os.path.expanduser(d[k])))
    d["DIR"] = base
    return d


def subckt_ports(netlist, cell):
    if not netlist or not os.path.isfile(netlist):
        die("netlist not found: %s" % netlist)
    txt = re.sub(r"\n\+", " ", open(netlist, encoding="utf-8", errors="replace").read())
    names = []
    for m in re.finditer(r"^\s*\.subckt\s+(\S+)[ \t]*(.*)$", txt, re.M | re.I):
        names.append(m.group(1))
        if m.group(1).lower() == cell.lower():
            return [p for p in m.group(2).split() if "=" not in p]
    die("%s has no '.subckt %s' (found: %s)" % (netlist, cell, ", ".join(names) or "no .subckt at all"))


def pex_wrapper(ports, top, pex, out):
    """Write .subckt <top> <ports> that calls the netlist extracted by magic, pins matched by name. Returns messages."""
    txt = re.sub(r"\n\+", " ", open(pex, encoding="utf-8", errors="replace").read())
    subs = re.findall(r"^\s*\.subckt\s+(\S+)[ \t]*(.*)$", txt, re.M | re.I)
    if not subs:
        die("no .subckt in " + pex)
    pname, pports = subs[-1][0], subs[-1][1].split()
    low = {p.lower(): p for p in ports}
    extra = [p for p in pports if p.lower() not in low]
    miss = [p for p in ports if p.lower() not in {q.lower() for q in pports}]
    with open(out, "w", encoding="utf-8") as f:
        f.write("* post-layout netlist of %s, extracted cell %s\n.include %s\n" % (top, pname, os.path.abspath(pex)))
        f.write(".subckt %s %s\nXpex %s %s\n.ends\n" % (top, " ".join(ports), " ".join(low.get(p.lower(), "0") for p in pports), pname))
    msg = []
    if extra:
        msg.append("Pins only in the layout (tied to 0): " + " ".join(extra))
    if miss:
        msg.append("WARNING: schematic pins missing in the layout: " + " ".join(miss))
    return msg


def pick_netlist(conf, view, override=None):
    """view: pre = schematic; c / rc = post-layout, produced by run_pex or check_cell."""
    if override:
        return os.path.abspath(override)
    if view == "pre":
        return conf.get("SCH")
    name = conf["NAME"]
    p = os.path.join(conf["DIR"], conf.get("OUT") or "results/" + name, "dut_post_%s.spice" % view)
    if not os.path.isfile(p):
        die("%s not found: run run_pex first" % p)
    return p


def run_ngspice(deck, tag, keep):
    f = os.path.join(keep, tag + ".cir")
    open(f, "w", encoding="utf-8").write(deck)
    try:
        r = subprocess.run(["ngspice", "-b", f], cwd=keep, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=900)
    except FileNotFoundError:
        die("ngspice is not installed")
    except subprocess.TimeoutExpired:
        r = None
    log = r.stdout.decode("utf-8", "replace") if r else "TIMEOUT"
    open(os.path.join(keep, tag + ".log"), "w", encoding="utf-8").write(log)
    res = {}
    for m in re.finditer(r"^\s*([A-Za-z_]\w*)\s*=\s*(%s)(?=\s|$)" % NUM, log, re.M):
        res.setdefault(m.group(1).lower(), float(m.group(2)))
    return res


def expand(text, what="list"):
    """'1,2,3' or 'start:stop:step' (end point included), can be mixed: '1:3:0.5,4' -> list of numbers."""
    out = []
    try:
        for w in str(text).replace(" ", "").split(","):
            p = [float(x) for x in w.split(":")]
            if len(p) == 1:
                out += p
            elif len(p) == 3 and p[2] > 0 and p[1] >= p[0]:
                out += [round(p[0] + k * p[2], 9) for k in range(int((p[1] - p[0]) / p[2] + 1e-6) + 1)]
            else:
                raise ValueError
    except ValueError:
        die("%s is not valid: %s (use 1,2,3 or start:stop:step)" % (what, text))
    if len(out) > 500:
        die("%s is too long (%d points)" % (what, len(out)))
    return list(dict.fromkeys(out))


def points(corners, volts, temps):
    return [(c, float(v), float(t)) for c in corners for v in volts for t in temps]


def run_all(fn, pts, jobs):
    with ThreadPoolExecutor(max_workers=jobs) as ex:
        return list(ex.map(lambda p: fn(*p), pts))


def add_pvt_args(ap, pvt_default):
    ap.add_argument("-c", "--corner", help="process corners, comma separated (tt,ss,ff,sf,fs)")
    ap.add_argument("-v", "--vdd", help="supply voltages, e.g. 1.62,1.8,1.98 or 1.6:2.0:0.1")
    ap.add_argument("-t", "--temp", help="temperatures, e.g. -40,27,125 (write -t=-40,27,125)")
    ap.add_argument("--view", choices=["pre", "c", "rc"], default="pre",
                    help="pre: schematic (default); c / rc: post-layout, run run_pex first")
    ap.add_argument("-s", "--netlist", help="use this netlist instead of the one in the .conf")
    ap.add_argument("-j", "--jobs", type=int, default=max(1, (os.cpu_count() or 2) // 2))
    ap.set_defaults(pvt_default=pvt_default)


def pvt_lists(a, full):
    c = a.corner.split(",") if a.corner else (CORNERS if full else ["tt"])
    bad = [x for x in c if x not in CORNERS]
    if bad:
        die("unknown corner: " + ",".join(bad))
    v = expand(a.vdd, "--vdd") if a.vdd else ([1.62, 1.8, 1.98] if full else [1.8])
    t = expand(a.temp, "--temp") if a.temp else ([-40, 27, 125] if full else [27])
    return c, v, t


def workdir(conf, kind, view):
    d = os.path.join(conf["DIR"], "results", conf["NAME"] + "_" + kind + "_" + view)
    os.makedirs(d, exist_ok=True)
    return d


def detail(wd):
    """Per-run files (deck, log, waveform), kept apart from the main results."""
    d = os.path.join(wd, "details")
    os.makedirs(d, exist_ok=True)
    return d


def load(path):
    if not path.endswith(".conf") and os.path.isfile(path + ".conf"):
        path += ".conf"
    conf = read_conf(path)
    conf["NAME"] = os.path.splitext(os.path.basename(path))[0]
    if not conf.get("TOP"):
        die("TOP= is missing in " + path)
    return conf


def read_table(path, need_out=True):
    if not path or not os.path.isfile(path):
        die("truth table not found: %s (LOGIC= in the .conf)" % path)
    rows = [l.split("#")[0].strip() for l in open(path, encoding="utf-8")]
    rows = [l for l in rows if l]
    if len(rows) < 2 or any(l.count("|") != 1 for l in rows):
        die("the truth table needs a line of pin names and at least one row, like 'A B | Y'")
    ins, outs = [x.split() for x in rows[0].split("|")]
    tab = []
    for l in rows[1:]:
        i, o = [x.split() for x in l.split("|")]
        if len(i) != len(ins) or len(o) != len(outs) or set(i) - {"0", "1"} or set(o) - {"0", "1", "-"}:
            die("bad row in the truth table: " + l)
        tab.append((i, o))
    if need_out and all(e == "-" for _, o in tab for e in o):
        die("the truth table is not filled in: replace the - in the output columns by 0 or 1 in " + path)
    return ins, outs, tab


def parse_set(text):
    d = {}
    for x in (text or "").split(","):
        if x.strip():
            m = re.fullmatch(r"\s*(\w+)\s*=\s*([01])\s*", x)
            if not m:
                die("--set must look like B=0,C=1")
            d[m.group(1).lower()] = int(m.group(2))
    return d


def choose_path(conf, a_in, a_out, a_set):
    """Pick the measured path: input, output and the level of the other inputs (from the truth table without --set)."""
    ins, outs, tab = read_table(conf.get("LOGIC"), need_out=False)
    pick = lambda n, lst: next((x for x in lst if x.lower() == n.lower()), None) if n else lst[0]
    i, o = pick(a_in, ins), pick(a_out, outs)
    if i is None or o is None:
        die("no such pin. Inputs: %s. Outputs: %s" % (" ".join(ins), " ".join(outs)))
    side, given = [x for x in ins if x != i], parse_set(a_set)
    if set(given) - {x.lower() for x in side}:
        die("--set is only for the other inputs: " + " ".join(side))
    if all(x.lower() in given for x in side):
        return ins, outs, i, o, {x: given[x.lower()] for x in side}
    k, ko, seen = ins.index(i), outs.index(o), {}
    for iv, ov in tab:
        s = tuple(v for j, v in enumerate(iv) if j != k)
        if ov[ko] == "-" or any(x.lower() in given and int(v) != given[x.lower()] for x, v in zip(side, s)):
            continue
        if s in seen and seen[s][0] != iv[k] and seen[s][1] != ov[ko]:
            return ins, outs, i, o, {x: int(v) for x, v in zip(side, s)}
        seen[s] = (iv[k], ov[ko])
    die("found no level of %s that makes %s follow %s. Fill in the truth table, or use --set, e.g. --set %s"
        % (" ".join(side), o, i, ",".join(x + "=1" for x in side)))


def pin_nodes(conf, ports, ins, outs):
    """Testbench net of every pin; stops if the pins do not match."""
    vdd, vss = conf.get("VDD") or "VDD", conf.get("VSS") or "VSS"
    node = {x.lower(): "n_" + x.lower() for x in ins + outs}
    node.update({vdd.lower(): "n_vdd", vss.lower(): "0"})
    if set(node) != {p.lower() for p in ports}:
        die("pins do not match. Netlist: %s. Truth table + supplies: %s" % (" ".join(ports), " ".join(ins + outs + [vdd, vss])))
    return node


def dut_line(name, ports, node, cell):
    return "%s %s %s" % (name, " ".join(node[p.lower()] for p in ports), cell)


def read_xy(path):
    """Read an ngspice wrdata file: x y"""
    out = []
    try:
        for l in open(path):
            w = l.split()
            if len(w) >= 2:
                out.append((float(w[0]), float(w[1])))
    except (OSError, ValueError):
        return []
    return out


def cross(xs, ys, level=0.0):
    """First x where y crosses level (linear interpolation), or None."""
    for n in range(1, len(xs)):
        a, b = ys[n - 1] - level, ys[n] - level
        if a == 0:
            return xs[n - 1]
        if a * b <= 0:
            return xs[n - 1] + (xs[n] - xs[n - 1]) * a / (a - b)
    return None


def vtc_metrics(xy, vdd):
    """From Vout(Vin): VM, VIL, VIH, VOL, VOH, NML, NMH, maximum gain."""
    if len(xy) < 10:
        return {}
    x, y = [p[0] for p in xy], [p[1] for p in xy]
    inv = y[0] > y[-1]
    r = {"inv": inv, "voh": max(y[0], y[-1]), "vol": min(y[0], y[-1])}
    if r["voh"] - r["vol"] < 0.5 * vdd:      # the output does not switch
        return r
    r["vm"] = cross(x, [b - a for a, b in xy]) if inv else cross(x, y, vdd / 2)
    g = [abs((y[n + 1] - y[n - 1]) / (x[n + 1] - x[n - 1])) for n in range(1, len(x) - 1)]
    gx = x[1:-1]
    r["gain"] = max(g)
    top = g.index(r["gain"])
    lo = next((n for n in range(top, -1, -1) if g[n] < 1), None)
    hi = next((n for n in range(top, len(g)) if g[n] < 1), None)
    if r["gain"] > 1 and lo is not None and hi is not None:
        r["vil"], r["vih"] = gx[lo], gx[hi]
        r["nml"], r["nmh"] = r["vil"] - r["vol"], r["voh"] - r["vih"]
    return r


# ---------------------------------------------------------------- ngspice charts and logs
class Tee:
    """Print to the screen and to the log file."""
    def __init__(self, path):
        self.f, self.o = open(path, "w", encoding="utf-8"), sys.stdout

    def write(self, x):
        self.o.write(x); self.f.write(x)

    def flush(self):
        self.o.flush(); self.f.flush()


def start_log(wd, kind, conf, net):
    path = os.path.join(wd, kind + ".log")
    sys.stdout = Tee(path)
    print("# %s   %s" % (" ".join([os.path.basename(sys.argv[0])] + sys.argv[1:]), datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    print("# netlist: %s   cell: %s" % (net, conf["TOP"]))
    return path


def log_only(text):
    f = getattr(sys.stdout, "f", None)
    if f:
        f.write(text + "\n")


def log_ngspice(wd, tags):
    """Append the result lines printed by ngspice, with all digits, to the log."""
    log_only("\n===== RAW NGSPICE RESULTS (SI units: V, s, A, W, J) =====")
    for t in tags:
        log_only("\n--- " + t + " ---")
        try:
            for l in open(os.path.join(wd, "details", t + ".log"), encoding="utf-8", errors="replace"):
                if re.match(r"\s*[A-Za-z_]\w*\s*=\s*" + NUM, l) or re.search(r"\berror\b|failed|too small", l, re.I):
                    log_only(l.rstrip())
        except OSError:
            log_only("(no log)")


def write_raw(path, plots):
    """plots: [(x name, [y names], [[x, y...], ...])]; writes an ASCII raw file for ngspice."""
    with open(path, "w") as f:
        for xn, yn, rows in plots:
            f.write("Title: sky130-eda-flow\nDate: -\nPlotname: DC transfer characteristic\nFlags: real\nNo. Variables: %d\nNo. Points: %d\nVariables:\n" % (len(yn) + 1, len(rows)))
            for k, n in enumerate([xn] + yn):
                f.write("\t%d\t%s\tnotype\n" % (k, n))
            f.write("Values:\n")
            for k, r in enumerate(rows):
                f.write(" %d\t%.9e\n" % (k, r[0]) + "".join("\t%.9e\n" % y for y in r[1:]))


def ng_charts(wd, kind, loads, charts):
    """loads: raw files to load. charts: [(name, expression, title, x label, y label, extra)].
    Draws SVG files with the ngspice hardcopy command and writes view_<kind>.cir for interactive windows."""
    head = ["* charts: " + kind, ".control"]
    setup = ["set hcopydevtype=svg", "set svg_intopts=( 1000 620 16 0 1 2 0 )", "setcs svg_stropts=( white Arial Arial )",
             "set color0=white", "set color1=black"]
    cmds = lambda verb: ["%s %s xlabel '%s' ylabel '%s' title '%s' %s" % (verb % c[0] if "%s" in verb else verb, c[1], c[3], c[4], c[2], c[5]) for c in charts]
    ld = ["load " + x for x in loads]
    draw = os.path.join(detail(wd), "draw_%s.cir" % kind)
    open(draw, "w").write("\n".join(head + setup + ld + cmds("hardcopy %s.svg") + [".endc", ".end"]) + "\n")
    open(os.path.join(wd, "view_%s.cir" % kind), "w").write("\n".join(head + ["set color0=white", "set color1=black", "set xbrushwidth=2"] + ld + cmds("plot") + [".endc", ".end"]) + "\n")
    for c in charts:
        f = os.path.join(wd, c[0] + ".svg")
        if os.path.exists(f):
            os.remove(f)
    r = subprocess.run(["ngspice", "-b", draw], cwd=wd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    open(os.path.join(wd, "details", "draw_%s.log" % kind), "wb").write(r.stdout)
    made = [c[0] + ".svg" for c in charts if os.path.isfile(os.path.join(wd, c[0] + ".svg"))]
    print("\nResults folder: " + wd)
    print("  Charts (ngspice):  " + (" ".join(made) or "NOT DRAWN, see details/draw_%s.log" % kind))
    print("  Log:               %s.log" % kind)
    print("  Open in ngspice:   cd %s && ngspice view_%s.cir" % (wd, kind))
    return made
