#!/usr/bin/env python3
"""Build the A-vitro2 board (outline, stack, rules, planes, placement).

Implements steps 2 and 3 of Place_and_route.md. The placement is read from
positions.csv: x and y in mm from the upper left corner of the board (front
view), angle in degrees counter-clockwise as seen from the side on which the
component is mounted.

Run with the Python interpreter shipped with KiCad (see the Makefile):
  build_board.py netlist            build the board from positions.csv
  build_board.py netlist --force    same, discarding changes made in KiCad
  build_board.py netlist --rules    write only the project settings and design rules
  build_board.py --export           copy the positions of the board to the CSV
"""
import csv, json, os, subprocess, sys
import pcbnew as pn
import silkscreen

HERE = os.path.dirname(os.path.abspath(__file__))
KICAD = os.path.join(HERE, "..", "kicad")
PCB = os.path.join(KICAD, "A-vitro2.kicad_pcb")
PRO = os.path.join(KICAD, "A-vitro2.kicad_pro")
DRU = os.path.join(KICAD, "A-vitro2.kicad_dru")
CSV = os.path.join(HERE, "positions.csv")
CLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
LIBS = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"
W, H = 100.0, 80.0              # board size (BRD-1)
X0, Y0 = 50.0, 50.0             # board corner on the drawing sheet
HOLES = [(4, 4), (96, 4), (4, 76), (96, 76)]   # BRD-2
BARRIER = (25.1, 30.1)          # GND-3: 5 mm without copper
HOST = ("GND_USB", "+5V_USB", "+3V3_USB", "/VDD_USB_PHY", "/CC1", "/CC2", "Net-(F1-Pad1)", "Net-(J1-*",
        "Net-(R3-Pad1)", "Net-(R4-Pad1)", "Net-(U2-UD+)", "Net-(U2-UD-)", "Net-(U3-+Vin)", "Net-(U4-+Vin)",
        "Net-(U6-OUT?)", "Net-(R9-Pad1)", "Net-(R1?-Pad1)", "/EVT?_OUT", "/TRIG?_IN",
        "Net-(U17-IN?)", "Net-(C68-Pad1)", "Net-(C69-Pad1)", "Net-(C70-Pad1)", "Net-(C71-Pad1)")
mm = pn.FromMM


def P(x, y):
    return pn.VECTOR2I(mm(X0 + x), mm(Y0 + y))


def is_host(net):
    from fnmatch import fnmatchcase
    return any(fnmatchcase(net, h) for h in HOST)


# ------------------------------------------------------------------ netlist
def sexpr(text):
    import re
    stack = [[]]
    for t in re.findall(r'"(?:[^"\\]|\\.)*"|[()]|[^\s()]+', text):
        if t == "(":
            stack.append([])
        elif t == ")":
            e = stack.pop()
            stack[-1].append(e)
        else:
            stack[-1].append(t[1:-1].replace('\\"', '"').replace("\\\\", "\\") if t[0] == '"' else t)
    return stack[0][0]


def get(e, key):
    return next((x for x in e if isinstance(x, list) and x[0] == key), None)


def read_netlist(path):
    root = sexpr(open(path, encoding="utf-8").read())
    comps, pins = {}, {}
    for c in get(root, "components")[1:]:
        props = {p[1][1]: (p[2][1] if len(p) > 2 else "") for p in c if isinstance(p, list) and p[0] == "property"}
        fields = {f[1][1]: (f[2] if len(f) > 2 else "") for f in (get(c, "fields") or [])[1:]}
        comps[get(c, "ref")[1]] = dict(value=get(c, "value")[1], fp=get(c, "footprint")[1], uuid=get(c, "tstamps")[1],
                                       dnp="dnp" in props, nobom="exclude_from_bom" in props, fields=fields,
                                       ds=(get(c, "datasheet") or [0, ""])[1], desc=(get(c, "description") or [0, ""])[1])
    for n in get(root, "nets")[1:]:
        for node in n:
            if isinstance(node, list) and node[0] == "node":
                pins[get(node, "ref")[1], get(node, "pin")[1]] = get(n, "name")[1]
    return comps, pins


# ------------------------------------------------------------------ positions
def read_csv():
    with open(CSV) as f:
        return {r["ref"]: (float(r["x_mm"]), float(r["y_mm"]), float(r["angle_deg"]) % 360, r["side"]) for r in csv.DictReader(f)}


def board_positions(board):
    out = {}
    for f in board.GetFootprints():
        if f.GetReference().startswith(("H", "LOGO")):
            continue
        p, a = f.GetPosition(), f.GetOrientationDegrees()
        # KiCad stores the angle seen from the front: convert to the mounting side
        a = (180 - a) if f.IsFlipped() else a
        out[f.GetReference()] = (round(pn.ToMM(p.x) - X0, 3), round(pn.ToMM(p.y) - Y0, 3), round(a, 1) % 360,
                                 "back" if f.IsFlipped() else "front")
    return out


def export():
    pos = board_positions(pn.LoadBoard(PCB))
    order = list(read_csv())
    with open(CSV, "w") as f:
        f.write("ref,x_mm,y_mm,angle_deg,side\n")
        for r in sorted(pos, key=lambda r: order.index(r) if r in order else len(order)):
            f.write("%s,%g,%g,%g,%s\n" % ((r,) + pos[r]))
    print("exported", len(pos), "positions")


# ------------------------------------------------------------------ board items
def line(board, a, b, layer, w):
    s = pn.PCB_SHAPE(board, pn.SHAPE_T_SEGMENT)
    s.SetStart(P(*a)); s.SetEnd(P(*b)); s.SetLayer(layer); s.SetWidth(mm(w)); board.Add(s)


def zone(board, pts, layers, net=None, name="", keepout=False):
    z = pn.ZONE(board)
    ls = pn.LSET()
    for l in layers:
        ls.AddLayer(l)
    z.SetLayerSet(ls); z.SetZoneName(name)
    o = z.Outline(); o.NewOutline()
    for p in pts:
        o.Append(P(*p))
    if keepout:
        z.SetIsRuleArea(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowZoneFills(True)
        z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    else:
        z.SetNetCode(board.FindNet(net).GetNetCode()); z.SetLocalClearance(mm(.2)); z.SetMinThickness(mm(.2))
        z.SetPadConnection(pn.ZONE_CONNECTION_THERMAL); z.SetThermalReliefGap(mm(.25)); z.SetThermalReliefSpokeWidth(mm(.4))
    board.Add(z)


def build(netlist, force):
    for n in ("~A-vitro2.kicad_pcb.lck", "~A-vitro2.kicad_pro.lck", "~A-vitro2.kicad_sch.lck"):
        if os.path.exists(os.path.join(KICAD, n)):
            sys.exit("KiCad has this project open (%s): close it first." % n)
    pos = read_csv()
    if os.path.exists(PCB) and not force:
        old = pn.LoadBoard(PCB)
        cur = board_positions(old)
        moved = [r for r in cur if r not in pos or cur[r][3] != pos[r][3] or max(abs(cur[r][i] - pos[r][i]) for i in (0, 1)) > .01
                 or abs((cur[r][2] - pos[r][2] + 180) % 360 - 180) > .1]
        if moved or len(list(old.GetTracks())):
            sys.exit("The board was changed in KiCad (moved: %s). Use --export to keep the positions, or --force to discard them."
                     % (", ".join(moved) or "none, but it contains tracks"))
    comps, pins = read_netlist(netlist)
    diff = set(comps) ^ set(pos)
    if diff:
        sys.exit("positions.csv does not match the netlist: " + ", ".join(sorted(diff)))

    board = pn.CreateEmptyBoard()
    board.SetCopperLayerCount(4)
    for l, n in ((pn.F_Cu, "L1_Front"), (pn.In1_Cu, "L2_GND"), (pn.In2_Cu, "L3_GND"), (pn.B_Cu, "L4_Back")):
        board.SetLayerName(l, n)
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(mm(1.6)); ds.SetAuxOrigin(P(0, 0)); ds.SetGridOrigin(P(0, 0))
    ds.m_CopperEdgeClearance = mm(.3); ds.m_TrackMinWidth = mm(.15); ds.m_MinClearance = mm(.15)
    ds.m_ViasMinSize = mm(.5); ds.m_MinThroughDrill = mm(.3); ds.m_ViasMinAnnularWidth = mm(.13); ds.m_HoleToHoleMin = mm(.5)
    ds.m_HoleClearance = mm(.25); ds.m_MinSilkTextHeight = mm(1); ds.m_MinSilkTextThickness = mm(.15)
    tb = board.GetTitleBlock()
    tb.SetTitle("A-vitro2: two-channel MEA voltage stimulator"); tb.SetRevision("0.1"); tb.SetCompany("Aldini - F. Kolbl"); tb.SetDate("2026-12-28")

    for n in sorted(set(pins.values())):
        board.Add(pn.NETINFO_ITEM(board, n))
    for ref, c in comps.items():
        lib, name = c["fp"].split(":")
        f = pn.FootprintLoad(os.path.join(KICAD, "lib", "Aldini.pretty") if lib == "Aldini" else os.path.join(LIBS, lib + ".pretty"), name)
        f.SetFPID(pn.LIB_ID(lib, name)); f.SetReference(ref); f.SetValue(c["value"]); f.SetPath(pn.KIID_PATH("/" + c["uuid"]))
        f.SetDNP(c["dnp"]); f.SetExcludedFromBOM(c["nobom"])
        for k, v in list(c["fields"].items()) + [("Datasheet", c["ds"]), ("Description", c["desc"])]:
            if k in ("Footprint",):
                continue
            f.SetField(k, v); f.GetField(k).SetVisible(False)
        board.Add(f)
        for p in f.Pads():
            net = pins.get((ref, p.GetNumber()))
            if net:
                p.SetNet(board.FindNet(net))
        x, y, a, side = pos[ref]
        f.SetPosition(P(x, y)); f.SetOrientationDegrees(a)
        if side == "back":
            f.Flip(P(x, y), pn.FLIP_DIRECTION_LEFT_RIGHT)
    for i, (x, y) in enumerate(HOLES, 1):
        f = pn.FootprintLoad(LIBS + "/MountingHole.pretty", "MountingHole_3.2mm_M3")
        f.SetFPID(pn.LIB_ID("MountingHole", "MountingHole_3.2mm_M3")); f.SetReference("H%d" % i); f.SetBoardOnly(True)
        f.SetExcludedFromBOM(True); f.SetExcludedFromPosFiles(True); f.Reference().SetVisible(False); f.SetPosition(P(x, y)); board.Add(f)

    c = [(0, 0), (W, 0), (W, H), (0, H)]
    for a, b in zip(c, c[1:] + c[:1]):
        line(board, a, b, pn.Edge_Cuts, .1)
    cu = (pn.F_Cu, pn.In1_Cu, pn.In2_Cu, pn.B_Cu); inner = (pn.In1_Cu, pn.In2_Cu)
    y0, y1 = BARRIER; e = .5
    zone(board, [(0, y0), (W, y0), (W, y1), (0, y1)], cu, name="BARRIER", keepout=True)
    import math
    for i, (x, y) in enumerate(HOLES, 1):
        zone(board, [(x + 3.5 * math.cos(k * math.pi / 16), y + 3.5 * math.sin(k * math.pi / 16)) for k in range(32)], cu, name="HOLE%d" % i, keepout=True)
    zone(board, [(e, e), (W - e, e), (W - e, y0), (e, y0)], inner, "GND_USB", "GND_USB")
    zone(board, [(e, y1), (W - e, y1), (W - e, H - e), (e, H - e)], inner, "GND", "GND")
    silkscreen.draw(board)
    pn.SaveBoard(PCB, board)
    write_stackup(); write_project(sorted(set(pins.values()))); write_rules()
    # The planes are filled by kicad-cli, which applies the net classes and rules just written
    subprocess.run([CLI, "pcb", "drc", "--refill-zones", "--save-board", "-o", os.devnull, PCB], check=True, stdout=subprocess.DEVNULL)
    print("built", len(comps), "components")


# ------------------------------------------------------------------ text files
def write_stackup():
    """JLC04161H-7628 values, to be confirmed at order."""
    s = '(stackup (layer "F.SilkS" (type "Top Silk Screen")) (layer "F.Mask" (type "Top Solder Mask") (thickness 0.015))'
    s += ' (layer "F.Cu" (type "copper") (thickness 0.035)) (layer "dielectric 1" (type "prepreg") (thickness 0.21) (material "FR4") (epsilon_r 4.4) (loss_tangent 0.02))'
    s += ' (layer "In1.Cu" (type "copper") (thickness 0.0152)) (layer "dielectric 2" (type "core") (thickness 1.065) (material "FR4") (epsilon_r 4.6) (loss_tangent 0.02))'
    s += ' (layer "In2.Cu" (type "copper") (thickness 0.0152)) (layer "dielectric 3" (type "prepreg") (thickness 0.21) (material "FR4") (epsilon_r 4.4) (loss_tangent 0.02))'
    s += ' (layer "B.Cu" (type "copper") (thickness 0.035)) (layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.015)) (layer "B.SilkS" (type "Bottom Silk Screen"))'
    s += ' (copper_finish "ENIG") (dielectric_constraints no))'
    t = open(PCB, encoding="utf-8").read()
    if "(stackup" not in t:
        t = t.replace("(setup", "(setup\n\t\t" + s, 1)
        open(PCB, "w", encoding="utf-8").write(t)


def write_project(nets):
    p = json.load(open(PRO))
    base = dict(bus_width=12, diff_pair_gap=.2, diff_pair_via_gap=.25, diff_pair_width=.3, line_style=0, microvia_diameter=.3, microvia_drill=.1,
                pcb_color="rgba(0, 0, 0, 0.000)", schematic_color="rgba(0, 0, 0, 0.000)", via_diameter=.6, via_drill=.3, wire_width=6)
    cls = [("Default", .2, .2), ("Supply", .5, .2), ("USB", .3, .2), ("Sensitive", .2, .3), ("Output", .3, .5)]
    p["net_settings"]["classes"] = [dict(base, name=n, track_width=w, clearance=c, priority=2147483647 if n == "Default" else i) for i, (n, w, c) in enumerate(cls)]
    pat = {"Supply": ["+5V_USB", "+3V3_USB", "+3.3V", "+3.3VA", "+5VA", "-5VA", "Net-(F1-Pad1)", "Net-(U3-+Vin)", "Net-(U4-+Vin)", "Net-(U3-+Vout)", "Net-(U3--Vout)"],
           "USB": ["USB_DP", "USB_DN", "Net-(J1-D*", "Net-(R3-Pad1)", "Net-(R4-Pad1)", "Net-(U2-UD*", "Net-(U2-DD*"],
           "Sensitive": ["/VREF", "Net-(U10A--)", "Net-(U10B--)", "Net-(U11A--)", "Net-(U11B--)", "Net-(U14-+)", "Net-(U14--)", "Net-(U15-+)", "Net-(U15--)",
                         "Net-(R39-Pad?)", "Net-(R43-Pad?)", "Net-(U9-RFB?)"],
           "Output": ["DAC_OUT1", "DAC_OUT2", "/OUT1", "/OUT2"]}
    from fnmatch import fnmatchcase
    for c, l in pat.items():
        for x in l:
            if not any(fnmatchcase(n, x) for n in nets):
                sys.exit("net class pattern without net: " + x)
    p["net_settings"]["netclass_patterns"] = [dict(netclass=c, pattern=x) for c, l in pat.items() for x in l]
    p["net_settings"]["meta"] = {"version": 4}
    p["board"]["design_settings"]["rules"] = dict(min_clearance=.15, min_track_width=.15, min_via_diameter=.5, min_via_annular_width=.13, min_through_hole_diameter=.3,
                                                  min_hole_clearance=.25, min_hole_to_hole=.5, min_copper_edge_clearance=.3, min_text_height=1.0, min_text_thickness=.15)
    json.dump(p, open(PRO, "w"), indent=2)


def write_rules():
    host = " || ".join("%s.NetName == '%s'" % ("A", h) for h in HOST)
    bath_excl = " && ".join("B.NetName != '%s'" % h for h in HOST)
    open(DRU, "w").write("""(version 1)
# Written by layout/build_board.py: see Place_and_route.md, GND-3.
(rule "Isolation barrier: 5 mm between host and bath conductors"
  (condition "(%s) && %s && B.NetName != 'unconnected-*' && B.NetName != '' && A.NetName != ''")
  (constraint clearance (min 5mm)))
(rule "Not fitted barrier capacitor C67"
  (condition "A.memberOfFootprint('C67') || B.memberOfFootprint('C67')")
  (constraint clearance (min 2.5mm)))
(rule "Escape from the controller: 0.15 mm under U8"
  (condition "A.Type != 'Zone' && B.Type != 'Zone' && A.intersectsCourtyard('U8') && B.intersectsCourtyard('U8')")
  (constraint clearance (min 0.15mm)))
(rule "Outputs at the pins of U13: 0.3 mm instead of 0.5 mm"
  (condition "A.NetClass == 'Output' && A.intersectsCourtyard('U13') && B.intersectsCourtyard('U13')")
  (constraint clearance (min 0.3mm)))
(rule "Fine pitch components"
  (condition "A.memberOfFootprint('U7') || A.memberOfFootprint('U8') || A.memberOfFootprint('U9') || A.memberOfFootprint('U13')")
  (constraint clearance (min 0.15mm)))
# Limits of JLCPCB for four layers and 35 um copper that the project settings do not cover: Place_and_route.md, Section 6.4.
(rule "JLCPCB: plated hole of a pad to a track, 0.28 mm"
  (condition "A.Type == 'Pad' && A.Pad_Type == 'Through-hole' && B.Type == 'Track'")
  (constraint hole_clearance (min 0.28mm)))
(rule "JLCPCB: plated hole of a pad to inner copper, 0.3 mm"
  (layer inner)
  (condition "A.Type == 'Pad' && A.Pad_Type == 'Through-hole'")
  (constraint hole_clearance (min 0.3mm)))
(rule "JLCPCB: annular ring of a pad, 0.15 mm"
  (condition "A.Type == 'Pad' && A.Pad_Type == 'Through-hole'")
  (constraint annular_width (min 0.15mm)))
(rule "JLCPCB: silkscreen to pad, 0.15 mm"
  (condition "B.Type == 'Pad'")
  (constraint silk_clearance (min 0.15mm)))
(rule "Library test points: circle at 0.14 mm"
  (condition "A.memberOfFootprint('TP*') && B.memberOfFootprint('TP*') && B.Type == 'Pad'")
  (constraint silk_clearance (min 0.13mm)))
""" % (host, bath_excl))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--export"]:
        export()
    elif len(a) == 2 and a[1] == "--rules":
        write_project(sorted(set(read_netlist(a[0])[1].values()))); write_rules(); print("project settings and rules written")
    elif a and not a[0].startswith("-"):
        build(a[0], "--force" in a)
    else:
        sys.exit(__doc__)
