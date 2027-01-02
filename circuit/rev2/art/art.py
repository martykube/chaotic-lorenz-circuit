"""Board artwork, drawn as 1-bit masks at PX px/mm in BACK-VIEW coordinates (as you look at the back side).

Outputs (art/out/):
  back_silk.png   white = B.Silkscreen ink
  back_gold.png   white = B.Mask opening over the GND pour (bare ENIG/HASL copper easter egg)
  front_silk.png  white = F.Silkscreen ink (title block)
  mockup.png      colour preview of both sides
The KiCad import (to_kicad.py) mirrors the back masks into board coordinates.
"""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter

PX = 20                      # px per mm
W, H = 100, 70               # board mm
os.makedirs('out', exist_ok=True)
FB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
FS = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
FM = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf'

def mm(v): return int(round(v * PX))
def font(path, h_mm): return ImageFont.truetype(path, mm(h_mm))

def attractor(sig=10., rho=28.04, beta=2.679, dt=0.004, n=9000):
    s = np.array([1., 1., 25.]); out = []; f = lambda s: np.array([sig*(s[1]-s[0]), s[0]*(rho-s[2])-s[1], s[0]*s[1]-beta*s[2]])
    for i in range(n):
        k1 = f(s); k2 = f(s+dt/2*k1); k3 = f(s+dt/2*k2); k4 = f(s+dt*k3); s = s+dt/6*(k1+2*k2+2*k3+k4)
        if i > 2500: out.append(s.copy())
    return np.array(out)
TRAJ = attractor()

def text_center_px(d, xy, s, f, fill=255):
    b = d.textbbox((0, 0), s, font=f); d.text((xy[0] - (b[2] - b[0]) / 2 - b[0], xy[1] - (b[3] - b[1]) / 2 - b[1]), s, font=f, fill=fill)
def text_center(d, xy, s, f, fill=255): text_center_px(d, (mm(xy[0]), mm(xy[1])), s, f, fill)

def ring_text(img, cx, cy, r, s, f, mid=-90, step=7.0):
    """characters along an arc centred at angle `mid`; top arcs read clockwise, bottom arcs counter-clockwise, all upright"""
    n = len(s); top = math.sin(math.radians(mid)) < 0; sgn = 1 if top else -1
    for i, ch in enumerate(s):
        deg = mid + sgn * step * (i - (n - 1) / 2); ang = math.radians(deg)
        t = Image.new('L', (mm(3), mm(3)), 0); text_center_px(ImageDraw.Draw(t), (mm(1.5), mm(1.5)), ch, f)
        t = t.rotate(-(deg + 90) if top else -(deg - 90), resample=Image.BICUBIC)
        x = cx + r * math.cos(ang); y = cy + r * math.sin(ang)
        img.paste(255, (mm(x) - mm(1.5), mm(y) - mm(1.5)), t.point(lambda v: 255 if v > 110 else 0))

def logo(img, gold, cx, cy, R):
    """house badge: same rings, lettering and halo as THE CHAOTIC JERK, with the butterfly in bare gold"""
    d = ImageDraw.Draw(img); g = ImageDraw.Draw(gold)
    d.ellipse((mm(cx-R), mm(cy-R), mm(cx+R), mm(cy+R)), outline=255, width=mm(0.35))
    d.ellipse((mm(cx-R+3.2), mm(cy-R+3.2), mm(cx+R-3.2), mm(cy+R-3.2)), outline=255, width=mm(0.25))
    ring_text(img, cx, cy, R-1.6, "THE CHAOTIC LORENZ", font(FB, 1.55), mid=-90, step=8.4)
    ring_text(img, cx, cy, R-1.6, "σ = 10  ρ = 28  β = 8/3", font(FB, 1.3), mid=90, step=6.6)
    for a in (180, 0):
        x = cx+(R-1.6)*math.cos(math.radians(a)); d.ellipse((mm(x-.35), mm(cy-.35), mm(x+.35), mm(cy+.35)), fill=255)
    d.ellipse((mm(cx-4.2), mm(cy-7.9), mm(cx+4.2), mm(cy-5.9)), outline=255, width=mm(0.3))
    X, Z = TRAJ[:, 0], TRAJ[:, 2]; w, h = 14.6, 10.6
    g.line([(mm(cx+x/np.abs(X).max()*w/2), mm(cy+1.4-((z-Z.min())/np.ptp(Z)-.5)*h)) for x, z in zip(X, Z)], fill=255, width=mm(0.16), joint='curve')

def back():
    s = Image.new('L', (mm(W), mm(H)), 0); g = Image.new('L', (mm(W), mm(H)), 0); logo(s, g, 15.5, 15.5, 12.5); d = ImageDraw.Draw(s)
    text_center(d, (38, 52.0), 'For Dr. Edward N. Lorenz, 1917-2008', font(FB, 1.6))
    text_center(d, (38, 56.6), 'NOT TO BE USED FOR WEATHER FORECASTING', font(FB, 2.0))
    text_center(d, (38, 59.6), 'or navigation', font(FB, 1.4))
    text_center(d, (38, 62.6), 'Open hardware: github.com/martykube/chaotic-lorenz-circuit', font(FB, 1.5))
    return s, g

def front():
    s = Image.new('L', (mm(W), mm(H)), 0); d = ImageDraw.Draw(s); x0 = 62.5
    d.text((mm(x0), mm(59.4)), 'CHAOTIC LORENZ CIRCUIT  rev 2', font=font(FB, 1.75), fill=255)
    d.text((mm(x0), mm(62.1)), 'σ = 10   ρ = 28   β = 8/3', font=font(FB, 1.5), fill=255)
    d.text((mm(x0), mm(64.6)), 'Marty Kube 2026  •  CERN-OHL-S-2.0', font=font(FB, 1.15), fill=255)
    for k, n in enumerate(('X', '-Y', 'Z', 'W1', 'W2', '2V5', '+12V', '-12V', 'GND', 'GND')):      # J1 signal names, reading upwards
        t = Image.new('L', (mm(5), mm(1.8)), 0); ImageDraw.Draw(t).text((mm(.1), mm(.2)), n, font=font(FB, 1.15), fill=255); t = t.rotate(90, expand=True)
        s.paste(t, (mm(30+2.54*k)-t.size[0]//2, mm(64.2)-t.size[1]))
    text_center(d, (36.8, 14.0), '+-15 V MODULE', font(FB, 1.1))
    for y, t in ((22., 'IF YOU CAN READ'), (24.2, 'THIS, PLUG IN'), (26.4, 'THE PICO')): text_center(d, (13., y), t, font(FB, 1.3))
    return s

def preview(silk, gold, flip):
    base = Image.new('RGB', silk.size, (13, 56, 37))
    base.paste((205, 160, 60), mask=gold); base.paste((240, 240, 235), mask=silk)
    d = ImageDraw.Draw(base); d.rectangle((0, 0, base.size[0] - 1, base.size[1] - 1), outline=(200, 200, 120), width=3)
    return base

if __name__ == '__main__':
    bs, bg = back(); fs = front()
    bs.save('out/back_silk.png'); bg.save('out/back_gold.png'); fs.save('out/front_silk.png')
    import json
    for name, im in (('back_silk', bs), ('back_gold', bg), ('front_silk', fs)):     # 10 px/mm run lists for to_kicad.py
        a = np.array(im.resize((W * 10, H * 10), Image.BOX)) > 127
        runs = []
        for r, row in enumerate(a):
            d = np.diff(np.concatenate(([0], row.astype(np.int8), [0])))
            runs += [[r, int(s0), int(e0)] for s0, e0 in zip(np.nonzero(d == 1)[0], np.nonzero(d == -1)[0])]
        json.dump(runs, open(f'out/{name}.runs.json', 'w'))
    a = preview(fs, Image.new('L', fs.size, 0), False); b = preview(bs, bg, True)
    sheet = Image.new('RGB', (a.size[0], a.size[1] * 2 + 40), (30, 30, 30)); sheet.paste(a, (0, 0)); sheet.paste(b, (0, a.size[1] + 40))
    sheet.save('out/mockup.png'); print('ok', sheet.size)
