# Textbook-style drawings of the Lorenz board: the AD633 multiplier and the whole circuit (simplified).
# Needs schemdraw (pip install schemdraw). Run from this folder: python make_circuits.py
# Every connection was checked against the KiCad netlist (circuit/kicad/lorenz.kicad_sch).
import schemdraw, schemdraw.elements as elm
schemdraw.config(fontsize=12, bgcolor='white')

def integ(d, x0, y0, inputs, cap, name):
    op = elm.Opamp(leads=True).anchor('in1').at((x0, y0)).label(name, 'center', fontsize=10)
    elm.Line().left(0.5).at(op.in2); elm.Ground().right()
    elm.Line().left(1.2).at(op.in1); elm.Dot(); bus = d.here
    elm.Line().up(1.5).at(bus); elm.Capacitor().right().tox(op.out).label(cap)
    elm.Line().down().toy(op.out)
    for k, (net, rl) in enumerate(inputs):
        y = bus.y - k * 1.2
        if k: elm.Line().at((bus.x, bus.y - (k - 1) * 1.2)).to((bus.x, y)); elm.Dot().at((bus.x, y))
        elm.Resistor().left().at((bus.x, y)).label(rl, fontsize=10); elm.Line().left(0.3); elm.Tag().left().label(net, fontsize=11)
    elm.Line().right(0.8).at(op.out); elm.Dot(open=True); return d.here

def mult(d, xy, name, ins, out):
    pins = [elm.IcPin(name=n, side='left') for n in ('Y2', 'Y1', 'X2', 'X1')] + [elm.IcPin(name='W', side='right', slot='2/4')]
    ic = elm.Ic(pins=pins, size=(3.4, 3.4), label=f'AD633\n{name}', pinspacing=0.75, edgepadW=0.5).at(xy).anchor('X1')
    for pin, net in zip(('X1', 'X2', 'Y1', 'Y2'), ins):
        p = getattr(ic, pin)
        if net == 'GND': elm.Line().left(0.4).at(p); elm.Ground().right()
        else: elm.Line().left(0.6).at(p); elm.Tag().left().label(net, fontsize=11)
    elm.Line().right(0.8).at(ic.W); elm.Dot(open=True).label(out, 'right', fontsize=11)

with schemdraw.Drawing(file='multiplier.svg', show=False) as d:
    pins = [elm.IcPin(name=n, side='left') for n in ('Y2', 'Y1', 'X2', 'X1')] + [elm.IcPin(name='W', side='right', slot='2/4'), elm.IcPin(name='Z', side='right', slot='1/4')]
    ic = elm.Ic(pins=pins, size=(3.4, 3.4), label='AD633', pinspacing=0.75, edgepadW=0.5)
    elm.Line().right(0.8).at(ic.W); elm.Dot(open=True).label('W = (X1 − X2)(Y1 − Y2)/10 V + Z', 'right')
    elm.Line().right(0.4).at(ic.Z); elm.Ground().right()

with schemdraw.Drawing(file='lorenz-circuit.svg', show=False) as d:
    pX = integ(d, 0, 0, [('X', 'R1 75k'), ('YM', 'R2 49.9k')], 'C1 47n', 'U1A'); elm.Label().at(pX).label('X', 'right')
    pY = integ(d, 10.5, 0, [('X', 'R3 40.2k'), ('YM', 'R4 750k'), ('W1', 'R5 15k')], 'C2 47n', 'U1B'); elm.Label().at(pY).label('YM', 'right')
    pZ = integ(d, 21, 0, [('Z', 'R6 280k'), ('W2', 'R7 40.2k')], 'C3 47n', 'U1C'); elm.Label().at(pZ).label('Z', 'right')
    mult(d, (4, -5.5), 'U3', ('GND', 'X', 'Z', 'GND'), 'W1 = −XZ/10')
    mult(d, (15, -5.5), 'U4', ('X', 'GND', 'YM', 'GND'), 'W2 = X·YM/10')
