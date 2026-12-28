# Builds schematic_report.pdf from the KiCad schematic and the Quarto source.
# Requires: quarto, a LaTeX distribution (xelatex), kicad-cli, rsvg-convert,
#           python3 with numpy and matplotlib.
KICAD_CLI ?= $(firstword $(shell command -v kicad-cli) \
             /Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli)
PYTHON    ?= python3
SCH       := ../kicad/A-vitro2.kicad_sch
export KICAD_CLI

.PHONY: all clean
all: schematic_report.pdf

schematic_report.pdf: schematic_report.qmd figures/window7.pdf figures/calculations.pdf
	quarto render $< --to pdf

figures/window7.pdf: $(SCH) figures.py
	$(PYTHON) figures.py $(SCH) figures

figures/calculations.pdf: calculations.py
	mkdir -p figures
	$(PYTHON) calculations.py figures | tee figures/calculations.txt

clean:
	rm -rf figures .quarto schematic_report.pdf schematic_report.tex schematic_report_files
