"""ngspice run of the core with finite-gain op-amps, switch resistance and AD633 offset/gain/nonlinearity."""
import sys, numpy as np, ngs; from design import R, C
def net(R, seed=None, ron=80):
    g = np.random.default_rng(seed); z = seed is None
    r = {k: v*(1 if z else 1+1e-3*g.uniform(-1, 1)) for k, v in R.items()}; c = [C*(1 if z else 1+1e-2*g.uniform(-1, 1)) for _ in range(3)]
    o = np.zeros(6) if z else g.normal(0, 1, 6)*.005; k = np.ones(2) if z else 1+.0025*g.normal(0, 1, 2); nl = 0 if z else .004
    oa = lambda n, m, q: f"B{n} {q}i 0 V=11*tanh(1e5*(-V({m}))/11)\nR{n}o {q}i {q}x 1k\nC{n}o {q}x 0 {1/(2*np.pi*1e3*30):.4e}\nE{n}b {q} 0 {q}x 0 1"
    mul = lambda n, a, b, s, i: f"B{n} {n} 0 V={s*k[i]:.6f}*((V({a})+{o[3*i]:.6f})*(V({b})+{o[3*i+1]:.6f})/10)+{o[3*i+2]:.6f}+{nl}*V({a})*(V({a})*V({a})/100-1)*V({b})/10"
    return f"""* lorenz
{oa('1','n1','x')}
{oa('2','n2','ym')}
{oa('3','n3','z')}
{mul('w1','x','z',-1,0)}
{mul('w2','x','ym',1,1)}
C1 n1 x {c[0]} IC=0.4
C2 n2 ym {c[1]} IC=-0.3
C3 n3 z {c[2]} IC=4
RS1 s1 n1 {ron}
RS2 s2 n2 {ron}
RS3 s3 n3 {ron}
RXX x s1 {r['RXX']}
RXY ym s1 {r['RXY']}
RYX x s2 {r['RYX']}
RYY ym s2 {r['RYY']}
RYW w1 s2 {r['RYW']}
RZZ z s3 {r['RZZ']}
RZW w2 s3 {r['RZW']}
.options method=gear reltol=1e-5
.tran 50u 6 0 50u uic"""
if __name__ == '__main__':
    print({k: f'{v/1e3:g}k' for k, v in R.items()})
    for s in [None, 1, 2, 3, 4, 5, 6]:
        v = ngs.run(net(R, s), ['time', 'x', 'ym', 'z', 'w1', 'w2']); m = v['time'] > .5; X = v['x'][m]; sw = np.sum(np.diff(np.sign(X)) != 0); late = v['x'][v['time'] > 4]
        print('ideal' if s is None else f'tol {s}', ' '.join(f"{k}[{v[k][m].min():+.2f},{v[k][m].max():+.2f}]" for k in ('x', 'ym', 'z', 'w1', 'w2')), 'lobe switches', sw, 'late std %.2f' % late.std(), flush=True)
