"""One simulated Lorenz board with realistic part errors (same model as circuit/calib.py), for testing without hardware.
Assumed, not measured: ADC noise and bow, AD633 nonlinearity, hold leakage."""
import os, sys
import numpy as np
from scipy.optimize import fsolve
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'circuit'))
from design import R, C, SX, SY, SZ, RHO, BETA, SIGMA, TAU

SIGMA_B = (-SIGMA, -1.0, -BETA)                 # nominal self-decay of X, YM, Z per time unit


class Board:
    def __init__(self, seed=0, nl=.004, bow=2., noise=1.5, leak=1e-9):
        g = np.random.default_rng(seed)
        self.e = np.array([R[k] * (1 + 1e-3 * g.uniform(-1, 1)) for k in ('RXX', 'RXY', 'RYX', 'RYY', 'RYW', 'RZZ', 'RZW')])
        self.c = C * (1 + 1e-2 * g.uniform(-1, 1, 3))
        self.o, self.oo, self.k = g.normal(0, .005, 6), g.normal(0, .001, 3), 1 + .0025 * g.normal(0, 1, 2)
        self.nl, self.bow, self.noise, self.leak = nl, bow, noise, leak

    def args(self):
        return [repr(float(x)) for x in (*self.e, *self.c, *self.o, *self.oo, *self.k, self.nl, self.bow, self.noise, self.leak)]

    def f(self, v):
        """Time derivative, volts per time unit (TAU)."""
        X, Y, Z = v; e, c, o, oo, k = self.e, self.c, self.o, self.oo, self.k
        n = lambda a, b: self.nl * a * (a * a / 100 - 1) * b / 10
        w1 = -(k[0] * (X + o[0]) * (Z + o[1]) / 10 + n(X, Z)) + o[2]
        w2 = k[1] * (X + o[3]) * (Y + o[4]) / 10 + n(X, Y) + o[5]
        return -TAU * (np.array([(X - oo[0]) / e[0] + (Y - oo[0]) / e[1],
                                 (X - oo[1]) / e[2] + (Y - oo[1]) / e[3] + (w1 - oo[1]) / e[4],
                                 (Z - oo[2]) / e[5] + (w2 - oo[2]) / e[6]]) + self.leak) / c


_c = np.sqrt(BETA * (RHO - 1))
NOMINAL = dict(O=np.zeros(3), Cp=np.array([_c / SX, -_c / SY, (RHO - 1) / SZ]), Cm=np.array([-_c / SX, _c / SY, (RHO - 1) / SZ]))


def fixed_points(f):
    """{name: (position in node volts, eigenvalues per time unit)}, eigenvalues sorted by real then imaginary part."""
    out = {}
    for name, p in NOMINAL.items():
        x = fsolve(f, p, xtol=1e-12)
        J = np.stack([(f(x + h) - f(x - h)) / 2e-5 for h in 1e-5 * np.eye(3)], 1)
        e = np.linalg.eigvals(J).astype(complex)
        out[name] = x, e[np.lexsort((-e.imag, -e.real.round(9)))]
    return out
