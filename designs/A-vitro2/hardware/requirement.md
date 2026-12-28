# A-vitro2: Hardware Requirements Specification

| | |
|---|---|
| **Project** | Aldini |
| **Device** | A-vitro2, two-channel voltage-controlled stimulator for microelectrode arrays |
| **Version** | 0.2 (draft) |
| **Date** | 28 December 2026 |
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

- The electrodes are accessed at the MEA preamplifier, using Dupont-type jumper wires. The user selects the stimulated electrodes manually; the device performs no electrode multiplexing.
- The stimulator is placed inside the incubator, at most 10 to 15 cm from the MEA, to limit lead length.
- The host computer and the recording system remain outside the incubator.

### 1.4 Scope

This version covers voltage-controlled stimulation *in vitro*. Current-controlled stimulation, neural recording, and any *in vivo* or human use are excluded.

## 2. Conventions

"Shall" denotes a mandatory requirement and "should" a design objective. The status column distinguishes:

- **S** (specified): requirement set by the experimental need or by a design decision already made;
- **P** (proposed): engineering value to be confirmed at design review.

Unless stated otherwise, voltages are referred to the stimulator analogue ground, which is connected to the culture bath reference.

## 3. System overview

```
  outside incubator   |   inside incubator
                      |
                      |   +-----------+
  Host PC  ---(1)---->|-->|           |--SPI--> DAC8812 (2 channels)
  (Python) <--(2)-----|---|           |            |
                      |   |           |         I/V + bipolar stage
                      |   | STM32H743 |            |
                      |   |           |         reconstruction filter
                      |   |           |            |
                      |   |           |<--ADC-- current sensing
                      |   |           |            |
                      |   |           |--ctrl-> output switch ----> MEA
  Recording           |   |           |         (active/shorted/high-Z)
  system   <--(3)-----|---|           |
                      |   +-----------+

  (1) USB virtual COM port: commands, waveforms
  (2) USB virtual COM port: status, stored current samples
  (3) 4 event outputs (SMA + ribbon)
```

Current samples are captured in device memory during stimulation and transferred to the host afterwards; they are not streamed in real time.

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
| DYN-7 | The analogue -3 dB bandwidth should be 200 kHz, with a second-order low-pass response. | P |
| DYN-8 | SINAD should be at least 80 dB at 1 kHz and 74 dB (12 effective bits) at 20 kHz, for a 7 V peak-to-peak sine wave in a 100 kHz measurement bandwidth. | P |

### 4.3 Output states and charge balancing

| ID | Requirement | Status |
|---|---|---|
| BAL-1 | Each channel shall provide a short-circuit state connecting its output to the bath reference, for passive charge balancing or to neutralise the channel. | S |
| BAL-2 | Each channel should also provide a high-impedance state. | P |
| BAL-3 | The state of each channel shall be controlled independently and synchronously with the waveform. | P |
| BAL-4 | The driver shall be disconnected from the electrode before the short circuit is applied. | P |
| BAL-5 | Switch charge injection should be below 5 pC. | P |

### 4.4 Event outputs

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

### 4.5 Control and waveform memory

| ID | Requirement | Status |
|---|---|---|
| CTL-1 | The controller should be an STM32H743 (Cortex-M7, up to 480 MHz, 1 MB RAM), in a package shared with other members of the family to secure supply. | P |
| CTL-2 | The device shall be controlled through the Python package shared by all Aldini designs. | S |
| CTL-3 | Playback, once started, shall not depend on host timing. | P |
| CTL-4 | The maximum duration of a non-repeated waveform is not specified for this prototype. It shall be derived from the available memory and reported to the user (Section 5.3). | S |
| CTL-5 | The host link shall be a USB connection exposing a virtual COM port. | S |
| CTL-6 | The link shall be bidirectional: commands and waveforms to the device; status and current samples to the host. | S |

### 4.6 Current measurement

| ID | Requirement | Status |
|---|---|---|
| CUR-1 | The device shall measure the output current of each channel and return the samples to the host. | S |
| CUR-2 | Real-time streaming is not required. Samples shall be stored in device memory and transferred on request. | S |
| CUR-3 | The user shall be able to select the acquisition window as one or several stimulation periods. | S |
| CUR-4 | The first acquired period should also be selectable, so that steady state can be observed after a given number of repetitions. | P |
| CUR-5 | Current sampling should be synchronous with the DAC update, at up to 1 MS/s per channel, both channels being sampled simultaneously. | P |
| CUR-6 | The measurement bandwidth should be at least 100 kHz, with an anti-aliasing filter. | P |
| CUR-7 | The on-chip 16-bit ADCs should be used for this prototype, subject to characterisation of their effective resolution. | P |
| CUR-8 | It should be possible to bypass the sensing element without affecting stimulation. | P |

### 4.7 Protection

| ID | Requirement | Status |
|---|---|---|
| PRO-1 | At power-up, on reset, and on firmware fault, no stimulation shall reach the electrodes. | P |
| PRO-2 | The DAC shall reset to mid-scale (0 V output), using its MSB and RS pins. | P |
| PRO-3 | The user shall be able to set an amplitude limit below ±3.5 V, enforced by the firmware. | P |
| PRO-4 | The galvanic isolation strategy shall cover the host link, the power supply and the event outputs together. | P |

### 4.8 Mechanical and environmental

| ID | Requirement | Status |
|---|---|---|
| MEC-1 | The device shall be housed in a dedicated plastic enclosure. | S |
| MEC-2 | The device shall operate inside a cell culture incubator, nominally at 37 °C, 5 % CO2 and up to 95 % relative humidity. | S |
| MEC-3 | The enclosure shall allow placement within 10 to 15 cm of the MEA. | S |
| MEC-4 | The stimulation outputs shall accept Dupont-type leads (2.54 mm pitch), including a connection to the bath reference. | S |
| MEC-5 | Electronics should be protected against condensation, by conformal coating or a sealed enclosure. | P |
| MEC-6 | The enclosure should withstand wiping with 70 % ethanol. | P |
| MEC-7 | Total dissipation should not exceed 1.5 W and should not raise the culture medium temperature by more than 0.5 °C. | P |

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

At 1 MS/s, the first image of a 20 kHz sine wave lies at 980 kHz. The zero-order hold attenuates it by 34 dB and a second-order 200 kHz Butterworth filter by a further 28 dB, i.e. 61 dB in total. The corresponding 10-90 % rise time is 1.7 µs and the 1 % settling time 5.2 µs, compared with a 25 µs phase for a 20 kHz biphasic square wave. Attenuation at 20 kHz is negligible (< 0.01 dB).

### 5.5 Amplifier requirements

A 20 kHz, ±3.5 V sine wave requires 0.44 V/µs, and a full 7 V step through the filter about 4 V/µs. The dominant constraint on the I/V amplifier is therefore settling and stability with the code-dependent DAC output capacitance, rather than slew rate.

## 6. Technical risks

| ID | Risk | Mitigation |
|---|---|---|
| R1 | **Mid-scale glitch.** The specified 5 nV·s impulse (10 V reference) occurs at the major code transition, which corresponds to 0 V in bipolar operation. Scaled to this design, it represents about 2 mV peak after filtering at each zero crossing. | Measure on an evaluation board; if necessary, shift the electrical zero away from the major transition. |
| R2 | **Dynamic linearity.** The -105 dB THD in the datasheet is measured with an AC reference at fixed code, and does not describe waveform synthesis. | Measure SINAD at 1 and 20 kHz before board layout. |
| R3 | **SPI timing.** Little margin remains at 1 MS/s on two channels. | Verify early the 50 MHz SPI clock, native 18-bit frames and chip-select timing on the STM32H743 (24-bit frames would exceed the available time); otherwise reduce the update rate. |
| R4 | **Switch charge injection.** 5 pC on a 0.4 nF interface produces about 12 mV. | Select a low-injection switch (e.g. ADGS1212); characterise on an electrode model. |
| R5 | **Ground loops.** SMA shields connected to a recording system may bypass isolation provided on the host link. | Treat all external connections in a single grounding scheme (PRO-4). |
| R6 | **Current sensing.** The small voltage across the shunt is superimposed on a common-mode signal of up to ±3.5 V; finite common-mode rejection at 20 kHz may dominate the error. | Characterise with an open output; compare high-side sensing with sensing in the bath return, the latter being usable for one active channel at a time. |
| R7 | **Heat and humidity.** Dissipation near the culture may cause heating and evaporation; condensation may cause leakage currents. | Limit controller clock frequency and supply losses; test in the incubator without cells. |

## 7. Verification

| Test | Method | Requirements |
|---|---|---|
| V1 | Static transfer function and offset, both channels | OUT-3 to OUT-5 |
| V2 | Spectral analysis of 1 and 20 kHz sine waves, and frequency response | DYN-1, DYN-7, DYN-8 |
| V3 | Biphasic square wave with 25 µs phases, on resistive and capacitive loads | OUT-2, OUT-6, DYN-4 |
| V4 | Identical step on both channels, delay measurement | OUT-1, DYN-5, DYN-6 |
| V5 | Switching between output states on an RC electrode model | BAL-1 to BAL-5 |
| V6 | Event timing relative to the analogue output, for each configurable event | EVT-1 to EVT-8 |
| V7 | Power cycling, reset and forced firmware fault during stimulation | PRO-1 to PRO-3 |
| V8 | Operation in the incubator for at least 24 h, with temperature logging in a dish of medium without cells | MEC-1 to MEC-7 |
| V9 | Current measurement on calibrated resistive and RC loads, from DC to 20 kHz, over one and several periods | CUR-1 to CUR-8 |
| V10 | Host link: waveform upload, sample download and data integrity through the virtual COM port | CTL-2, CTL-5, CTL-6 |
| V11 | Stimulation of an MEA in saline, without cells, with the complete wiring | System level |

## 8. References

1. D. A. Wagenaar, J. Pine, S. M. Potter, "Effective parameters for stimulation of dissociated cultures using multi-electrode arrays," *J. Neurosci. Methods*, vol. 138, pp. 27-37, 2004. doi:10.1016/j.jneumeth.2004.03.005
2. D. A. Wagenaar, S. M. Potter, "A versatile all-channel stimulator for electrode arrays, with real-time control," *J. Neural Eng.*, vol. 1, 2004.
3. Multi Channel Systems, *Microelectrode Array (MEA) Manual*. <https://alascience.com/products/pdf/MEA_Manual.pdf>
4. D. A. Wagenaar, J. Pine, S. M. Potter, "Real-time bidirectional communication with neuronal cultures," conference abstract, 2004. <https://people.biology.ucsd.edu/dwagenaa/abstracts/04-WPP3.html>
5. Multi Channel Systems, *MEA2100-System Manual*, 2022. <https://www.multichannelsystems.com/sites/multichannelsystems.com/files/documents/manuals/MCS_MEA2100-System_Manual.pdf>
6. Texas Instruments, *DAC8812 Datasheet*, SBAS349F, 2016. <https://www.ti.com/lit/gpn/dac8812>

---

F. Kolbl, 28 December 2026
