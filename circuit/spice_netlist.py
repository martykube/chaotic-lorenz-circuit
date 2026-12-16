"""SPICE built from the DRAWN netlist (kicad/lorenz.net), not from design.py: every R, C, op-amp, multiplier, switch and clamp.
Supplies, starting voltages and HOLD lines are varied. AD633 input/output limits follow datasheet TPC 3 (read off the plot)."""
import re, sys, numpy as np, ngs; from collections import defaultdict
s = open('kicad/lorenz.net').read(); val = dict(re.findall(r'\(comp \(ref "([^"]+)"\)\s*\(value "([^"]*)"\)', s)); pin = {}
for m in re.finditer(r'\(net \(code "\d+"\) \(name "([^"]+)"\)(.*?)(?=\(net \(code|\Z)', s, re.S):
    for r, p in re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"', m.group(2)): pin[r, p] = m.group(1).lstrip('/')
nn = lambda n: '0' if n in ('GND', 'AGND') else 'n_' + re.sub(r'\W', lambda c: {'+': 'p', '-': 'm'}.get(c.group(), '_'), n).lower()
g = lambda r, p: nn(pin[r, str(p)]); num = lambda v: float(re.match(r'[\d.]+', v)[0]) * {'k': 1e3, 'n': 1e-9, 'u': 1e-6, 'R': 1, 'M': 1e6}[re.match(r'[\d.]+(.)', v)[1]]
def net(vs=12., ic=(.4, -.3, 4), hold=None, tend=5):
    o = ['* from netlist', f'VP {nn("+12V")} 0 {vs}', f'VN {nn("-12V")} 0 {-vs}', f'V3 {nn("3V3")} 0 3.3', f'V5 {nn("+5V")} 0 5', '.model DS D(IS=1u RS=1)']
    for u in ('U7', 'U8'): o.append(f'VZ{u} {g(u,1)} {g(u,2)} 2.5')   # LM4040 as ideal 2.5 V
    for r, v in val.items():
        if re.match(r'R\d', r): o.append(f'{r} {g(r,1)} {g(r,2)} {max(num(v), .01)}')
        if re.match(r'C\d', r):
            a, b = pin[r, '1'], pin[r, '2']; i = {'C1': 0, 'C2': 1, 'C3': 2}.get(r)
            if i is not None or 'ADC' in a: o.append(f'{r} {nn(a)} {nn(b)} {num(v)}' + (f' IC={-ic[i]}' if i is not None else ''))
        if re.match(r'D\d', r): o += [f'{r}a {g(r,1)} {g(r,3)} DS', f'{r}b {g(r,3)} {g(r,2)} DS']
    for u in ('U1', 'U2'):
        for k, (p, m, q) in enumerate([(3, 2, 1), (5, 6, 7), (10, 9, 8), (12, 13, 14)]):
            n = f'{u}{k}'; o += [f'B{n} {n}i 0 V={vs-.3}*tanh(1e5*(V({g(u,p)})-V({g(u,m)}))/{vs-.3})', f'R{n}o {n}i {n}x 1k', f'C{n}o {n}x 0 {1/(2*np.pi*1e3*30):.4e}', f'E{n}b {g(u,q)} 0 {n}x 0 1']
    li, lo = min(12, 4 + (vs-8.6)*8/6.2), min(14, 5.2 + (vs-8)*8.8/8)
    c = lambda n: '0' if n == '0' else f'max(min(V({n}),{li}),{-li})'
    for u in ('U3', 'U4'): z = g(u, 4); o.append(f'B{u} {g(u,5)} 0 V=max(min(({c(g(u,7))}-{c(g(u,8))})*({c(g(u,1))}-{c(g(u,2))})/10+{"0" if z=="0" else "V("+z+")"},{lo}),{-lo})')
    for (com, a, b), ctl in zip([(14, 12, 13), (15, 2, 1), (4, 5, 3)], (11, 10, 9)):
        h = pin['U6', str(ctl)] in (hold or ()); o += [f'RSW{com}a {g("U6",com)} {g("U6",a)} {1e9 if h else 80}', f'RSW{com}b {g("U6",com)} {g("U6",b)} {80 if h else 1e9}']
    return '\n'.join(o + ['.options method=gear reltol=1e-5', f'.tran 50u {tend} 0 50u uic'])
if __name__ == '__main__':
    V = ['x', 'ym', 'z', 'w1', 'w2', 'adc0', 'adc1', 'adc2']; nm = [nn(a) for a in ('X', 'YM', 'Z', 'W1', 'W2', 'ADC0', 'ADC1', 'ADC2')]
    for lab, kw in [('+-12 V', {}), ('+-11.4 V', dict(vs=11.4)), ('+-12.6 V', dict(vs=12.6)), ('sagging +-10.7 V', dict(vs=10.7)), ('start rails +++', dict(ic=(11, 11, 11))), ('start rails -+-', dict(ic=(-11, 11, -11))), ('start rails ++-', dict(ic=(11, 11, -11))), ('start rails --- at 11.4', dict(vs=11.4, ic=(-11, -11, -11)))]:
        v = ngs.run(net(**kw), ['time'] + nm); m = v['time'] > 1; X = v[nm[0]][m]
        print(f'{lab:26s}', ' '.join(f'{a}[{v[b][m].min():+.2f},{v[b][m].max():+.2f}]' for a, b in zip(V, nm)), 'switches', int(np.sum(np.diff(np.sign(X)) != 0)), flush=True)
    for h in (('HY', 'HZ'), ('HX', 'HZ'), ('HX', 'HY')):
        v = ngs.run(net(hold=h, ic=(2, -2, 4), tend=.5), ['time'] + nm); print('hold', h, {a: f'{v[b][5]:+.3f} -> {v[b][-1]:+.3f}' for a, b in zip(V[:3], nm)})
    from design import *
    print('expected: X releases to', round(-R['RXX']/R['RXY']*-2, 3), '| Z releases to', round(-R['RZZ']/R['RZW']*(2*-2/10), 3), '| YM releases to', round(-R['RYY']*(2/R['RYX'] - 2*4/10/R['RYW']), 2), '(clips if beyond supply)')
