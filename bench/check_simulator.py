#!/usr/bin/env python3
"""CI check of the README's no-hardware path, end to end: capture.py cal --fake records a hold-and-release calibration
from the real firmware (compiled for this PC) on simulated boards with random part errors, fit_cal.py fits it, and the
fitted fixed points and eigenvalues must match each simulated board's own (true) ones: positions within 0.05 attractor
standard deviations, eigenvalues within 1 %."""
import glob, os, subprocess, sys, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fit_cal, fakeboard

SD = np.array([7.9 / 3.054, 9 / 4.591, 8.6 / 7.515])       # attractor standard deviations, node volts (as test_firmware.py)
worst = worst_pos = 0
for seed in (1, 2, 3):
    with tempfile.TemporaryDirectory() as d:
        subprocess.run([sys.executable, os.path.join(HERE, 'capture.py'), 'cal', '--fake', '--fake-seed', str(seed),
                        '--board', '99', '--out', d], check=True)
        paths = glob.glob(os.path.join(d, '*-cal-*.npz'))
        subprocess.run([sys.executable, os.path.join(HERE, 'fit_cal.py')] + paths, check=True)   # the CLI runs
        f, info = fit_cal.fit(fit_cal.load(paths))
    got, true = fakeboard.fixed_points(f), fakeboard.fixed_points(fakeboard.Board(seed).f)
    for n in true:
        e = np.abs((got[n][1] - true[n][1]) / true[n][1]).max(); worst = max(worst, e)
        p = np.linalg.norm((got[n][0] - true[n][0]) / SD); worst_pos = max(worst_pos, p)
        print(f'seed {seed} {n:2}: position off {p:.4f} std; eigenvalues fitted {np.round(got[n][1], 3)}  true {np.round(true[n][1], 3)}  worst {100 * e:.2f} %')
assert worst_pos < 0.05, f'fixed points {worst_pos:.3f} attractor std from the simulated boards\' own'
assert worst < 0.01, f'eigenvalues {100 * worst:.2f} % from the simulated boards\' own'
print('ok: calibration through the real firmware recovers each simulated board\'s own answer')
