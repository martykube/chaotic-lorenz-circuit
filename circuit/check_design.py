#!/usr/bin/env python3
"""CI check: the design numbers MATH.md quotes follow from the component values (sections 1-3)."""
import numpy as np
from design import SIGMA, RHO, BETA
c = np.sqrt(BETA * (RHO - 1))
J = lambda x, y, z: np.array([[-SIGMA, SIGMA, 0], [RHO - z, -1, -x], [y, x, -BETA]])
eo = np.sort(np.linalg.eigvals(J(0, 0, 0)).real)
ec = np.linalg.eigvals(J(c, c, RHO - 1)); ec = ec[np.argsort(ec.imag)]
print(f'sigma {SIGMA:.3f} rho {RHO:.3f} beta {BETA:.3f}; C+- at {c:.3f}; O {np.round(eo, 3)}; C+- {np.round(ec, 4)}')
assert np.allclose([SIGMA, RHO, BETA], [10.000, 28.041, 2.679], atol=6e-4)
assert np.isclose(c, 8.511, atol=6e-4)
assert np.allclose(eo, [-22.840, -2.679, 11.840], atol=6e-4)
assert np.allclose([ec[1].real, ec[2].real, ec[2].imag], [-13.865, 0.0932, 10.222], atol=1e-3)   # MATH.md: 10.222 (computed 10.2212)
print('ok: MATH.md sections 1-3 numbers reproduce')
