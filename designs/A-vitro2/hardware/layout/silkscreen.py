#!/usr/bin/env python3
"""Silkscreen of the board: barrier lines, texts, logo and component references (Place_and_route.md, BRD-5 and BRD-7).

Run with the Python interpreter of KiCad:
  silkscreen.py            redraw the silkscreen of the board; copper and positions are not modified
  silkscreen.py --board F  work on another board file (trials)
"""
import glob, os, sys
import pcbnew as pn

HERE = os.path.dirname(os.path.abspath(__file__))
O, W, H = 50, 100, 80                      # board corner on the sheet and board size, mm
BARRIER = (25.1, 30.1)
SIZE, STROKE, GAP = 1.0, .15, .15          # minimum text height, line width and distance to pads of JLCPCB, mm
LOGO = "OSHW-Logo_7.5x8mm_SilkScreen"
mm = pn.FromMM
# text, x, y, height, width
TEXTS = [("USB", 4, 22.8), ("EVENT 1", 23.5, 3, 1, .8), ("EVENT 2", 36.5, 3, 1, .8), ("EVENT 3", 49.5, 3, 1, .8), ("EVENT 4", 62.5, 3, 1, .8), ("EVENTS", 90, 11),
         ("RESET", 6.4, 63.5), ("BOOT", 6.8, 69), ("SHIELD", 14, 75.3), ("POWER", 39.6, 78.7), ("STATUS", 46, 78.7), ("STIM", 52, 78.7), ("USER", 66.5, 76.9),
         ("ISOLATION", 94, 26.7), ("BARRIER", 94, 28.4)]
TEXTS += [(t, 6.7, 45.94 + 2.54 * i) for i, t in enumerate(("3V3", "CLK", "GND", "DIO", "RST", "SWO"))]
TEXTS += [(t, 15.6, 50.5 + 1.7 * i, 1, .8) for i, t in enumerate(("ST-LINK BYPASSES", "ISOLATION: NEVER", "USE WITH AN MEA"))]
TEXTS += [(t, 93.4, 51.19 + 2.54 * i) for i, t in enumerate(("CH1", "BATH", "BATH", "CH2"))]
TEXTS += [("ALDINI vitro-2", 82, 61, 2.0), ("Neuro-Interface Lab", 82, 64, 1.2), ("F. Kolbl - 2027", 82, 75, 1.2), ("rev 0.1", 82, 77.4)]


def P(x, y):
    return pn.VECTOR2I(mm(x + O), mm(y + O))


def grown(b, d):
    b = pn.BOX2I(b.GetPosition(), b.GetSize()); b.Inflate(mm(d)); return b


def obstacles(board, silk, own=True):
    """Boxes of the pads (with the distance to the silkscreen) and, if own, of the silkscreen of the footprints."""
    cu = pn.F_Cu if silk == pn.F_SilkS else pn.B_Cu
    out = []
    for f in board.GetFootprints():
        out += [(grown(p.GetBoundingBox(), GAP), f.GetReference() + "." + p.GetNumber()) for p in f.Pads() if p.IsOnLayer(cu) or p.GetDrillSize().x]
        if own:
            out += [(g.GetBoundingBox(), f.GetReference()) for g in f.GraphicalItems() if g.GetLayer() == silk]
    return out


def draw_barrier(board):
    """Lines at the limits of the barrier, interrupted at pads and component outlines."""
    for silk in (pn.F_SilkS, pn.B_SilkS):
        obs = [b for b, _ in obstacles(board, silk)]
        for y in BARRIER:
            band = [(pn.ToMM(b.GetLeft()) - O - .25, pn.ToMM(b.GetRight()) - O + .25) for b in obs
                    if pn.ToMM(b.GetTop()) - O - .15 < y < pn.ToMM(b.GetBottom()) - O + .15]
            x = .5
            for a, c in sorted(band) + [(W - .5, W)]:
                if a - x > .8:
                    s = pn.PCB_SHAPE(board, pn.SHAPE_T_SEGMENT)
                    s.SetStart(P(x, y)); s.SetEnd(P(a, y)); s.SetLayer(silk); s.SetWidth(mm(STROKE)); board.Add(s)
                x = max(x, c)


def draw_texts(board):
    obs = obstacles(board, pn.F_SilkS, own=False)
    for t, x, y, *size in TEXTS:
        width = (size or [SIZE])[-1]; size = (size or [SIZE])[0]
        s = pn.PCB_TEXT(board)
        s.SetText(t); s.SetPosition(P(x, y)); s.SetLayer(pn.F_SilkS); s.SetTextSize(pn.VECTOR2I(mm(width), mm(size))); s.SetTextThickness(mm(size * .15))
        board.Add(s)
        b = grown(s.GetBoundingBox(), -.15)
        hit = sorted({n for o, n in obs if b.Intersects(o)})
        if hit:
            print("text %r meets %s" % (t, ", ".join(hit)))


def place_references(board):
    """Put each reference at a free position, closer to its component than to any other; hide it if there is none.

    The order of the components is changed until no better result is found, so that as few references as possible are hidden."""
    hidden = []
    edge = (mm(O + .3), mm(O + .3), mm(O + W - .3), mm(O + H - .3))
    box = lambda b: (b.GetLeft(), b.GetTop(), b.GetRight(), b.GetBottom())
    for silk, crt in ((pn.F_SilkS, pn.F_CrtYd), (pn.B_SilkS, pn.B_CrtYd)):
        fps = [f for f in board.GetFootprints() if f.IsFlipped() == (silk == pn.B_SilkS) and f.GetReference()[0] != "H" and f.GetReference() != "LOGO1"]
        fixed = [box(b) for b, _ in obstacles(board, silk)] + [box(d.GetBoundingBox()) for d in board.GetDrawings() if d.GetLayer() == silk]
        meet = lambda a, b: a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
        far = lambda a, b: max(a[0] - b[2], b[0] - a[2], 0) ** 2 + max(a[1] - b[3], b[1] - a[3], 0) ** 2
        body = {f.GetReference(): box(grown(f.GetCourtyard(crt).BBox(), -.25)) for f in fps}
        own = lambda q, n: all(far(q, body[n]) < .7 * far(q, o) for k, o in body.items() if k != n)       # no doubt about the component
        cand = {}
        for f in fps:
            t = f.Reference(); c = f.GetCourtyard(crt).BBox(); m = c.GetCenter(); r = cand[f.GetReference()] = []
            t.SetVisible(True); t.SetTextSize(pn.VECTOR2I(mm(.8), mm(SIZE))); t.SetTextThickness(mm(STROKE)); t.SetKeepUpright(False)
            for out in (-.1, .3, .7):
                for k in range(0, 9):
                    for ang in (0, 90):
                        t.SetTextAngleDegrees(ang); t.SetPosition(m); b = grown(t.GetBoundingBox(), -.1)
                        dx, dy = c.GetWidth() // 2 + b.GetWidth() // 2 + mm(out), c.GetHeight() // 2 + b.GetHeight() // 2 + mm(out); s = mm(.25) * k
                        for x, y in ((s, -dy), (-s, -dy), (s, dy), (-s, dy), (dx, s), (dx, -s), (-dx, s), (-dx, -s)):
                            q = (b.GetLeft() + x, b.GetTop() + y, b.GetRight() + x, b.GetBottom() + y)
                            if q[0] > edge[0] and q[1] > edge[1] and q[2] < edge[2] and q[3] < edge[3] and not any(meet(q, o) for o in fixed) and own(q, f.GetReference()):
                                r.append((ang, m.x + x, m.y + y, q))
        order = sorted(cand, key=lambda n: (len(cand[n]), n)); best = None
        for _ in range(60):
            busy, put, miss = [], {}, []
            for n in order:
                for p in cand[n]:
                    if not any(meet(p[3], o) for o in busy):
                        busy.append(p[3]); put[n] = p; break
                else:
                    miss.append(n)
            if best is None or len(miss) < len(best[1]):
                best = put, miss
            if not miss:
                break
            order = miss + [n for n in order if n not in miss]      # the components without room choose first
        for f in fps:
            n = f.GetReference(); t = f.Reference()
            if n in best[0]:
                ang, x, y, _ = best[0][n]; t.SetTextAngleDegrees(ang); t.SetPosition(pn.VECTOR2I(int(x), int(y)))
            else:
                t.SetPosition(f.GetCourtyard(crt).BBox().GetCenter()); t.SetVisible(False); hidden.append(n)
    print("references not printed (no room):", " ".join(sorted(hidden)) or "none")


def draw(board):
    for d in [d for d in board.GetDrawings() if d.GetLayer() in (pn.F_SilkS, pn.B_SilkS)]:
        board.Delete(d)
    if not board.FindFootprintByReference("LOGO1"):
        f = pn.FootprintLoad("/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/Symbol.pretty", LOGO)   # OSHWA open source hardware logo
        f.SetFPID(pn.LIB_ID("Symbol", LOGO)); f.SetReference("LOGO1"); f.SetBoardOnly(True); f.SetExcludedFromBOM(True)
        f.SetExcludedFromPosFiles(True); f.Reference().SetVisible(False); f.SetPosition(P(82, 69.6)); board.Add(f)
    draw_barrier(board); draw_texts(board); place_references(board)


if __name__ == "__main__":
    a = sys.argv[1:]
    pcb = os.path.abspath(a[a.index("--board") + 1]) if "--board" in a else os.path.join(HERE, "..", "kicad", "A-vitro2.kicad_pcb")
    if glob.glob(os.path.join(os.path.dirname(pcb), "~*.lck")):
        sys.exit("The project is open in KiCad: close it first.")
    b = pn.LoadBoard(pcb); draw(b)
    b.GetDesignSettings().m_MinSilkTextHeight = mm(SIZE); b.GetDesignSettings().m_MinSilkTextThickness = mm(STROKE)
    pn.SaveBoard(pcb, b); print("silkscreen redrawn")
