#!/usr/bin/env python3
"""Check the placement against Place_and_route.md (Section 8). Usage: check_placement.py drc.json"""
import collections, json, math, os, re, sys
import pcbnew as pn
from build_board import PCB, BARRIER, HOLES, X0, Y0, is_host, read_csv

b = pn.LoadBoard(PCB)
fps = {f.GetReference(): f for f in b.GetFootprints() if f.GetReference() != "LOGO1"}
mm = pn.ToMM
bad = 0


def result(name, ok, detail=""):
    global bad
    bad += not ok
    print("%-4s %-46s %s" % ("ok" if ok else "FAIL", name, detail))


def yard(r):
    f = fps[r]
    p = f.GetCourtyard(pn.B_CrtYd if f.IsFlipped() else pn.F_CrtYd)
    o = p.Outline(0)
    return [(mm(o.CPoint(i).x) - X0, mm(o.CPoint(i).y) - Y0) for i in range(o.PointCount())]


def box(pts):
    return min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)


def gap(a, c):
    (ax0, ay0, ax1, ay1), (bx0, by0, bx1, by1) = box(yard(a)), box(yard(c))
    return math.hypot(max(bx0 - ax1, ax0 - bx1, 0), max(by0 - ay1, ay0 - by1, 0))


def pads(ref, num):
    return [(mm(p.GetPosition().x) - X0, mm(p.GetPosition().y) - Y0) for p in fps[ref].Pads() if p.GetNumber() == str(num)]


def expand(s):
    out = []
    for m in re.finditer(r"([A-Z]+)(\d+)(?:-(\d+))?", s):
        out += [m[1] + str(i) for i in range(int(m[2]), int(m[3] or m[2]) + 1)]
    return out


BACK = set(expand("U9-16 R28-39 R41-43 R45-46 C38-52 C54 C56-63 C65-66"))
CONV = expand("U3 U4 L1-4")

# CHK-10, courtyards inside the board
wrong = [r for r, f in fps.items() if r[0] != "H" and f.IsFlipped() != (r in BACK)]
result("CHK-10 side of each component", not wrong, " ".join(wrong))
EDGE = set(expand("J1-6 J8-9"))
out = [r for r in fps if r[0] != "H" and r not in EDGE and not (0.3 <= box(yard(r))[0] and box(yard(r))[2] <= 99.7 and .3 <= box(yard(r))[1] and box(yard(r))[3] <= 79.7)]
result("components inside the outline", not out, " ".join(out))

# CHK-11: pads near the holes
near = [f.GetReference() for f in fps.values() if f.GetReference()[0] != "H" for p in f.Pads()
        for h in HOLES if math.hypot(mm(p.GetPosition().x) - X0 - h[0], mm(p.GetPosition().y) - Y0 - h[1]) < 3.5 + mm(max(p.GetSize().x, p.GetSize().y)) / 2]
result("CHK-11 no pad within 7 mm hole areas", not near, " ".join(sorted(set(near))))
body = [r for r in fps if r[0] != "H" for h in HOLES if math.hypot(*(max(box(yard(r))[i] - h[i], h[i] - box(yard(r))[i + 2], 0) for i in (0, 1))) < 3.5]
result("standoff areas free of components", not body, " ".join(sorted(set(body))))

# CHK-2: pads of the two domains on their side of the barrier
w = set()
hp, bp = [], []
for f in b.GetFootprints():
    for p in f.Pads():
        n = p.GetNetname()
        if not n or n.startswith("unconnected"):
            continue
        y = mm(p.GetPosition().y) - Y0
        (hp if is_host(n) else bp).append((mm(p.GetPosition().x), y, max(mm(p.GetSize().x), mm(p.GetSize().y)) / 2, f.GetReference(), n))
        if (is_host(n) and y > BARRIER[0]) or (not is_host(n) and y < BARRIER[1]):
            w.add(f.GetReference())
result("CHK-2 each domain on its side", w <= {"C67"}, "exceptions: " + " ".join(sorted(w)))

# CHK-5
d = sorted((gap(a, c), a, c) for a in BACK for c in CONV)
result("CHK-5 analogue to converters and inductors", d[0][0] >= 25, "shortest %.1f mm (%s-%s)" % d[0])
ov = [(a, c) for a in BACK for c in expand("U2-4 L1-4 Y1 R3-6") if gap(a, c) == 0]
result("FLP-5 nothing analogue under sources", not ov, str(ov or ""))


d = min((gap(l, "U8"), l) for l in ("L1", "L2"))
result("CHK-13 L1 and L2 to U8, 5 mm", d[0] >= 5, "shortest %.1f mm (%s)" % d)

# CHK-6: minimum spanning tree of the pads of each summing node
def tree(net):
    pts = [(mm(p.GetPosition().x), mm(p.GetPosition().y)) for f in b.GetFootprints() for p in f.Pads() if p.GetNetname() == net]
    done, tot = [pts.pop()], 0
    while pts:
        l, q = min((math.dist(a, c), c) for a in done for c in pts)
        tot += l; done.append(q); pts.remove(q)
    return tot


t = {n: tree("Net-(%s)" % n) for n in ("U10A--", "U11A--", "U10B--", "U11B--")}
result("CHK-6 I/V summing nodes below 10 mm", max(t["U10A--"], t["U11A--"]) < 10, "%.1f, %.1f mm (pad to pad)" % (t["U10A--"], t["U11A--"]))
result("CHK-6 bipolar summing nodes below 12 mm", max(t["U10B--"], t["U11B--"]) < 12, "%.1f, %.1f mm (pad to pad)" % (t["U10B--"], t["U11B--"]))

# CHK-7: decoupling, capacitor pad to IC pin on the same net
DEC = [("C72", "U17", 1, 2), ("C75", "U17", 16, 2), ("C73", "U18", 5, 5), ("C74", "U19", 5, 5), ("C20", "U6", 16, 2), ("C21", "U6", 1, 2), ("C1", "U2", 1, 5), ("C2", "U2", 3, 5), ("C3", "U2", 14, 5), ("C4", "U2", 16, 5), ("C19", "U7", 14, 5),
       ("C27", "U8", 6, 5), ("C28", "U8", 11, 5), ("C29", "U8", 27, 5), ("C30", "U8", 50, 5), ("C31", "U8", 75, 5), ("C32", "U8", 100, 5),
       ("C24", "U8", 48, 5), ("C25", "U8", 73, 5), ("C34", "U8", 21, 5), ("C36", "U8", 20, 5),
       ("C65", "U9", 13, 5), ("C51", "U9", 13, 5), ("C45", "U10", 8, 5), ("C46", "U10", 4, 5), ("C47", "U11", 8, 5), ("C48", "U11", 4, 5),
       ("C42", "U12", 2, 5), ("C44", "U12", 5, 5), ("C66", "U12", 6, 5), ("C56", "U14", 8, 8), ("C57", "U14", 5, 8), ("C58", "U15", 8, 8), ("C59", "U15", 5, 8),
       ("C60", "U13", 13, 5), ("C61", "U13", 4, 5), ("C63", "U16", 5, 5)]
r = []
for c, u, pin, lim in DEC:
    net = next(p.GetNetname() for p in fps[u].Pads() if p.GetNumber() == str(pin))
    q = [p for p in fps[c].Pads() if p.GetNetname() == net]
    if not q:
        r.append((99, c, u, pin, lim)); continue
    # edge to edge
    pc = q[0].GetEffectivePolygon(pn.F_Cu if not fps[c].IsFlipped() else pn.B_Cu); lay = pn.B_Cu if fps[u].IsFlipped() else pn.F_Cu
    pu = next(p for p in fps[u].Pads() if p.GetNumber() == str(pin)).GetEffectivePolygon(lay)
    A = [pc.Outline(0).CPoint(i) for i in range(pc.Outline(0).PointCount())]; B = [pu.Outline(0).CPoint(i) for i in range(pu.Outline(0).PointCount())]
    r.append((round(min(math.hypot(mm(a.x - k.x), mm(a.y - k.y)) for a in A for k in B), 1), c, u, pin, lim))
result("CHK-7 decoupling distances", all(x[0] <= x[4] for x in r), "largest: " + ", ".join("%s-%s.%s %.1f" % (x[1], x[2], x[3], x[0]) for x in sorted(r, reverse=True)[:6]))
iso = [x for x in r if x[2] in ("U6", "U17")]
result("CHK-7 U6 and U17 within 2 mm", all(x[0] <= 2 for x in iso), ", ".join("%s %.1f" % (x[1], x[0]) for x in iso))

# PLC-11: shunt to amplifier inputs, short and symmetrical (pad centre to pad centre)
for u, sh in (("U14", "R38"), ("U15", "R42")):
    p, m = math.dist(pads(sh, 1)[0], pads(u, 4)[0]), math.dist(pads(sh, 2)[0], pads(u, 1)[0])
    result("CHK-12 %s to %s, 5 mm and matched" % (sh, u), max(p, m) <= 5 and abs(p - m) <= .2, "+ %.2f mm, - %.2f mm" % (p, m))
result("USB receptacle 1 mm beyond the edge", abs(min(mm(g.GetBoundingBox().GetLeft()) for g in fps["J1"].GraphicalItems() if g.GetLayer() == pn.F_Fab) - X0 + 1) < .1)

# PLC-15
back = sorted(BACK)
n1 = sorted((round(gap(a, c), 2), a, c) for i, a in enumerate(back) for c in back[i + 1:])
s1 = [x for x in n1 if x[0] < .45]
result("PLC-15 back side, courtyards >= 0.45 mm apart", not s1, " ".join("%s-%s %.2f" % (a, c, g) for g, a, c in s1[:8]))
s2 = [x for x in n1 if ("U9" in x or "U13" in x) and x[0] < 1.5]
print("info PLC-15 under 1.5 mm around U9 and U13:", ", ".join("%s-%s %.2f" % (a, c, g) for g, a, c in s2) or "none")

# ENV-1: heat sources
for u in ("U12", "U10", "U11"):
    print("info ENV-1 distance of", u, "to", ", ".join("%s %.0f mm" % (s, gap(u, s)) for s in ("U3", "U4", "U8")))

# DRC
j = json.load(open(sys.argv[1]))
k = collections.Counter(v["type"] for v in j["violations"])
s = [v for v in j["violations"] if v["severity"] == "error"]
result("CHK-1 DRC errors before routing", not s, "by type: " + (", ".join("%s %d" % x for x in k.items()) or "none"))
for v in s[:15]:
    print("      ", v["type"], "|", v["description"][:90], "|", " / ".join(i["description"][:60] for i in v["items"]))
result("CHK-1 schematic parity", not j["schematic_parity"], "; ".join(v["description"][:80] for v in j["schematic_parity"][:5]))
print("info connections to route:", len(j["unconnected_items"]))
print("PLACEMENT", "OK" if not bad else "%d POINTS TO CORRECT" % bad)
