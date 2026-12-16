#!/usr/bin/env python3
"""Tests the real firmware code (compiled for this PC) and the calibration fit against simulated boards. No hardware.
  test_firmware.py [number of boards]"""
import sys, time
import numpy as np
from multiprocessing import Pool
from capture import Board
from fakeboard import fixed_points
from fit_cal import fit, releases
from lorenzproto import parse_state, codes_to_volts

SD = np.array([7.9 / 3.054, 9 / 4.591, 8.6 / 7.515])       # attractor standard deviations, node volts


def pin_log(dev):
    return [tuple(map(int, l.split()[1:])) for l in open(dev.pins.name) if l.startswith('PIN')]


def one_board(seed):
    b = Board(True, None, seed); fs = 5000
    b.ask(f'RATE {fs}')
    codes, have, ev, st, flags = b.record('CAL 3 360', 70)
    f, _ = fit(releases(codes, have, ev, fs)); got, true = fixed_points(f), fixed_points(b.dev.board.f)
    b.close()
    out = []
    for n in true: out.append((np.linalg.norm((got[n][0] - true[n][0]) / SD), abs((got[n][1] - true[n][1]) / true[n][1]).max(),
                               abs(got[n][1][0].real - true[n][1][0].real)))
    return out, int((~have).sum()), flags


def check(name, ok, note=''):
    print(('ok    ' if ok else 'FAIL  ') + name + (f'  ({note})' if note else ''), flush=True); FAILED.extend([] if ok else [name])
FAILED = []


def commands():
    b = Board(True, None, 99)
    for fs in (1000, 5000, 20000, 50000):
        st = parse_state(b.ask(f'RATE {fs}')); check(f'RATE {fs}', abs(float(st['fs']) - fs) < 1e-3 and float(st['raw']) <= 5e5 + 1, f"D={st['D']}")
    # timestamps: every event in a calibration must match the true reading index of the pin change
    b.ask('RATE 5000'); n0 = len(pin_log(b.dev))
    codes, have, ev, st, fl = b.record('CAL 3 900 5 1 5', 20)
    true = np.array(pin_log(b.dev)[n0:]); got = np.array([(e['pins'], e['frame'] * 96) for e in ev])
    check('one event per pin change', len(true) == len(got) == 900 * 3 + 1, f'{len(true)} changes, {len(got)} events')
    err = abs(true[:, 1] - got[:, 1]); check('hold pattern matches', (true[:, 0] == got[:, 0]).all())
    check('switch timestamps', err.max() <= 1, f'worst error {err.max():.0f} of 96 readings per frame')
    rel = [e['pins'] for e in ev if chr(e['code']) == 'R']; check('releases rotate X, YM, Z', rel == [6, 5, 3] * 300)
    check('board left running', parse_state(b.ask('STATE'))['cal'] == '0' and pin_log(b.dev)[-1][0] == 0)
    codes, have, ev, st, fl = b.record('CAL 1 4', 2); check('CAL 1 releases only YM', [e['pins'] for e in ev if chr(e['code']) == 'R'] == [5] * 4)
    # a plain run: exact length, nothing missing, really chaotic
    codes, have, ev, st, fl = b.record('RUN 300000', 60); x = codes_to_volts(codes[10000:, 0])
    check('RUN 300000', len(codes) == 300000 and have.all() and fl == 0); check('run is chaotic', 20 < (np.diff(np.sign(x)) != 0).sum() < 2000, f'{(np.diff(np.sign(x)) != 0).sum()} lobe switches, X {x.min():+.2f}..{x.max():+.2f} V')
    # interrupting
    b.ask('CAL 3 100000'); time.sleep(.3); b.ask('STOP', 'DONE'); check('STOP during CAL releases all holds', pin_log(b.dev)[-1][0] == 0 and parse_state(b.ask('STATE'))['stream'] == '0')
    for bad in ('CAL', 'CAL 4 10', 'CAL 1 0', 'CAL 1 5 0 5 80', 'CAL 1 5 60 5 99999', 'HOLD 8', 'HOLD', 'RATE 0', 'RATE 5000 5000', 'RATE 1 1', 'NONSENSE', 'x' * 300):
        try: b.ask(bad, timeout=1); check(f'rejects {bad[:20]!r}', False)
        except RuntimeError: check(f'rejects {bad[:20]!r}', True)
    check('DMA stopped safely (chip erratum E5)', not [l for l in open(b.dev.pins.name) if l.startswith('E5')])
    b.ask('CAL 3 100000'); time.sleep(.2); d = b.dev; d.proc.stdin.close()
    t = time.time()                                                       # laptop unplugged mid-calibration
    while d.proc.poll() is None and time.time() - t < 10: d.read()
    check('port closed during CAL releases all holds', d.proc.poll() == 0 and pin_log(d)[-1][0] == 0)


if __name__ == '__main__':
    commands()
    nb = int(sys.argv[1]) if len(sys.argv) > 1 else 24
    with Pool(8) as p: res = p.map(one_board, range(nb), chunksize=1)
    check(f'{nb} calibrations: no missing data', all(r[1] == 0 and r[2] == 0 for r in res))
    q = np.percentile([r[0] for r in res], 90, axis=0)
    for n, z in zip(('O ', 'C+', 'C-'), q): print(f'      {n} 90th percentile: position {z[0]:.4f} std, worst eigenvalue {100*z[1]:.2f} %, growth rate {z[2]:.4f}')
    check('eigenvalues within 0.5 % (90th percentile)', q[:, 1].max() < .005)
    sys.exit(f'{len(FAILED)} FAILED: {FAILED}' if FAILED else 0)
