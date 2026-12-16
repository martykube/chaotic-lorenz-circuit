# Chaotic Lorenz circuit: feasibility, 2026-12-15 (no schematic yet)

- Two AD633 multipliers (SOIC-8) + op-amp integrators. Datasheet (seen via search excerpts; read in full before layout): total error 1 % typ / 2 % max, scale error 0.25 % typ, output offset 5 mV typ / 50 max, input offset 5 / 30 mV.
- **Supply: needs about +-12 V.** The jerk board's +5 / -3.9 V will not do. Candidate: A0512S-1WR3 isolated 5 V -> +-12 V module (C5369386, $1.88, 3,170 in stock; through-hole) + filtering. Check AD633 supply range, total current against 1 W, and ripple at the ADC.
- JLC stock 2026-12-15 (catalog mirror): AD633ARZ-R7 C77810 $17.20, 96 pcs; AD633JRZ-R7 C412448 $18.73, 227 pcs.
- Truth (circuit/truth_mc.py, sigma 10, rho 28, beta 8/3), 95 % ranges:
  - typical parts, uncalibrated: real eigenvalue +-0.9 %, Im +-1.1 %, Re of complex pair 0.093 +-0.032
  - pessimistic multipliers: Re +-0.146, so even its sign is unsure
  - calibrated (gains 0.2 %, offsets 1 mV): real +-0.2 %, Im +-0.3 %, Re +-0.007
  - **Calibration is therefore required**: the board needs a way to inject known voltages and read multiplier gain and offset.
- ADC range: signals near +-10 V must be divided to 0-3.3 V with clamps that cannot feed +-12 V into the Pico.
- Order: 5 boards, all 5 assembled (Marty, 2026-12-15). 10 multipliers, about $170-190 at catalog prices.

## Core design passed simulation (2026-12-15 evening)

- `circuit/design.py`: tau = 47 ms, three inverting integrators (X, YM = -y, Z), two AD633 (W1 = -X*Z/10 by swapping an input pair, W2 = X*YM/10), no extra inverters. RXX 100k, RXY 71.5k, RYX 49.9k, RYY 1M, RYW 25.5k, RZZ 374k, RZW 63.4k.
- `spice_core.py`: ideal + 6 toleranced boards all keep switching lobes over 6 s; signals within +-8.6 V.
- **Hold-and-release calibration** (`calib.py`): one 74HC4053 at the summing nodes (near 0 V, so a low-voltage switch is fine) sends each integrator's input current to RUN or ground. Freeze two signals at random chaotic values, release the third, fit its equation. Independent of the chaotic records. 120 releases per channel, 24 simulated boards, 90th percentile: every eigenvalue within 0.4 %, growth rate at C+- within 0.009, with AD633 nonlinearity 0.4 % FS and ADC bow 2 LSB (ADC noise and bow ASSUMED; hold droop and switch charge injection not yet simulated).
- AD633 datasheet read directly (Rev. E, 2002, UNL copy; check a newer revision): operating supply +-8 to +-18 V, 6 mA max quiescent. SOIC pins: 1 Y1, 2 Y2, 3 -VS, 4 Z, 5 W, 6 +VS, 7 X1, 8 X2 (DIP differs).

## In-stock resistors (2026-12-15, supersedes the values above)

RXX 75k, RXY 49.9k, RYX 40.2k, RYY 750k, RYW 20k, RZZ 280k, RZW 46.4k, all 0.1 % 0603 in stock per catalog mirror (confirm on JLC). sigma 10.000, rho 28.041, beta 2.679; tau = 750k x 47n = 35.25 ms; scales 2.46 / 3.70 / 5.64. SPICE (ideal + 6 toleranced) and calibration rerun: both still pass, every eigenvalue within 0.4 % (90th percentile, 24 boards, same assumed ADC errors).
Noise: no noise hardware on the board. Measurement noise is added in software to clean recordings; firmware averages several ADC readings per sample.

## Schematic v1.0 (2026-12-15 evening): `kicad/gen_sch.py` (made by `make_gen.py` from the jerk generator)

- **Supply changed to +-15 V** (YLPTEC A0515S-1WR3, C5369388, 354 in stock on the mirror; pinout and +-15 % accuracy read from the A_S-1WR3 datasheet). Reason: at a +-12 V module's low end (10.2 V) AD633 inputs only reach about +-6 V (datasheet TPC 3), and our signals reach +-8 V. At 12.75 V they reach about +-9 V; at 17.25 V we are under the 18 V limit. Through-hole.
- HOLD switch runs on +3.3 V / -2.5 V at the summing nodes. No reset switch: the circuit starts from any tested state.
- ADC: 1.625 V - 0.15*in.
- ERC: 0 errors, 4 harmless warnings.
- `spice_netlist.py` builds the simulation from the drawn netlist: chaotic at 12.75 / 15 / 17.25 V, recovers from four rail starts, and HOLD end points equal the hand-calculated values. Op-amps, references and switches are simplified models; supply ripple, switch charge injection and leakage are not modelled.

## Layout, first pass (2026-12-15 evening)

`gen_pcb.py` -> Freerouting -> `finish_pcb.py`. 100 x 70 mm, 4 layers. DRC: 0 violations, 0 unconnected. Summing nodes N1-N3 26-37 mm, S1-S3 14-20 mm of track. Power module top-left by the Pico, away from the integrators. No artwork yet. Module body side relative to its pins is not certain from the datasheet, so space is reserved on both sides.

## Artwork and layout, second pass (2026-12-15 evening)

House badge shared with the jerk board (rings, lettering, halo) with the simulated Lorenz attractor in exposed copper; dedication to Dr. Edward N. Lorenz on the back. Test header labelled, filter capacitors moved next to their chips. DRC: 0 errors, 0 unconnected, 3 silkscreen warnings (reference text touching pads). The butterfly is gold only with ENIG finish; with HASL it is silver.

## JLC files (2026-12-15 evening)

`kicad/export_jlc.py` -> `kicad/jlcpcb/`. 27 BOM lines, 60 placements. Schematic parity: 0 issues. U5 (A0515S-1WR3, through-hole), the Pico sockets and J1 are NOT in the assembly files: 5 of each to buy and hand-solder. The catalog mirror knows all 27 parts but returned no stock figure for most, so confirm stock in JLC's BOM page. CHECK in JLC's preview: pin 1 on U1-U4, U6, and orientation of U7, U8, D1-D3.
Order settings: 5 boards, 4 layers, 100 x 70 mm, all 5 assembled, top side; ENIG if the butterfly should be gold.

## Hand-soldered parts (2026-12-15)

- **U5: Traco TMA 0515D** (DigiKey 1951-2718-ND, 170 in stock, $5.38 at 5+; Mouser 495-TMA-0515D, 1,467 in stock, $5.01). Datasheet Rev. Oct 2026 read: pins 1 +Vin, 2 -Vin, 4 -Vout, 5 Common, 6 +Vout, same spacing as the A0515S footprint; +-34 mA, +-3 % set accuracy (full load), unregulated, 50 mVpp typical ripple, 100 uF max per output. Light-load voltage is in an application note not read: MEASURE it on the bench (must stay under 18 V). The datasheet advises against traces under the converter; one solder-masked trace and the ground pour are there.
- Same as the jerk boards: sockets 2x SSK02-FPH-254-A20 per board, J1 SSK01-MPH-254-A10, Pico 2 H (SC1632).

## Supply redesign: regulated +-12 V (2026-12-15, supersedes the supply, scale and ADC values above)

- **Why.** Traco's characteristic curves (tma_characteristic_curves.pdf, p. 6) show the TMA 0515D typically at about 15.7 V at our estimated load (roughly a third of 34 mA), up to about +10 % across parts at light load, and a further roughly +20 to +25 % at 5.5 V input (values read off graphs). The stacked worst case passes the AD633's 18 V absolute maximum.
- **Fix.** U9 L78L12ABUTR (C915681) and U10 L79L12ACUTR (C157399), SOT-89, after the LC filters, 1 uF at each output. Inputs rated 35 V. Pinouts checked against ST's drawings: L78L 1 OUT, 2 GND, 3 IN; L79L 1 GND, 2 IN, 3 OUT (the two differ).
- **Smaller signals to fit +-12 V.** RYW 15k, RZW 40.2k; scales 3.05 / 4.59 / 7.52; sigma 10.000, rho 28.041, beta 2.679 unchanged. ADC: 1.70 V - 0.2*in.
- **Checks.** Netlist SPICE is chaotic at +-12.6, 12, 11.4 and 10.7 V (the last stands for low USB, where the regulators drop out) and from 4 rail starts. Calibration simulation (24 boards, assumed ADC errors): eigenvalues within 0.24 % at the 90th percentile. ERC 0 errors, DRC 0 errors and 0 unconnected (4 cosmetic silkscreen warnings), parity 0 issues.
- **Now 28 BOM lines, 64 placements.** Still hand-soldered: U5, Pico sockets, J1.
- **Not verified:** JLC preview 2026-12-15 showed U10 turned 180 and both SOT-89s 0.65 mm right, corrected in the CPL; recheck after re-upload, OPA4171 supply current, supply ripple, module voltage on the real board.
- **First power-up:** meter J1 +12V and -12V before anything else.
