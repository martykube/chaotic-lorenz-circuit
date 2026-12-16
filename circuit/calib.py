"""Hold-and-release calibration. Freeze two signals at random chaotic values, release the third, record it; repeat.
Fit 13 bilinear coefficients jointly. Compare recovered fixed points/eigenvalues with the true (nonlinear) circuit.
Assumed, to be replaced by bench values: ADC noise 1.5 LSB, ADC bow 2 LSB, AD633 X nonlinearity 0.4 % FS."""
import numpy as np, warnings; from scipy.optimize import fsolve, least_squares; from scipy.integrate import solve_ivp; from design import *
warnings.filterwarnings('ignore'); LSB = 16.5/4096
def board(g, nl):
    e = {k: v*(1+1e-3*g.uniform(-1, 1)) for k, v in R.items()}; c = C*(1+1e-2*g.uniform(-1, 1, 3)); o = g.normal(0, .005, 6); oo = g.normal(0, .001, 3); k = 1+.0025*g.normal(0, 1, 2)
    def f(v):
        X, Y, Z = v; n = lambda a, b: nl*a*(a*a/100-1)*b/10; w1 = -(k[0]*(X+o[0])*(Z+o[1])/10+n(X, Z))+o[2]; w2 = k[1]*(X+o[3])*(Y+o[4])/10+n(X, Y)+o[5]
        return -np.array([((X-oo[0])/e['RXX']+(Y-oo[0])/e['RXY'])/c[0], ((X-oo[1])/e['RYX']+(Y-oo[1])/e['RYY']+(w1-oo[1])/e['RYW'])/c[1], ((Z-oo[2])/e['RZZ']+(w2-oo[2])/e['RZW'])/c[2]])*TAU
    return f
c0 = np.sqrt(BETA*(RHO-1)); P = [np.zeros(3), np.array([c0/SX, -c0/SY, (RHO-1)/SZ]), np.array([-c0/SX, c0/SY, (RHO-1)/SZ])]; SD = np.array([7.9/SX, 9/SY, 8.6/SZ])
def eig(f, p):
    x = fsolve(f, p, xtol=1e-12); J = np.stack([(f(x+h)-f(x-h))/2e-5 for h in 1e-5*np.eye(3)], 1); e = np.linalg.eigvals(J).astype(complex); return x, e[np.lexsort((-e.imag, -e.real.round(9)))]
def run(seed, nl, bow, K=120):
    g = np.random.default_rng(seed); f = board(g, nl); ph = g.uniform(0, 6.28, 3); dt = 2e-4/TAU
    adc = lambda v, i, n=1: np.round((v+bow*LSB*np.sin(v/11*np.pi+ph[i])+1.5*LSB/np.sqrt(n)*g.standard_normal(np.shape(v)))/LSB*n)*LSB/n
    Y = solve_ivp(lambda t, v: f(v), (0, 400), [.4, -.3, 4], t_eval=np.linspace(10, 400, 3*K), rtol=1e-8).y.T; basis = [lambda a, b: np.array([1, b]), lambda a, b: np.array([1, a, b, a*b]), lambda a, b: np.array([1, a, b, a*b])]
    oth = [(2, 1), (0, 2), (0, 1)]; fit = []
    for i in range(3):
        S = []
        for v in Y[i::3]:
            def h(t, u): w = v.copy(); w[i] = u[0]; return [f(w)[i]]
            T = np.arange(1, 400)*dt; s = solve_ivp(h, (0, T[-1]), [v[i]], t_eval=T, rtol=1e-9, atol=1e-10).y[0]; bad = np.where(abs(s) > 7.4)[0]; n = bad[0] if len(bad) else len(s)
            if n > 8: a, b = oth[i]; S.append((basis[i](adc(v[a], a, 256), adc(v[b], b, 256)), T[:n], adc(s[:n], i)))
        # v(t) = v0 e^{bt} + a (e^{bt}-1)/b, a = basis . q : separable; b is the only nonlinear unknown
        def solve(b):
            M = np.zeros((len(S[0][0]),)*2); q = np.zeros(len(M)); D = []
            for B, T, y in S: E = np.exp(b*T); G = (E-1)/b; Eh = E/np.linalg.norm(E); G = G-Eh*(Eh@G); yy = y-Eh*(Eh@y); D.append((B, G, yy)); M += np.outer(B, B)*(G@G); q += B*(G@yy)
            c = np.linalg.solve(M, q); return c, np.concatenate([yy-G*(B@c) for B, G, yy in D])
        b = least_squares(lambda b: solve(b[0])[1], [(-SIGMA, -1, -BETA)[i]], x_scale=.1).x[0]; fit.append((solve(b)[0], b))
    F = lambda v: np.array([fit[0][0]@basis[0](v[2], v[1])+fit[0][1]*v[0], fit[1][0]@basis[1](v[0], v[2])+fit[1][1]*v[1], fit[2][0]@basis[2](v[0], v[1])+fit[2][1]*v[2]])
    out = []
    for p in P: (x, e), (y, d) = eig(f, p), eig(F, p); out += [np.linalg.norm((x-y)/SD), *(abs(d-e)/abs(e)), abs(d[0].real-e[0].real)]
    return out
if __name__ == '__main__':
    import multiprocessing as mp, os
    for nl, bow in [(0, 0), (.004, 0), (0, 2), (.004, 2)]:
        with mp.Pool(12) as p: q = np.array(p.starmap(run, [(s, nl, bow) for s in range(24)]))
        print(f'\nAD633 nonlinearity {nl*100:.1f}% FS, ADC bow {bow} LSB: 90th percentile error over 24 boards', flush=True)
        for j, n in enumerate(['O ', 'C+', 'C-']): z = np.percentile(q[:, 5*j:5*j+5], 90, axis=0); print(f'  {n} position {z[0]:.4f} std | eigenvalues rel. error '+' '.join(f'{v*100:.2f}%' for v in z[1:4])+f' | growth rate abs error {z[4]:.4f}')
