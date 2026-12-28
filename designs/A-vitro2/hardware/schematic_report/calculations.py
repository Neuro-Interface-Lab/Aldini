"""Design calculations quoted in schematic_report.qmd.

Usage: python3 calculations.py OUTPUT_DIR
Prints every computed value and writes calculations.pdf.
Input values come from the manufacturer datasheets unless marked "assumed".
"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

pi = np.pi
f = np.logspace(3, 8, 100001)
s = 2j * pi * f


def show(label, value, unit=""):
    print(f"{label:<58s}{value:>10.4g} {unit}")


def par(*r):
    return 1 / sum(1 / x for x in r)


# --- 2. Power supplies -----------------------------------------------------
print("[2] Power supplies")
L, C, Cd, Rd = 22e-6, 22e-6, 47e-6, 1.0
show("LC corner", 1 / (2 * pi * np.sqrt(L * C)) / 1e3, "kHz")
show("LC characteristic impedance", np.sqrt(L / C), "ohm")
g = np.logspace(2, 6, 40001)
p = 2j * pi * g
Zc = 1 / (p * C + 1 / (Rd + 1 / (p * Cd)))
H = abs(Zc / (Zc + p * L))
show("LC peaking with damping branch", 20 * np.log10(H.max()), "dB")
show("LC attenuation at 100 kHz", -20 * np.log10(np.interp(1e5, g, H)), "dB")
show("Capacitance on USB VBUS", 1 + 2.2 + 2.2 + 0.1, "uF")

# --- 4. Microcontroller ----------------------------------------------------
print("[4] Microcontroller")
C0, CL, ESR = 7e-12, 10e-12, 100  # crystal limits, assumed
show("Critical gm at 16 MHz",
     4 * ESR * (2 * pi * 16e6) ** 2 * (C0 + CL) ** 2 * 1e3, "mA/V (max 1.5)")

# --- 6. DAC and bipolar stages ---------------------------------------------
print("[6] DAC and bipolar stages")
Vref, GBW = 4.096, 10e6
show("Reference load", 2 * (Vref / 5e3 + Vref / 10e3) * 1e3, "mA")
show("Worst-case zero error, 0.1 % resistors", Vref * 2e-3 * 1e3, "mV")
show("Worst-case zero drift, 25 ppm/K resistors (assumed)",
     Vref * 50e-6 * 1e3, "mV/K")


def stage(Rf, Rin, Cin, Cf):
    """Inverting stage: crossover, phase margin, -3 dB bandwidth, response."""
    A = GBW / (1j * f)
    Zf = 1 / (1 / Rf + s * Cf)
    T = A / (1 + Zf * (1 / Rin + s * Cin))
    i = np.argmin(abs(abs(T) - 1))
    h = Zf * T / (1 + T)
    m = abs(h) / abs(h[0])
    return f[i], 180 + np.degrees(np.angle(T[i])), f[m < 0.7071][0], m


# Input capacitance: DAC 50 pF (I/V only), OPA2192 8 pF, board 3-5 pF (assumed)
STAGES = {"I/V": (5e3, 5e3, 61e-12), "Bipolar": (10e3, par(10e3, 10e3, 10e3), 13e-12)}
for name, args in STAGES.items():
    for Cf in (0.1e-12, 4.7e-12, 10e-12, 15e-12, 22e-12):
        fc, pm, bw, m = stage(*args, Cf)
        print(f"  {name:8s} Cf={Cf*1e12:5.1f} pF  phase margin {pm:4.0f} deg  "
              f"bandwidth {bw/1e6:.2f} MHz  peaking {20*np.log10(m.max()):.1f} dB")

# --- 7. Output stage -------------------------------------------------------
print("[7] Output stage")
show("Reconstruction filter corner", 1 / (2 * pi * 220 * 3.3e-9) / 1e3, "kHz")
G, Rs = 1 + 49.4 / 2.49, 100.0
show("INA826 gain", G)
show("Current full scale (ADC limited)", 1.65 / G / Rs * 1e6, "uA")
show("Current per 16-bit code", 3.3 / 65536 / G / Rs * 1e9, "nA")
show("Current per effective LSB (12 bit ENOB)", 3.3 / 4096 / G / Rs * 1e6, "uA")
show("Offset current, typical", (40 + 200 / G) / Rs, "uA")
show("Offset current, maximum", (150 + 700 / G) / Rs, "uA")
for tol in (0.01, 0.001):
    show(f"Zero error from VMID divider, {tol:.1%} resistors",
         3.3 / 4 * 2 * tol / G / Rs * 1e6, "uA")
show("CMRR error at 3.5 V, 100 dB", 3.5e-5 / Rs * 1e6, "uA")
fina, frc = 60e3 * 100 / G, 1 / (2 * pi * 470 * 2.2e-9)
show("INA826 bandwidth at this gain (constant GBW)", fina / 1e3, "kHz")
show("Anti-aliasing corner", frc / 1e3, "kHz")
w = np.logspace(4, 6, 20001)
m = 1 / np.sqrt((1 + (w / fina) ** 2) * (1 + (w / frc) ** 2))
show("Combined measurement bandwidth", w[m < 0.7071][0] / 1e3, "kHz")


def imax(v, vdd):
    """Largest positive current (uA) before the INA826 input stage saturates."""
    return np.clip(2 * (vdd - 0.1 - 0.8 - v) / G / Rs * 1e6, 0,
                   1.65 / G / Rs * 1e6)


for vdd in (5.0, 4.95, 4.75):
    show(f"Max. measurable current at +3.5 V, +5VA = {vdd} V", imax(3.5, vdd), "uA")
R1, Ce = 11e3, 1.6e-9  # electrode model of requirement.md, Section 5.7
for fr in (1e3, 20e3):
    Z = R1 + 1 / (2j * pi * fr * Ce)
    show(f"Peak electrode current at 3.5 V, {fr/1e3:g} kHz", 3.5 / abs(Z) * 1e6, "uA")
    for txt, R in (("shunt + switch", 185), ("+ filter", 405), ("+ filter, max. RON at 85 C", 460)):
        show(f"  amplitude error, {txt} ({R} ohm)", 100 * (1 - abs(Z / (Z + R))), "%")

# --- Figure ----------------------------------------------------------------
plt.rcParams.update({"font.size": 8, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True,
                     "grid.color": "#dddddd", "grid.linewidth": 0.5})
fig, (a, b) = plt.subplots(1, 2, figsize=(6.5, 2.6), constrained_layout=True)
for Cf, c, ls in ((0.1e-12, "#b0413e", ":"), (4.7e-12, "#d08c2f", "--"), (10e-12, "#1f4e79", "-")):
    lab = "no capacitor" if Cf < 1e-12 else f"{Cf*1e12:g} pF"
    a.semilogx(f, 20 * np.log10(stage(*STAGES["I/V"], Cf)[3]), color=c, ls=ls, label=lab)
a.set(xlim=(1e4, 2e7), ylim=(-15, 10), xlabel="Frequency (Hz)",
      ylabel="Normalised gain (dB)", title="(a) I/V stage")
a.legend(frameon=False, loc="lower left")
v = np.linspace(2.5, 4.096, 400)
for vdd, c, ls in ((5.0, "#1f4e79", "-"), (4.75, "#b0413e", "--")):
    b.plot(v, imax(v, vdd), color=c, ls=ls, label=f"+5VA = {vdd:.2f} V")
b.axvline(3.5, color="#555555", lw=0.8)
b.plot([3.5], [3.5 / abs(R1 + 1 / (2j * pi * 20e3 * Ce)) * 1e6], "o", color="#222222", ms=4)
b.annotate("electrode model,\n20 kHz, 3.5 V", (3.5, 290), (2.55, 180), fontsize=7,
           arrowprops={"arrowstyle": "-", "lw": 0.6})
b.set(xlabel="Output voltage (V)", ylabel="Measurable current (µA)", ylim=(0, 900),
      title="(b) Current-sensing range")
b.legend(frameon=False, loc="upper right")
fig.savefig(sys.argv[1] + "/calculations.pdf")
