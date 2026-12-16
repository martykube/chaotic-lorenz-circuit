"""Find in-stock 0.1 % 0603 resistors giving sigma=10, rho=28, beta=8/3 (catalog mirror; confirm on JLC before ordering)."""
import sys, json, os, time, itertools, numpy as np; sys.path.insert(0, '/data/marty/chaotic-jerk-circuit/circuit')
from jlc_lookup import get; from design import E96
F = 'stock.json'
if not os.path.exists(F):
    S = {}
    vals = sorted({round(v/100*d) for v in list(E96)+[120,160,180,200,220,240,270,300,330,360,390,430,470,510,560,620,680,750,820,910] for d in (1e4, 1e5)} | {1000000})
    for v in vals:
        for k in range(3):
            try:
                rows = [r for r in get('resistors/list.json', resistance=int(v), package='0603', limit=100)['resistors'] if r['resistance'] == v and 0 < r.get('tolerance_fraction', 1) <= .001 and (r.get('stock') or 0) >= 300]
                if rows: r = max(rows, key=lambda r: r['stock']); S[v] = (f"C{r['lcsc']}", r['mfr'], r['stock'])
                break
            except Exception: time.sleep(1)
        time.sleep(.12)
    json.dump(S, open(F, 'w'))
S = {int(k): v for k, v in json.load(open(F)).items()}; V = np.array(sorted(S), float); print(len(V), 'values in stock'); near = lambda v: V[np.argmin(abs(np.log(V/v)))]
best = []
# U = RYY-equivalent (tau = U*47n); gains: scale-free invariants sigma=U/RXX, beta=U/RZZ, rho = U^2... checked directly
for U in V[(V >= 3e5) & (V <= 1e6)]:
    XX, ZZ = near(U/10), near(U/(8/3)); sig, bet = U/XX, U/ZZ
    for XY in V[(V >= U/18) & (V <= U/11)]:
        a = U/XY/sig                                   # SY/SX
        YX = near(U*a/28); rho = U/YX*a                # rho = gain * SY/SX
        for SX in np.linspace(2.4, 2.8, 5):
            SY = a*SX
            for SZ in (5., 5.5, 6.):
                YW, ZW = near(U/(10*SX*SZ/SY)), near(U/(10*SX*SY/SZ)); g1, g2 = U/YW/10, U/ZW/10      # SX*SZ/SY=g1, SX*SY/SZ=g2 -> actual scales
                sx = np.sqrt(g1*g2); sz = g1*a; sy = a*sx
                if not (2.4 < sx < 3 and 5 < sz < 6.3 and 3.2 < sy < 4.2): continue
                best.append((abs(sig/10-1)+abs(rho/28-1)+abs(bet*3/8-1), U, XX, XY, YX, YW, ZZ, ZW, sig, rho, bet, sx, sy, sz))
best = sorted(set(best))[:6]
for q in best: print(f'mismatch {q[0]*100:.2f}%', dict(zip('RYY RXX RXY RYX RYW RZZ RZW'.split(), (f'{v/1e3:g}k' for v in q[1:8]))), 'sigma %.3f rho %.3f beta %.3f | scales %.2f %.2f %.2f' % q[8:])
if best:
    for n, v in zip('RYY RXX RXY RYX RYW RZZ RZW'.split(), best[0][1:8]): print(n, f'{v/1e3:g}k', S[int(v)])
