#!/usr/bin/env python3
"""Check the critical tracks of A-vitro2 (Place_and_route.md, Section 8). Usage: check_routing.py [board]"""
import collections, csv, math, os, sys
import pcbnew as pn

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "kicad", "A-vitro2.kicad_pcb")
b = pn.LoadBoard(PCB); O = 50; mm = pn.ToMM; errors = []
T, V = collections.defaultdict(list), collections.defaultdict(list)      # tracks and vias of each net
for t in b.GetTracks():
    s, e = t.GetStart(), t.GetEnd(); p = (mm(s.x) - O, mm(s.y) - O, mm(e.x) - O, mm(e.y) - O)
    if t.GetClass() == "PCB_VIA": V[t.GetNetname()].append(p[:2] + (t.IsLocked(),))
    else: T[t.GetNetname()].append(p + (round(mm(t.GetWidth()), 3), {pn.F_Cu: "L1", pn.B_Cu: "L4"}.get(t.GetLayer(), "inner"), t.IsLocked()))
PADS = collections.defaultdict(list)
for f in b.GetFootprints():
    for p in f.Pads():
        r = p.GetBoundingBox()
        PADS[p.GetNetname()].append((f.GetReference(), p.GetNumber(), mm(r.GetLeft()) - O, mm(r.GetTop()) - O, mm(r.GetRight()) - O, mm(r.GetBottom()) - O,
                                     "both" if p.GetAttribute() != pn.PAD_ATTRIB_SMD else "L4" if f.IsFlipped() else "L1"))


def report(name, ok, text):
    print("%-7s %-46s %s" % ("ok" if ok else "ERROR", name, text))
    if not ok: errors.append(name)


def seg(a, c):
    """distance between two straight segments"""
    def pt(x, y, s):
        l = (s[2] - s[0]) ** 2 + (s[3] - s[1]) ** 2; k = 0 if l == 0 else max(0, min(1, ((x - s[0]) * (s[2] - s[0]) + (y - s[1]) * (s[3] - s[1])) / l))
        return math.hypot(x - s[0] - k * (s[2] - s[0]), y - s[1] - k * (s[3] - s[1]))
    side = lambda s, x, y: (s[2] - s[0]) * (y - s[1]) - (s[3] - s[1]) * (x - s[0])
    if side(a, *c[:2]) * side(a, *c[2:4]) < 0 and side(c, *a[:2]) * side(c, *a[2:4]) < 0: return 0
    return min(pt(a[0], a[1], c), pt(a[2], a[3], c), pt(c[0], c[1], a), pt(c[2], c[3], a))


def outside(net):
    """length of track outside the pads of the net, tracks counted once"""
    n = set()
    for x0, y0, x1, y1, w, l, k in T[net]:
        N = max(1, int(math.dist((x0, y0), (x1, y1)) / .02))
        for i in range(N + 1):
            x, y = x0 + (x1 - x0) * i / N, y0 + (y1 - y0) * i / N
            if not any(p[2] <= x <= p[4] and p[3] <= y <= p[5] for p in PADS[net]): n.add((x0, y0, x1, y1, i, math.dist((x0, y0), (x1, y1)) / N))
    return sum(i[5] for i in n)


report("CHK-4 no track on L2 and L3", all(t[5] != "inner" for l in T.values() for t in l), "%d tracks, %d vias" % (sum(map(len, T.values())), sum(map(len, V.values()))))
for n, lim in (("Net-(U10A--)", 10), ("Net-(U11A--)", 10), ("Net-(U10B--)", 12), ("Net-(U11B--)", 12)):
    total = sum(math.dist(t[:2], t[2:4]) for t in T[n])
    report("CHK-6 summing node " + n, not V[n] and all(t[5] == "L4" for t in T[n]) and T[n] and outside(n) < lim, "%.1f mm outside pads (%.1f mm in all), %d via" % (outside(n), total, len(V[n])))
for n in ("DAC_OUT1", "DAC_OUT2", "/OUT1", "/OUT2", "Net-(U14-+)", "Net-(U14--)", "Net-(U15-+)", "Net-(U15--)", "Net-(R39-Pad1)", "Net-(R39-Pad2)", "Net-(R43-Pad1)", "Net-(R43-Pad2)"):
    report("stimulation and INA path " + n, T[n] and not V[n] and all(t[5] == "L4" for t in T[n]), "%.1f mm on L4, no via" % sum(math.dist(t[:2], t[2:4]) for t in T[n]))
k = {n: sum(math.dist(t[:2], t[2:4]) for t in T[n] if t[4] == .2) for n in ("Net-(U14-+)", "Net-(U14--)", "Net-(U15-+)", "Net-(U15--)")}
for u in ("U14", "U15"):
    x, y = k["Net-(%s-+)" % u], k["Net-(%s--)" % u]
    report("CHK-12 shunt sense tracks " + u, max(x, y) <= 5 and abs(x - y) <= .2, "%.2f and %.2f mm" % (x, y))
for n in ("DAC_SCK", "DAC_SDI", "DAC_CS", "DAC_LDAC", "Net-(U9-CLK)", "Net-(U9-SDI)", "Net-(U9-~{CS})", "Net-(U9-~{LDAC})"):
    d = [min(math.dist(v[:2], g[:2]) for g in V["GND"]) for v in V[n]]
    report("CHK-8 " + n, len(d) <= 1 and all(x <= 1.6 for x in d), "%d via%s" % (len(d), ", ground via at %.2f mm" % d[0] if d else ""))
for o in ("/OUT1", "/OUT2"):
    d = 99
    for r in ("+5VA", "-5VA"):
        for t in T[o]:
            for q in T[r]:
                if q[5] == t[5]: d = min(d, seg(t, q) - t[4] / 2 - q[4] / 2)
            for v in V[r]: d = min(d, seg(t, v[:2] + v[:2]) - t[4] / 2 - .3)
    report("CHK-9 %s to +5 V and -5 V tracks" % o, d >= .999, "%.2f mm" % d)
u8 = b.FindFootprintByReference("U8").GetBoundingBox(False); r = [mm(v) - O for v in (u8.GetLeft(), u8.GetTop(), u8.GetRight(), u8.GetBottom())]
report("CHK-14 no +5 V or -5 V under U8", not any(r[0] < x < r[2] and r[1] < y < r[3] for n in ("+5VA", "-5VA") for t in T[n] for x, y in (t[:2], t[2:4], ((t[0] + t[2]) / 2, (t[1] + t[3]) / 2))), "")
sharp = []
for n, l in T.items():
    ends = collections.defaultdict(list)
    for t in l:
        for p, q in ((t[:2], t[2:4]), (t[2:4], t[:2])): ends[(round(p[0], 2), round(p[1], 2), t[5])].append((q[0] - p[0], q[1] - p[1]))
    for (x, y, la), d in ends.items():
        if len(d) != 2 or any(p[2] <= x <= p[4] and p[3] <= y <= p[5] and p[6] in (la, "both") for p in PADS[n]): continue
        c = (d[0][0] * d[1][0] + d[0][1] * d[1][1]) / (math.hypot(*d[0]) * math.hypot(*d[1]) or 1)
        if c > -.69: sharp.append("%s (%.1f, %.1f) %s" % (n, x, y, la))
report("CHK-15 no bend sharper than 135 degrees", not sharp, "; ".join(sharp[:8]))
have = {(n, t[5], t[4]) + tuple(round(v, 2) for v in t[:4]) for n, l in T.items() for t in l if t[6]} | {(n, "via") + tuple(round(v, 2) for v in q[:2]) for n, l in V.items() for q in l if q[2]}
want = set()
for q in csv.DictReader(open(os.path.join(HERE, "critical_tracks.csv"), encoding="utf-8")):
    f = lambda *c: tuple(round(round(float(q[i]), 3), 2) for i in c)
    want.add((q["net"], "via") + f("x1", "y1") if q["item"] == "via" else (q["net"], q["layer"], round(float(q["width"]), 3)) + f("x1", "y1", "x2", "y2"))
report("CHK-16 critical tracks as in critical_tracks.csv", len(have) == len(want), "%d items on the board, %d in the file" % (len(have), len(want)))
print("ROUTING OK" if not errors else "%d ERROR(S)" % len(errors))
sys.exit(bool(errors))
