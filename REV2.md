# Rev 2 plan (staged 2026-12-25; not started)

Rev 1 boards arrived 2026-12-25; bring-up from 2026-12-27. **Rev 2 waits for what bring-up teaches.** This file collects the goals so lessons can be added as they come.

## Goals
1. **Dynamical-noise input:** a calibrated, switchable noise path into the circuit, with the exact noise sequence recorded. Measurement noise can be added in software later; noise inside the dynamics has to be injected in hardware. This turns noise level into a variable the benchmark sets on real hardware.
2. **Full JLC assembly:** no hand soldering (rev 1: U5 the ±15 V module, the Pico 2 socket strips, J1). Options: an SMT supply module or JLC through-hole assembly, and the Pico mounted by its castellated edge.
3. **Lessons from rev 1 bring-up:** table below, filled in from 2026-12-27.

## Noise path on this board
- **Injection point:** the summing node of the y integrator (y' = x(28 − z) − y), one more summing resistor. Optional second DAC channel into x or z to test where noise enters.
- **Calibration interplay:** the freeze-and-release calibration holds two signals and releases the third; keep the noise path off during calibration, or use it as a known input and fit its gain in `bench/fit_cal.py`.
- **Simulate first:** add the noise source to `circuit/spice_core.py` and sweep amplitude and cutoff (as `rossler_core.py` does in chaotic-rossler-circuit). Check AD633 input range with noise: rev 1 signals already reach about ±8 V.

### Shared noise block (same on all boards, Rössler included)
- **Source:** MCP4822 dual 12-bit SPI DAC on the Pico's free SPI0 pins (SCK GP18, TX GP19, CS GP17; rev 1 firmware uses none of these). The Pico generates seeded pseudo-random noise (e.g. xorshift) at a fixed rate.
- **Shaping:** 2-pole low-pass filter, cutoff well above the attractor's frequencies, so the noise is white as far as the dynamics are concerned. The cutoff is a design parameter, set from simulation.
- **Switch and gain:** an analog switch (same family as rev 1's) turns the path off for clean runs. Amplitude comes from DAC scaling, with an injection resistor sized from simulation.
- **Known realization:** the firmware streams the injected noise values alongside the ADC channels (PROTOCOL.md version bump), so every noisy recording carries its exact noise sequence. Same seed, same noise.
- **Calibration:** measure the noise path's gain with DAC steps, the same way the other inputs are calibrated.
- **Headroom:** the Rössler step 1 check found that strong noise can drive a state past its voltage range. Size the injection so the largest planned noise keeps every signal inside the rails and multiplier limits, and add a firmware ceiling.

## Firmware changes
- SPI DAC driver and noise generator (seed, rate, amplitude, on/off commands).
- Noise samples interleaved in the stream; host tests (`firmware/hosttest/`) extended with a mock DAC.
- `bench/capture.py`, `bench/live.py`, `bench/fit_cal.py`: noise controls; the noise channel saved with each run.

## Lessons from rev 1 bring-up
| Date | What we saw | Change for rev 2 |
|---|---|---|
| | | |
