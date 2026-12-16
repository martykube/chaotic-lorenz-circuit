#!/usr/bin/env python3
"""Fit the board's three equations from hold-and-release calibration runs, then find its fixed points and eigenvalues.

  fit_cal.py data/bench/board3/*-cal-*.npz

With the other two signals frozen, each signal obeys dv/dt = a + b v. The constant a depends on the frozen values:
X: 1, Y;  Y: 1, X, Z, X Z;  Z: 1, X, Y, X Y. One least-squares fit per equation over all its releases.
Voltages are as the ADC sees them. A gain or offset error in an ADC channel moves the fixed points slightly but leaves
the eigenvalues unchanged; the chaotic records are read through the same ADC, so the two are directly comparable."""
import json, sys
import numpy as np
from scipy.optimize import least_squares
from lorenzproto import codes_to_volts
from fakeboard import fixed_points, TAU, SIGMA_B

BASIS = [lambda v: np.array([1, v[1]]), lambda v: np.array([1, v[0], v[2], v[0] * v[2]]), lambda v: np.array([1, v[0], v[1], v[0] * v[1]])]
VMAX = 7.3          # ignore readings past this: near the ADC limits


def releases(codes, have, events, fs, guard=1):
    """[(channel, frozen values as basis row, times in TAU, volts)] for each release in one calibration run."""
    v = codes_to_volts(codes); out = []
    ev = [e for e in events if chr(e['code']) in 'RN']
    for a, b in zip(ev, ev[1:]):
        if chr(a['code']) != 'R' or chr(b['code']) != 'N': continue
        ch = [i for i in range(3) if not a['pins'] >> i & 1][0]
        i, j = int(np.ceil(a['frame'])) + guard, int(b['frame']) - guard
        if j - i < 8 or not have[i:j].all(): continue
        y = v[i:j, ch]; bad = np.where(abs(y) > VMAX)[0]; n = bad[0] if len(bad) else len(y)
        frozen = v[i:j].mean(0); others = [k for k in range(3) if k != ch]
        if n < 8 or abs(frozen[others]).max() > VMAX: continue
        out.append((ch, BASIS[ch](frozen), np.arange(n) / fs / TAU, y[:n]))
    return out


def fit(rel):
    """Returns (f, info): f(v) = time derivative in volts per TAU."""
    par, info = [], []
    for ch in range(3):
        S = [r[1:] for r in rel if r[0] == ch]
        if len(S) < 8: raise SystemExit(f'only {len(S)} usable releases for channel {ch}')
        def solve(b):           # v(t) = v0 e^{bt} + a (e^{bt}-1)/b: linear in v0 and a once b is fixed
            M = np.zeros((len(S[0][0]),) * 2); q = np.zeros(len(M)); D = []
            for B, t, y in S:
                E = np.exp(b * t); G = (E - 1) / b; u = E / np.linalg.norm(E)
                G = G - u * (u @ G); yy = y - u * (u @ y)
                D.append((B, G, yy)); M += np.outer(B, B) * (G @ G); q += B * (G @ yy)
            c = np.linalg.solve(M, q)
            return c, np.concatenate([yy - G * (B @ c) for B, G, yy in D])
        b = least_squares(lambda b: solve(b[0])[1], [SIGMA_B[ch]], x_scale=.1).x[0]
        c, res = solve(b); par.append((c, b))
        info.append(dict(releases=len(S), rms_mV=1e3 * res.std(), b=b, a=c.tolist()))
    return (lambda v: np.array([par[i][0] @ BASIS[i](v) + par[i][1] * v[i] for i in range(3)])), info


def load(paths):
    rel = []
    for p in paths:
        d = np.load(p); m = json.loads(str(d['meta'])); rel += releases(d['codes'], d['have'], d['events'], m['fs'])
    return rel


def show(fp):
    for n, (x, e) in fp.items():
        print(f'  {n:2}  X {x[0]:+.4f}  YM {x[1]:+.4f}  Z {x[2]:+.4f} V   eigenvalues per {TAU*1e3:.2f} ms: ' + '  '.join(f'{z.real:+.4f}{z.imag:+.4f}i' for z in e))


if __name__ == '__main__':
    if len(sys.argv) < 2: raise SystemExit(__doc__)
    f, info = fit(load(sys.argv[1:]))
    for n, i in zip(('X ', 'YM', 'Z '), info): print(f"  {n} {i['releases']} releases, residual {i['rms_mV']:.2f} mV rms")
    show(fixed_points(f))
