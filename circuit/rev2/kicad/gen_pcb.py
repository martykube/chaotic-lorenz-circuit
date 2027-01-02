"""Generate lorenz.kicad_pcb from lorenz.net: 100 x 70 mm, 4 layers (F signal, In1 GND plane, In2 signal, B signal + GND pour)."""
import re, sys
import pcbnew
from pcbnew import VECTOR2I, FromMM as MM

FPLIB = '/usr/share/kicad/footprints'
X0, Y0, W, H = 100.0, 100.0, 100.0, 70.0

net_txt = open('lorenz.net').read()
comps = re.findall(r'\(comp \(ref "([^"]+)"\)\s*\(value "([^"]*)"\)\s*\(footprint "([^"]*)"\)', net_txt)
pinnet = {}
for m in re.finditer(r'\(net \(code "\d+"\) \(name "([^"]+)"\)(.*?)\)\)\s*(?=\(net |\)\s*\)\s*$)', net_txt, re.S):
    for r, p in re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"', m.group(2)):
        pinnet[(r, p)] = m.group(1)

b = pcbnew.BOARD()
b.SetCopperLayerCount(4)
b.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER)

nets = {}
def net(name):
    if name not in nets:
        n = pcbnew.NETINFO_ITEM(b, name); b.Add(n); nets[name] = n
    return nets[name]

fps = {}
for ref, val, fpid in comps:
    lib, name = fpid.split(':')
    fp = pcbnew.FootprintLoad('lorenz.pretty' if lib == 'lorenz' else f'{FPLIB}/{lib}.pretty', name)
    fp.SetReference(ref); fp.SetValue(val)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    b.Add(fp); fps[ref] = fp
    for pad in fp.Pads():
        n = pinnet.get((ref, pad.GetNumber()))
        if n: pad.SetNet(net(n))
missing = [(r, p.GetNumber()) for r, fp in fps.items() for p in fp.Pads() if p.GetNumber() and p.GetNetCode() == 0 and not r.startswith('H')]
print('pads without net:', len(missing), missing[:12])

def at(ref, x, y, rot=0, back=False):
    fp = fps[ref]
    if back: fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
    fp.SetPosition(VECTOR2I(MM(X0 + x), MM(Y0 + y))); fp.SetOrientationDegrees(rot)

def grid(refs, x, y, cols, dx=4.2, dy=3.0, rot=0):
    for i, r in enumerate(refs):
        at(r, x + (i % cols) * dx, y + (i // cols) * dy, rot)

at('A1', 12.39, 27.13)   # rev 2: SMD footprint origin is the module centre (THT origin was pin 1 at 3.5, 3.0)
# --- power: isolated module in the top-left next to VBUS, far from the integrators; LC filter to its right
at('FB1', 26.0, 3.6, 90); at('C19', 26.0, 8.2, 90); at('U5', 30.5, 7.0)
at('C20', 52.0, 4.0); at('C21', 52.0, 9.0); at('L1', 56.5, 4.0); at('L2', 56.5, 9.0); at('C22', 61.0, 4.0); at('C23', 61.0, 9.0)
at('U9', 66.6, 4.6); at('C24', 72.0, 4.0); at('U10', 66.6, 11.0); at('C25', 72.0, 10.5)
# --- ADC level shifters next to the Pico ADC pins
at('U2', 34.0, 32.0, 90); grid([f'R{i}' for i in range(11, 20)], 26.5, 18.0, 3); grid(['D1', 'D2', 'D3'], 27.0, 40.0, 3, dx=4.4)
grid(['C12', 'C13', 'C14', 'R25'], 26.5, 44.0, 3); at('C16', 34.0, 27.3); at('C15', 34.0, 36.7)
# --- references
at('U7', 46.0, 18.0); grid(['R20', 'C17', 'R21', 'R22', 'C18'], 43.5, 21.5, 2)
# --- core: U1, integrator caps, input resistors, hold switch in one column so N1-N3 and S1-S3 stay short
at('U1', 62.0, 32.0, 90); at('C5', 62.0, 27.3); at('C4', 62.0, 36.8); grid(['C1', 'C2', 'C3'], 56.0, 40.2, 3, dx=6.0)
grid(['R1', 'R2', 'R3', 'R4', 'R5', 'R6', 'R7'], 54.0, 43.5, 4, dx=4.6, dy=2.6); at('U6', 61.0, 53.0, 90)
grid(['C10', 'C11'], 71.0, 50.0, 1); grid(['R8', 'R9', 'R10'], 71.0, 57.0, 3); at('U8', 78.0, 51.0); at('R23', 83.0, 51.0)
# --- multipliers on the right
at('U3', 82.0, 24.0); at('U4', 82.0, 38.0); at('C6', 87.6, 24.6); at('C7', 76.4, 24.6, 180); at('C8', 87.6, 38.6); at('C9', 76.4, 38.6, 180)
at('J1', 30.0, 66.0, 90)
for r, (x, y) in zip(['H1', 'H2', 'H3', 'H4'], [(96.5, 3.5), (96.5, 66.5), (3.5, 66.5), (58.5, 66.5)]): at(r, x, y)

# --- outline
def seg(x1, y1, x2, y2):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1))
    s.SetStart(VECTOR2I(MM(X0 + x1), MM(Y0 + y1))); s.SetEnd(VECTOR2I(MM(X0 + x2), MM(Y0 + y2))); b.Add(s)
for a in [(0, 0, W, 0), (W, 0, W, H), (W, H, 0, H), (0, H, 0, 0)]: seg(*a)

# --- design rules (JLC 4-layer capable: 0.09 mm; we stay conservative)
ds = b.GetDesignSettings()
ds.m_TrackMinWidth = MM(0.1); ds.m_MinResolvedSpokes = 1; ds.m_MinClearance = MM(0.15); ds.m_ViasMinSize = MM(0.45); ds.m_MinThroughDrill = MM(0.25)
ns = ds.m_NetSettings
dflt = ns.GetDefaultNetclass(); dflt.SetTrackWidth(MM(0.2)); dflt.SetClearance(MM(0.2)); dflt.SetViaDiameter(MM(0.6)); dflt.SetViaDrill(MM(0.3))
pw = pcbnew.NETCLASS('Power'); pw.SetTrackWidth(MM(0.4)); pw.SetClearance(MM(0.2)); pw.SetViaDiameter(MM(0.7)); pw.SetViaDrill(MM(0.35))
ns.SetNetclass('Power', pw)
for n in ['/VBUS', '/+5V', '/+12V', '/-12V', '/VP', '/VN', '/VPF', '/VNF', '/3V3', '/GND', '/AGND']:
    ns.SetNetclassPatternAssignment(n, 'Power')
b.SynchronizeNetsAndNetClasses(True)

# --- solid GND plane on In1 (exported to the router as a plane)
def zone(layer, netname, prio=0):
    z = pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(net(netname)); z.SetAssignedPriority(prio)
    ol = z.Outline(); ol.NewOutline()
    for x, y in [(0.3, 0.3), (W - 0.3, 0.3), (W - 0.3, H - 0.3), (0.3, H - 0.3)]:
        ol.Append(MM(X0 + x), MM(Y0 + y))
    z.SetMinThickness(MM(0.2)); z.SetThermalReliefGap(MM(0.3)); z.SetThermalReliefSpokeWidth(MM(0.4))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    b.Add(z); return z
zone(pcbnew.In1_Cu, '/GND')

# --- 1 mm keep-out strip for tracks and vias along every edge (the router otherwise hugs the edge)
ls = pcbnew.LSET(); [ls.AddLayer(l) for l in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu)]
for x1, y1, x2, y2 in [(0, 0, W, 1.0), (0, H - 1.0, W, H), (0, 0, 1.0, H), (W - 1.0, 0, W, H)]:
    k = pcbnew.ZONE(b); k.SetIsRuleArea(True); k.SetLayerSet(ls)
    k.SetDoNotAllowTracks(True); k.SetDoNotAllowVias(True); k.SetDoNotAllowCopperPour(False); k.SetDoNotAllowPads(False); k.SetDoNotAllowFootprints(False)
    o = k.Outline(); o.NewOutline()
    for x, y in [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]: o.Append(MM(X0 + x), MM(Y0 + y))
    b.Add(k)


sys.path.insert(0, '../art'); import to_kicad
print('gold keepout', to_kicad.add_keepout(b))
# Title block (shown in KiCad's PCB editor and on PDF plots); date = the day this rev was ordered
tb = b.GetTitleBlock(); tb.SetTitle('Chaotic Lorenz circuit: benchmark board'); tb.SetDate('2027-01-02'); tb.SetRevision('rev 2')
tb.SetCompany('Marty Kube'); tb.SetComment(0, 'open hardware (CERN-OHL-S-2.0)'); b.SetTitleBlock(tb)
pcbnew.SaveBoard('lorenz.kicad_pcb', b)
print('saved', len(fps), 'footprints,', len(nets), 'nets')
print('DSN', pcbnew.ExportSpecctraDSN(b, 'lorenz.dsn'))
