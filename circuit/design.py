"""Lorenz board core. Volts: X=x/SX, YM=-y/SY, Z=z/SZ. tau = 750k x 47n = 35.25 ms. No inverters needed:
 X  integrator: inputs X (RXX), YM (RXY);  YM integrator: X (RYX), YM (RYY), W1=-X*Z/10 (RYW);  Z integrator: Z (RZZ), W2=X*YM/10 (RZW)
Each integrator's input resistors join at one switch: RUN -> summing node, HOLD -> ground."""
import numpy as np
C = 47e-9; TAU = 750e3*C
# In-stock 0.1 % values (pick_resistors.py, 2026-12-15). Scales and parameters follow from them.
R = dict(RXX=75e3, RXY=49.9e3, RYX=40.2e3, RYY=750e3, RYW=20e3, RZZ=280e3, RZW=46.4e3)
_U = R['RYY']; SIGMA = _U/R['RXX']; BETA = _U/R['RZZ']; _a = _U/R['RXY']/SIGMA; RHO = _U/R['RYX']*_a
_g1, _g2 = _U/R['RYW']/10, _U/R['RZW']/10; SX = (_g1*_g2)**.5; SY = _a*SX; SZ = _g1*_a   # volts = value / scale
