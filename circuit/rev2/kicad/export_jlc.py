"""JLCPCB fabrication outputs: Gerbers + drill (zip), BOM csv, CPL csv.

Rev 2: everything is assembled: the Pico 2 module (A1, SMD castellated), U5 and J1 (through-hole); only H1-H4 (holes) are skipped.
CPL rotation = KiCad rotation + per-package offset (offsets from earlier JLC orders;
# WSON -90: JLC preview 2026-12-14 showed U4 pin 1 bottom-left at 0 (silk pin 1 top-left).
ALWAYS confirm pin 1 in JLC's placement preview before ordering).
"""
import csv, os, re, subprocess, zipfile, collections
import pcbnew

OUT = 'jlcpcb'
os.makedirs(f'{OUT}/gerbers', exist_ok=True)
subprocess.run(['kicad-cli', 'pcb', 'export', 'gerbers', '--no-protel-ext', '--subtract-soldermask',
                '-l', 'F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts',
                '-o', f'{OUT}/gerbers/', 'lorenz.kicad_pcb'], check=True, capture_output=True)
subprocess.run(['kicad-cli', 'pcb', 'export', 'drill', '--format', 'excellon', '--excellon-separate-th',
                '--generate-map', '--map-format', 'gerberx2', '-o', f'{OUT}/gerbers/', 'lorenz.kicad_pcb'],
               check=True, capture_output=True)
with zipfile.ZipFile(f'{OUT}/lorenz-gerbers-JLCPCB.zip', 'w', zipfile.ZIP_DEFLATED) as z:
    for f in sorted(os.listdir(f'{OUT}/gerbers')):
        z.write(f'{OUT}/gerbers/{f}', f)

net = open('lorenz.net').read()
lcsc = {}
for m in re.finditer(r'\(comp \(ref "([^"]+)"\)(.*?)\(sheetpath', net, re.S):
    f = re.search(r'\(field \(name "LCSC"\) "([^"]*)"\)', m.group(2))
    lcsc[m.group(1)] = f.group(1) if f else ''

OFFSET = [('SOIC', -90), ('SOT-23', 180), ('SOT-89', 180), ('WSON', -90), ('SOD-123', 0)]
# JLC preview 2026-12-15: L79L12 (U10) model is 180 from the L78L12 (U9); both SOT-89 models sit 0.65 mm right
REF_ROT = {'U10': 180}; REF_DX = {'U9': -0.65, 'U10': -0.65}
SKIP = re.compile(r'^H\d')   # rev 2: JLC assembles everything; H = mounting holes
b = pcbnew.LoadBoard('lorenz.kicad_pcb')
bom = collections.OrderedDict(); cpl = []
for fp in sorted(b.GetFootprints(), key=lambda f: f.GetReference()):
    ref = fp.GetReference()
    if SKIP.match(ref): continue
    pid = lcsc.get(ref, '')
    if pid.startswith('global:'): pid = ''   # JLC global sourcing: no LCSC number; matched by the part number in Comment
    else: assert re.fullmatch(r'C\d+', pid), (ref, pid)
    name = fp.GetFPID().GetLibItemName().wx_str()
    key = (fp.GetValue(), name, pid)
    bom.setdefault(key, []).append(ref)
    rot = fp.GetOrientationDegrees() + next((o for k, o in OFFSET if k in name), 0) + REF_ROT.get(ref, 0)
    p = fp.GetPosition()
    cpl.append([ref, f'{pcbnew.ToMM(p.x) + REF_DX.get(ref, 0):.3f}mm', f'{-pcbnew.ToMM(p.y):.3f}mm',
                'Top' if fp.GetLayer() == pcbnew.F_Cu else 'Bottom', f'{rot % 360:.0f}'])
with open(f'{OUT}/lorenz-BOM-JLCPCB.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #'])
    for (val, fpn, pid), refs in bom.items():
        w.writerow([val, ','.join(sorted(refs, key=lambda r: (re.sub(r'\d', '', r), int(re.sub(r'\D', '', r))))), fpn, pid])
with open(f'{OUT}/lorenz-CPL-JLCPCB.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation']); w.writerows(cpl)
print(f'{len(bom)} BOM lines, {len(cpl)} placements, zip has {len(os.listdir(OUT + "/gerbers"))} files')
