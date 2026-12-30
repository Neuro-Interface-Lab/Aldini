# A-vitro2: Placement and Routing Specification

| | |
|---|---|
| **Project** | Aldini |
| **Device** | A-vitro2, two-channel voltage-controlled stimulator for microelectrode arrays |
| **Version** | 0.6 (draft) |
| **Date** | 30 December 2026 |
| **Author** | F. Kolbl |

## 1. Purpose

This document defines the placement and routing rules of the A-vitro2 board, and the process used to apply and verify them. It complements [`requirement.md`](requirement.md) (version 0.7) and the [schematic report](schematic_report/schematic_report.pdf) (schematic revision 0.4).

The device operates in an incubator, close to the culture. The layout must therefore limit noise at the electrodes, heat transfer and leakage currents. Placement determines most of this performance; routing is largely automated.

"Shall" denotes a mandatory rule and "should" an objective. The basis of each rule is indicated as **[R]** user requirement, **[D]** manufacturer recommendation, **[C]** calculation or measured footprint geometry, **[A]** engineering judgement.

## 2. Board

| ID | Rule | Basis |
|---|---|---|
| BRD-1 | The board shall measure 100 mm × 80 mm, in 1.6 mm FR-4 with four copper layers. | [R] |
| BRD-2 | Four M3 non-plated holes shall be provided near the corners, with no copper on any layer within a 7 mm diameter. The standoffs shall not contact any ground. | [R][A] |
| BRD-3 | All front-side components shall be suitable for assembly by JLCPCB. All surface-mount components on the back side are hand-soldered. | [R] |
| BRD-4 | The surface finish should be ENIG. | [A] |
| BRD-5 | Text on the board shall identify each connector, the pinout of J7 and J8, and the ST-LINK warning (CTL-9). It shall be printed on the front side, so that it is readable with the board in its normal position. | [R] |
| BRD-7 | Printed text shall be at least 1.0 mm high with 0.15 mm lines, and at least 0.15 mm away from pads (limits of JLCPCB [9]). A component reference shall be closer to its component than to any other; it is not printed where this is impossible. | [R] |
| BRD-6 | The front side shall carry the name "ALDINI vitro-2", "Neuro-Interface Lab", the open source hardware logo, the signature "F. Kolbl - 2027" and the board revision. | [R] |

### 2.1 Layer stack

| Layer | Content | Copper |
|---|---|---|
| L1, front | Power converters, controller, USB, events; 3.3 V distribution | 1 oz |
| L2, inner | Ground, uninterrupted within each domain | 0.5 oz |
| L3, inner | Ground, uninterrupted within each domain | 0.5 oz |
| L4, back | Analogue stages; ±5 V distribution | 1 oz |

Two ground planes are preferred to one ground and one supply plane: each outer layer has its own reference, at about 0.2 mm. A signal changing from L1 to L4 keeps a ground reference, provided that a ground via is placed beside the signal via.

## 3. Grounds and isolation

| ID | Rule | Basis |
|---|---|---|
| GND-1 | The board has two ground domains only: `GND_USB` (host side) and `GND` (bath side). | [R] |
| GND-2 | The two domains shall never overlap, even on different layers. | [A] |
| GND-3 | Planes, tracks and vias of the two domains shall be at least 5 mm apart on all layers. The only exceptions are the pads of the isolating components and C67. | [A] |
| GND-4 | No conductor shall cross the barrier under U2, U3, U4, U6 or U17. | [D] |
| GND-5 | `GND` shall be a single plane, without a slot between analogue and digital areas. | [A] |
| GND-6 | The analogue area shall be a dead end of the `GND` plane: no return current from the converters, controller, LEDs or switches shall cross it. | [C] |
| GND-7 | L2 and L3 shall carry no track. | [A] |
| GND-8 | The two `GND` planes shall be stitched by vias spaced by about 10 mm, and along the edge of each ground area. | [A] |
| GND-9 | J9 (shield) shall be on the lower edge, in the power area, outside the analogue area. | [A] |

**Pad geometry.** The gap between opposite pads is 7.25 mm for U2, U6 and U17. For U3 and U4, it is only 3.2 mm between pins 3 and 5, which are both unconnected; the nearest connected pins (2 and 6) are 8.3 mm apart, pad to pad.

**Single plane.** The DAC8812 datasheet and the STM32H7 application note recommend separate grounds joined at one point [1, 2]. The objective, i.e. keeping digital return currents out of the analogue area, is met here by GND-6. A physical split would force the SPI, LDAC and ADC signals to cross a slot, which would enlarge their return loops.

**Order of magnitude.** A 200 mA current produces about 0.2 mV per square in one 17.5 µm plane, more than the 125 µV step of the DAC. This justifies GND-6.

## 4. Floorplan

Front view. The analogue area is on the back side.

```
                    event connectors (100 mm edge)
      +-o--------------------------------------------------o-+
 J1   |  HOST AREA (GND_USB)                                 |
 USB  |  F1 U1   J2 J3 J4 J5   U5 U7   U18 U19    J6 ribbon  |
      |                                                      |
      |====U4=====U3==========U2========U6=======U17=========|  barrier
      |                 |                  |                 |
      |  POWER AREA     |  DIGITAL AREA    |  ANALOGUE AREA  |
 J7   |  LC filters     |  U8, Y1, LEDs    |  (back side)    |  J8
 SWD  |                 |  ADC filters     |  U9 to U16      |  to MEA
      |                 |  SW3             |                 |
      +-o----[J9 SHIELD]-----------------------------------o-+
```

| ID | Rule | Basis |
|---|---|---|
| FLP-1 | J1 and J7 shall be on the left 80 mm edge: J1 in the host area, J7 in the `GND` area. | [R] |
| FLP-2 | J2 to J6 shall be on the upper 100 mm edge, and J8 on the right 80 mm edge. | [R] |
| FLP-3 | U8 shall be oriented with pins 26 to 50 (SPI, ADC, LDAC) towards the analogue area and pins 51 to 75 (switch commands, events, USB) towards the barrier. | [C] |
| FLP-4 | U3, U4, L1 and L2 shall be on the side opposite to J8, with L3 and L4 in the host area near U3 and U4. L1 and L2 should be at least 5 mm from U8 and as far as possible from Y1; the strip between them and U8 shall be filled with `GND` and stitched by vias. | [A][C] |
| FLP-5 | No analogue component or track shall be placed under U3, U4, L1 to L4, Y1 or the USB lines. | [A] |
| FLP-6 | The analogue components should be at least 25 mm from U3, U4 and L1 to L4. | [A] |
| FLP-7 | The front side facing the analogue area should carry only static or slow signals. | [A] |

The offset required by FLP-5 and FLP-6 remains necessary despite the planes. At 100 kHz, the skin depth of copper is 0.21 mm, much more than the plane thickness: the planes attenuate electric fields effectively, but low-frequency magnetic fields only slightly.

**Field of L1 and L2.** These are filter inductors, not switching inductors. With 50 mV peak-to-peak at 100 kHz, the ripple current in 22 µH is about 2 mA peak, whereas the switching currents of several hundred mA remain inside U3 and U4. Treated as a dipole (20 turns, 7 mm², effective permeability of 5, all assumed), such an inductor produces about 3 µT at 4.5 mm and induces about 4 µV in a 10 mm track over its plane, negligible for logic signals. The 5 mm distance of FLP-4 is therefore a precaution for the crystal and the controller supplies, at no cost. The dominant sources are U3 and U4 themselves.

**Feasibility.** The footprints occupy about 28 cm², compared with 80 cm² per side. The upper edge is the most constrained: four SMA connectors at a 13 mm pitch and the ribbon connector require about 73 mm, out of 84 mm between the hole areas. The right-angle ribbon connector is about 14 mm deep, i.e. 5 mm more than the vertical version, which sets the depth of the host area.

### 4.1 Edge connectors

| Connector | Part | Position |
|---|---|---|
| J1 | HRO TYPE-C-31-M-12 | Front face 1 mm beyond the board edge, to be flush with the outside of the enclosure. The wall is thinned locally: its thickness plus the gap to the board shall be 1 mm. The limit is about 1.5 mm, set by the fixing pads. |
| J2 to J5 | Kinghelm KH-SMA-KWE17-G, LCSC C530662 | Board edge 4 mm in front of the centre pin, as drawn in the footprint. The thread extends about 16 mm beyond the board, with its axis about 7 mm above it. |
| J6 | HCTL HC-JN254-2-05-W, LCSC C5372873 | Front face aligned with the board edge |

The threads pass through the enclosure wall and are secured by nuts. The board must therefore be inserted towards this wall during assembly.

## 5. Component placement

### 5.1 Allocation

| Area | Side | Components |
|---|---|---|
| Host | Front | J1 to J6, F1, U1, U5, U7, U18, U19, D6, L3, L4, R1 to R4, R9 to R12, R51 to R58, C1, C2, C5, C12, C17 to C20, C68 to C74 |
| Barrier | Front | U2, U3, U4, U6, U17, C67 (not fitted) |
| Power | Front | L1, L2, FB3, R7, R8, R49, C6 to C11, C13 to C16, J9 |
| Digital | Front | U8, Y1, D1 to D3, SW1 to SW3, J7, R5, R6, R13 to R27, R50, C3, C4, C21 to C37, C75 |
| ADC inputs | Front, near U8 | R40, R44, C53, C55, D4, D5, R47, R48, C64 |
| Analogue | Back | U9 to U16, R28 to R39, R41 to R43, R45, R46, C38 to C52, C54, C56 to C63, C65, C66 |
| Output | Right edge | J8 |

Test points shall be accessible when the board is mounted on its development support.

### 5.2 Placement rules

| ID | Component | Rule | Basis |
|---|---|---|---|
| PLC-1 | U1 | Next to J1, with a very short connection to `GND_USB`. | [D] |
| PLC-2 | U2 | R3 to R6 close to U2. Total connection length of each bypass capacitor below 10 mm. | [D] |
| PLC-3 | U3, U4 | L3 and L4 against pin 2 (+Vin), then C5 and C12 on the supply side, returned to pin 1 by a short, wide connection. C6, C7 and C13 against the output pins. | [D][A] |
| PLC-4 | U6, U17 | C20 and C21 (U6), C72 and C75 (U17) within 2 mm of the supply pins, on their respective sides. | [D] |
| PLC-5 | U8 | One 100 nF capacitor per VDD/VSS pair, on the same side as U8 and as close as possible. C24 and C25 at the VCAP pins, C33 to C36 at VDDA and VREF+. | [D] |
| PLC-6 | Y1 | As close as possible to pins 12 and 13, with a local ground area and no other signal nearby. | [D] |
| PLC-7 | R23 to R26 | At the controller end of the lines. | [A] |
| PLC-8 | U9 | C51 and C65 against pin 13, C65 closest. AGNDA, AGNDB and DGND connected directly to the plane by their own vias. | [D] |
| PLC-9 | U10, U11 | Feedback capacitors and resistors against the inverting inputs. U10 and U11 as close as possible to U9. | [D] |
| PLC-10 | U12 | C42 at the input, C44 at the NR pin, R36 with C43 and C66 at the output. | [D] |
| PLC-11 | U14, U15 | R38 and R42 connected to the inputs by separate (Kelvin) tracks from the pads. The input pins shall face the shunt, with R39 and R43 between them against the RG pins. The two connections of each shunt shall be at most 5 mm long and equal within 0.2 mm, pad to pad. | [D][C] |
| PLC-12 | U13 | Between the shunts and J8, with the shortest possible outputs. | [A] |
| PLC-13 | Both channels | Identical, translated placement of the DAC stages (U10, U11). The output stages (U14, U15) are arranged on either side of U13, whose pinout is symmetrical; the mirror image of the INA826 pinout does not exist, so R41 and C54 are on the other side of U15. | [A] |
| PLC-14 | Op-amps, INA826, U13, U16 | 100 nF on each supply, against the pins. | [D] |
| PLC-15 | Back side | At least 1 mm between 0603 components and 2 mm around U9 and U13, for hand soldering. | [A] |
| PLC-16 | D6, U18, U19 | D6 between J6 and the input resistors; C73 and C74 against U18 and U19. | [D][A] |
| PLC-17 | SW3 | Beside the LEDs, near the lower edge. | [R] |

**Shunt connections.** One millimetre of shared track adds about 2 mΩ to the 100 Ω shunt, which is negligible. The critical point is symmetry: the INA826 requires matched input paths to reject the common mode (±3.5 V). In addition, any capacitance on the output side of the shunt draws a current that is measured in error, about 0.44 µA per pF at 3.5 V and 20 kHz, i.e. 0.15 % of the current of the electrode model.

### 5.3 Incubator constraints

| ID | Rule | Basis |
|---|---|---|
| ENV-1 | U3, U4 and U8 are the main heat sources. U12 and R28 to R35 shall be placed as far from them as possible. | [A] |
| ENV-2 | The four resistors R28 to R31 shall be grouped and at the same distance from the heat sources; likewise R32 to R35. | [A] |
| ENV-3 | OUT1 and OUT2 shall be surrounded by `GND`, and at least 1 mm from any ±5 V conductor. In the high-impedance state, a leakage of a few nA would polarise the electrode. | [A] |
| ENV-4 | The summing nodes of U10 and U11 shall be surrounded by `GND`, their potential in operation. | [D] |
| ENV-5 | After assembly, the board shall be cleaned and dried, e.g. 30 min at 85 °C as recommended for the OPA2192, then coated. Connectors, buttons and test points shall be masked. | [D][A] |
| ENV-6 | Condensation on U3 and U4 shall be prevented: their specification is limited to 95 % relative humidity, non-condensing, which is the upper limit of MEC-2. | [D] |

## 6. Routing rules

### 6.1 Net classes

| Class | Nets | Width | Clearance |
|---|---|---|---|
| Default | All others | 0.20 mm | 0.20 mm |
| Fine | Pads of U7, U8, U9 and U13, and tracks under U8 | 0.15 mm | 0.15 mm |
| Supply | `+5V_USB`, `+3.3V`, `+3.3VA`, `+5VA`, `-5VA`, `+3V3_USB` | 0.50 mm minimum, or copper area | 0.20 mm |
| USB | D+ and D- lines | 0.30 mm, pair gap 0.20 mm (about 95 Ω differential for 0.21 mm of FR-4, to be confirmed for the ordered stack) | 0.20 mm |
| Sensitive | Summing nodes, `VREF`, shunt tracks, RG nodes | 0.20 mm | 0.30 mm |
| Output | `DAC_OUT1`, `DAC_OUT2`, `OUT1`, `OUT2` | 0.30 mm | 0.50 mm |

The default via has a 0.6 mm pad and a 0.3 mm hole. These values are well above the minimum published by JLCPCB (0.09 mm tracks and spacing) [9].

**Local reduction at U13.** The Output clearance of 0.50 mm cannot be met between the pins of U13, whose pitch is 0.65 mm. It is reduced to 0.30 mm between tracks within its courtyard, and to 0.15 mm at its pads. The distance to the ±5 V tracks remains at least 1 mm (ENV-3).

### 6.2 Current capacity

Temperature rise of outer tracks in 35 µm copper, from the IPC-2221 relation I = 0.048 ΔT^0.44 A^0.725 (A in square mils), and voltage drop at 20 °C.

| Conductor | Current | Width | Density | Temperature rise | Voltage drop |
|---|---|---|---|---|---|
| `+5V_USB`, budget | 285 mA | 0.8 mm | 10 A/mm² | 0.1 K | 8 mV over 40 mm |
| USB input, limit of the port | 500 mA | 0.5 mm | 29 A/mm² | 0.9 K | 5 mV over 10 mm |
| `+3.3V` copper area, budget | 200 mA | 2 mm | 3 A/mm² | < 0.1 K | 2 mV over 35 mm |
| `+3.3V` copper area, converter limit | 500 mA | 2 mm | 7 A/mm² | 0.1 K | 5 mV over 35 mm |
| `+3.3V` tracks on L1 that join the parts of this area | 500 mA | 0.6 mm | 24 A/mm² | 0.7 K | 9 mV from C13 to the farthest pin of U8 (computed on the routed copper) |
| `+5VA`, `-5VA`, budget | 20 mA | 0.5 mm | 1 A/mm² | < 0.1 K | 2 mV over 100 mm |
| `+5VA`, `-5VA`, converter limit | 200 mA | 0.5 mm | 11 A/mm² | 0.1 K | 21 mV over 100 mm |
| `OUT1`, `OUT2`, peak | 32 mA | 0.3 mm | 3 A/mm² | < 0.1 K | < 1 mV |
| One via, 0.3 mm hole, 18 µm plating (assumed) | 500 mA | - | 29 A/mm² | 1 K | 1 mV |

Heating of the tracks is negligible. The widths are therefore set by voltage drop and inductance, and the +3.3 V supply of U8 is distributed by a copper area on L4. The temperature of U8 depends on its own dissipation (about 0.7 W), not on its tracks; the ground vias and planes around it are the heat path.

### 6.3 Rules

| ID | Rule | Basis |
|---|---|---|
| RTE-1 | Signals are routed on L1 and L4 only. | [A] |
| RTE-2 | Each summing node shall remain on L4, without a via. The I/V nodes shall be shorter than 10 mm and the bipolar nodes, which connect five components, shorter than 12 mm, measured outside the pads. | [D][A] |
| RTE-3 | The SPI and LDAC lines shall change layer once at most, with an adjacent ground via, and shall not run along an analogue track. | [A] |
| RTE-4 | `VREF` shall be distributed from the output of U12 (C66, R36 and C43) by separate branches to U9 and to R30 and R34. As a static, low-impedance node, it may change layer. | [A] |
| RTE-5 | The ±5 V rails shall reach the analogue area after the LC filters, without passing under U8. | [A] |
| RTE-6 | The common resistance of the DAC analogue ground connections shall remain well below 76 mΩ, which represents 1 LSB at 2 mA. | [D] |
| RTE-7 | `IMON1`, `IMON2` and `VMID` shall be kept away from the SPI lines and switch commands. | [A] |
| RTE-8 | `GND` shall fill the free areas of L1 and L4 in the bath domain, and `GND_USB` in the host domain, with no isolated copper. | [D] |
| RTE-9 | No track shall bend by more than 45°, including at the exit of a via. T-junctions are allowed. | [R] |
| RTE-10 | The feedback connections of the DAC (RFBA, RFBB), driven by the outputs of U10 and U11, may change layer to leave L4 free for the summing nodes. | [A] |

### 6.4 Manufacturing limits

Limits published by JLCPCB for four layers and 35 µm copper [9], read on 30 December 2026, and values applied by the design rules of the project.

| Item | JLCPCB minimum | Project |
|---|---|---|
| Track width, spacing | 0.09 mm, 0.09 mm | 0.15 mm, 0.15 mm |
| Via hole, via diameter | 0.15 mm, 0.25 mm | 0.3 mm, 0.6 mm |
| Spacing between via holes | 0.2 mm | 0.5 mm |
| Via hole to track | 0.2 mm | 0.25 mm |
| Plated hole of a pad to a track | 0.28 mm | 0.28 mm |
| Plated hole of a pad to inner copper | 0.3 mm | 0.3 mm |
| Annular ring of a pad | 0.15 mm (0.20 mm recommended) | 0.15 mm |
| Copper to routed board edge | 0.2 mm | 0.3 mm |
| Text height, line width | 1.0 mm, 0.15 mm | 1.0 mm, 0.15 mm |
| Silkscreen to pad | 0.15 mm | 0.15 mm (0.14 mm for the library test points) |

The vias shall be ordered covered with solder mask ("tented"). Vias filled with solder mask ("plugged") require 0.35 mm to the neighbouring mask openings, which this board does not respect.

`make rules` writes these limits to the project, and `make silkscreen` redraws the texts and references without changing the copper. Seven DRC warnings remain: the outlines of J1, J6 and J9 extend beyond the board edge, as the connectors do, and are cut by the manufacturer.

## 7. Process

| Step | Content | Tool | Exit criterion |
|---|---|---|---|
| 1 | Final connectors, footprints and part availability | KiCad, JLCPCB library | Every footprint checked against its datasheet |
| 2 | Outline, holes, stack, net classes, barrier, keep-out areas | Script | Rules of Sections 2, 3 and 6.1 present in the project |
| 3 | Placement from a versioned position table (reference, x, y, angle, side) | Script | Automatic checks of Section 8 passed |
| 4 | **Review of the placement by the author** | KiCad | Explicit approval before any routing |
| 5 | Ground planes and supply areas | Script | No interruption of L2 and L3 within a domain |
| 6 | Critical tracks, then locked (Section 7.1) | Script or manual | Visual review |
| 7 | Remaining tracks, ground fills of L1 and L4, stitching vias (Section 7.2) | Script | 100 % routed, critical tracks unchanged |
| 8 | Verification and corrections | DRC and scripts | All criteria of Section 8 |
| 9 | **Final review by the author**, then fabrication files | KiCad | Explicit approval before ordering |

Routing shall not compensate for a poor placement: if step 7 fails or requires many vias, the process returns to step 3.

### 7.1 Tracks routed before the autorouter

The autorouter considers widths, clearances and keep-out areas, but not the sensitivity of a node. The following are therefore routed first and locked, in this order of priority:

| Priority | Tracks | Constraint |
|---|---|---|
| 1 | `DAC_OUT1`, `DAC_OUT2`, `OUT1`, `OUT2`; shunt connections and RG nodes of U14 and U15; summing nodes of U10 and U11 | L4 only, no via |
| 2 | `VREF`, `IMON1`, `IMON2`, `VMID` | Away from switching signals |
| 3 | Crystal, USB pairs, SPI and LDAC | One via at most for SPI and LDAC, none for the crystal and USB |
| 4 | Decoupling and VCAP of U8, converter loops and LC filters, ±5 V and 3.3 V distribution | Short and wide |

The tracks are listed in `layout/critical_tracks.csv` (net, layer, width, coordinates), drawn and locked by `make critical`, and checked by `make check`. A track corrected by hand in KiCad must also be corrected in this file.

The autorouter shall be prevented from using L2 and L3, the barrier, and the analogue area for signals that do not belong to it.

### 7.2 Remaining tracks

Freerouting 2.6.0 was tried in four configurations of 8 minutes each. Every result left 3 to 8 connections open and contained more than 300 clearance errors. The remaining connections were therefore routed by a purpose-written maze router with rip-up and retry, using the same classes and clearances. The critical tracks are fixed obstacles, and the 3.3 V connections are routed first: signals cut the `+3.3V` area of L4 into several parts, which are joined by tracks on L1.

The result is stored in `layout/remaining_tracks.csv`, together with the stitching vias. `make complete` draws these tracks and fills the free copper of L1 and L4 with the ground of each domain. It discards every track that is not locked, including those drawn by hand. The router itself is not part of the repository.

## 8. Verification

| ID | Check | Criterion |
|---|---|---|
| CHK-1 | KiCad DRC, including schematic parity | No error, no unconnected item |
| CHK-2 | Copper distance between the two ground domains, on all layers | At least 5 mm, except listed pads |
| CHK-3 | Overlap between `GND` and `GND_USB` | None |
| CHK-4 | Tracks on L2 and L3 | None |
| CHK-5 | Distance from the analogue components to U3, U4 and L1 to L4 | Shortest distances listed; objective 25 mm |
| CHK-6 | Length and layer of the summing nodes | Below 10 mm (I/V) and 12 mm (bipolar), L4 only, no via |
| CHK-7 | Distance of decoupling capacitors to their pins | 2 mm for U6 and U17; list of distances for the others |
| CHK-8 | Layer changes of SPI and LDAC | One at most, ground via within 1.6 mm |
| CHK-9 | Surroundings of OUT1 and OUT2 | At least 1 mm from ±5 V |
| CHK-10 | Side of each component | Conforms to Section 5.1 |
| CHK-11 | Copper around the mounting holes | None within 7 mm diameter |
| CHK-12 | Shunt to INA826 connections | At most 5 mm, equal within 0.2 mm |
| CHK-13 | L1 and L2 to U8, courtyard to courtyard | At least 5 mm |
| CHK-14 | ±5 V tracks under U8 | None |
| CHK-15 | Bends of tracks | At most 45° |
| CHK-16 | Locked tracks compared with `critical_tracks.csv` | Same number of items |

## 9. Enclosure and shield

- The conductive tape shall leave a clear insulating margin around the USB and SMA openings. Contact with their shells would connect `GND` to `GND_USB` and cancel the isolation.
- The inner face of the tape should be insulated wherever it could touch the board.
- The tape sections shall be electrically continuous and connected only at J9.
- The shield attenuates electric fields, not the low-frequency magnetic field of the converters.
- The Dupont leads to the MEA remain outside the shield. They should be short, and each output lead twisted with a bath lead.

## 10. Open points

| No. | Open point | Consequence |
|---|---|---|
| 1 | Dedicated SMA footprint, drawn from the manufacturer drawing: to be checked against a real part before ordering | Assembly of J2 to J5 |
| 2 | Low JLCPCB stock on 28 December 2026: 3 units of TMR 0521 (C7073547) and 8 of TMR 0510 (C6286549) | Early reservation, or assembly by hand |
| 3 | The footprint used for U3 and U4 belongs to another Traco series. Pin order, pitch and orientation match the TMR 2 drawing; its outline is about 1 mm larger in each direction | None: conservative |
| 4 | Effect of the input filter (L3, L4), whose capacitors are limited by the USB specification to less than the Traco recommendation [11] | Measurement on the prototype |
| 5 | Filter values R40/C53 and R44/C55 (ADC protection in case of a short circuit) | Values only, same footprints |
| 6 | Exact thickness of the ordered stack | USB track geometry |
| 7 | Enclosure and visibility of the LEDs | Position of D1 to D3 |
| 8 | Visual review of the tracks placed by the router, in particular the switch commands `CHx_ON` and `CHx_SHORT` in the analogue area | Step 9 |
| 9 | Availability of the 74LVC2G17 and SP0504BAHT, and quantity of ISO6740F (two per board) | Assembly of the event inputs |
| 10 | Shielding of the inductor finally chosen for L1 and L2 | A shielded type is required by the estimate of Section 4 |

## 11. References

1. Texas Instruments, *DAC8812 Datasheet*, SBAS349F, Section 11. <https://www.ti.com/lit/gpn/dac8812>
2. STMicroelectronics, *AN4938: Getting started with STM32H74xI/G and STM32H75xI/G hardware development*, Sections 7 and 9. <https://www.st.com/resource/en/application_note/an4938-getting-started-with-stm32h74xig-and-stm32h75xig-mcu-hardware-development-stmicroelectronics.pdf>
3. Texas Instruments, *OPA2192 Datasheet*, SBOS620E, Section 11. <https://www.ti.com/lit/gpn/opa2192>
4. Texas Instruments, *INA826 Datasheet*, SBOS562G, Section 11. <https://www.ti.com/lit/gpn/ina826>
5. Texas Instruments, *REF50xx Datasheet*, SBOS410O, Section 9.4. <https://www.ti.com/lit/gpn/ref50>
6. Texas Instruments, *ISO674x Datasheet*, SLLSFJ6G, Section 12. <https://www.ti.com/lit/gpn/iso6740>
7. Analog Devices, *ADuM3160 Datasheet*, Rev. D. <https://www.analog.com/media/en/technical-documentation/data-sheets/ADuM3160.pdf>
8. Traco Power, *TMR 2 Series Datasheet*. <https://www.tracopower.com/products/tmr2.pdf>
9. JLCPCB, *PCB Manufacturing Capabilities*. <https://jlcpcb.com/capabilities/pcb-capabilities>
10. STMicroelectronics, *USBLC6-2 Datasheet*. <https://www.st.com/resource/en/datasheet/usblc6-2.pdf>
11. Traco Power, *TMR 2 Series, EMI Consideration*, January 2024. <https://www.tracopower.com/sites/default/files/products/application_notes/tmr2_emc_consideration.pdf>

---

F. Kolbl, 30 December 2026
