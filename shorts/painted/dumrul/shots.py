"""Deli Dumrul — boyalı çekimler (görünüm denemesi: birinci sahnenin ilk üç çekimi). 24 kare/sn; çizimler ikişer karede değişir, kamera her karede oynar."""
import json, math, os
import numpy as np
from .. import comp as C, paint as P
from ..ink import Cel
from ..comp import keyed
from . import cast as K, sets as S

FPS = 24
W, H = S.W, S.H
DUM = (0.3, 10.35, S.TOP)                     # Dumrul köprünün ortasında
lerp = lambda a, b, t: tuple(np.asarray(a, np.float64) * (1 - t) + np.asarray(b, np.float64) * t)
ease = lambda t: t * t * (3 - 2 * t)


def stand(cel, cam, pos, d, light=(-2.4, 1.8), **pose):
    """Figürü dünyadaki yerine oturtur: ölçek kameradan gelir."""
    xy, z = cam.project([pos]); k = cam.f / z[0] / 100
    cel.tf = (xy[0][0], xy[0][1], k, 0, False); cel.light = np.array(light); cel.d = d; cel.wob = 0.22; cel._n = 0
    K.dumrul(cel, **pose)


def flag(cel, cam, d, light=(-2.4, 1.8)):
    """Haraç direği ve al bayrak: bayrak her çizimde yeniden kıvrılır."""
    base = (3.9, 10.4, S.TOP)
    xy, z = cam.project([base]); k = cam.f / z[0] / 100
    cel.tf = (xy[0][0], xy[0][1], k, 0, False); cel.light = np.array(light); cel.d = d; cel.wob = 0.15; cel._n = 500
    K.lit(cel, [(-4.5, 0), (4.5, 0), (3, -330), (-3, -330)], K.STRAP, K.STRAP_S, smooth=False, w=1.8, seed=1)
    wv = lambda u: 13 * u * math.sin(5.2 * u - d * 0.85) + 5 * u * math.sin(11 * u - d * 1.3)
    top = [(3, -324 + 0)] + [(3 + u * 165, -322 + u * 16 + wv(u)) for u in np.linspace(0.14, 1, 7)]
    bot = [(3 + u * 165 - (26 if u == 1 else 0), -262 + u * 4 + wv(u) * 0.9 + (0 if u < 1 else -22)) for u in np.linspace(1, 0.14, 7)] + [(3, -264)]
    mid = [(3 + 165, -290 + wv(1.0) + 14)]
    K.lit(cel, np.array(top + mid[:0] + [(3 + 165, -322 + 16 + wv(1) + 8)] + bot, np.float64), K.SASH, K.SASH_S, w=1.9, seed=2)
    cel.fill([(-6, -338), (0, -346), (6, -338), (0, -330)], K.BRASS); cel.line([(-6, -338), (0, -346), (6, -338), (0, -330)], 1.4, closed=True, seed=3)


def reeds(d3, seed=4):
    """Ön plandaki kuru otlar: çizilmiş eğriler olarak eğilir (üçer karede), mercek dışında kalır."""
    cel = Cel(W, H); rng = np.random.default_rng(seed)
    cols = [K.c('#4a4436'), K.c('#5d5a3c'), K.c('#3a3340'), K.c('#77703f')]
    for i in range(46):
        side = rng.random() < 0.62
        x = rng.uniform(-40, 330) if side else rng.uniform(820, 1120)
        hgt = rng.uniform(260, 760) * (1.0 if side else 0.7); lean = rng.uniform(-0.25, 0.4) * (1 if side else -1)
        sway = 0.05 * math.sin(d3 * 0.55 + x * 0.011 + i) + 0.02 * math.sin(d3 * 1.3 + i * 2.1)
        pts = [(x, H + 30), (x + (lean * 0.3 + sway * 0.3) * hgt, H - hgt * 0.5), (x + (lean + sway) * hgt, H - hgt)]
        cel.line(pts, rng.uniform(9, 20), cols[rng.integers(0, 4)], taper=(0.0, 0.85), press=0.15, seed=i)
        if rng.random() < 0.4:                                               # başak
            tip = np.array(pts[2]); cel.line([tip, tip + (lean * 60 + 18, -70)], rng.uniform(16, 26), cols[rng.integers(0, 4)], taper=(0.3, 0.6), seed=100 + i)
    return C.bokeh(cel.rgba(), 6.5)


def tint(rgba, col, amt):
    out = rgba.copy(); out[..., :3] = rgba[..., :3] * (1 - amt) + np.asarray(col, np.float32) * amt * rgba[..., 3:4]
    return out


HAZE = P.rgb('#cfd8d6')


def wide(f, n):
    """Geniş: köprü ve sahibi. Kamera yatağın içinden ağır ağır yaklaşır; Dumrul ellerini beline koyar, göğsünü şişirir."""
    t = ease(f / (n - 1)); d = f // 2
    cam = S.camera(lerp((-2.5, -1.2, 1.35), (-2.25, 0.5, 1.4), t), lerp((0.7, 10.4, 3.25), (0.6, 10.4, 3.5), t))
    img = S.plate(cam)
    cel = Cel(W, H)
    flag(cel, cam, d)
    blink = d in (6, 7, 44, 45)
    stand(cel, cam, DUM, d,
          hl=keyed(d, [(0, (-44, -84), 'hold'), (14, (-44, -84), 'slow'), (16, (-50, -78), 'fast'), (20, (-41, -96), 'hold')]),
          hr=keyed(d, [(0, (44, -84), 'hold'), (14, (44, -84), 'slow'), (16, (50, -78), 'fast'), (20, (41, -96), 'hold')]),
          sink=float(keyed(d, [(0, 0, 'hold'), (13, 0, 'lin'), (16, 4, 'fast'), (19, -1.5, 'lin'), (22, 0, 'hold')])),
          puff=float(keyed(d, [(0, 0, 'hold'), (16, 0, 'fast'), (19, 1.3, 'lin'), (23, 1.0, 'hold')])),
          tilt=float(keyed(d, [(0, 0, 'hold'), (16, 0, 'fast'), (20, -4, 'hold')])),
          expr='blink' if blink else ('neutral' if d < 17 else 'smug'))
    img = C.over(img, tint(cel.rgba(), HAZE, 0.07))
    img = C.over(img, reeds(f // 3))
    return C.finish(img, f, hal=0.22, vig=0.14)


def mud(f, n):
    """Eşya: çatlamış çay yatağı. Kamera yere yakın, yatağın üstünden süzülür."""
    t = f / (n - 1)
    cam = S.camera(lerp((-1.6, 0.6, 0.75), (-1.2, 1.5, 0.75), t), lerp((0.4, 6.0, 0.0), (0.6, 6.9, 0.0), t), 50)
    return C.finish(S.plate(cam), f, hal=0.18, vig=0.16)


def low(f, n):
    """Alt açı: Dumrul köprüsünün üstünde, göğsüne vurur."""
    t = ease(f / (n - 1)); d = f // 2
    cam = S.camera(lerp((-1.1, 5.6, 1.15), (-1.0, 5.9, 1.2), t), (0.45, 10.2, 5.05), 42)
    img = S.plate(cam)
    cel = Cel(W, H)
    flag(cel, cam, d)
    stand(cel, cam, DUM, d, hl=(-41, -96),
          hr=keyed(d, [(0, (41, -96), 'hold'), (3, (41, -96), 'slow'), (5, (52, -104), 'fast'), (8, (9, -128), 'lin'), (9, (13, -124), 'hold')]),
          br='down', puff=float(keyed(d, [(0, 1.0, 'hold'), (7, 1.0, 'fast'), (9, 1.5, 'lin'), (12, 1.15, 'hold')])),
          tilt=float(keyed(d, [(0, -4, 'hold'), (7, -4, 'fast'), (9, 3, 'hold')])), turn=0.4, expr='smug')
    img = C.over(img, tint(cel.rgba(), HAZE, 0.04))
    return C.finish(img, f, hal=0.24, vig=0.14)


LEAD = 0.25
SHOTS = [('wide', wide, 'Oğuz’da Duha Koca oğlu|Deli Dumrul derler|bir er vardı.'), ('mud', mud, 'Kuru bir çayın üstüne'), ('low', low, 'köprü yaptırmıştı.')]
END = 7.25                                    # denemenin sonu (sn): üçüncü çekimden sonra kısa bir duruş


def timeline():
    """Sesin harf zamanlamasından çekim sınırları ve altyazı başlangıçları (kare)."""
    d = json.load(open('shorts/deli_dumrul/audio/01-kopru.json')); st = d['alignment']['character_start_times_seconds']
    pos = 0; cuts = []; caps = []
    for _, _, c in SHOTS:
        for i, ch in enumerate(c.split('|')):
            fr = int(round((LEAD + st[pos]) * FPS)) if pos else 0
            if i == 0: cuts.append(max(0, fr - 2) if pos else 0)
            caps.append((fr, ch)); pos += len(ch) + 1
    cuts.append(int(END * FPS))
    return cuts, caps


def frame(what, f):
    """what: çekim adı (yerel kare) ya da 'film' (bütün deneme, altyazılı)."""
    if what != 'film':
        name, fn, _ = next(s for s in SHOTS if s[0] == what)
        cuts, _ = timeline(); i = [s[0] for s in SHOTS].index(what)
        return fn(f, cuts[i + 1] - cuts[i])
    cuts, caps = timeline()
    i = max(k for k in range(len(SHOTS)) if cuts[k] <= f)
    img = SHOTS[i][1](f - cuts[i], cuts[i + 1] - cuts[i])
    from PIL import Image
    from ...deli_dumrul import film as F0
    text = [c for fr, c in caps if fr <= f][-1]
    return np.asarray(F0.caption(Image.fromarray(C.to8(img)), text), np.float32) / 255
