#!/usr/bin/env python3
"""Add the remaining tracks, the ground fills of L1 and L4 and the stitching vias (Place_and_route.md, steps 7 and 8).

Run with the Python interpreter of KiCad, after route_critical.py:
  complete_routing.py            add remaining_tracks.csv and the ground fills; refuses if other tracks exist
  complete_routing.py --force    same, discarding the tracks that are not locked
  complete_routing.py --board F  work on another board file (trials)
"""
import csv, glob, os, subprocess, sys
import pcbnew as pn

HERE = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[1:]
PCB = os.path.abspath(args[args.index("--board") + 1]) if "--board" in args else os.path.join(HERE, "..", "kicad", "A-vitro2.kicad_pcb")
CLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
O = 50                                     # position of the board corner on the sheet, mm
# ground fills: net, upper and lower limits (the 5 mm barrier lies between them)
FILLS = {"FILL_GND_USB": ("GND_USB", .5, 25.1), "FILL_GND": ("GND", 30.1, 79.5)}


def main():
    if glob.glob(os.path.join(os.path.dirname(PCB), "~*.lck")):
        sys.exit("The project is open in KiCad: close it first.")
    b = pn.LoadBoard(PCB)
    mm, at = pn.FromMM, lambda x, y: pn.VECTOR2I(pn.FromMM(float(x) + O), pn.FromMM(float(y) + O))
    free = [t for t in b.GetTracks() if not t.IsLocked()]
    if free and "--force" not in args:
        sys.exit("%d tracks are not locked. Use --force to discard them." % len(free))
    for t in free:
        b.Delete(t)
    for z in [z for z in b.Zones() if z.GetZoneName() in FILLS]:
        b.Delete(z)
    layer = {"L1": pn.F_Cu, "L4": pn.B_Cu}
    for r in csv.DictReader(open(os.path.join(HERE, "remaining_tracks.csv"), encoding="utf-8")):
        net = b.FindNet(r["net"])
        if net is None:
            sys.exit("unknown net " + r["net"])
        if r["item"] == "via":
            t = pn.PCB_VIA(b); t.SetPosition(at(r["x1"], r["y1"])); t.SetDrill(mm(.3)); t.SetWidth(mm(.6))
        else:
            t = pn.PCB_TRACK(b); t.SetStart(at(r["x1"], r["y1"])); t.SetEnd(at(r["x2"], r["y2"])); t.SetLayer(layer[r["layer"]]); t.SetWidth(mm(float(r["width"])))
        t.SetNet(net); b.Add(t)
    for name, (net, y0, y1) in FILLS.items():
        z = pn.ZONE(b); s = pn.LSET(); s.AddLayer(pn.F_Cu); s.AddLayer(pn.B_Cu); z.SetLayerSet(s)
        z.SetNet(b.FindNet(net)); z.SetZoneName(name); z.SetAssignedPriority(0)
        z.SetLocalClearance(mm(.25)); z.SetMinThickness(mm(.25)); z.SetThermalReliefGap(mm(.25)); z.SetThermalReliefSpokeWidth(mm(.4))
        z.SetPadConnection(pn.ZONE_CONNECTION_THERMAL); z.SetIslandRemovalMode(pn.ISLAND_REMOVAL_MODE_ALWAYS)
        p = z.Outline(); p.NewOutline()
        for x, y in ((.5, y0), (99.5, y0), (99.5, y1), (.5, y1)):
            p.Append(at(x, y))
        b.Add(z)
    for p in b.FindFootprintByReference("J1").Pads():                    # too close to their neighbours for thermal spokes
        if p.GetNetname() == "GND_USB" and p.GetAttribute() == pn.PAD_ATTRIB_SMD:
            p.SetLocalZoneConnection(pn.ZONE_CONNECTION_FULL)
    pn.SaveBoard(PCB, b)
    subprocess.run([CLI, "pcb", "drc", "--refill-zones", "--save-board", "-o", os.devnull, PCB], check=True, stdout=subprocess.DEVNULL)
    print("remaining tracks and ground fills added")


main()
