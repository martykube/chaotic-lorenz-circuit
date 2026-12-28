# bench/: run and calibrate the board

**Why:** the host side: talk to the board's Pico 2 over USB, watch the attractor, record calibrations and chaotic runs, and turn calibrations into the board's own equations, fixed points and eigenvalues.

**What:**

| Path | What |
|---|---|
| `live.py`, `live.html` | Live view in a web browser: a software oscilloscope (time traces and X-Z phase plot) |
| `capture.py` | Record calibrations and chaotic runs to `data/bench/board<N>/` (`.npz`, one per record, with a JSON `meta` field); `--fake` needs no board |
| `fit_cal.py` | Calibration records -> each equation fitted, then fixed points and eigenvalues, in the raw ADC volts the recordings use |
| `lorenzproto.py` | The USB protocol (`../firmware/PROTOCOL.md`) on the host side, and ADC codes -> volts |
| `fakeboard.py` | One simulated board with realistic part errors, for testing without hardware |
| `test_firmware.py` | Runs the real firmware (`../firmware/main.c`) on a PC against simulated boards |

**How:**

    python3 bench/capture.py id --port /dev/ttyACM0          # which board is this
    python3 bench/live.py                                    # watch it
    python3 bench/capture.py cal --board N                   # calibrate (about a minute)
    python3 bench/fit_cal.py data/bench/boardN/*-cal-*.npz   # the board's fixed points and eigenvalues
    python3 bench/capture.py session --board N               # calibration, 5 x 62 s runs, calibration again

Power the board for at least 10 minutes before calibrating. Needs Python 3 with numpy, scipy and pyserial.
