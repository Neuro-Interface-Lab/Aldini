# A-vitro2: Placement and Routing Specification

| | |
|---|---|
| **Project** | Aldini |
| **Device** | A-vitro2, two-channel voltage-controlled stimulator for microelectrode arrays |
| **Version** | 0.2 (draft) |
| **Date** | 28 December 2026 |
| **Author** | F. Kolbl |

## 1. Purpose

This document defines the placement and routing rules of the A-vitro2 board, and the process used to apply and verify them. It complements [`requirement.md`](requirement.md) (version 0.6) and the [schematic report](schematic_report/schematic_report.pdf) (schematic revision 0.3).

The device operates in an incubator, close to the culture. The layout must therefore limit noise at the electrodes, heat transfer and leakage currents. Placement determines most of this performance; routing is largely automated.

"Shall" denotes a mandatory rule and "should" an objective. The basis of each rule is indicated as **[R]** user requirement, **[D]** manufacturer recommendation, **[C]** calculation or measured footprint geometry, **[A]** engineering judgement.

## 2. Board

| ID | Rule | Basis |
|---|---|---|
| BRD-1 | The board shall measure 100 mm × 80 mm, in 1.6 mm FR-4 with four copper layers. | [R] |
| BRD-2 | Four M3 non-plated holes shall be provided near the corners, with no copper on any layer within a 7 mm diameter. The standoffs shall not contact any ground. | [R][A] |
| BRD-3 | All front-side components shall be suitable for assembly by JLCPCB. All surface-mount components on the back side are hand-soldered. | [R] |
| BRD-4 | The surface finish should be ENIG. | [A] |
| BRD-5 | Text on the board shall identify each connector, the pinout of J7 and J8, and the ST-LINK warning (CTL-9). | [R] |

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
| GND-4 | No conductor shall cross the barrier under U2, U3, U4 or U6. | [D] |
| GND-5 | `GND` shall be a single plane, without a slot between analogue and digital areas. | [A] |
| GND-6 | The analogue area shall be a dead end of the `GND` plane: no return current from the converters, controller, LEDs or switches shall cross it. | [C] |
| GND-7 | L2 and L3 shall carry no track. | [A] |
| GND-8 | The two `GND` planes shall be stitched by vias spaced by about 10 mm, and along the edge of each ground area. | [A] |
| GND-9 | J9 (shield) shall be on the lower edge, in the power area, outside the analogue area. | [A] |

**Pad geometry.** The gap between opposite pads is 7.25 mm for U2 and U6. For U3 and U4, it is only 3.2 mm between pins 3 and 5, which are both unconnected; the nearest connected pins (2 and 6) are 8.3 mm apart, pad to pad.

**Single plane.** The DAC8812 datasheet and the STM32H7 application note recommend separate grounds joined at one point [1, 2]. The objective, i.e. keeping digital return currents out of the analogue area, is met here by GND-6. A physical split would force the SPI, LDAC and ADC signals to cross a slot, which would enlarge their return loops.

**Order of magnitude.** A 200 mA current produces about 0.2 mV per square in one 17.5 µm plane, more than the 125 µV step of the DAC. This justifies GND-6.

## 4. Floorplan

Front view. The analogue area is on the back side.

```
                    event connectors (100 mm edge)
      +-o--------------------------------------------------o-+
 J1   |  HOST AREA (GND_USB)                                 |
 USB  |  F1 U1 U5            J6 ribbon   J2 J3 J4 J5    U7   |
      |                                                      |
      |====U4=====U3==========U2============U6===============|  barrier
      |                 |                  |                 |
      |  POWER AREA     |  DIGITAL AREA    |  ANALOGUE AREA  |
 J7   |  LC filters     |  U8, Y1, LEDs    |  (back side)    |  J8
 SWD  |                 |  ADC filters     |  U9 to U16      |  to MEA
      |                 |                  |                 |
      +-o----[J9 SHIELD]-----------------------------------o-+
```

| ID | Rule | Basis |
|---|---|---|
| FLP-1 | J1 and J7 shall be on the left 80 mm edge: J1 in the host area, J7 in the `GND` area. | [R] |
| FLP-2 | J2 to J6 shall be on the upper 100 mm edge, and J8 on the right 80 mm edge. | [R] |
| FLP-3 | U8 shall be oriented with pins 26 to 50 (SPI, ADC, LDAC) towards the analogue area and pins 51 to 75 (switch commands, events, USB) towards the barrier. | [C] |
| FLP-4 | U3, U4, L1 and L2 shall be on the side opposite to J8, with L3 and L4 in the host area near U3 and U4. | [A] |
| FLP-5 | No analogue component or track shall be placed under U3, U4, L1 to L4, Y1 or the USB lines. | [A] |
| FLP-6 | The analogue components should be at least 25 mm from U3, U4 and L1 to L4. | [A] |
| FLP-7 | The front side facing the analogue area should carry only static or slow signals. | [A] |

The offset required by FLP-5 and FLP-6 remains necessary despite the planes. At 100 kHz, the skin depth of copper is 0.21 mm, much more than the plane thickness: the planes attenuate electric fields effectively, but low-frequency magnetic fields only slightly.

**Feasibility.** The footprints occupy about 28 cm², compared with 80 cm² per side. The upper edge is the most constrained: four SMA connectors at a 13 mm pitch and the ribbon connector require about 73 mm, out of 84 mm between the hole areas. The right-angle ribbon connector is about 14 mm deep, i.e. 5 mm more than the vertical version, which sets the depth of the host area.

### 4.1 Edge connectors

| Connector | Part | Position |
|---|---|---|
| J2 to J5 | Kinghelm KH-SMA-KWE17-G, LCSC C530662 | Board edge 4 mm in front of the centre pin, as drawn in the footprint. The thread extends about 16 mm beyond the board, with its axis about 7 mm above it. |
| J6 | HCTL HC-JN254-2-05-W, LCSC C5372873 | Front face aligned with the board edge |

The threads pass through the enclosure wall and are secured by nuts. The board must therefore be inserted towards this wall during assembly.

## 5. Component placement

### 5.1 Allocation

| Area | Side | Components |
|---|---|---|
| Host | Front | J1 to J6, F1, U1, U5, U7, L3, L4, R1 to R4, R9 to R12, C1, C2, C5, C12, C17 to C20 |
| Barrier | Front | U2, U3, U4, U6, C67 (not fitted) |
| Power | Front | L1, L2, FB3, R7, R8, R49, C6 to C11, C13 to C16, J9 |
| Digital | Front | U8, Y1, D1 to D3, SW1, SW2, J7, R5, R6, R13 to R27, C3, C4, C21 to C37 |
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
| PLC-4 | U6 | C20 and C21 within 2 mm of the supply pins, on their respective sides. | [D] |
| PLC-5 | U8 | One 100 nF capacitor per VDD/VSS pair, on the same side as U8 and as close as possible. C24 and C25 at the VCAP pins, C33 to C36 at VDDA and VREF+. | [D] |
| PLC-6 | Y1 | As close as possible to pins 12 and 13, with a local ground area and no other signal nearby. | [D] |
| PLC-7 | R23 to R26 | At the controller end of the lines. | [A] |
| PLC-8 | U9 | C51 and C65 against pin 13, C65 closest. AGNDA, AGNDB and DGND connected directly to the plane by their own vias. | [D] |
| PLC-9 | U10, U11 | Feedback capacitors and resistors against the inverting inputs. U10 and U11 as close as possible to U9. | [D] |
| PLC-10 | U12 | C42 at the input, C44 at the NR pin, R36 with C43 and C66 at the output. | [D] |
| PLC-11 | U14, U15 | R38 and R42 connected to the inputs by separate (Kelvin) tracks from the pads. R39 and R43 against the RG pins. Symmetrical input tracks. | [D] |
| PLC-12 | U13 | Between the shunts and J8, with the shortest possible outputs. | [A] |
| PLC-13 | Both channels | Identical, translated placement of the two channels. | [A] |
| PLC-14 | Op-amps, INA826, U13, U16 | 100 nF on each supply, against the pins. | [D] |
| PLC-15 | Back side | At least 1 mm between 0603 components and 2 mm around U9 and U13, for hand soldering. | [A] |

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
| Fine | Escape from U8, U9, U7 and U13 | 0.15 mm | 0.15 mm |
| Supply | `+5V_USB`, `+3.3V`, `+3.3VA`, `+5VA`, `-5VA`, `+3V3_USB` | 0.50 mm minimum, or copper area | 0.20 mm |
| USB | D+ and D- lines | 90 Ω differential, to be calculated for the ordered stack | 0.20 mm |
| Sensitive | Summing nodes, `VREF`, shunt tracks, RG nodes | 0.20 mm | 0.30 mm |
| Output | `DAC_OUT1`, `DAC_OUT2`, `OUT1`, `OUT2` | 0.30 mm | 0.50 mm |

The default via has a 0.6 mm pad and a 0.3 mm hole. These values are well above the minimum published by JLCPCB (0.09 mm tracks and spacing) [9]. A 0.30 or 0.50 mm clearance may be reduced locally at component pads.

### 6.2 Rules

| ID | Rule | Basis |
|---|---|---|
| RTE-1 | Signals are routed on L1 and L4 only. | [A] |
| RTE-2 | Each summing node shall remain on L4, without a via, and be shorter than 10 mm. | [D][A] |
| RTE-3 | The SPI and LDAC lines shall change layer once at most, with an adjacent ground via, and shall not run along an analogue track. | [A] |
| RTE-4 | `VREF` shall be distributed from C43 by separate branches to U9 and to R30 and R34. | [A] |
| RTE-5 | The ±5 V rails shall reach the analogue area after the LC filters, without passing under U8. | [A] |
| RTE-6 | The common resistance of the DAC analogue ground connections shall remain well below 76 mΩ, which represents 1 LSB at 2 mA. | [D] |
| RTE-7 | `IMON1`, `IMON2` and `VMID` shall be kept away from the SPI lines and switch commands. | [A] |
| RTE-8 | `GND` shall fill the free areas of L1 and L4 in the bath domain, and `GND_USB` in the host domain, with no isolated copper. | [D] |

## 7. Process

| Step | Content | Tool | Exit criterion |
|---|---|---|---|
| 1 | Final connectors, footprints and part availability | KiCad, JLCPCB library | Every footprint checked against its datasheet |
| 2 | Outline, holes, stack, net classes, barrier, keep-out areas | Script | Rules of Sections 2, 3 and 6.1 present in the project |
| 3 | Placement from a versioned position table (reference, x, y, angle, side) | Script | Automatic checks of Section 8 passed |
| 4 | **Review of the placement by the author** | KiCad | Explicit approval before any routing |
| 5 | Ground planes and supply areas | Script | No interruption of L2 and L3 within a domain |
| 6 | Critical tracks, then locked (Section 7.1) | Script or manual | Visual review |
| 7 | Remaining tracks | Freerouting | 100 % routed, critical tracks unchanged |
| 8 | Verification and corrections | DRC and scripts | All criteria of Section 8 |
| 9 | **Final review by the author**, then fabrication files | KiCad | Explicit approval before ordering |

Routing shall not compensate for a poor placement: if step 7 fails or requires many vias, the process returns to step 3.

### 7.1 Tracks routed before the autorouter

The autorouter considers widths, clearances and keep-out areas, but not the sensitivity of a node. The following are therefore routed first and locked:

1. converter input and output loops, LC filters;
2. summing nodes and feedback of U10 and U11, `VREF`;
3. Kelvin connections of the shunts, RG nodes;
4. `DAC_OUT1`, `DAC_OUT2`, `OUT1`, `OUT2`;
5. crystal, VCAP and controller decoupling;
6. USB pairs;
7. SPI and LDAC lines.

The autorouter shall be prevented from using L2 and L3, the barrier, and the analogue area for signals that do not belong to it.

## 8. Verification

| ID | Check | Criterion |
|---|---|---|
| CHK-1 | KiCad DRC, including schematic parity | No error, no unconnected item |
| CHK-2 | Copper distance between the two ground domains, on all layers | At least 5 mm, except listed pads |
| CHK-3 | Overlap between `GND` and `GND_USB` | None |
| CHK-4 | Tracks on L2 and L3 | None |
| CHK-5 | Distance from the analogue components to U3, U4 and L1 to L4 | Shortest distances listed; objective 25 mm |
| CHK-6 | Length and layer of the summing nodes | Below 10 mm, L4 only, no via |
| CHK-7 | Distance of decoupling capacitors to their pins | 2 mm for U6; list of distances for the others |
| CHK-8 | Layer changes of SPI and LDAC | One at most, ground via adjacent |
| CHK-9 | Surroundings of OUT1 and OUT2 | At least 1 mm from ±5 V |
| CHK-10 | Side of each component | Conforms to Section 5.1 |
| CHK-11 | Copper around the mounting holes | None within 7 mm diameter |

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
| 8 | Installation of Freerouting | Step 7 |

## 11. References

1. Texas Instruments, *DAC8812 Datasheet*, SBAS349F, Section 11. <https://www.ti.com/lit/gpn/dac8812>
2. STMicroelectronics, *AN4938: Getting started with STM32H74xI/G and STM32H75xI/G hardware development*, Sections 7 and 9. <https://www.st.com/resource/en/application_note/an4938-getting-started-with-stm32h74xig-and-stm32h75xig-mcu-hardware-development-stmicroelectronics.pdf>
3. Texas Instruments, *OPA2192 Datasheet*, SBOS620E, Section 11. <https://www.ti.com/lit/gpn/opa2192>
4. Texas Instruments, *INA826 Datasheet*, SBOS562G, Section 11. <https://www.ti.com/lit/gpn/ina826>
5. Texas Instruments, *REF50xx Datasheet*, SBOS410O, Section 9.4. <https://www.ti.com/lit/gpn/ref50>
6. Texas Instruments, *ISO674x Datasheet*, SLLSFJ6G, Section 12. <https://www.ti.com/lit/gpn/iso6740>
7. Analog Devices, *ADuM3160 Datasheet*, Rev. D. <https://www.analog.com/media/en/technical-documentation/data-sheets/ADuM3160.pdf>
8. Traco Power, *TMR 2 Series Datasheet*. <https://www.tracopower.com/products/tmr2.pdf>
9. JLCPCB, *PCB Manufacturing Capabilities*. <https://jlcpcb.com/capabilities/Capabilities>
10. STMicroelectronics, *USBLC6-2 Datasheet*. <https://www.st.com/resource/en/datasheet/usblc6-2.pdf>
11. Traco Power, *TMR 2 Series, EMI Consideration*, January 2024. <https://www.tracopower.com/sites/default/files/products/application_notes/tmr2_emc_consideration.pdf>

---

F. Kolbl, 28 December 2026
