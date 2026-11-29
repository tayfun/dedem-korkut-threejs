"""Deli Dumrul — boyalı çekim motoru. 24 kare/sn; çizimler ikişer karede değişir (anahtar pozlar tutulur, geçişler sıçrar), kamera her karede oynar.
Bir çekim bir sözlüktür: c altyazı parçaları, eye/at/fov kamera (tek değer ya da (baş, son)), a oyuncular, fx ekran uzayı çizimi, focus arka plan bulanıklığı."""
import json, math, os
import numpy as np, cv2
from .. import comp as C, paint as P
from ..ink import Cel
from ..comp import keyed
from . import cast as K, sets as S

FPS = 24
W, H = S.W, S.H
LEAD, TAIL = 0.2, 0.3
HAZE = P.rgb('#cfd8d6')
ease = lambda t: t * t * (3 - 2 * t)
A = K.A


def val(spec, u, fast=2.4, arc=0.0):
    """Sabit değer ya da anahtar listesi [(u, değer, kip?)]. Metin değerler basamaklıdır; sayılar anahtarlar arasında aralanır."""
    if isinstance(spec, list) and spec and isinstance(spec[0], tuple) and isinstance(spec[0][0], (int, float)) and len(spec[0]) in (2, 3) and not isinstance(spec[0][1], (int, float)) or \
       (isinstance(spec, list) and spec and isinstance(spec[0], tuple) and len(spec[0]) == 3 and isinstance(spec[0][2], str)) or (isinstance(spec, list) and spec and isinstance(spec[0], tuple) and len(spec[0]) == 2 and isinstance(spec[0][1], (int, float)) and isinstance(spec, KeyList)):
        if isinstance(spec[0][1], str): return [k[1] for k in spec if k[0] <= u + 1e-9][-1] if spec[0][0] <= u + 1e-9 else spec[0][1]
        return keyed(u, [(k[0], k[1], k[2] if len(k) > 2 else 'lin') for k in spec], fast, arc)
    return spec


class KeyList(list):
    pass


def snap(u0, a, b, du=0.09):
    """Hazırlık, sıçrayış, taşma, oturma: bir pozdan ötekine çizgi film geçişi."""
    a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
    out = [(0.0, a, 'hold'), (max(0.0, u0 - du * 0.5), a, 'slow'), (u0, a - (b - a) * 0.12, 'fast'), (u0 + du * 0.6, b + (b - a) * 0.10, 'lin'), (u0 + du, b, 'hold')]
    return out


def chain(*parts):
    """Art arda geçişler: snap listelerini tek anahtar dizisinde birleştirir."""
    out = []
    for p in parts: out += [k for k in p if not out or k[0] > out[-1][0]]
    return out


def pair(v, u):
    return v if not (isinstance(v, tuple) and len(v) == 2 and isinstance(v[0], tuple)) else tuple(np.asarray(v[0], np.float64) * (1 - u) + np.asarray(v[1], np.float64) * u)


def flag(cel, d):
    """Haraç direği ve al bayrak: bayrak her çizimde yeniden kıvrılır."""
    K.lit(cel, [(-4.5, 0), (4.5, 0), (3, -330), (-3, -330)], K.STRAP, K.STRAP_S, smooth=False, w=1.8, seed=1)
    wv = lambda u: 13 * u * math.sin(5.2 * u - d * 0.85) + 5 * u * math.sin(11 * u - d * 1.3)
    top = [(3, -324)] + [(3 + u * 165, -322 + u * 16 + wv(u)) for u in np.linspace(0.14, 1, 7)]
    bot = [(3 + u * 165 - (26 if u == 1 else 0), -262 + u * 4 + wv(u) * 0.9 + (0 if u < 1 else -22)) for u in np.linspace(1, 0.14, 7)] + [(3, -264)]
    K.lit(cel, np.array(top + [(3 + 165, -322 + 16 + wv(1) + 8)] + bot, np.float64), K.SASH, K.SASH_S, w=1.9, seed=2)
    cel.fill([(-6, -338), (0, -346), (6, -338), (0, -330)], K.BRASS); cel.line([(-6, -338), (0, -346), (6, -338), (0, -330)], 1.4, closed=True, seed=3)


def reeds(d3, seed=4):
    """Ön plandaki kuru otlar: çizilmiş eğriler olarak eğilir (üçer karede), mercek dışında kalır."""
    cel = Cel(W, H); rng = np.random.default_rng(seed)
    cols = [K.c('#5a4c38'), K.c('#8a7a45'), K.c('#463a40'), K.c('#b09a55'), K.c('#6d6a40')]
    for i in range(46):
        side = rng.random() < 0.62
        x = rng.uniform(-40, 330) if side else rng.uniform(820, 1120)
        hgt = rng.uniform(260, 760) * (1.0 if side else 0.7); lean = rng.uniform(-0.25, 0.4) * (1 if side else -1)
        sway = 0.05 * math.sin(d3 * 0.55 + x * 0.011 + i) + 0.02 * math.sin(d3 * 1.3 + i * 2.1)
        pts = [(x, H + 30), (x + (lean * 0.3 + sway * 0.3) * hgt, H - hgt * 0.5), (x + (lean + sway) * hgt, H - hgt)]
        cel.line(pts, rng.uniform(9, 20), cols[rng.integers(0, 5)], taper=(0.0, 0.85), press=0.15, seed=i)
        if rng.random() < 0.4:
            tip = np.array(pts[2]); cel.line([tip, tip + (lean * 60 + 18, -70)], rng.uniform(16, 26), cols[rng.integers(0, 5)], taper=(0.3, 0.6), seed=100 + i)
    return C.bokeh(cel.rgba(), 6.5)


def tint(rgba, col, amt):
    out = rgba.copy(); out[..., :3] = rgba[..., :3] * (1 - amt) + np.asarray(col, np.float32) * amt * rgba[..., 3:4]
    return out


def rays(img, k, f):
    """İlahî buyruk yalnızca ışıktır: yukarıdan inen huzmeler (kişi gösterilmez)."""
    if k <= 0: return img
    m = np.zeros((H, W), np.float32)
    for i in range(7):
        a = -0.5 + i * 0.166; x1 = 540 + math.sin(a) * 2600; w = 70 + 30 * math.sin(i * 2.1)
        o = 0.5 + 0.3 * math.sin(f * 0.11 + i * 1.7)
        lay = np.zeros((H, W), np.uint8); cv2.fillPoly(lay, [np.array([(520, -40), (560, -40), (x1 + w, 1960), (x1 - w, 1960)], np.int32)], 255, cv2.LINE_AA)
        m += lay.astype(np.float32) / 255 * o
    m = C.blur(m, 18)[..., None] * k
    return C.screen(img, m * np.array([1.0, 0.92, 0.7], np.float32) * 0.6) + 0 * img


FLAG_KIND = 'flag'
POSE = ('hl', 'hr', 'kl', 'kr', 'expr', 'turn', 'tilt', 'puff', 'lean', 'sink', 'bl', 'br')
BLINKS = ('neutral', 'smug', 'joy', 'grief')


# Kişinin temposu: (geçişin çabukluğu, ardından gelen parçaların sönümü, salınım sıklığı). Ağır Dumrul geç oturur, oğlan çabuktur, Azrail süzülür.
TEMPO = dict(dumrul=(1.8, 3.0, 0.85), azrail=(1.4, 3.6, 0.6), father=(1.5, 2.8, 0.8), mother=(1.9, 2.4, 1.0), wife=(2.6, 2.2, 1.1), boy=(3.6, 1.6, 1.4), trav=(3.0, 1.8, 1.3), dede=(1.5, 3.0, 0.8))


def motion(cam, a, d, n, k):
    """Oyuncunun son çizimlerdeki hareketinden üç şey çıkarır (yerel cm): ardından gelen parçaların gecikmesi (sakal, etek, kanat, yele),
    düşey hız (uzama) ve yeni durmuş düşüş (ezilme). Kare, geçmiş çizimlerin anahtarlarından hesaplanır; durum taşınmaz."""
    who = a.get('who', a['k']); fast, tau, om = TEMPO.get(who, (2.4, 2.2, 1.1))
    def F(dd):
        u = min(1.0, max(0.0, 2 * dd / max(1, n - 1)))
        xy = cam.project([np.asarray(val(a['pos'], u), np.float64)])[0][0] / k
        g = lambda key, df=0.0: float(val(a.get(key, df), u, fast)) if not isinstance(val(a.get(key, df), u, fast), (str, bool)) else 0.0
        return np.array([xy[0] + g('lean') * 21 + g('tilt') * 0.4, xy[1] + g('sink') - g('up') * 100 + g('puff') * -3])
    pts = [F(d - j) for j in range(0, 10)]
    v = [(pts[j] - pts[j + 1]) if d - j - 1 >= 0 else np.zeros(2) for j in range(9)]
    lag = -sum(v[j] * 0.85 * math.exp(-j / tau) * math.cos(om * j) for j in range(9))
    m = np.linalg.norm(lag)
    if m > 16: lag = lag * 16 / m
    vy = [float(q[1]) for q in v]
    stretch = min(0.12, abs(vy[0]) / 70)
    squash = min(0.14, max(0.0, (max(0, vy[1]) + max(0, vy[2])) / 2 - 3 * abs(vy[0])) / 40 * 0.14)
    sy = 1 + stretch - squash
    return lag, (sy ** -0.6, sy), fast


def draw_actor(cel, cam, a, ud, d, idx, n=48):
    kind = a['k']; pos = np.asarray(val(a['pos'], ud), np.float64); cel.lag = None
    xy, z = cam.project([pos]); k = cam.f / z[0] / 100
    if z[0] < 0.2: return
    cel.light = np.array(a.get('light', (-2.4, 1.8))); cel.d = d; cel._n = idx * 1000
    if kind == 'flag':
        cel.tf = (xy[0][0], xy[0][1], k, 0, False); cel.wob = 0.15; flag(cel, d); return
    if kind == 'horse':
        cel.lag = np.array([9.0, 4.0 if d % 2 else -4.0]) if val(a.get('gallop', False), ud) else None
        cel.tf = (xy[0][0], xy[0][1], k, float(val(a.get('rot', 0), ud)), bool(val(a.get('flip', False), ud))); cel.wob = 0.2; K.horse(cel, (d % 2) if val(a.get('gallop', False), ud) else None); return
    if kind == 'bier':
        cel.tf = (xy[0][0], xy[0][1], k, 0, False); cel.wob = 0.15; K.bier(cel, bool(val(a.get('dead', False), ud))); return
    rid = kind == 'rider'
    sp = K.CAST[a['who'] if rid else kind]
    lag, q, fast = motion(cam, a, d, n, k * (1 if rid else sp['k']))
    flip = bool(val(a.get('flip', False), ud)); rot = float(val(a.get('rot', 0), ud))
    gal = rid and val(a.get('gallop', False), ud)
    if gal: lag = lag + np.array([9.0, -5.0 if d % 2 else 5.0])                           # dörtnalda yele, sakal ve kuyruk geride kalır
    if abs(rot) > 30: lag = lag * 0.3; q = (1.0, 1.0)                                      # yatan gövdede sarkan parça azdır
    cel.lag = lag * [(-1 if flip else 1), 1]
    cel.tf = (xy[0][0], xy[0][1] - float(val(a.get('up', 0), ud, fast)) * k * 100, k * (1 if rid else sp['k']), rot, flip, None if rid else q); cel.wob = 0.22
    pose = {p: val(a[p], ud, fast, 0.2 if p in ('hl', 'hr') else 0.0) for p in POSE if p in a}
    for p in ('hl', 'hr'):
        if p in pose: pose[p] = tuple(np.asarray(pose[p], np.float64))
    for p in ('turn', 'tilt', 'puff', 'lean', 'sink'):
        if p in pose: pose[p] = float(pose[p])
    if pose.get('expr', 'neutral') in BLINKS and (d + idx * 17) % 44 in (20, 21): pose['expr'] = 'blink'
    if val(a.get('walk', False), ud): pose['step'] = d * 0.95
    if rid:
        if gal: cel.tf = (cel.tf[0], cel.tf[1] - (10 if d % 2 else 0) * k, cel.tf[2], (-4 if d % 2 else 3) * (-1 if cel.tf[4] else 1), cel.tf[4])
        K.rider(cel, sp, (d % 2) if gal else None, **pose)
    else: K.human(cel, sp, **pose)


def run(shot, f, n):
    u = f / max(1, n - 1); d = f // 2; ud = min(1.0, 2 * d / max(1, n - 1))
    t = ease(u)
    eye, at = np.asarray(pair(shot['eye'], t), np.float64), np.asarray(pair(shot['at'], t), np.float64)
    if shot.get('shake'):
        rng = np.random.default_rng(d * 31 + 5); at = at + rng.normal(0, shot['shake'], 3) * (1 if shot.get('shake_at', 0) <= u else 0)
    cam = S.camera(tuple(eye), tuple(at), shot.get('fov', 58))
    S.WORLD['oba'] = shot.get('set') == 'oba'
    back, body, front = S.layers(cam)
    high = cam.eye[2] > S.TOP + 0.2
    acts = [(i, a, np.asarray(val(a['pos'], ud), np.float64)) for i, a in enumerate(shot.get('a', []))]
    acts.sort(key=lambda it: -cam.project([it[2]])[1][0])
    for i, a, p in acts:                                                      # yere düşen gölgeler
        if a['k'] == 'flag' or a.get('noshadow'): continue
        hh, rr = (1.0, 0.8) if a['k'] == 'bier' else (2.5, 0.8) if a['k'] in ('rider', 'horse') else (1.9 * K.CAST[a['k']]['k'], 0.42)
        if high: back = S.ground_shadow(back, cam, p, hh, rr)
        elif p[1] < S.Y0: front[..., :3] = S.ground_shadow(front[..., :3], cam, p, hh, rr)
    fo = shot.get('focus', 0)
    if fo: back = C.blur(back, fo); body = C.blur(body, fo); front = C.blur(front, fo)
    mid, top = Cel(W, H), Cel(W, H)
    for i, a, p in acts: draw_actor(top if (high or p[1] < S.Y0) else mid, cam, a, ud, d, i, n)
    if shot.get('fx'):
        top.tf = None; top.wob = 0.0; top.d = d; top._n = 9000; top.light = np.array((-2.4, 1.8)); shot['fx'](top, cam, ud, d)
    img = C.over(back, tint(mid.rgba(), HAZE, 0.06))
    img = C.over(C.over(img, body), front)
    img = C.over(img, tint(top.rgba(), HAZE, 0.04))
    if shot.get('reeds'): img = C.over(img, reeds(f // 3))
    if shot.get('dim'): img = img * (1 - float(val(shot['dim'], u))) * np.array([0.96, 0.97, 1.06], np.float32) ** float(val(shot['dim'], u) * 6)
    if shot.get('rays'): img = rays(img, float(val(shot['rays'], u)), f)
    if shot.get('wash'): img = img + (np.asarray(shot['wash'][0], np.float32) - img) * float(val(shot['wash'][1], u))
    return C.finish(img, f, hal=shot.get('hal', 0.22), vig=0.14)


# ----------------------------------------------------------------------------- ekran uzayı çizimleri (sel; ikişer karede)
def fx_palm(n=33):
    """Açık avuca dökülen akçeler: her biri kendi karesinde düşer, konduğu yerde kalır."""
    def fx(cel, cam, u, d):
        cel.tf = (520, 1330, 27, 8, False); K.hand(cel, A(0, 0), 'open', 1, 0.0)
        cel.tf = None; rng = np.random.default_rng(12)
        for i in range(n):
            x, y, t0 = 548 + rng.normal(0, 62), 1330 + rng.normal(0, 46) - i * 2.2, 0.05 + 0.8 * i / n
            if u < t0: continue
            k = min(1.0, (u - t0) / 0.07); r = 40 + rng.uniform(-5, 6)
            K.coin(cel, x + (1 - k) * rng.normal(0, 30), y - (1 - k) ** 2 * 1500, r, i, 0.62 + 0.3 * (1 - k))
    return fx


def star(cel, x, y, r, seed=0):
    pts = [(x + math.cos(i * 0.3927 + seed) * (r if i % 2 == 0 else r * 0.42), y + math.sin(i * 0.3927 + seed) * (r if i % 2 == 0 else r * 0.42)) for i in range(16)]
    cel.fill(pts, K.c('#fff3da'), smooth=False); cel.line(pts, 3.2, closed=True, smooth=False, seed=seed)
    for i in range(6):
        a = i * 1.05 + seed; cel.line([(x + math.cos(a) * r * 1.2, y + math.sin(a) * r * 1.2), (x + math.cos(a) * r * 1.7, y + math.sin(a) * r * 1.7)], 5, taper=(0.1, 0.8), seed=seed + i)


def fx_hits(pos, times):
    """Darbe yıldızı: vuruş anında bir iki çizim görünür, büyüyüp kaybolur."""
    def fx(cel, cam, u, d):
        xy = cam.project([pos])[0][0]; k = cam.f / cam.project([pos])[1][0]
        for j, t0 in enumerate(times):
            dt = u - t0
            if 0 <= dt < 0.07: star(cel, xy[0], xy[1], k * (0.28 + dt * 4.5), j * 2 + d)
    return fx


def fx_toss(hand, u0=0.0, period=0.42):
    """Avuçta hoplatılan akçe."""
    def fx(cel, cam, u, d):
        ph = ((u - u0) / period) % 1.0; z = 4 * ph * (1 - ph) * 0.55
        p = np.asarray(hand, np.float64) + (0, 0, 0.1 + z); xy, zz = cam.project([p]); k = cam.f / zz[0]
        K.coin(cel, xy[0][0], xy[0][1], k * 0.055, 3, abs(math.cos(ph * 9.4)) * 0.8 + 0.2)
    return fx


def fx_rain(n, mouth=None):
    """Yağan akçeler ve dişte bir parıltı."""
    def fx(cel, cam, u, d):
        rng = np.random.default_rng(21)
        for i in range(n):
            x, t0, v = rng.uniform(40, 1040), rng.uniform(-0.3, 0.9), rng.uniform(2400, 3600)
            y = (u - t0) * v - 80
            if -80 < y < H + 80: K.coin(cel, x, y, rng.uniform(26, 44), i, abs(math.cos(d * 0.9 + i)) * 0.8 + 0.2)
        if mouth is not None and (d % 8) < 3:
            xy = cam.project([mouth])[0][0]; r = 34 + 16 * (d % 8)
            pts = [(xy[0] + math.cos(i * 0.785) * (r if i % 2 == 0 else r * 0.16), xy[1] + math.sin(i * 0.785) * (r if i % 2 == 0 else r * 0.16)) for i in range(8)]
            cel.fill(pts, K.c('#fff6d0'), smooth=False)
    return fx


def fx_dove(pos, u0=0.0, to=(900, -200)):
    """Güvercin: Azrail'in büründüğü kuş; belirdiği yerden kanat çırparak uzaklaşır."""
    def fx(cel, cam, u, d):
        if u < u0: return
        t = (u - u0) / (1 - u0 + 1e-6); xy = cam.project([pos])[0][0]
        x, y, s = xy[0] + (to[0] - xy[0]) * t ** 1.3, xy[1] + (to[1] - xy[1]) * t - 120 * math.sin(t * 3.14), 2.6 - t * 1.6
        if t < 0.12: star(cel, xy[0], xy[1], 150 + t * 900, d)
        fl = (1 if d % 2 else -1) * 34 * s
        for sx in (-1, 1): K.lit(cel, [(x, y), (x + sx * 30 * s, y - 10 * s - fl), (x + sx * 62 * s, y - fl * 1.4), (x + sx * 40 * s, y + 8 * s - fl * 0.4), (x + sx * 8 * s, y + 12 * s)], K.WHT, K.WHT_S, w=1.6, seed=60 + sx)
        K.lit(cel, [(x - 10 * s, y - 2 * s), (x + 22 * s, y - 14 * s), (x + 34 * s, y - 6 * s), (x + 20 * s, y + 10 * s), (x - 26 * s, y + 14 * s), (x - 44 * s, y + 8 * s)], K.WHT, K.WHT_S, w=1.6, seed=63)
        cel.fill([(x + 34 * s, y - 7 * s), (x + 44 * s, y - 4 * s), (x + 34 * s, y - 2 * s)], K.BRASS, smooth=False)
    return fx


def fx_birds(n=11):
    """Uzak diyarlara uçan kuşlar: kanat çırparak küçülür."""
    def fx(cel, cam, u, d):
        rng = np.random.default_rng(31)
        for i in range(n):
            x0, y0 = 300 + (i % 4) * 90 + rng.uniform(-30, 30), 1250 - (i // 4) * 70 + rng.uniform(-20, 20)
            x, y, s = x0 + u * (260 + i * 16), y0 - u * (520 + i * 22), 1.25 - u * 0.75
            fl = math.sin(d * 1.9 + i * 1.3) * 16 * s
            cel.line([(x - 36 * s, y - fl), (x - 14 * s, y - 6 * s + fl * 0.2), (x, y), (x + 14 * s, y - 6 * s + fl * 0.2), (x + 36 * s, y - fl)], 5.5 * s, K.c('#3a3348'), taper=(0.5, 0.5), seed=i)
    return fx


from .scenes import SCENES, ORDER, AUDIO, TEXT, SPOKEN          # sahneler ayrı dosyada; yukarıdaki yardımcıları kullanır


# ----------------------------------------------------------------------------- zaman çizelgesi ve kare
def path(slug, ext):
    return f'{AUDIO}/{ORDER.index(slug) + 1:02d}-{slug}.{ext}'


_tl = {}


def timeline(slug):
    """Sesin harf zamanlamasından çekim sınırları (kare) ve altyazı başlangıçları."""
    if slug in _tl: return _tl[slug]
    shots = SCENES[slug]; d = json.load(open(path(slug, 'json')))
    assert d['text'] == TEXT[slug], f'{slug}: ses eski metinle üretilmiş; yeniden seslendir'; al = d['alignment']; st = al['character_start_times_seconds']
    text = ' '.join(s['c'].replace('|', ' ') for s in shots)
    at = (lambda i: st[i]) if d['text'] == text and len(st) == len(text) else (lambda i: st[min(len(st) - 1, int(i * len(st) / len(text)))])
    pos = 0; cuts = []; caps = []
    for s in shots:
        for i, ch in enumerate(s['c'].split('|')):
            fr = int(round((LEAD + at(pos)) * FPS)) if pos else 0
            if i == 0: cuts.append(max(0, fr - 2))
            caps.append((fr, ch)); pos += len(ch) + 1
    cuts.append(int(round((LEAD + al['character_end_times_seconds'][-1] + TAIL + shots[-1].get('hold', 0)) * FPS)))
    _tl[slug] = (cuts, caps); return _tl[slug]


def frames(slug):
    return timeline(slug)[0][-1]


def frame(slug, f, caption=True):
    """Sahnenin f. karesi (altyazılı)."""
    cuts, caps = timeline(slug)
    i = max(k for k in range(len(SCENES[slug])) if cuts[k] <= f)
    img = run(SCENES[slug][i], f - cuts[i], cuts[i + 1] - cuts[i])
    if not caption: return img
    from PIL import Image
    from ...deli_dumrul import film as F0
    return np.asarray(F0.caption(Image.fromarray(C.to8(img)), [c for fr, c in caps if fr <= f][-1]), np.float32) / 255


def still(slug, i, u=0.6):
    """Bir çekimin u anındaki karesi (denetim için)."""
    cuts, _ = timeline(slug); n = cuts[i + 1] - cuts[i]
    return frame(slug, cuts[i] + int(u * (n - 1)))
