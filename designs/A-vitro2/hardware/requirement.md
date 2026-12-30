# A-vitro2: Hardware Requirements Specification

| | |
|---|---|
| **Project** | Aldini |
| **Device** | A-vitro2, two-channel voltage-controlled stimulator for microelectrode arrays |
| **Version** | 0.7 (draft) |
| **Date** | 30 December 2026 |
| **Author** | F. Kolbl |

## 1. Context and experimental objective

### 1.1 Scientific context

Microelectrode arrays (MEAs) give long-term, non-invasive electrical access to neuronal cultures. Extracellular stimulation through the array is commonly delivered as biphasic rectangular pulses, and the influence of pulse shape, amplitude and polarity on the evoked response has been characterised in dissociated cortical cultures [1]. Multichannel voltage stimulators have been developed for this purpose [2].

Two limitations motivate the present device:

- **Waveform.** Many stimulators are designed around rectangular pulses. Studying the effect of the waveform itself requires arbitrary, user-defined signals.
- **Frequency.** Comparing conventional and supra-physiological (kilohertz-range) stimulation requires a single instrument with a known response over the whole range, so that observed differences can be attributed to the stimulus and not to the instrument.

### 1.2 Experimental objective

A-vitro2 shall deliver two independent, synchronous, user-defined voltage waveforms to selected electrodes of an MEA, from DC to at least 20 kHz, while the culture remains in the incubator. It shall provide timing signals that allow stimulation to be aligned with external recordings.

### 1.3 Experimental configuration

- The electrodes are accessed at the MEA preamplifier, using Dupont-type jumper wires for the prototype version. The user selects the stimulated electrodes manually and the device performs no electrode multiplexing.
- The stimulator is placed inside the incubator, at most 10 to 15 cm from the MEA, to limit lead length.
- The host computer and the recording system remain outside the incubator.

### 1.4 Scope

This version covers voltage-controlled stimulation *in vitro*. Neural recording is excluded from this design, and may be considered in other future versions to focus on closed-loop stimulation strategies.

## 2. Conventions

"Shall" denotes a mandatory requirement and "should" a design objective. The status column distinguishes:

- **S** (specified): requirement set by the experimental need or by a design decision already made;
- **P** (proposed): engineering value to be confirmed at design review.

Unless stated otherwise, voltages are referred to the stimulator isolated ground, which is connected to the culture bath reference.

## 3. System overview

```
  outside incubator   |   inside incubator
                      |
                      |   +-----------+
  Host PC  ---(1)---->|-->|           |--SPI--> DAC8812 (2 channels)
  (Python) <--(2)-----|---|           |            |
                      |   |           |         I/V + bipolar stage
                      |   | STM32H743 |            |
                      |   |           |         (reconstruction filter)
                      |   |           |            |
                      |   |           |<--ADC-- current sensing
                      |   |           |            |
                      |   |           |--ctrl-> output switch ----> MEA
  Recording           |   |           |         (active/shorted/high-Z)
  system   <--(3)---->|---|           |
                      |   +-----------+

  Isolation barrier: USB data and power, events (Section 4.8)

  (1) USB virtual COM port: commands, waveforms
  (2) USB virtual COM port: status, stored current samples
  (3) 4 event outputs (SMA + ribbon) and 4 event inputs (ribbon only)
```

Current samples are captured on demand in device memory during stimulation and transferred to the host afterwards; they are not streamed in real time. The reconstruction filter, shown in parentheses, is a passive network that can be bypassed at assembly (Section 5.4).

## 4. Requirements

### 4.1 Stimulation output

| ID | Requirement | Status |
|---|---|---|
| OUT-1 | The device shall provide two independently programmable, voltage-controlled output channels. | S |
| OUT-2 | Each channel shall reproduce arbitrary user-defined waveforms, including biphasic pulses. | S |
| OUT-3 | Each output shall be single-ended, referred to the culture bath reference, with a range of at least ±3.5 V, symmetrical about 0 V. | S |
| OUT-4 | The converter full-scale range should be ±4.096 V, i.e. a 125 µV step, leaving margin for offset and gain calibration. | P |
| OUT-5 | The residual output offset after calibration should not exceed 1 mV. | P |
| OUT-6 | Each output should deliver at least ±2 mA and remain stable with a capacitive load of up to 1 nF. | P |

### 4.2 Conversion and dynamic performance

| ID | Requirement | Status |
|---|---|---|
| DYN-1 | The usable signal bandwidth shall extend from DC to at least 20 kHz. | S |
| DYN-2 | Digital-to-analogue conversion shall use the DAC8812 (dual, 16-bit, multiplying). | S |
| DYN-3 | Grade C of the DAC8812 (INL ±1 LSB maximum) should be used. | P |
| DYN-4 | The update rate should reach 1 MS/s per channel with both channels active. | P |
| DYN-5 | Both channels shall be updated simultaneously, through the common LDAC signal. | S |
| DYN-6 | The inter-channel skew at the outputs should not exceed 100 ns. | P |
| DYN-7 | The reconstruction filter shall be a passive RC low-pass that can be bypassed at assembly, by fitting a 0 Ω resistor and leaving the capacitor unpopulated. | S |
| DYN-8 | SINAD should be at least 80 dB at 1 kHz and 74 dB (12 effective bits) at 20 kHz, for a 7 V peak-to-peak sine wave in a 100 kHz measurement bandwidth. | P |
| DYN-9 | When fitted, the filter should be first-order with a -3 dB frequency of about 200 kHz, e.g. 220 Ω and 3.3 nF. It should be placed upstream of the current-sensing shunt. | P |
| DYN-10 | The output amplifier shall be stable in both filter configurations. | P |

### 4.3 Output states and charge balancing

| ID | Requirement | Status |
|---|---|---|
| BAL-1 | Each channel shall provide a short-circuit state connecting its output to the bath reference, for passive charge balancing or to neutralise the channel. | S |
| BAL-2 | Each channel should also provide a high-impedance state. | P |
| BAL-3 | The state of each channel shall be controlled independently and synchronously with the waveform. | P |
| BAL-4 | The driver shall be disconnected from the electrode before the short circuit is applied. | P |
| BAL-5 | Switch charge injection should be below 5 pC. | P |

### 4.4 Event outputs and inputs

| ID | Requirement | Status |
|---|---|---|
| EVT-1 | The device shall provide four digital event outputs. | S |
| EVT-2 | Each event output shall be available on an individual SMA connector, and all four on a common ribbon-cable connector. | S |
| EVT-3 | The event assigned to each output shall be configurable in firmware. | S |
| EVT-4 | Available events shall include at least "stimulation on" and "stimulation output non-zero". | S |
| EVT-5 | Additional events should include sequence start, channel shorted, and a user-defined marker attached to waveform samples. | P |
| EVT-6 | Event timing should be generated by hardware, with jitter relative to the DAC update below one sample period. | P |
| EVT-7 | The advance or delay of each event should be adjustable, so that it can drive artefact blanking in a recording system. | P |
| EVT-8 | Outputs should be buffered, 3.3 V, TTL-compatible and short-circuit protected. | P |
| EVT-9 | The device shall provide four digital event inputs, on the ribbon-cable connector only, so that an external system can trigger stimulation. | S |
| EVT-10 | The ribbon-cable connector shall carry the four outputs, the four inputs and two ground conductors, the grounds separating the outputs from the inputs. | S |
| EVT-11 | Inputs should accept 3.3 V and 5 V TTL levels and be protected against electrostatic discharge. An open input, or an unpowered host side, shall read as inactive. | P |
| EVT-12 | At least two inputs should reach a hardware trigger input of a timer, so that stimulation can start without interrupt latency. All inputs should be usable as interrupts. | P |

### 4.5 Control and waveform memory

| ID | Requirement | Status |
|---|---|---|
| CTL-1 | The controller should be an STM32H743 (Cortex-M7, up to 480 MHz, 1 MB RAM), in a package shared with other members of the family to secure supply. | P |
| CTL-2 | The device shall be controlled through the Python package shared by all Aldini designs. | S |
| CTL-3 | Playback, once started, shall not depend on host timing. | P |
| CTL-4 | The maximum duration of a non-repeated waveform is not specified for this prototype. It shall be derived from the available memory and reported to the user (Section 5.3). | S |
| CTL-5 | The host link shall be a USB connection exposing a virtual COM port. | S |
| CTL-6 | The link shall be bidirectional: commands and waveforms to the device; status and current samples to the host. | S |
| CTL-7 | The controller clock shall be derived from an external quartz crystal. | S |
| CTL-8 | An internal ST-LINK connector (SWD) shall be provided for programming and debugging, in addition to USB. It need not be accessible to the end user. | S |
| CTL-9 | The ST-LINK shall not be connected while an MEA is attached, because it ties the isolated ground to the ground of the PC (PWR-2). This warning shall appear on the schematic and should be marked on the board. | P |
| CTL-10 | The device shall provide at least three surface-mount LEDs: power (red), status (green) and stimulation on (green). The two green LEDs shall be driven by the firmware and also be usable for debugging. | S |
| CTL-11 | LED placement shall be defined together with the enclosure, so that all three remain visible when it is closed. | S |
| CTL-12 | A user push-button, read by the firmware, shall be provided beside the LEDs for debugging and for test or characterisation programs, e.g. to confirm that a known load is connected. It shall have no function in normal operation. | S |

### 4.6 Current measurement

| ID | Requirement | Status |
|---|---|---|
| CUR-1 | The device shall be able to measure the output current of each channel and return the samples to the host. | S |
| CUR-2 | Real-time streaming is not required. Samples shall be stored in device memory and transferred on request. | S |
| CUR-3 | Current measurement shall be started on demand, by software command, for a determined duration, set as one or several stimulation periods. It shall be inactive otherwise. | S |
| CUR-4 | The first acquired period should also be selectable, so that steady state can be observed after a given number of repetitions. | P |
| CUR-5 | Current sampling should be synchronous with the DAC update, at up to 1 MS/s per channel, both channels being sampled simultaneously. | P |
| CUR-6 | The measurement bandwidth should be at least 100 kHz, with an anti-aliasing filter. | P |
| CUR-7 | The on-chip 16-bit ADCs should be used for this prototype, subject to characterisation of their effective resolution. | P |
| CUR-8 | The shunt resistor shall remain permanently in series with the output. Its value shall be negligible compared with the electrode impedance. | S |
| CUR-9 | The shunt value should not exceed 100 Ω. | P |
| CUR-10 | Stimulation shall not depend on current measurement: starting, stopping or omitting a measurement shall not alter the output waveform. | P |

### 4.7 Protection

| ID | Requirement | Status |
|---|---|---|
| PRO-1 | At power-up, on reset, and on firmware fault, no stimulation shall reach the electrodes. | P |
| PRO-2 | The DAC shall reset to mid-scale (0 V output), using its MSB and RS pins. | P |
| PRO-3 | The user shall be able to set an amplitude limit below ±3.5 V, enforced by the firmware. | P |
| PRO-4 | External triggering (EVT-9) shall be disabled after power-up and reset, and shall be armed explicitly by software command. | P |

### 4.8 Power supply and isolation

| ID | Requirement | Status |
|---|---|---|
| PWR-1 | The device shall be powered only from the 5 V supply of the USB connection to the host. All other supply voltages shall be generated internally. | S |
| PWR-2 | The device shall be galvanically isolated at the USB input, for both power and data. The controller, converters and front end shall share the same isolated ground, tied to the bath reference. | S |
| PWR-3 | The analogue front end shall be supplied with ±5 V, generated by a Traco Power isolated DC/DC converter. | S |
| PWR-4 | The ±5 V converter should be the TMR 0521 (regulated, ±200 mA, no minimum load). | P |
| PWR-5 | The 3.3 V supply of the controller should be generated by a second isolated converter, e.g. the TMR 0510 (500 mA). | P |
| PWR-6 | The USB data lines should be isolated by a full-speed isolator, e.g. the ADuM3160 [8]. | P |
| PWR-7 | The event outputs and inputs shall be isolated from the bath reference, so that connecting a recording system does not bypass PWR-2. | S |
| PWR-8 | The external side of the event isolators should be supplied from the USB side. SMA shells shall not contact the isolated ground. | P |
| PWR-9 | Each ±5 V rail should be filtered by an LC stage. The DAC logic supply and the 4.096 V reference should be derived from the filtered +5 V rail, and the ADC supply from a filtered 3.3 V rail. | P |
| PWR-10 | The controller shall keep all DAC inputs low until the analogue +5 V rail is established. | P |
| PWR-11 | Total USB current should not exceed 400 mA, and the inrush current shall comply with the USB specification. | P |
| PWR-12 | A terminal shall be provided to connect a conductive shield, fitted inside the enclosure, to the isolated ground (bath reference) at a single point. The shield shall not contact the USB or SMA shells. | S |
| PWR-13 | The board shall provide a position for a capacitor between the isolated and USB-side grounds, not fitted by default. | S |

The isolation is functional, intended to break ground loops. It is not a safety barrier and does not qualify the device for use on human subjects.

### 4.9 Mechanical and environmental

| ID | Requirement | Status |
|---|---|---|
| MEC-1 | The device shall be housed in a dedicated plastic enclosure. | S |
| MEC-2 | The device shall operate inside a cell culture incubator, nominally at 37 °C, 5 % CO2 and up to 95 % relative humidity. | S |
| MEC-3 | The enclosure shall allow placement within 10 to 15 cm of the MEA. | S |
| MEC-4 | The stimulation outputs shall accept Dupont-type leads (2.54 mm pitch), including a connection to the bath reference. | S |
| MEC-5 | Electronics should be protected against condensation, by conformal coating or a sealed enclosure. | P |
| MEC-6 | The enclosure should withstand wiping with 70 % ethanol. | P |
| MEC-7 | Total dissipation should not exceed 1.5 W and should not raise the culture medium temperature by more than 0.5 °C. | P |
| MEC-8 | The board should measure 100 mm × 80 mm, with four holes for standoffs. | S |
| MEC-9 | The USB and programming connectors shall be on one 80 mm edge, the event connectors on a 100 mm edge, and the stimulation outputs on the opposite 80 mm edge. | S |
| MEC-10 | The front side should be assembled by the board manufacturer. The analogue stages, on the back side, should be suitable for hand soldering. | S |

### 4.10 Calibration

Calibration is performed by firmware and host software; it requires no additional circuit on the device.

| ID | Requirement | Status |
|---|---|---|
| CAL-1 | The zero error of the current measurement shall be calibrated with the output switches open. It should be recorded over the whole output voltage range, so that the static common-mode error is also corrected. | S |
| CAL-2 | The stimulation voltage (gain and offset) and the current measurement (gain) shall be calibrated on a resistive load of accurately known value, e.g. 10 kΩ at ±3 V (about ±300 µA). | S |
| CAL-3 | During CAL-2, the voltage shall be measured across the load and not inferred from the programmed value, because the on-resistance of the output switch (about 85 Ω) is not accurately known. | S |
| CAL-4 | CAL-2 should be automated with an Analog Discovery 2 controlled from Python. The protocol, including the accuracy and input impedance of the instrument, remains to be defined. | P |
| CAL-5 | Calibration should be performed at the operating temperature (37 °C), after thermal stabilisation. | P |
| CAL-6 | Calibration coefficients should be stored in the non-volatile memory of the device. | P |
| CAL-7 | No MEA shall be connected during CAL-2. CAL-1 may be performed with an MEA connected, since the outputs are in high impedance. | P |

A current resolution of about 0.4 µA is sufficient, since the current measurement is intended for monitoring.

## 5. Design analysis

### 5.1 Electrode load and voltage control

Under voltage control, the applied voltage divides between the electrode-electrolyte interface and the electrolyte. For a disc electrode of radius $r$ in a medium of resistivity $\rho$, the spreading resistance is $R_s = \rho / 4r$, i.e. about 11 kΩ for a 30 µm diameter electrode with $\rho$ = 0.65 Ω·m.

The impedance reported for 30 µm TiN electrodes, 30 to 400 kΩ [3], is taken here at 1 kHz and assumed to be mainly capacitive. This gives an interface capacitance of 0.4 to 5.3 nF and a corner frequency $1/(2\pi R_s C)$ between approximately 3 and 37 kHz, **within or close to the stimulation band**.

Consequently, equal voltage amplitudes at 100 Hz and 20 kHz do not produce equal currents or equal fields in the medium. Comparisons between frequencies require either current measurement (Section 4.6) or prior impedance characterisation of the electrodes. The same model gives a passive discharge time constant $R_s C$ of 4 to 58 µs, which sets the minimum useful duration of the short-circuit state.

### 5.2 Electrochemical limits

The ±3.5 V range is an instrument capability, not a safe operating limit for the electrodes. It exceeds the potential range in which water electrolysis is avoided, particularly for long phases, where most of the voltage appears across the interface.

The literature is also not unanimous on polarity. Positive-first biphasic voltage pulses were reported as the most effective at a given peak voltage [4], whereas the array manufacturer advises against biphasic voltage-driven stimulation of TiN electrodes, because the electrode may be charged positively [5]. Amplitude, polarity and phase duration must therefore be set according to the electrode material. A zero-mean voltage waveform does not guarantee zero net charge, hence BAL-1.

### 5.3 Update rate and memory

The DAC8812 uses 18-bit words and a minimum clock period of 20 ns [6]. Loading both channels takes 720 ns, leaving 280 ns per period at 1 MS/s for chip-select and LDAC timing. This rate gives 50 samples per period at 20 kHz.

With 16-bit samples, the duration of a non-repeated waveform is $T = M / (2 N f_s)$, where $M$ is the memory in bytes, $N$ the number of channels and $f_s$ the update rate. Assuming that the 512 KiB AXI SRAM of the STM32H743 is reserved for waveforms:

| Update rate | One channel | Two channels |
|---|---|---|
| 1 MS/s | 262 ms | 131 ms |
| 500 kS/s | 524 ms | 262 ms |
| 200 kS/s | 1.31 s | 655 ms |

The 288 KiB of SRAM in the D2 domain can then hold the current samples, i.e. about 74 ms on two channels at 1 MS/s. This covers one period of a repeated stimulus down to about 14 Hz; longer periods require a lower sampling rate, a single channel or a different memory partition.

USB full speed (12 Mbit/s) cannot stream both channels at 1 MS/s, which would require 32 Mbit/s in each direction. This is consistent with stored playback (CTL-3) and deferred transfer of current samples (CUR-2).

### 5.4 Reconstruction filter

The filter is not essential for stimulation: the residual images lie far above the stimulation band. It is therefore reduced to an optional passive RC network. At 1 MS/s, the first image of a 20 kHz sine wave lies at 980 kHz:

| Configuration | Image attenuation at 980 kHz | Attenuation at 20 kHz |
|---|---|---|
| Bypassed (0 Ω, no capacitor) | 34 dB (zero-order hold only) | < 0.01 dB |
| 220 Ω, 3.3 nF (219 kHz) | 47 dB | 0.04 dB |

With the filter fitted, the 10-90 % rise time is 1.6 µs and the 1 % settling time 3.3 µs, compared with a 25 µs phase for a 20 kHz biphasic square wave. These values exclude the amplifier response, which alone sets the edges when the filter is bypassed.

The filter resistor is in series with the electrode and adds to the shunt (Section 5.7). A lower value reduces this error but increases the peak current drawn from the amplifier, which reaches about 32 mA for an ideal 7 V step into 220 Ω and 3.3 nF.

### 5.5 Amplifier requirements

A 20 kHz, ±3.5 V sine wave requires 0.44 V/µs, and an ideal 7 V step through the RC filter up to about 10 V/µs at the filter output. The dominant constraint on the I/V amplifier is therefore settling and stability with the code-dependent DAC output capacitance, rather than slew rate.

### 5.6 Supply architecture and power budget

```
 USB side                    |  isolated side (ground = bath reference)
                             |
 USB 5 V --+-- TMR 0521 -----|--> LC filters --> +/-5 V analogue:
           |                 |                   amplifiers, switches,
           |                 |                   reference, DAC (+5 V)
           +-- TMR 0510 -----|--> 3.3 V: controller, logic
           |                 |      +--> filter --> 3.3 V analogue: ADC
           +-- supply of USB-side isolator circuits
                             |
 USB data ---- ADuM3160 -----|--> controller USB full speed
 Events   <--> isolators ----|--- controller timers
```

The DAC8812 operates from 2.7 to 5.5 V and does not require a 3.3 V supply. With a 5 V supply its logic-high threshold is 2.4 V, so it can be driven directly by the 3.3 V controller [6]. However, its logic inputs must not exceed its supply by more than 0.3 V, hence PWR-10. The bipolar mid-point is derived from the 4.096 V reference and requires no additional rail.

With ±5 V rails, the headroom is 1.5 V at ±3.5 V and 0.9 V at the ±4.096 V full scale. Amplifiers with rail-to-rail outputs are therefore required.

| Load | Assumption | USB-side power |
|---|---|---|
| Controller and 3.3 V logic | 0.66 W at 76 % efficiency | 0.87 W |
| Analogue front end | ±20 mA, 0.20 W at 50 % efficiency (light load) | 0.40 W |
| Isolators and event circuits | 30 mA at 5 V | 0.15 W |
| **Total** | | **about 1.4 W (285 mA)** |

These are estimates, to be replaced by measurements. The margin with respect to MEC-7 (1.5 W) is small and is dominated by the controller clock frequency.

### 5.7 Current sensing and series resistance

An electrode impedance of 100 kΩ is a representative value at 1 kHz, but the impedance decreases with frequency towards the spreading resistance. With the model of Section 5.1 (100 kΩ at 1 kHz, $R_s$ = 11 kΩ, $C$ = 1.6 nF) and a 100 Ω shunt:

| | 1 kHz | 20 kHz |
|---|---|---|
| Electrode impedance | 100 kΩ | 12 kΩ |
| Amplitude error due to the shunt | 0.01 % | 0.8 % |
| Amplitude error due to the shunt and a 220 Ω filter resistor | 0.04 % | 2.4 % |
| Peak current at ±3.5 V | 35 µA | 290 µA |
| Peak shunt voltage | 3.5 mV | 29 mV |

The shunt can therefore remain permanently in circuit. The on-resistance of the output switch adds to these values: with the ADG612 (85 Ω typical at ±5 V [9]), the total series resistance is 405 Ω and the error at 20 kHz reaches 3.0 %. The shunt signal requires amplification before the ADC.

## 6. Technical risks

| ID | Risk | Mitigation |
|---|---|---|
| R1 | **Mid-scale glitch.** The specified 5 nV·s impulse (10 V reference) occurs at the major code transition, which corresponds to 0 V in bipolar operation. Scaled to this design, it represents about 4 nV·s at each zero crossing, i.e. up to about 6 mV peak after the RC filter, and a shorter, higher peak when the filter is bypassed. | Measure on an evaluation board; if necessary, shift the electrical zero away from the major transition. |
| R2 | **Dynamic linearity.** The -105 dB THD in the datasheet is measured with an AC reference at fixed code, and does not describe waveform synthesis. | Measure SINAD at 1 and 20 kHz before board layout. |
| R3 | **SPI timing.** Little margin remains at 1 MS/s on two channels. | Verify early the 50 MHz SPI clock, native 18-bit frames and chip-select timing on the STM32H743 (24-bit frames would exceed the available time); otherwise reduce the update rate. |
| R4 | **Switch charge injection.** 5 pC on a 0.4 nF interface produces about 12 mV. | Use a low-injection switch: the ADG612 is selected (-0.5 pC typical, on-resistance specified at ±5 V, direct parallel control) [9]; characterise on an electrode model. |
| R5 | **Ground loops.** Any connection between the isolated ground and an external shield or a debugging probe bypasses the isolation. | Isolate power, data and events together (PWR-2, PWR-7); restrict the use of the ST-LINK (CTL-9); verify with all cables connected. |
| R6 | **Current sensing.** The small voltage across the shunt is superimposed on a common-mode signal of up to ±3.5 V; finite common-mode rejection may dominate the error. For the example of Section 5.7, a 1 % error requires about 100 dB at 1 kHz and 82 dB at 20 kHz. | Characterise with an open output; compare high-side sensing with sensing in the bath return, the latter being usable for one active channel at a time. |
| R7 | **Heat and humidity.** Dissipation near the culture may cause heating and evaporation; condensation may cause leakage currents. | Limit controller clock frequency and supply losses; test in the incubator without cells. |
| R8 | **Converter noise.** The TMR 0521 has 50 mV peak-to-peak ripple and a variable switching frequency (100 to 650 kHz) [7], which the optional RC filter attenuates only slightly. | LC filtering (PWR-9), separation of converters and front end on the board; measure the output spectrum with both converters loaded. |
| R9 | **Low USB voltage.** The DC/DC converters require at least 4.5 V at their input. | Use a short cable and a direct host port, low-drop input protection; measure the input voltage at full load. |

## 7. Verification

| Test | Method | Requirements |
|---|---|---|
| V1 | Static transfer function and offset, both channels | OUT-3 to OUT-5 |
| V2 | Spectral analysis of 1 and 20 kHz sine waves, and frequency response, with the filter fitted and bypassed | DYN-1, DYN-7 to DYN-9 |
| V3 | Biphasic square wave with 25 µs phases, on resistive and capacitive loads, with the filter fitted and bypassed | OUT-2, OUT-6, DYN-4, DYN-10 |
| V4 | Identical step on both channels, delay measurement | OUT-1, DYN-5, DYN-6 |
| V5 | Switching between output states on an RC electrode model | BAL-1 to BAL-5 |
| V6 | Event timing relative to the analogue output, for each configurable event | EVT-1 to EVT-8 |
| V7 | Power cycling, USB disconnection, reset and forced firmware fault during stimulation; absence of any external trigger before arming | PRO-1 to PRO-4 |
| V8 | Operation in the incubator for at least 24 h, with temperature logging in a dish of medium without cells | MEC-1 to MEC-10 |
| V9 | Current measurement on calibrated resistive and RC loads, from DC to 20 kHz, over one and several periods; comparison of the output waveform with measurement active and inactive | CUR-1 to CUR-10 |
| V10 | Host link: waveform upload, sample download and data integrity through the virtual COM port | CTL-2, CTL-5, CTL-6 |
| V11 | Supply rails, ripple, start-up sequence, inrush and USB current under full load | PWR-1, PWR-3 to PWR-5, PWR-9 to PWR-11 |
| V12 | Resistance between the isolated ground and the USB and SMA grounds, with the shield fitted; output noise with and without host and recording system connected | PWR-2, PWR-6 to PWR-8, PWR-12, PWR-13 |
| V13 | Stimulation of an MEA in saline, without cells, with the complete wiring | System level |
| V14 | Programming through the ST-LINK and through USB, without MEA; clock frequency measurement; LED and push-button operation, LED visibility with the enclosure closed | CTL-7 to CTL-12 |
| V15 | Zero calibration with open outputs, then calibration on a known load; residual voltage and current errors on a second load of different value | CAL-1 to CAL-7 |
| V16 | Event inputs at 3.3 V and 5 V, open and with the host side unpowered; latency and jitter from trigger to analogue output; crosstalk from the event outputs through the ribbon cable | EVT-9 to EVT-12 |

## 8. References

1. D. A. Wagenaar, J. Pine, S. M. Potter, "Effective parameters for stimulation of dissociated cultures using multi-electrode arrays," *J. Neurosci. Methods*, vol. 138, pp. 27-37, 2004. doi:10.1016/j.jneumeth.2004.03.005
2. D. A. Wagenaar, S. M. Potter, "A versatile all-channel stimulator for electrode arrays, with real-time control," *J. Neural Eng.*, vol. 1, 2004.
3. Multi Channel Systems, *Microelectrode Array (MEA) Manual*. <https://alascience.com/products/pdf/MEA_Manual.pdf>
4. D. A. Wagenaar, J. Pine, S. M. Potter, "Real-time bidirectional communication with neuronal cultures," conference abstract, 2004. <https://people.biology.ucsd.edu/dwagenaa/abstracts/04-WPP3.html>
5. Multi Channel Systems, *MEA2100-System Manual*, 2022. <https://www.multichannelsystems.com/sites/multichannelsystems.com/files/documents/manuals/MCS_MEA2100-System_Manual.pdf>
6. Texas Instruments, *DAC8812 Datasheet*, SBAS349F, 2016. <https://www.ti.com/lit/gpn/dac8812>
7. Traco Power, *TMR 2 Series Datasheet*. <https://www.tracopower.com/products/tmr2.pdf>
8. Analog Devices, *ADuM3160 Datasheet*. <https://www.analog.com/media/en/technical-documentation/data-sheets/ADuM3160.pdf>
9. Analog Devices, *ADG611/ADG612/ADG613 Datasheet*, Rev. A. <https://www.analog.com/media/en/technical-documentation/data-sheets/ADG611_612_613.pdf>

---

F. Kolbl, 30 December 2026
