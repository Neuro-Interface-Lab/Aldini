#!/usr/bin/env python3
"""Draw the critical tracks of A-vitro2 (Place_and_route.md, steps 5 and 6).

Run with the Python interpreter of KiCad (see Makefile):
  route_critical.py            draw and lock the tracks of critical_tracks.csv and the +3.3 V area
  route_critical.py --remove   remove the locked tracks and the +3.3 V area
  route_critical.py --board F  work on another board file (trials)

critical_tracks.csv is the reference: one line per straight track or via, in mm from the upper left corner
of the board, on the front view. Only locked items are replaced: tracks that are not locked are kept.
"""
import csv, glob, os, subprocess, sys
import pcbnew as pn

HERE = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[1:]
PCB = os.path.abspath(args[args.index("--board") + 1]) if "--board" in args else os.path.join(HERE, "..", "kicad", "A-vitro2.kicad_pcb")
CLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
O = 50                                     # position of the board corner on the sheet, mm
AREA = "+3V3_AREA"
# +3.3 V copper area on L4: from U4 to U8, then to U2, U6 and U17
AREA_POINTS = [(14.0, 31.4), (18.0, 31.4), (26.0, 39.4), (41.2, 39.4), (42.6, 40.8), (42.6, 42.4), (50.0, 42.4), (50.0, 36.4), (46.3, 36.4), (46.3, 30.4), (82.3, 30.4), (82.3, 33.2), (80.3, 35.6), (78.6, 33.4), (60.6, 33.4), (60.6, 36.2), (54.0, 36.2), (54.0, 42.4), (57.4, 42.4), (57.4, 58.6), (48.0, 58.6), (48.0, 60.4), (38.0, 60.4), (38.0, 53.4), (41.0, 53.4), (41.0, 44.4), (38.2, 41.8), (24.2, 41.8), (18.4, 36.0), (18.4, 33.9), (14.0, 33.9)]


def main():
    if glob.glob(os.path.join(os.path.dirname(PCB), "~*.lck")):
        sys.exit("The project is open in KiCad: close it first.")
    b = pn.LoadBoard(PCB)
    mm, at = pn.FromMM, lambda x, y: pn.VECTOR2I(pn.FromMM(float(x) + O), pn.FromMM(float(y) + O))
    for t in [t for t in b.GetTracks() if t.IsLocked()]:
        b.Delete(t)
    for z in [z for z in b.Zones() if z.GetZoneName() == AREA]:
        b.Delete(z)
    if "--remove" not in args:
        layer = {"L1": pn.F_Cu, "L4": pn.B_Cu}
        for r in csv.DictReader(open(os.path.join(HERE, "critical_tracks.csv"), encoding="utf-8")):
            net = b.FindNet(r["net"])
            if net is None:
                sys.exit("unknown net " + r["net"])
            if r["item"] == "via":
                t = pn.PCB_VIA(b); t.SetPosition(at(r["x1"], r["y1"])); t.SetDrill(mm(.3)); t.SetWidth(mm(.6))
            else:
                t = pn.PCB_TRACK(b); t.SetStart(at(r["x1"], r["y1"])); t.SetEnd(at(r["x2"], r["y2"])); t.SetLayer(layer[r["layer"]]); t.SetWidth(mm(float(r["width"])))
            t.SetNet(net); t.SetLocked(True); b.Add(t)
        z = pn.ZONE(b); z.SetLayer(pn.B_Cu); z.SetNet(b.FindNet("+3.3V")); z.SetZoneName(AREA); z.SetAssignedPriority(5)
        z.SetLocalClearance(mm(.2)); z.SetMinThickness(mm(.25)); z.SetThermalReliefGap(mm(.25)); z.SetThermalReliefSpokeWidth(mm(.6))
        z.SetPadConnection(pn.ZONE_CONNECTION_THERMAL); z.SetIslandRemovalMode(pn.ISLAND_REMOVAL_MODE_ALWAYS)
        p = z.Outline(); p.NewOutline()
        for x, y in AREA_POINTS:
            p.Append(at(x, y))
        b.Add(z)
    pn.SaveBoard(PCB, b)
    subprocess.run([CLI, "pcb", "drc", "--refill-zones", "--save-board", "-o", os.devnull, PCB], check=True, stdout=subprocess.DEVNULL)
    print("critical tracks", "removed" if "--remove" in args else "drawn and locked")


main()
