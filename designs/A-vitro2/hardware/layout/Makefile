# Board construction and checks. Close the project in KiCad before "make board", "make critical" or "make complete".
# "make force" rebuilds the board from the placement table and discards every track.
KICAD := /Applications/KiCad/KiCad.app/Contents
PY    := $(KICAD)/Frameworks/Python.framework/Versions/Current/bin/python3
CLI   := $(KICAD)/MacOS/kicad-cli
SCH   := ../kicad/A-vitro2.kicad_sch
PCB   := ../kicad/A-vitro2.kicad_pcb

.PHONY: board force export check critical complete rules silkscreen
board: build/netlist.net
	$(PY) build_board.py $<
force: build/netlist.net
	$(PY) build_board.py $< --force
export:
	$(PY) build_board.py --export
check:
	mkdir -p build
	-$(CLI) pcb drc --severity-all --schematic-parity --format json -o build/drc.json $(PCB)
	$(PY) check_placement.py build/drc.json
	$(PY) check_routing.py
# draw and lock the tracks of critical_tracks.csv
critical:
	$(PY) route_critical.py
# add the tracks of remaining_tracks.csv, the ground fills and the stitching vias; discards the tracks that are not locked
complete:
	$(PY) complete_routing.py --force
# write the net classes and the design rules; the board is not modified
rules: build/netlist.net
	$(PY) build_board.py $< --rules
# redraw the texts and references; the copper is not modified
silkscreen:
	$(PY) silkscreen.py
build/netlist.net: $(SCH)
	mkdir -p build
	$(CLI) sch export netlist --format kicadsexpr -o $@ $<
