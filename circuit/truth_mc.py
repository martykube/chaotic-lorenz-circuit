"""Can we know the Lorenz circuit's true fixed points and eigenvalues well enough? Monte Carlo over part errors,
before drawing a schematic. Signals: X = x/SX, Y = y/SY, Z = z/SZ volts; multiplier W = (X1+ox)(Y1+oy)/10 * g + oo.
AD633 errors assumed (CHECK against the datasheet): gain +-1 %, input offsets 5 mV sd, output offset 5 mV sd ('typical'),
pessimistic case 3x. Resistors 0.1 %, capacitors 1 % (one per integrator)."""
import numpy as np
from scipy.optimize import fsolve
S, R, B = 10., 28., 8 / 3; SX, SY, SZ = 2.5, 3.5, 5.5; rng = np.random.default_rng(0)
def draw(r, c, g, oi, oo):
    e = 1 + r * rng.uniform(-1, 1, 7); C = 1 + c * rng.uniform(-1, 1, 3); G = 1 + g * rng.uniform(-1, 1, 2); o = rng.normal(0, 1, 6) * [oi, oi, oo, oi, oi, oo]
    def f(v):
        X, Y, Z = v; w1 = G[0] * (X + o[0]) * (Z + o[1]) / 10 + o[2]; w2 = G[1] * (X + o[3]) * (Y + o[4]) / 10 + o[5]
        return np.array([C[0] * (S * SY / SX * Y * e[0] - S * X * e[1]), C[1] * (R * SX / SY * X * e[2] - Y * e[3] - 10 * SX * SZ / SY * w1 * e[4]), C[2] * (10 * SX * SY / SZ * w2 * e[5] - B * Z * e[6])])
    return f
c0 = np.sqrt(B * (R - 1)); P = {'O': np.array([0, 0, 0.]), 'C+': np.array([c0 / SX, c0 / SY, (R - 1) / SZ]), 'C-': np.array([-c0 / SX, -c0 / SY, (R - 1) / SZ])}; sd = np.array([7.9 / SX, 9. / SY, 8.6 / SZ])
def eig(f, p):
    x = fsolve(f, p, xtol=1e-12); J = np.stack([(f(x + h) - f(x - h)) / 2e-5 for h in 1e-5 * np.eye(3)], 1); e = np.linalg.eigvals(J).astype(complex); e = e[np.argsort(-e.real)]; return x, e
for lab, a in (('typical parts', (1e-3, 1e-2, 1e-2, 5e-3, 5e-3)), ('pessimistic multiplier', (1e-3, 1e-2, 2e-2, 15e-3, 25e-3)), ('calibrated: rates and gains to 0.2%, offsets to 1 mV', (2e-3, 0, 0, 1e-3, 1e-3)), ('calibrated: 0.5%, 2 mV', (5e-3, 0, 0, 2e-3, 2e-3))):
    print(f'\n{lab}')
    Q = {k: [] for k in P}
    for _ in range(1500):
        f = draw(*a)
        for k, p in P.items(): x, e = eig(f, p); Q[k].append(np.r_[np.linalg.norm((x - p) / sd), e[0].real, abs(e[0].imag), e[1].real, e[2].real])
    for k in P:
        q = np.array(Q[k]); h = (np.percentile(q, 97.5, axis=0) - np.percentile(q, 2.5, axis=0)) / 2; m = np.median(q, axis=0)
        if k == 'O': print(f'  O : moves {np.percentile(q[:,0],95):.4f} std | eigenvalues ' + ', '.join(f'{m[j]:.2f} ±{h[j]/abs(m[j])*100:.1f}%' for j in (1, 3, 4)))
        else: print(f'  {k}: moves {np.percentile(q[:,0],95):.4f} std | complex {m[1]:.3f} ±{h[1]:.3f} (relative to |lambda| {h[1]/10.2*100:.1f}%), Im {m[2]:.2f} ±{h[2]/m[2]*100:.1f}% | real {m[4]:.2f} ±{h[4]/abs(m[4])*100:.1f}% | Re>0 in {np.mean(q[:,1]>0)*100:.0f}%')
