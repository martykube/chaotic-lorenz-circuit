"""Lorenz board core. Volts: X=x/2.5, YM=-y/3.5, Z=z/5.5. tau = 1M x 47n = 47 ms. No inverters needed:
 X  integrator: inputs X (RXX), YM (RXY);  YM integrator: X (RYX), YM (RYY), W1=-X*Z/10 (RYW);  Z integrator: Z (RZZ), W2=X*YM/10 (RZW)
Each integrator's input resistors join at one switch: RUN -> summing node, HOLD -> ground."""
import numpy as np
SX, SY, SZ, TAU, C = 2.5, 3.5, 5.5, 47e-3, 47e-9
IDEAL = dict(RXX=1e6/10, RXY=1e6/(10*SY/SX), RYX=1e6/(28*SX/SY), RYY=1e6, RYW=1e6/(10*SX*SZ/SY), RZZ=1e6/(8/3), RZW=1e6/(10*SX*SY/SZ))
E96 = np.array([100,102,105,107,110,113,115,118,121,124,127,130,133,137,140,143,147,150,154,158,162,165,169,174,178,182,187,191,196,200,205,210,215,221,226,232,237,243,249,255,261,267,274,280,287,294,301,309,316,324,332,340,348,357,365,374,383,392,402,412,422,432,442,453,464,475,487,499,511,523,536,549,562,576,590,604,619,634,649,665,681,698,715,732,750,768,787,806,825,845,866,887,909,931,953,976,1000.])
def near(v): d = 10**np.floor(np.log10(v)); return float(E96[np.argmin(abs(np.log(E96/100*d/v)))]/100*d)
R = {k: near(v) for k, v in IDEAL.items()}
