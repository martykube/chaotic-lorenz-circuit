# Ordering an assembled Lorenz board (rev 2)

1. At jlcpcb.com, upload `kicad/jlcpcb/lorenz-gerbers-JLCPCB.zip`. Settings: 4 layers, 100 x 70 mm, quantity 5, ENIG if you want the gold art, otherwise defaults.
2. Turn on **PCB Assembly**, top side, and choose how many of the 5 to assemble. Through-hole assembly must be allowed: U5 and J1 are through-hole.
3. Upload `kicad/jlcpcb/lorenz-BOM-JLCPCB.csv` and `kicad/jlcpcb/lorenz-CPL-JLCPCB.csv`. Every line should match a part in stock except U5, **TMA 0515D** (Traco): choose it through **Global Sourcing** (search the part number; JLC buys it, which adds a few days). Alternative with the same pinout, in JLC stock: A0515S-1WR3 (C5369388), not yet tested on a board.
4. **In the placement preview, check pin 1 and orientation** on U1-U4, U6, U7, U8, U9, U10 (turned 180 in v1's preview), D1-D3, A1 (the Pico: USB end at the board edge) and J1. Fix any rotation in the preview before paying.
5. When it arrives: **before anything else, meter J1 +12V and -12V** (the rails should read 12 V within a few percent). Then: hold the Pico's BOOTSEL button while plugging in USB (a new Pico needs no button), and copy the firmware `.uf2` from the GitHub release onto the drive that appears. The board then streams over USB; see `../../bench/README.md`.

No soldering and no tools are needed. A scope is optional: every signal also streams over USB, and J1 takes ordinary scope probes or jumper wires.
