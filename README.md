# Chaotic Lorenz Circuit

**The Lorenz butterfly on a circuit board.** Lorenz's 1963 equations are the best-known chaotic system there is; this board solves them in real time with op-amps and analog multipliers, and a Raspberry Pi Pico 2 records all three variables over USB. It is built for anyone who estimates fixed points and their stability from data: a real, noisy, physical system whose answer is known, because the board measures its own equations, so you can test a method against hardware instead of only against simulations. Here is the board:

<p align="center"><img src="circuit/render/lorenz-angle.png" width="54%" alt="3D render of the assembled board"> <img src="circuit/render/lorenz-top.png" width="40%" alt="3D render, top view"></p>
<p align="center"><sub>KiCad 3D renders of board v1.0.</sub></p>

An open-hardware analog Lorenz system with a **measurable answer**: the board is designed to calibrate its own equations, so the board's unstable fixed points and eigenvalues can be worked out with a stated uncertainty, independently of its chaotic data.

We know the answer because the equations are built in. Each op-amp integrator turns currents through precision resistors into a capacitor voltage (i = C dv/dt), and each multiplier computes XY/10 V, so Lorenz's equations, with σ, ρ and β set by resistor ratios, follow from the parts by first principles; the board's calibration then measures those coefficients on each physical copy, and repeat calibrations agree to 0.3 %.

**Three answers from one board**, which make it a bridge between simulations, where the answer is exact, and real-world data, where nobody knows it:
1. **The circuit equations**, from the schematic ([MATH.md](MATH.md)).
2. **The same equations fitted to this board**, in the volts it records: the answer key.
3. **What a method recovers from the recording alone**; compare it with 2.

The board is an analog simulation: three op-amp integrators and two analog multipliers obey the Lorenz differential equations in real time:

<p align="center"><img src="circuit/doc/math/lorenz-circuit.svg" width="90%" alt="Simplified schematic: three op-amp integrators and two AD633 multipliers"></p>
<p align="center"><sub>The circuit, simplified: each integrator is one differential equation (details in <a href="MATH.md">MATH.md</a>).</sub></p>


    x' = 10 (y - x)     y' = x (28 - z) - y     z' = x y - (8/3) z        (one time unit = 35 ms, nominal)

The circuit, the fixed points and eigenvalues, and how the board measures its own equations, step by step: [MATH.md](MATH.md).

Status: board v1.0, fabricated and assembled by JLCPCB.

## Example data (board v1.0)

<p align="center"><img src="doc/results/first-light-board1.png" width="100%" alt="Board 1 first light: the Lorenz butterfly in X vs Z, and two seconds of X, YM and Z"></p>
<p align="center"><sub>An example of the data you can collect: board 1's butterfly (X vs Z) and two seconds of the three recorded signals, 5 kS/s.</sub></p>

## Calibrate it

The calibration measures the board's own equations, independently of its chaotic data:

1. Power the board for at least 10 minutes first (warm-up).
2. `python3 bench/capture.py cal --board N` runs the firmware's hold-and-release sequence: switches freeze two of the three signals, release the third, and record how it moves; 120 releases per signal, about a minute.
3. `python3 bench/fit_cal.py data/bench/boardN/*-cal-*.npz` fits each equation from its releases and prints the board's fixed points and eigenvalues, in the raw ADC volts the recordings use.
4. `python3 bench/capture.py session --board N` does a calibration, 5 chaotic runs of 62 s, and a second calibration, so drift during the session shows.

## Build one

1. **Order:** upload the three files in `circuit/kicad/jlcpcb/` (Gerbers, BOM, placement) to a board fab with assembly. For v1.0 we used JLCPCB.
2. **Solder:** U5 (the ±15 V supply module), the Pico 2 socket strips and J1.
3. **Flash:** a Pico 2 with headers, from `firmware/` (`firmware/README.md`).
4. **Run:** calibrate and record (above).

## What is in this repository

| Folder | What |
|---|---|
| [`circuit/`](circuit/README.md) | The design: component values, KiCad project, fab files, SPICE and calibration checks |
| [`firmware/`](firmware/README.md) | Pico 2 firmware: streams X, YM and Z over USB and runs the calibration |
| [`bench/`](bench/README.md) | Host software: recording and calibration fit |
| [`doc/`](doc/README.md) | Pictures of real data |

Each folder's README says why it is there, what is in it, and how to use it. The math is in [MATH.md](MATH.md).

## Licences
- Hardware (everything under `circuit/`): **CERN-OHL-S-2.0**
- Firmware and software (`firmware/`, `bench/`, scripts): **MIT**

See `LICENSE.md`.

---

<p align="center"><sub><i>No meteorologists were harmed in the making of this board. Several showed sensitive dependence on initial conditions, but stayed on the attractor.</i></sub></p>
