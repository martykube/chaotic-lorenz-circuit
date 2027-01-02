"""Generate the Lorenz-circuit KiCad 9 schematic (net-label style) from a Python netlist.
Every pin gets a short wire stub and a local label; unused pins get no-connect flags.
Run:  python3 gen_sch.py  ->  lorenz.kicad_sch ; then kicad-cli sch erc / export netlist to verify."""
import re, uuid
SYM = '/usr/share/kicad/symbols/'
NS = uuid.UUID('6b1d0000-0000-4000-8000-00000000beef')
def U(*k): return str(uuid.uuid5(NS, '/'.join(map(str, k))))
PROJ = 'lorenz'; ROOT = U('root')

def block(s, start):
    d = 0; j = start
    while True:
        c = s[j]; d += c == '('; d -= c == ')'; j += 1
        if d == 0: return s[start:j]
_cache = {}
def libsym(lib, name):
    """Return (flattened symbol text named 'lib:name', pins dict unit->[(num,name,type,x,y,ang)])."""
    key = (lib, name)
    if key in _cache: return _cache[key]
    s = open(('./' if lib == 'lorenz' else SYM) + lib + '.kicad_sym').read()
    blk = block(s, s.index(f'(symbol "{name}"\n') if f'(symbol "{name}"\n' in s else s.index(f'(symbol "{name}"'))
    ext = re.search(r'\(extends "([^"]+)"\)', blk)
    if ext:
        parent = ext.group(1)
        pblk = block(s, s.index(f'(symbol "{parent}"'))
        # child's properties override parent's
        props = dict(re.findall(r'\(property "([^"]+)" ("(?:[^"\\]|\\.)*")', blk))
        pblk = re.sub(r'\(property "([^"]+)" ("(?:[^"\\]|\\.)*")',
                      lambda m: f'(property "{m.group(1)}" {props.get(m.group(1), m.group(2))}', pblk)
        pblk = pblk.replace(f'(symbol "{parent}_', f'(symbol "{name}_')
        blk = pblk.replace(f'(symbol "{parent}"', f'(symbol "{name}"', 1)
    text = blk.replace(f'(symbol "{name}"', f'(symbol "{lib}:{name}"', 1)
    pins = {}
    for m in re.finditer(r'\(symbol "' + re.escape(name) + r'_(\d+)_(\d+)"', blk):
        sub = block(blk, m.start()); unit = int(m.group(1))
        for p in re.finditer(r'\(pin (\w+) \w+\s+\(at ([-\d.]+) ([-\d.]+) (\d+)\)\s+\(length [\d.]+\)(?:\s+\(hide yes\))?\s+\(name "([^"]*)".*?\(number "([^"]*)"', sub, re.S):
            pins.setdefault(unit, []).append((p.group(6), p.group(5), p.group(1), float(p.group(2)), float(p.group(3)), int(p.group(4))))
    _cache[key] = (text, pins); return text, pins

def body_box(lib, name, unit):
    """Body extents (x0, y0, x1, y1) in schematic orientation (y down) from the unit's graphics (+ common unit 0)."""
    text, _ = libsym(lib, name); xs, ys = [], []
    for m in re.finditer(r'\(symbol "[^"]*_(\d+)_\d+"', text):
        if int(m.group(1)) not in (0, unit): continue
        sub = block(text, m.start())
        sub = re.sub(r'\(pin .*?\(number "[^"]*"[^)]*\)[^)]*\)\)', '', sub, flags=re.S)
        for q in re.finditer(r'\((?:start|end|xy|center) ([-\d.]+) ([-\d.]+)\)', sub): xs.append(float(q.group(1))); ys.append(-float(q.group(2)))
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None

def field_spots(lib, name, unit, upins, nets, ref, value):
    """Reference above the body, value below, each at the first spot clear of vertical pin stubs + labels on that side."""
    bb = body_box(lib, name, unit)
    if bb is None: return None
    x0, y0, x1, y1 = bb; cw = 1.1                     # approx char width (mm) at 1.27 font
    bands = []                                          # x-ranges blocked above (side -1) / below (+1)
    for n, nm, typ, px, py, ang in upins:
        if ang in (90, 270):
            sd = 1 if ang == 90 else -1               # pin direction 90 = points up, so it sits below the body
            bands.append((sd, px - 2.8, px + 2.8))   # stub + pin number + label
    def free(sd, xa, xb): return not any(b[0] == sd and b[1] < xb and xa < b[2] for b in bands)
    def pick(sd, txt):
        w = len(txt) * cw; y = (y0 - 1.6) if sd < 0 else (y1 + 2.6)
        for xa, j in (((x0 + x1) / 2 - w / 2, ''), (x0, ' (justify left)'), (x1 - w, ' (justify right)'), (x1 + 1.0, ' (justify left)')):
            xb = xa + w
            if free(sd, xa, xb):
                ax = {'': (x0 + x1) / 2, ' (justify left)': xa, ' (justify right)': x1}[j]
                return ax, y, j
        return None
    r = pick(-1, ref) or pick(1, ref); v = pick(1, value) or pick(-1, value)
    if r and v and abs(r[1] - v[1]) < 1: v = (v[0], v[1] + 1.8, v[2])
    return r, v

parts = []   # dicts: ref, lib, name, unit, x, y, value, fp, lcsc, nets{pin:net}
SX, SY = 1.45, 1.4   # spread the layout so labels and fields don't collide (positions only; nets unchanged)
def P(ref, lib, name, x, y, value, fp='', nets=None, unit=1, lcsc='', note=''):
    g = 2.54; x = round(x*SX/g)*g; y = round(y*SY/g)*g
    parts.append(dict(ref=ref, lib=lib, name=name, unit=unit, x=x, y=y, value=value, fp=fp, nets=nets or {}, lcsc=lcsc, note=note))
texts = []
def T(x, y, s, size=2.0): texts.append((x*SX, y*SY, s, size))

R0603 = 'Resistor_SMD:R_0603_1608Metric'; C0603 = 'Capacitor_SMD:C_0603_1608Metric'
C0805 = 'Capacitor_SMD:C_0805_2012Metric'; C1206 = 'Capacitor_SMD:C_1206_3216Metric'
SO14 = 'Package_SO:SOIC-14_3.9x8.7mm_P1.27mm'; SO16 = 'Package_SO:SOIC-16_3.9x9.9mm_P1.27mm'
LCSC = {'75k 0.1%': 'C723587', '49.9k 0.1%': 'C705780', '40.2k 0.1%': 'C667101', '750k 0.1%': 'C2984364', '20k 0.1%': 'C328424', '280k 0.1%': 'C705755', '46.4k 0.1%': 'C861420',
  '100k 0.1%': 'C860056', '15k 0.1%': 'C326733', '10k 0.1%': 'C95204', '13k 0.1%': 'C2961373', '4.7k 1%': 'C23162', '1k 1%': 'C21190', '100k 1%': 'C25803',
  '0R ': 'C21189', '100n': 'C14663', '4.7n': 'C343870', '1u': 'C91186', '4.7u': 'C7472969', '10u': 'C15850'}
def R(ref, x, y, val, a, b, lcsc='', tol='0.1%'): P(ref, 'Device', 'R', x, y, f'{val} {tol}', R0603, {'1': a, '2': b}, lcsc=lcsc or LCSC.get(f'{val} {tol}', 'TBD'))
def C(ref, x, y, val, a, b, fp=C0603, lcsc=''): P(ref, 'Device', 'C', x, y, val, fp, {'1': a, '2': b}, lcsc=lcsc or LCSC.get(val, 'TBD'))
OPA = dict(lib='Amplifier_Operational', name='TL074')

SO8 = 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm'

OP = dict(OPA, value='OPA4171AIDR', fp=SO14, lcsc='C46269')
T(20, 20, 'Lorenz core: X = x/3.05, YM = -y/4.59, Z = z/7.52 (V); tau = 750k x 47n = 35.25 ms; W1 = -X Z/10, W2 = X YM/10', 2.2)
P('U1', **OP, x=75, y=50, unit=1, nets={'3': 'GND', '2': 'N1', '1': 'X'}); C('C1', 75, 35, '47n C0G 1%', 'N1', 'X', C1206, 'C1864482')
R('R1', 32, 45, '75k', 'X', 'S1'); R('R2', 45, 45, '49.9k', 'YM', 'S1')
P('U1', **OP, x=150, y=50, unit=2, nets={'5': 'GND', '6': 'N2', '7': 'YM'}); C('C2', 150, 35, '47n C0G 1%', 'N2', 'YM', C1206, 'C1864482')
R('R3', 100, 45, '40.2k', 'X', 'S2'); R('R4', 113, 45, '750k', 'YM', 'S2'); R('R5', 126, 45, '15k', 'W1', 'S2')
P('U1', **OP, x=215, y=50, unit=3, nets={'10': 'GND', '9': 'N3', '8': 'Z'}); C('C3', 215, 35, '47n C0G 1%', 'N3', 'Z', C1206, 'C1864482')
R('R6', 178, 45, '280k', 'Z', 'S3'); R('R7', 191, 45, '40.2k', 'W2', 'S3')
P('U1', **OP, x=250, y=50, unit=4, nets={'12': 'GND', '13': 'SP1', '14': 'SP1'})
P('U1', **OP, x=285, y=50, unit=5, nets={'4': '+12V', '11': '-12V'}); C('C4', 297, 45, '100n', '+12V', 'GND'); C('C5', 307, 45, '100n', '-12V', 'GND')
T(20, 80, 'Multipliers AD633 (SOIC): W = (X1-X2)(Y1-Y2)/10 + Z', 2.0)
P('U3', 'lorenz', 'AD633_SOIC', 60, 105, 'AD633ARZ', SO8, {'7': 'GND', '8': 'X', '1': 'Z', '2': 'GND', '4': 'GND', '5': 'W1', '6': '+12V', '3': '-12V'}, lcsc='C77810')
P('U4', 'lorenz', 'AD633_SOIC', 130, 105, 'AD633ARZ', SO8, {'7': 'X', '8': 'GND', '1': 'YM', '2': 'GND', '4': 'GND', '5': 'W2', '6': '+12V', '3': '-12V'}, lcsc='C77810')
C('C6', 85, 100, '100n', '+12V', 'GND'); C('C7', 95, 100, '100n', '-12V', 'GND'); C('C8', 155, 100, '100n', '+12V', 'GND'); C('C9', 165, 100, '100n', '-12V', 'GND')
T(200, 80, 'HOLD switches: low = run (S to N), high = hold (S to GND)', 2.0)
P('U6', 'Analog_Switch', 'CD4053B', 230, 110, '74HC4053', SO16, {'7': 'VEE', '8': 'GND', '16': '3V3', '6': 'GND', '11': 'HX', '10': 'HY', '9': 'HZ',
  '14': 'S1', '12': 'N1', '13': 'GND', '15': 'S2', '2': 'N2', '1': 'GND', '4': 'S3', '5': 'N3', '3': 'GND'}, lcsc='C507178')
C('C10', 260, 100, '100n', '3V3', 'GND'); C('C11', 270, 100, '100n', 'VEE', 'GND')
for i, n in enumerate(('HX', 'HY', 'HZ')): R(f'R{8+i}', 282+10*i, 100, '100k', n, 'GND', tol='1%')
T(20, 150, 'ADC level shift: out = 1.70 V - 0.2*in (+-7.5 V -> 0.20..3.20 V); 1k + BAT54S clamp; 4.7n', 2.0)
for k, (unit, sig, pins) in enumerate([(1, 'X', ('3', '2', '1')), (2, 'YM', ('5', '6', '7')), (3, 'Z', ('10', '9', '8'))]):
    x0 = 45 + 85*k; n, o, a = f'N{6+k}', f'AO{k}', f'ADC{k}'
    P('U2', **OP, x=x0, y=175, unit=unit, nets={pins[0]: 'VB', pins[1]: n, pins[2]: o})
    R(f'R{11+3*k}', x0-20, 168, '100k', sig, n); R(f'R{12+3*k}', x0, 160, '20k', n, o); R(f'R{13+3*k}', x0+20, 168, '1k', o, a, tol='1%')
    P(f'D{1+k}', 'Diode', 'BAT54S', x0+35, 185, 'BAT54S', 'Package_TO_SOT_SMD:SOT-23', {'1': 'GND', '2': '3V3', '3': a}, lcsc='C408389'); C(f'C{12+k}', x0+50, 185, '4.7n', a, 'GND')
P('U2', **OP, x=285, y=175, unit=4, nets={'12': 'GND', '13': 'SP2', '14': 'SP2'})
P('U2', **OP, x=310, y=175, unit=5, nets={'4': '+12V', '11': '-12V'}); C('C15', 322, 170, '100n', '+12V', 'GND'); C('C16', 332, 170, '100n', '-12V', 'GND')
T(20, 215, 'References: VREF +2.5 V; VB = 2.5*13/23 = 1.413 V; VEE = -2.5 V for the switch', 2.0)
LM = dict(lib='Reference_Voltage', name='LM4040DBZ-2.5', value='LM4040AIM3-2.5', fp='Package_TO_SOT_SMD:SOT-23', lcsc='C111866')
R('R20', 40, 235, '4.7k', '+5V', 'VREF', tol='1%'); P('U7', **LM, x=60, y=245, nets={'1': 'VREF', '2': 'GND'}); C('C17', 75, 245, '100n', 'VREF', 'GND')
R('R21', 90, 235, '10k', 'VREF', 'VB'); R('R22', 90, 255, '13k', 'VB', 'GND'); C('C18', 103, 255, '100n', 'VB', 'GND')
R('R23', 125, 235, '4.7k', '-12V', 'VEE', tol='1%'); P('U8', **LM, x=145, y=245, nets={'1': 'GND', '2': 'VEE'})
T(180, 215, 'Power: USB 5 V -> TMA 0515D isolated module (14-18 V, varies with load and USB) -> LC -> L78L12 / L79L12 -> +-12 V', 2.0)
P('FB1', 'Device', 'FerriteBead', 190, 240, '600R@100MHz', 'Inductor_SMD:L_0805_2012Metric', {'1': 'VBUS', '2': '+5V'}, lcsc='C1017'); C('C19', 208, 240, '10u', '+5V', 'GND', C0805)
P('U5', 'lorenz', 'A0515S', 230, 245, 'TMA 0515D', 'lorenz:SIP_A0515S', {'1': '+5V', '2': 'GND', '4': 'VN', '5': 'GND', '6': 'VP'}, lcsc='global:TMA 0515D')
C('C20', 255, 240, '1u', 'VP', 'GND', C0805); C('C21', 265, 240, '1u', 'VN', 'GND', C0805)
P('L1', 'Device', 'L', 277, 240, '10uH', 'Inductor_SMD:L_0805_2012Metric', {'1': 'VP', '2': 'VPF'}, lcsc='C88182'); P('L2', 'Device', 'L', 287, 240, '10uH', 'Inductor_SMD:L_0805_2012Metric', {'1': 'VN', '2': 'VNF'}, lcsc='C88182')
C('C22', 299, 240, '10u', 'VPF', 'GND', C0805); C('C23', 309, 240, '10u', 'VNF', 'GND', C0805)
P('U9', 'Regulator_Linear', 'L78L12_SOT89', 330, 236, 'L78L12ABUTR', 'Package_TO_SOT_SMD:SOT-89-3', {'3': 'VPF', '2': 'GND', '1': '+12V'}, lcsc='C915681'); C('C24', 350, 236, '1u', '+12V', 'GND', C0805)
P('U10', 'Regulator_Linear', 'L79L12_SOT89', 330, 261, 'L79L12ACUTR', 'Package_TO_SOT_SMD:SOT-89-3', {'2': 'VNF', '1': 'GND', '3': '-12V'}, lcsc='C157399'); C('C25', 350, 261, '1u', '-12V', 'GND', C0805)
for i, n in enumerate(('+5V', 'VPF', 'VNF', 'VEE')): P(f'#FLG{i+1}', 'power', 'PWR_FLAG', 190+12*i, 265, 'PWR_FLAG', '', {'1': n})
R('R25', 320, 140, '0R', 'AGND', 'GND', tol='')
P('A1', 'MCU_Module', 'RaspberryPi_Pico', 360, 100, 'Raspberry Pi Pico 2', 'Module:RaspberryPi_Pico_Common_SMD', {'31': 'ADC0', '32': 'ADC1', '34': 'ADC2', '33': 'AGND', '7': 'HX', '9': 'HY', '10': 'HZ',
  '40': 'VBUS', '36': '3V3', **{p: 'GND' for p in ('3', '8', '13', '18', '23', '28', '38')}}, lcsc='C41407547')
T(330, 50, 'Pico 2: USB power, 3 ADC channels; GP5/6/7 = hold X/Y/Z', 2.0)
P('J1', 'Connector_Generic', 'Conn_01x10', 360, 175, 'Scope/test', 'Connector_PinHeader_2.54mm:PinHeader_1x10_P2.54mm_Vertical', dict(zip('1 2 3 4 5 6 7 8 9 10'.split(), ('X', 'YM', 'Z', 'W1', 'W2', 'VREF', '+12V', '-12V', 'GND', 'GND'))), lcsc='C492409')
for i in range(4): P(f'H{i+1}', 'Mechanical', 'MountingHole', 340+10*i, 210, 'M3', 'MountingHole:MountingHole_3.2mm_M3')

# ---------------- emit ----------------
def fmt(v): return f'{v:.4f}'.rstrip('0').rstrip('.')
out = [f'(kicad_sch (version 20250114) (generator "gen_sch.py") (generator_version "9.0") (uuid "{ROOT}") (paper "A2")',
       '(title_block (title "Chaotic Lorenz circuit: benchmark board") (date "2027-01-02") (rev "rev 2") (comment 1 "sigma 10, rho 28.04, beta 2.679; open hardware (CERN-OHL-S)"))',
       '(lib_symbols']
seen = set()
for p in parts:
    k = (p['lib'], p['name'])
    if k not in seen:
        seen.add(k); out.append(libsym(*k)[0])
out.append(')')
nc_types = {'no_connect'}
for p in parts:
    text, pins = libsym(p['lib'], p['name'])
    sid = U(p['ref'], p['unit'])
    hide = ' (hide yes)'
    upins = pins.get(p['unit'], []) + pins.get(0, [])
    # two-pin vertical parts (R, C, L, ferrite): reference and value beside the body, clear of the pin stubs and labels;
    # small 3-pin parts with a pin hanging below (BAT54S, LM4040): both fields above
    side = len(upins) == 2 and all(a in (90, 270) for *_, a in upins)
    below = len(upins) == 3 and any(a == 90 for *_, a in upins)
    rdx, rdy, vdx, vdy, j = ((2.0, -0.8, 2.0, 1.6, ' (justify left)') if side else
                             (0, -6.5, 0, -4.2, '') if below else (0, -4, 0, 4, ''))
    if p['name'] == 'FerriteBead': rdx = vdx = 3.2                   # diagonal body is wider than a resistor
    if p['ref'].startswith('#FLG'): rdx, rdy, vdx, vdy = 0, -5.6, 0, -3.6   # label hangs below the flag, so text goes above
    rj = vj = j
    if not side and not below and not p['ref'].startswith(('#', 'H')):
        fs = field_spots(p['lib'], p['name'], p['unit'], upins, p['nets'], p['ref'], p['value'])
        if fs and fs[0] and fs[1]:
            (rx, ry, rj), (vx, vy, vj) = fs; rdx, rdy, vdx, vdy = rx, ry, vx, vy
    props = [('Reference', p['ref'], rdx, rdy), ('Value', p['value'], vdx, vdy), ('Footprint', p['fp'], 0, 0), ('Datasheet', '', 0, 0), ('Description', '', 0, 0)]
    if p['lcsc']: props.append(('LCSC', p['lcsc'], 0, 0))
    ps = ' '.join(f'(property "{k}" "{v}" (at {fmt(p["x"]+dx)} {fmt(p["y"]+dy)} 0) (effects (font (size 1.27 1.27)){rj if k == "Reference" else vj if k == "Value" else ""}{"" if k in ("Reference","Value") else hide}))' for k, v, dx, dy in props)
    pinuu = ' '.join(f'(pin "{n}" (uuid "{U(p["ref"], p["unit"], "pin", n)}"))' for n, *_ in upins)
    ref = p['ref']; isflag = ref.startswith('#')
    out.append(f'(symbol (lib_id "{p["lib"]}:{p["name"]}") (at {fmt(p["x"])} {fmt(p["y"])} 0) (unit {p["unit"]}) (exclude_from_sim no) (in_bom {"no" if isflag or ref.startswith("H") else "yes"}) (on_board {"no" if isflag else "yes"}) (dnp no) (uuid "{sid}") {ps} {pinuu} '
               f'(instances (project "{PROJ}" (path "/{ROOT}" (reference "{ref}") (unit {p["unit"]})))))')
    done = set()
    for n, nm, typ, px, py, ang in upins:
        ax, ay = p['x'] + px, p['y'] - py
        if (ax, ay) in done: continue   # stacked GND pins on the Pico
        done.add((ax, ay))
        net = p['nets'].get(n)
        if net is None:
            if typ not in nc_types: out.append(f'(no_connect (at {fmt(ax)} {fmt(ay)}) (uuid "{U(ref, p["unit"], "nc", n)}"))')
            continue
        d = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}[ang]   # outward = opposite of pin direction
        bx, by = ax + 2.54*d[0], ay + 2.54*d[1]
        out.append(f'(wire (pts (xy {fmt(ax)} {fmt(ay)}) (xy {fmt(bx)} {fmt(by)})) (stroke (width 0) (type default)) (uuid "{U(ref, p["unit"], "w", n)}"))')
        rot = {(-1, 0): 180, (1, 0): 0, (0, 1): 270, (0, -1): 90}[d]
        just = 'right' if rot in (180, 270) else 'left'   # 270 (pin below): text runs downward, away from the part
        out.append(f'(label "{net}" (at {fmt(bx)} {fmt(by)} {rot}) (effects (font (size 1.27 1.27)) (justify {just} bottom)) (uuid "{U(ref, p["unit"], "l", n)}"))')
for x, y, s, sz in texts:
    out.append(f'(text "{s}" (exclude_from_sim no) (at {fmt(x)} {fmt(y)} 0) (effects (font (size {sz} {sz})) (justify left bottom)) (uuid "{U("t", x, y)}"))')
out.append(f'(sheet_instances (path "/" (page "1")))')
out.append(')')
open('lorenz.kicad_sch', 'w').write('\n'.join(out) + '\n')
open('lorenz.kicad_pro', 'w').write('{"meta": {"filename": "lorenz.kicad_pro", "version": 3}, "schematic": {}, "board": {}}\n') if not __import__('os').path.exists('lorenz.kicad_pro') else None
print(len(parts), 'symbol units written')
