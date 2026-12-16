import re
s = open('/data/marty/chaotic-jerk-circuit/circuit/kicad/gen_sch.py').read()
head = s[:s.index('# ---------------- core: three')]; tail = s[s.index('# ---------------- emit')]if 0 else s[s.index('# ---------------- emit'):]
head = head.replace('jerk-circuit', 'Lorenz-circuit').replace("PROJ = 'jerk'", "PROJ = 'lorenz'").replace('jerk.kicad_sch', 'lorenz.kicad_sch').replace('00000000cafe', '00000000beef')
head = head.replace("    s = open(SYM + lib + '.kicad_sym').read()", "    s = open(('./' if lib == 'lorenz' else SYM) + lib + '.kicad_sym').read()")
head = re.sub(r"LCSC = \{.*?\n  '0R '", """LCSC = {'75k 0.1%': 'C723587', '49.9k 0.1%': 'C705780', '40.2k 0.1%': 'C667101', '750k 0.1%': 'C2984364', '20k 0.1%': 'C328424', '280k 0.1%': 'C705755', '46.4k 0.1%': 'C861420',
  '100k 0.1%': 'C860056', '15k 0.1%': 'C326733', '10k 0.1%': 'C95204', '13k 0.1%': 'C2961373', '4.7k 1%': 'C23162', '1k 1%': 'C21190', '100k 1%': 'C25803',
  '0R '""", head, flags=re.S)
tail = tail.replace('jerk.kicad', 'lorenz.kicad').replace('Chaotic jerk circuit: saddle-focus benchmark board', 'Chaotic Lorenz circuit: benchmark board').replace('v1.1', 'v1.0').replace("x\\'\\'\\' = -A x\\'\\' - x\\' + |x| - 1; open", "sigma 10, rho 28.04, beta 2.679; open")
body = r'''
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
P('FB1', 'Device', 'FerriteBead', 190, 240, '600R@100MHz', 'Inductor_SMD:L_0805_2012Metric', {'1': 'VBUS', '2': '+5V'}, lcsc='C1017'); C('C19', 202, 240, '10u', '+5V', 'GND', C0805)
P('U5', 'lorenz', 'A0515S', 230, 245, 'TMA 0515D', 'lorenz:SIP_A0515S', {'1': '+5V', '2': 'GND', '4': 'VN', '5': 'GND', '6': 'VP'}, lcsc='hand-solder')
C('C20', 255, 240, '1u', 'VP', 'GND', C0805); C('C21', 265, 240, '1u', 'VN', 'GND', C0805)
P('L1', 'Device', 'L', 277, 240, '10uH', 'Inductor_SMD:L_0805_2012Metric', {'1': 'VP', '2': 'VPF'}, lcsc='C88182'); P('L2', 'Device', 'L', 287, 240, '10uH', 'Inductor_SMD:L_0805_2012Metric', {'1': 'VN', '2': 'VNF'}, lcsc='C88182')
C('C22', 299, 240, '10u', 'VPF', 'GND', C0805); C('C23', 309, 240, '10u', 'VNF', 'GND', C0805)
P('U9', 'Regulator_Linear', 'L78L12_SOT89', 330, 240, 'L78L12ABUTR', 'Package_TO_SOT_SMD:SOT-89-3', {'3': 'VPF', '2': 'GND', '1': '+12V'}, lcsc='C915681'); C('C24', 350, 240, '1u', '+12V', 'GND', C0805)
P('U10', 'Regulator_Linear', 'L79L12_SOT89', 330, 265, 'L79L12ACUTR', 'Package_TO_SOT_SMD:SOT-89-3', {'2': 'VNF', '1': 'GND', '3': '-12V'}, lcsc='C157399'); C('C25', 350, 265, '1u', '-12V', 'GND', C0805)
for i, n in enumerate(('+5V', 'VPF', 'VNF', 'VEE')): P(f'#FLG{i+1}', 'power', 'PWR_FLAG', 190+12*i, 265, 'PWR_FLAG', '', {'1': n})
R('R25', 320, 140, '0R', 'AGND', 'GND', tol='')
P('A1', 'MCU_Module', 'RaspberryPi_Pico', 360, 100, 'Raspberry Pi Pico 2', 'Module:RaspberryPi_Pico_Common_THT', {'31': 'ADC0', '32': 'ADC1', '34': 'ADC2', '33': 'AGND', '7': 'HX', '9': 'HY', '10': 'HZ',
  '40': 'VBUS', '36': '3V3', **{p: 'GND' for p in ('3', '8', '13', '18', '23', '28', '38')}}, lcsc='hand-solder')
T(330, 50, 'Pico 2: USB power, 3 ADC channels; GP5/6/7 = hold X/Y/Z', 2.0)
P('J1', 'Connector_Generic', 'Conn_01x10', 360, 175, 'Scope/test', 'Connector_PinHeader_2.54mm:PinHeader_1x10_P2.54mm_Vertical', dict(zip('1 2 3 4 5 6 7 8 9 10'.split(), ('X', 'YM', 'Z', 'W1', 'W2', 'VREF', '+12V', '-12V', 'GND', 'GND'))))
for i in range(4): P(f'H{i+1}', 'Mechanical', 'MountingHole', 340+10*i, 210, 'M3', 'MountingHole:MountingHole_3.2mm_M3')

'''
open('gen_sch.py', 'w').write(head + "SO8 = 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm'\n" + body + tail)
def sym(n, ref, pins):
    f = ''.join(f'(property "{k}" "{v}" (at 0 {y} 0) (effects (font (size 1.27 1.27)){h}))' for k, v, y, h in [('Reference', ref, 10.16, ''), ('Value', n, -10.16, ''), ('Footprint', '', 0, ' (hide yes)'), ('Datasheet', '', 0, ' (hide yes)'), ('Description', '', 0, ' (hide yes)')])
    p = ''.join(f'\n(pin {t} line\n (at {x} {y} {a})\n (length 2.54)\n (name "{nm}" (effects (font (size 1.27 1.27))))\n (number "{nu}" (effects (font (size 1.27 1.27)))))' for nu, nm, t, x, y, a in pins)
    return f'(symbol "{n}"\n (exclude_from_sim no) (in_bom yes) (on_board yes) {f}\n(symbol "{n}_0_1" (rectangle (start -7.62 8.89) (end 7.62 -8.89) (stroke (width 0.254) (type default)) (fill (type background))))\n(symbol "{n}_1_1"{p}))'
L, RR = (-10.16, 0), (10.16, 180)
a = sym('AD633_SOIC', 'U', [('7', 'X1', 'input', L[0], 7.62, 0), ('8', 'X2', 'input', L[0], 5.08, 0), ('1', 'Y1', 'input', L[0], 0, 0), ('2', 'Y2', 'input', L[0], -2.54, 0), ('4', 'Z', 'input', L[0], -7.62, 0), ('6', '+VS', 'power_in', RR[0], 7.62, 180), ('5', 'W', 'output', RR[0], 0, 180), ('3', '-VS', 'power_in', RR[0], -7.62, 180)])
m = sym('A0515S', 'U', [('1', '+Vin', 'power_in', L[0], 5.08, 0), ('2', '-Vin', 'power_in', L[0], -5.08, 0), ('6', '+Vout', 'power_out', RR[0], 5.08, 180), ('5', 'COM', 'passive', RR[0], 0, 180), ('4', '-Vout', 'power_out', RR[0], -5.08, 180)])
open('lorenz.kicad_sym', 'w').write(f'(kicad_symbol_lib (version 20241209) (generator "make_gen") (generator_version "9.0")\n{a}\n{m})\n')
open('sym-lib-table', 'w').write('(sym_lib_table (version 7) (lib (name "lorenz")(type "KiCad")(uri "${KIPRJMOD}/lorenz.kicad_sym")(options "")(descr "")))\n')
