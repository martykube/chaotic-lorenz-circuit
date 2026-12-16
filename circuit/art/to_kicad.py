"""Put art/out/*.png onto a KiCad board as filled polygons.

back_*.png are drawn as seen from the back, so x is mirrored into board coordinates.
Resolution: masks are resampled to 10 px/mm (0.1 mm), above JLC's 0.15 mm silkscreen line limit after merging.
"""
import os
import json
import pcbnew
from pcbnew import FromMM as MM

HERE = os.path.dirname(os.path.abspath(__file__))
X0, Y0, W, H = 100.0, 100.0, 100.0, 70.0
RES = 10  # px/mm

def load(name):
    """run list [[row, col_start, col_end), ...] at RES px/mm, written by art.py"""
    return json.load(open(os.path.join(HERE, 'out', name.replace('.png', '.runs.json'))))

def polyset(runs, mirror):
    ps = pcbnew.SHAPE_POLY_SET()
    for r, s, e in runs:
        x1, x2 = s / RES, e / RES
        if mirror: x1, x2 = W - x2, W - x1
        y1, y2 = r / RES, (r + 1) / RES
        ps.NewOutline()
        for x, y in [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]:
            ps.Append(MM(X0 + x), MM(Y0 + y))
    ps.Simplify()
    return ps

def add_poly(board, ps, layer):
    for i in range(ps.OutlineCount()):
        sh = pcbnew.PCB_SHAPE(board); sh.SetShape(pcbnew.SHAPE_T_POLY); sh.SetLayer(layer)
        one = pcbnew.SHAPE_POLY_SET(); one.AddOutline(ps.Outline(i))
        for h in range(ps.HoleCount(i)): one.AddHole(ps.Hole(i, h))
        sh.SetPolyShape(one); sh.SetFilled(True); sh.SetWidth(0)
        board.Add(sh)

def gold_bbox(margin=0.8):
    runs = load('back_gold.png')
    x1 = min(s for _, s, _ in runs) / RES - margin; x2 = max(e for _, _, e in runs) / RES + margin
    y1 = min(r for r, _, _ in runs) / RES - margin; y2 = (max(r for r, _, _ in runs) + 1) / RES + margin
    return W - x2, y1, W - x1, y2     # board-relative mm, mirrored

def add_keepout(board):
    """B.Cu rule area under the gold art: no tracks, no vias (the GND pour still fills it)"""
    if not load('back_gold.png'): return None     # no exposed-copper art -> no keepout
    x1, y1, x2, y2 = gold_bbox()
    z = pcbnew.ZONE(board); z.SetIsRuleArea(True); z.SetLayer(pcbnew.B_Cu)
    z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowPads(False)
    z.SetDoNotAllowCopperPour(False); z.SetDoNotAllowFootprints(False)
    ol = z.Outline(); ol.NewOutline()
    for x, y in [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]: ol.Append(MM(X0 + x), MM(Y0 + y))
    board.Add(z)
    return x1, y1, x2, y2

def add_art(board):
    add_poly(board, polyset(load('back_silk.png'), True), pcbnew.B_SilkS)
    add_poly(board, polyset(load('back_gold.png'), True), pcbnew.B_Mask)    # mask opening = exposed copper
    add_poly(board, polyset(load('front_silk.png'), False), pcbnew.F_SilkS)
