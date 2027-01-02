"""Import Freerouting SES, add GND pours on F.Cu/B.Cu, fill zones, save."""
import pcbnew
from pcbnew import FromMM as MM
b = pcbnew.LoadBoard('lorenz.kicad_pcb')
assert pcbnew.ImportSpecctraSES(b, 'lorenz.ses')

ds = b.GetDesignSettings(); ds.m_TrackMinWidth = MM(0.1); ds.m_MinResolvedSpokes = 1

# drop pre-placed vias the router did not use (no track on any layer other than F.Cu ends on them)
for v in [t for t in b.GetTracks() if isinstance(t, pcbnew.PCB_VIA) and t.IsLocked()]:
    p = v.GetPosition()
    used = any(t is not v and not isinstance(t, pcbnew.PCB_VIA) and t.GetLayer() != pcbnew.F_Cu and p in (t.GetStart(), t.GetEnd())
               for t in b.GetTracks())
    if not used:
        b.Remove(v); print('removed unused via at', pcbnew.ToMM(p.x), pcbnew.ToMM(p.y))
        for t in [t for t in b.GetTracks() if not isinstance(t, pcbnew.PCB_VIA) and t.IsLocked() and p in (t.GetStart(), t.GetEnd())]:
            b.Remove(t); print('  and its stub segment')
ns = b.GetDesignSettings().m_NetSettings
ns.GetDefaultNetclass().SetClearance(MM(0.19))
for _n, _c in ns.GetNetclasses().items(): _c.SetClearance(MM(0.19))
b.SynchronizeNetsAndNetClasses(False)
gnd = b.FindNet('/GND')
X0, Y0, W, H = 100.0, 100.0, 100.0, 70.0
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(gnd)
    ol = z.Outline(); ol.NewOutline()
    for x, y in [(0.3, 0.3), (W - 0.3, 0.3), (W - 0.3, H - 0.3), (0.3, H - 0.3)]:
        ol.Append(MM(X0 + x), MM(Y0 + y))
    z.SetMinThickness(MM(0.2)); z.SetLocalClearance(MM(0.3)); z.SetThermalReliefGap(MM(0.3)); z.SetThermalReliefSpokeWidth(MM(0.4))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    b.Add(z)
# smaller reference labels on passives so silkscreen does not collide
import re as _re
for fp in b.GetFootprints():
    if _re.match(r'^(R|C|D|FB|L)\d', fp.GetReference()):
        t = fp.Reference(); t.SetTextSize(pcbnew.VECTOR2I(MM(0.8), MM(0.8))); t.SetTextThickness(MM(0.15))
import sys; sys.path.insert(0, '../art'); import to_kicad; to_kicad.add_art(b)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard('lorenz.kicad_pcb', b)
print('tracks', len(b.GetTracks()))
