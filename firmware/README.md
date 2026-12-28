# Pico 2 firmware

Streams X, YM and Z over USB and runs the hold-and-release calibration. Protocol: `PROTOCOL.md`. Laptop side: `../bench/capture.py`.

**Build** (Pico SDK 2.2.0 at /data/marty/pico-sdk, or set PICO_SDK_PATH):

    mkdir -p build && cd build && cmake -DCMAKE_BUILD_TYPE=Release .. && make -j8

**Flash:** hold BOOTSEL while plugging in USB, then copy `build/lorenz_fw.uf2` to the RP2350 drive. After the first flash, `BOOT` over serial reboots into the bootloader, so the button isn't needed again.

**Check:** the LED blinks once a second when idle and fast while streaming. Run `python bench/capture.py id`.

At power-up all three signals run, so the circuit works without the laptop.

**Test without a board:** `python bench/test_firmware.py` compiles this same `main.c` for the PC (`hosttest/`), connects it to a simulated Lorenz board, and checks the commands, the switch timestamps and the calibration result.

**Tested on hardware:** boards 1 and 2 (2026-12-27/28): calibrations and chaotic runs, no frames lost. The PC test cannot check the real ADC, DMA, USB or pin wiring, hold droop beyond an assumed 1 nA, or switch charge injection; the hardware runs exercise the ADC, DMA, USB and wiring, but droop and charge injection have not been measured separately.

**Calibration:** the firmware runs the hold-and-release sequence itself (`CAL` command, `PROTOCOL.md`). How to run a calibration and fit it: [`../bench/README.md`](../bench/README.md).
