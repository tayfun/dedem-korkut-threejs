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
LEAD, TAIL = 0.25, 0.45
AUDIO = 'shorts/deli_dumrul/audio'
ORDER = ['kopru', 'ovunme', 'oba', 'soru', 'buyruk', 'sofra', 'at', 'yalvaris', 'dua', 'baba', 'ana', 'veda', 'es', 'ikinci-dua', 'bagis', 'dede']
HAZE = P.rgb('#cfd8d6')
ease = lambda t: t * t * (3 - 2 * t)
A = K.A


def val(spec, u):
    """Sabit değer ya da anahtar listesi [(u, değer, kip?)]. Metin değerler basamaklıdır; sayılar anahtarlar arasında aralanır."""
    if isinstance(spec, list) and spec and isinstance(spec[0], tuple) and isinstance(spec[0][0], (int, float)) and len(spec[0]) in (2, 3) and not isinstance(spec[0][1], (int, float)) or \
       (isinstance(spec, list) and spec and isinstance(spec[0], tuple) and len(spec[0]) == 3 and isinstance(spec[0][2], str)) or (isinstance(spec, list) and spec and isinstance(spec[0], tuple) and len(spec[0]) == 2 and isinstance(spec[0][1], (int, float)) and isinstance(spec, KeyList)):
        if isinstance(spec[0][1], str): return [k[1] for k in spec if k[0] <= u + 1e-9][-1] if spec[0][0] <= u + 1e-9 else spec[0][1]
        return keyed(u, [(k[0], k[1], k[2] if len(k) > 2 else 'lin') for k in spec])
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


POSE = ('hl', 'hr', 'kl', 'kr', 'expr', 'turn', 'tilt', 'puff', 'lean', 'sink', 'bl', 'br')
BLINKS = ('neutral', 'smug', 'joy', 'grief')


def draw_actor(cel, cam, a, ud, d, idx):
    kind = a['k']; pos = np.asarray(val(a['pos'], ud), np.float64)
    xy, z = cam.project([pos]); k = cam.f / z[0] / 100
    if z[0] < 0.2: return
    cel.light = np.array(a.get('light', (-2.4, 1.8))); cel.d = d; cel._n = idx * 1000
    if kind == 'flag':
        cel.tf = (xy[0][0], xy[0][1], k, 0, False); cel.wob = 0.15; flag(cel, d); return
    if kind == 'bier':
        cel.tf = (xy[0][0], xy[0][1], k, 0, False); cel.wob = 0.15; K.bier(cel, bool(val(a.get('dead', False), ud))); return
    rid = kind == 'rider'
    sp = K.CAST[a['who'] if rid else kind]
    cel.tf = (xy[0][0], xy[0][1] - float(val(a.get('up', 0), ud)) * k * 100, k * (1 if rid else sp['k']), float(val(a.get('rot', 0), ud)), bool(a.get('flip', False))); cel.wob = 0.22
    pose = {p: val(a[p], ud) for p in POSE if p in a}
    for p in ('hl', 'hr'):
        if p in pose: pose[p] = tuple(np.asarray(pose[p], np.float64))
    for p in ('turn', 'tilt', 'puff', 'lean', 'sink'):
        if p in pose: pose[p] = float(pose[p])
    if pose.get('expr', 'neutral') in BLINKS and (d + idx * 17) % 44 in (20, 21): pose['expr'] = 'blink'
    if val(a.get('walk', False), ud): pose['step'] = d * 0.95
    if rid:
        gal = val(a.get('gallop', False), ud)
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
        hh, rr = (1.0, 0.8) if a['k'] == 'bier' else (2.5, 0.8) if a['k'] == 'rider' else (1.9 * K.CAST[a['k']]['k'], 0.42)
        if high: back = S.ground_shadow(back, cam, p, hh, rr)
        elif p[1] < S.Y0: front[..., :3] = S.ground_shadow(front[..., :3], cam, p, hh, rr)
    fo = shot.get('focus', 0)
    if fo: back = C.blur(back, fo); body = C.blur(body, fo); front = C.blur(front, fo)
    mid, top = Cel(W, H), Cel(W, H)
    for i, a, p in acts: draw_actor(top if (high or p[1] < S.Y0) else mid, cam, a, ud, d, i)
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


# ----------------------------------------------------------------------------- sahneler
T = S.TOP
DK = (0.3, 11.2, T)                                 # Dumrul köprünün ortasında
FLAG = dict(k='flag', pos=(3.9, 11.2, T))
HIP_L, HIP_R, DOWN_L, DOWN_R = (-41, -96), (41, -96), (-44, -84), (44, -84)
LOW = dict(eye=((-1.1, 5.6, 1.15), (-1.0, 5.9, 1.2)), at=(0.45, 10.4, 5.05), fov=42)
DL = (0.3, 10.45, T)                                # alttan bakılan çekimlerde köprünün ön kenarında
DECK2 = dict(eye=((-4.9, 7.2, 5.5), (-4.6, 7.5, 5.5)), at=(-0.5, 11.2, 4.8), fov=40)
SCENES = {}

SCENES['kopru'] = [
    dict(n='Geniş: köprü ve sahibi', c='Oğuz’da Duha Koca oğlu|Deli Dumrul derler|bir er vardı.', eye=((-2.5, -1.2, 1.35), (-2.25, 0.5, 1.4)), at=((0.7, 10.4, 3.25), (0.6, 10.4, 3.5)), reeds=True,
         a=[FLAG, dict(k='dumrul', pos=DK, hl=snap(0.3, DOWN_L, HIP_L), hr=snap(0.3, DOWN_R, HIP_R), sink=[(0, 0, 'hold'), (0.26, 0, 'lin'), (0.3, 4, 'fast'), (0.35, -1.5, 'lin'), (0.4, 0, 'hold')],
                       puff=[(0, 0, 'hold'), (0.3, 0, 'fast'), (0.35, 1.3, 'lin'), (0.42, 1.0, 'hold')], tilt=[(0, 0, 'hold'), (0.3, 0, 'fast'), (0.37, -4, 'hold')], expr=[(0, 'neutral'), (0.33, 'smug')])]),
    dict(n='Eşya: çatlamış çay yatağı', c='Kuru bir çayın üstüne', eye=((-1.6, 0.6, 0.75), (-1.2, 1.5, 0.75)), at=((0.4, 6.0, 0.0), (0.6, 6.9, 0.0)), fov=50, hal=0.18),
    dict(n='Alt açı: köprüsünün üstünde', c='köprü yaptırmıştı.', **LOW, hal=0.24,
         a=[FLAG, dict(k='dumrul', pos=DL, hl=HIP_L, hr=chain(snap(0.2, HIP_R, (52, -104), 0.06), [(0.32, (9, -128), 'lin'), (0.4, (13, -124), 'hold')]), br='down',
                       puff=[(0, 1.0, 'hold'), (0.3, 1.0, 'fast'), (0.38, 1.5, 'lin'), (0.5, 1.15, 'hold')], tilt=[(0, -4, 'hold'), (0.3, -4, 'fast'), (0.4, 3, 'hold')], turn=0.4, expr='smug')]),
    dict(n='İkili: bezirgân köprüde', c='Geçenden', **DECK2,
         a=[FLAG, dict(k='dumrul', pos=(0.5, 11.3, T), hl=snap(0.25, HIP_L, (-58, -112)), kl=[(0, 'fist'), (0.25, 'open')], hr=HIP_R, turn=-0.8, expr='smug', puff=1.0),
            dict(k='trav', pos=[(0, (-3.6, 11.1, T), 'lin'), (0.7, (-1.5, 11.1, T), 'hold')], walk=[(0, True), (0.7, False)], hl=(-12, -108), hr=(14, -106), bl='down', br='down', kl='open', kr='open', expr='fear', turn=0.8,
                 sink=[(0, 0, 'hold'), (0.7, 0, 'fast'), (0.8, 7, 'hold')])]),
    dict(n='Eşya: otuz üç akçe', c='otuz üç akçe alır,', eye=(-4.6, 7.5, 5.5), at=(-0.5, 11.2, 4.8), fov=40, focus=16, fx=fx_palm(33)),
    dict(n='Tepki: çayın içinden geçen', c='geçmeyenden', eye=((-2.3, 2.3, 1.3), (-2.1, 2.9, 1.3)), at=(0.3, 9.0, 2.5), fov=52,
         a=[FLAG, dict(k='dumrul', pos=(0.9, 10.5, T), hl=HIP_L, hr=snap(0.45, HIP_R, (58, -196)), turn=-0.9, tilt=[(0, 0, 'hold'), (0.4, 0, 'fast'), (0.5, -9, 'hold')], expr=[(0, 'neutral'), (0.4, 'anger')], lean=[(0, 0, 'hold'), (0.4, 0, 'fast'), (0.5, -0.5, 'hold')]),
            dict(k='trav', pos=[(0, (-2.7, 7.4, 0), 'lin'), (1, (0.9, 7.9, 0), 'hold')], walk=True, hl=(-12, -108), hr=(14, -106), bl='down', br='down', kl='open', kr='open', expr='fear', sink=6, turn=0.8)]),
    dict(n='Yakın: döve döve', c='döve döve', eye=(-0.2, 3.3, 1.4), at=(0.45, 7.8, 1.2), fov=44, shake=0.03, fx=fx_hits((-0.3, 7.8, 1.45), (0.3, 0.7)),
         a=[dict(k='dumrul', pos=(1.2, 7.9, 0), hr=HIP_R, hl=[(0, (-34, -206), 'hold'), (0.22, (-28, -212), 'fast'), (0.3, (-66, -128), 'hold'), (0.45, (-66, -128), 'lin'), (0.6, (-30, -210), 'hold'), (0.64, (-28, -212), 'fast'), (0.7, (-66, -128), 'hold')],
                 expr='anger', turn=-0.9, lean=[(0, 0.2, 'hold'), (0.22, 0.2, 'fast'), (0.3, -0.7, 'hold'), (0.45, -0.7, 'lin'), (0.6, 0.2, 'hold'), (0.64, 0.2, 'fast'), (0.7, -0.7, 'hold')], puff=1.0),
            dict(k='trav', pos=(-0.35, 7.8, 0), hl=(-17, -176), hr=(17, -176), kl='open', kr='open', expr='fear', sink=[(0, 12, 'hold'), (0.28, 12, 'fast'), (0.33, 26, 'lin'), (0.5, 14, 'hold'), (0.68, 14, 'fast'), (0.73, 28, 'hold')], tilt=10)]),
    dict(n='Yakın: kırk akçe', c='kırk akçe alırdı.', eye=((0.8, 4.2, 1.45), (0.85, 4.6, 1.45)), at=(1.2, 7.9, 1.42), fov=32, focus=5, fx=fx_rain(40, (1.2, 7.85, 1.56)), hold=0.4,
         a=[dict(k='dumrul', pos=(1.2, 7.9, 0), hl=HIP_L, hr=snap(0.2, HIP_R, (44, -150)), kr=[(0, 'fist'), (0.2, 'open')], expr='joy', puff=1.2, tilt=-5, noshadow=True)]),
]

MED = dict(eye=((-2.4, 6.6, 5.3), (-2.2, 6.9, 5.3)), at=(0.4, 11.2, 5.05), fov=38)
NEAR = dict(eye=((-0.8, 7.9, 5.45), (-0.7, 8.2, 5.45)), at=(0.3, 11.2, 5.5), fov=30)
SCENES['ovunme'] = [
    dict(n='Yakın: akçe hoplatır', c='Bunu neden yapardı?', **MED, focus=3, fx=fx_toss((0.75, 11.05, T + 1.2)),
         a=[FLAG, dict(k='dumrul', pos=DK, hl=HIP_L, hr=(40, -116), kr='open', expr='smug', puff=1.0, tilt=[(0, -4, 'hold'), (0.5, -4, 'fast'), (0.6, 5, 'hold')])]),
    dict(n='Geniş: pazı gösterir', c='“Benden deli,|benden güçlü', eye=((-4.6, 6.4, 5.2), (-4.3, 6.7, 5.2)), at=(-1.1, 11.2, 4.85), fov=48,
         a=[FLAG, dict(k='dumrul', pos=DK, hl=snap(0.12, HIP_L, (-52, -178)), hr=snap(0.12, HIP_R, (52, -178)), expr=[(0, 'smug'), (0.12, 'anger')], puff=[(0, 1, 'hold'), (0.12, 1, 'fast'), (0.2, 1.6, 'lin'), (0.3, 1.3, 'hold'), (0.52, 1.3, 'fast'), (0.6, 1.7, 'lin'), (0.7, 1.4, 'hold')],
                       sink=[(0, 0, 'hold'), (0.08, 5, 'fast'), (0.16, -2, 'lin'), (0.24, 0, 'hold'), (0.5, 4, 'fast'), (0.58, -2, 'lin'), (0.66, 0, 'hold')]),
            dict(k='trav', pos=(-2.6, 11.3, T), hl=(-12, -108), hr=(14, -106), bl='down', br='down', kl='open', kr='open', expr='fear', turn=0.9, sink=[(0, 4, 'hold'), (0.14, 4, 'fast'), (0.2, 12, 'hold')])]),
    dict(n='Yakın: haykırış', c='er var mı ki çıksın,', **NEAR, shake=0.012, focus=4,
         a=[dict(k='dumrul', pos=DK, hl=(-52, -178), hr=(52, -178), expr='anger', puff=1.5, tilt=[(0, -6, 'hold'), (0.3, 6, 'hold'), (0.6, -5, 'hold')], turn=[(0, -0.6, 'hold'), (0.3, 0.6, 'hold'), (0.6, -0.4, 'hold')])]),
    dict(n='İkili: yumruk havada', c='benimle savaşsın?” derdi.', eye=((-4.3, 6.7, 5.2), (-4.6, 6.4, 5.2)), at=(-1.3, 11.2, 4.85), fov=48,
         a=[FLAG, dict(k='dumrul', pos=DK, hl=HIP_L, hr=snap(0.15, (52, -178), (60, -204)), expr='anger', puff=1.4, lean=[(0, 0, 'hold'), (0.15, 0, 'fast'), (0.24, -0.5, 'hold')], turn=-0.8),
            dict(k='trav', pos=[(0, (-2.6, 11.3, T), 'hold'), (0.2, (-2.6, 11.3, T), 'slow'), (1.0, (-7.5, 11.4, T), 'hold')], walk=[(0, False), (0.2, True)], flip=True, hl=(-17, -176), hr=(17, -176), kl='open', kr='open', expr='fear', turn=0.9)]),
    dict(n='Alt açı: kahraman duruşu', c='“Erliğim, bahadırlığım,|yiğitliğim', **LOW, hal=0.26,
         a=[FLAG, dict(k='dumrul', pos=DL, hl=HIP_L, br='down', hr=[(0, (41, -96), 'hold'), (0.1, (52, -104), 'fast'), (0.17, (9, -128), 'hold'), (0.42, (40, -112), 'fast'), (0.5, (9, -128), 'hold'), (0.72, (40, -112), 'fast'), (0.8, (9, -128), 'hold')],
                       puff=[(0, 1.0, 'hold'), (0.15, 1.6, 'lin'), (0.3, 1.2, 'hold'), (0.48, 1.6, 'lin'), (0.6, 1.2, 'hold'), (0.78, 1.6, 'lin'), (0.9, 1.3, 'hold')], tilt=3, turn=0.4, expr='smug')]),
    dict(n='Eşya: uzak diyarlara uçan kuşlar', c='Rum’a, Şam’a gitsin,', eye=(0.0, 11.2, 5.6), at=((5.0, 60.0, 7.0), (6.0, 60.0, 16.0)), fov=52, fx=fx_birds(11)),
    dict(n='Yakın: kendinden memnun', c='ün salsın.”', **NEAR, focus=4, hold=0.5,
         a=[dict(k='dumrul', pos=DK, hl=HIP_L, hr=HIP_R, expr=[(0, 'smug'), (0.35, 'joy')], puff=[(0, 1.0, 'hold'), (0.3, 1.0, 'fast'), (0.42, 1.5, 'hold')], tilt=[(0, 0, 'hold'), (0.3, 0, 'fast'), (0.42, -7, 'hold')])]),
]


def sway(a, b, n=4, u0=0.0, u1=1.0):
    """Ağıtla sallanma: iki poz arasında tutularak gidip gelir."""
    return [(u0 + (u1 - u0) * i / n, a if i % 2 == 0 else b, 'hold') for i in range(n + 1)]


def M(i, pos, **kw):
    """Yas tutan kadın: eller yüzde ya da havada, sallanır."""
    up = kw.pop('up_', False)
    base = dict(k=f'mourner{i}', pos=pos, expr='grief', kl='open', kr='open', hl=(-14, -168) if up else (-9, -150), hr=(14, -168) if up else (9, -150), bl='out', br='out',
                tilt=sway(-7, 7, 5), lean=sway(-0.25, 0.25, 5), sink=sway(0, 5, 5))
    base.update(kw); return base


BIER = (-12.4, 14.6, T)
OB = dict(set='oba')
RID = dict(k='rider', who='dumrul', flip=True)
SCENES['oba'] = [
    dict(n='Geniş: oba', c='Bir gün köprüsünün yamacına|bir bölük oba konmuştu.', **OB, eye=((-9.0, -3.0, 6.1), (-9.4, -0.5, 5.9)), at=(-13.0, 18.0, 5.0), fov=52,
         a=[dict(k='extra', pos=(-10.6, 13.0, T), hl=HIP_L, hr=DOWN_R, expr='neutral', turn=-0.5), dict(k='mourner0', pos=(-14.6, 15.0, T), hl=DOWN_L, hr=DOWN_R, expr='neutral', turn=0.6),
            dict(k='boy', pos=[(0, (-15.5, 12.0, T), 'lin'), (1, (-11.8, 11.4, T), 'hold')], walk=True, hl=(-40, -130), hr=(40, -130), expr='joy')]),
    dict(n='Yakın: hasta yiğit', c='O obada iyi, güzel|bir yiğit hastalandı;', **OB, eye=((-10.4, 8.4, 5.3), (-10.7, 8.8, 5.2)), at=(-12.2, 14.6, 4.6), fov=40,
         a=[dict(k='bier', pos=BIER), M(1, (-13.0, 15.4, T), sink=28, tilt=sway(-3, 4, 3), lean=0, hl=(-9, -150), hr=(9, -150))]),
    dict(n='Geniş: ışık söner', c='Allah’ın buyruğuyla öldü.', **OB, eye=((-10.9, 8.6, 5.6), (-10.9, 8.0, 5.9)), at=(-12.3, 14.6, 4.6), fov=44, dim=[(0, 0.0, 'lin'), (0.55, 0.0, 'lin'), (0.9, 0.28, 'hold')], rays=[(0, 0.7, 'lin'), (0.6, 0.0, 'hold')],
         a=[dict(k='bier', pos=BIER, dead=[(0, False), (0.55, True)]), M(1, (-13.0, 15.4, T), sink=28, tilt=[(0, 0, 'hold'), (0.55, 0, 'fast'), (0.65, 14, 'hold')], lean=0, up_=[(0, False), (0.6, True)],
                                                                                 hl=[(0, (-9, -150), 'hold'), (0.55, (-9, -150), 'fast'), (0.65, (-30, -186), 'hold')], hr=[(0, (9, -150), 'hold'), (0.55, (9, -150), 'fast'), (0.65, (30, -186), 'hold')])]),
    dict(n='Yakın: “oğul”', c='Kimi “oğul” diye,', **OB, eye=(-12.6, 10.8, 5.3), at=(-14.2, 15.6, 5.25), fov=30, focus=5, a=[M(0, (-14.2, 15.6, T), up_=True, hl=sway((-30, -186), (-22, -176), 5), hr=sway((30, -186), (22, -176), 5))]),
    dict(n='Yakın: “kardeş”', c='kimi “kardeş” diye ağladı;', **OB, eye=(-9.2, 10.6, 5.3), at=(-10.9, 15.2, 5.25), fov=30, focus=5, a=[M(2, (-10.9, 15.2, T))]),
    dict(n='Geniş: büyük yas', c='o yiğidin üstüne|büyük bir yas koptu.', **OB, eye=((-11.4, 6.6, 6.2), (-11.6, 5.6, 6.6)), at=(-12.4, 14.8, 4.6), fov=50, hold=0.4,
         a=[dict(k='bier', pos=BIER, dead=True), M(0, (-14.2, 15.6, T), up_=True, hl=sway((-30, -186), (-22, -176), 6), hr=sway((30, -186), (22, -176), 6)), M(1, (-12.6, 16.0, T), sink=24), M(2, (-10.6, 15.4, T)),
            dict(k='extra', pos=(-9.3, 14.2, T), hl=(-8, -150), hr=(10, -150), kl='open', kr='open', expr='grief', tilt=8), dict(k='extra', pos=(-15.6, 14.0, T), hl=DOWN_L, hr=DOWN_R, expr='grief', tilt=-8, flip=True),
            dict(k='boy', pos=(-11.4, 13.2, T), hl=(-10, -140), hr=(10, -140), kl='open', kr='open', expr='grief')]),
]

WIDE4 = dict(eye=((-9.2, 4.6, 6.0), (-9.5, 5.1, 5.9)), at=(-10.4, 14.4, 5.0), fov=56)
RP = (-9.0, 13.2, T)                                  # atlı Dumrul'un durduğu yer
RC = dict(eye=((-7.8, 8.6, 6.3), (-7.9, 8.9, 6.3)), at=(-9.1, 13.2, 6.2), fov=32)       # atlıya yakın
CROWD = [dict(k='bier', pos=BIER, dead=True), M(0, (-14.2, 15.6, T), up_=True), M(1, (-12.6, 16.0, T), sink=24)]
SCENES['soru'] = [
    dict(n='Geniş: dörtnala gelir', c='Deli Dumrul|dörtnala yetişti:', **OB, **WIDE4,
         a=CROWD + [dict(RID, pos=[(0, (0.0, 12.0, T), 'lin'), (0.72, (-8.4, 13.0, T), 'fast'), (0.8, RP, 'hold')], gallop=[(0, True), (0.76, False)], hl=(-40, -118), hr=(40, -118), expr='anger')]),
    dict(n='Yakın: “Bre kavatlar”', c='“Bre kavatlar,|ne ağlarsınız?', **OB, **RC, focus=4,
         a=[dict(RID, pos=RP, hl=(-40, -118), hr=snap(0.12, (40, -118), (58, -176)), expr='anger', turn=-0.7, tilt=sway(-5, 4, 3))]),
    dict(n='İkili: köprüsünü gösterir', c='Köprümün yanında|bu kavga nedir?”', **OB, eye=((-11.6, 6.4, 6.0), (-11.3, 6.8, 6.0)), at=(-8.0, 13.0, 5.4), fov=48,
         a=[FLAG, dict(RID, pos=RP, hl=(-40, -118), hr=snap(0.15, (58, -176), (72, -150)), kr=[(0, 'fist'), (0.15, 'open')], expr='anger', turn=0.8), M(2, (-10.9, 14.6, T), tilt=0, lean=0, sink=6, turn=0.8)]),
    dict(n='Yakın: “yiğidimiz öldü”', c='“Hanım, iyi bir|yiğidimiz öldü” dediler,', **OB, eye=(-10.9, 9.2, 5.5), at=(-12.6, 15.0, 4.8), fov=40, a=CROWD + [M(2, (-10.9, 15.2, T))]),
    dict(n='Geniş: al kanatlı Azrail', c='“al kanatlı Azrail|canını aldı.”', **OB, eye=((-11.2, 5.6, 5.4), (-11.3, 5.2, 5.2)), at=(-12.4, 15.0, 7.2), fov=54, rays=0.25,
         a=[dict(k='bier', pos=BIER, dead=True), M(0, (-14.2, 15.6, T), up_=True, tilt=-10, lean=0), M(2, (-10.6, 15.4, T), hl=(-6, -150), hr=snap(0.2, (9, -150), (34, -196)), tilt=8, lean=0),
            dict(k='azrail', pos=(-12.4, 13.6, T), up=[(0, 3.3, 'lin'), (1, 3.7, 'hold')], hl=(-34, -100), hr=(34, -100), kl='open', kr='open', expr='neutral', noshadow=True)]),
    dict(n='Yakın: küçümser', c='“Azrail dediğiniz|kimdir ki', **OB, **RC, focus=4, a=[dict(RID, pos=RP, hl=(-40, -118), hr=(40, -118), expr='smug', tilt=sway(-6, 5, 2), puff=1.0)]),
    dict(n='Yakın: yumruk', c='adamın canını alır?', **OB, **RC, focus=4, shake=0.01, a=[dict(RID, pos=RP, hl=(-40, -118), hr=snap(0.15, (40, -118), (54, -190)), expr='anger', puff=1.3, turn=-0.5)]),
    dict(n='Geniş: göğe seslenir', c='Ya kadir Allah,|birliğin, varlığın|hakkı için', **OB, eye=((-9.4, 7.0, 4.9), (-9.3, 7.4, 4.8)), at=(-9.0, 13.2, 7.0), fov=50, rays=[(0, 0.0, 'lin'), (0.3, 0.75, 'hold')],
         a=[dict(RID, pos=RP, hl=snap(0.1, (-40, -118), (-52, -196)), hr=snap(0.1, (40, -118), (52, -196)), kl='open', kr='open', expr='anger', tilt=-8)]),
    dict(n='Çok yakın: gözler', c='Azrail’i gözüme göster;', **OB, eye=(-8.4, 10.6, 6.5), at=(-9.05, 13.2, 6.5), fov=20, focus=6, a=[dict(RID, pos=RP, hl=(-40, -118), hr=(40, -118), expr='anger', turn=[(0, -0.9, 'hold'), (0.5, 0.9, 'hold')])]),
    dict(n='Geniş: kılıcı savurur', c='savaşayım, çekişeyim,', **OB, **WIDE4, a=CROWD + [dict(RID, pos=RP, hl=(-40, -118), kr='sword', hr=[(0, (50, -150), 'hold'), (0.15, (30, -196), 'fast'), (0.3, (72, -140), 'hold'), (0.55, (34, -198), 'fast'), (0.7, (74, -150), 'hold')],
                                                                                                    lean=[(0, 0, 'hold'), (0.15, 0.3, 'fast'), (0.3, -0.4, 'hold'), (0.55, 0.3, 'fast'), (0.7, -0.4, 'hold')], expr='anger')]),
    dict(n='Geniş: kefenin başında', c='yiğidin canını|kurtarayım!”', **OB, eye=((-9.5, 5.1, 5.9), (-9.8, 5.8, 5.7)), at=(-10.4, 14.4, 5.0), fov=52, hold=0.4,
         a=CROWD + [dict(RID, pos=RP, hl=(-40, -118), kr='sword', hr=snap(0.2, (74, -150), (40, -200)), expr='anger', puff=1.4), dict(k='boy', pos=(-11.2, 13.0, T), hl=(-10, -140), hr=(10, -140), kl='open', kr='open', expr='fear')]),
]


HV = dict(eye=(0.0, 0.0, 60.0), at=((0.0, 40.0, 80.0), (0.0, 40.0, 86.0)), fov=50)        # gökler: yalnızca bulut ve ışık
AZ = dict(k='azrail', pos=(0.0, 9.0, 62.3), noshadow=True, kl='open', kr='open', light=(-3.0, 2.2))
SCENES['buyruk'] = [
    dict(n='Geniş: gök kararır', c='Dumrul’un sözü|Hak Teala’ya|hoş gelmedi.', **HV, dim=[(0, 0.0, 'lin'), (0.7, 0.3, 'hold')], rays=[(0, 0.3, 'lin'), (0.5, 0.9, 'hold')]),
    dict(n='Yukarıdan bakış', c='“Bak bak, bu deli kavat', eye=((-3.0, -4.0, 17.0), (-2.6, -2.5, 16.0)), at=(0.3, 11.2, 4.2), fov=38, rays=0.55,
         a=[FLAG, dict(k='dumrul', pos=DK, hl=HIP_L, hr=HIP_R, expr='smug', puff=1.0)]),
    dict(n='Yakın: kahkaha', c='benim birliğimi bilmez,|birliğime şükretmez;', **NEAR, focus=4, rays=0.35,
         a=[dict(k='dumrul', pos=DK, hl=HIP_L, hr=HIP_R, expr='joy', puff=sway(1.0, 1.5, 7), tilt=sway(-8, -2, 7), sink=sway(0, 3, 7))]),
    dict(n='Geniş: ışığın altında gezer', c='ulu dergâhımda gezer,|benlik eder” dedi.', eye=((-2.5, -1.2, 1.35), (-2.3, 0.0, 1.4)), at=(0.6, 10.4, 3.5), reeds=True, rays=0.6,
         a=[FLAG, dict(k='dumrul', pos=[(0, (-2.6, 11.2, T), 'lin'), (0.8, (1.2, 11.2, T), 'hold')], walk=[(0, True), (0.8, False)], hl=HIP_L, hr=HIP_R, expr='smug', puff=1.2)]),
    dict(n='Geniş: Azrail huzurda', c='Azrail’e buyurdu:', **HV, rays=0.8, a=[dict(AZ, hl=(-12, -110), hr=(12, -110), bl='down', br='down', tilt=14, expr='blink')]),
    dict(n='Yakın: başını kaldırır', c='“Ya Azrail, var,', eye=(0.0, 3.4, 61.6), at=(0.0, 9.0, 64.5), fov=36, rays=0.8,
         a=[dict(AZ, hl=(-12, -110), hr=(12, -110), bl='down', br='down', tilt=[(0, 14, 'hold'), (0.3, 14, 'fast'), (0.45, -5, 'hold')], expr=[(0, 'blink'), (0.4, 'neutral')])]),
    dict(n='Geniş: kollarını açar', c='o deli kavatın|gözüne görün;', **HV, rays=0.7,
         a=[dict(AZ, hl=snap(0.2, (-12, -110), (-58, -120)), hr=snap(0.2, (12, -110), (58, -120)), expr='neutral', up=[(0, 0.0, 'hold'), (0.2, 0.0, 'fast'), (0.35, 0.5, 'hold')])]),
    dict(n='Yakın: benzi sararır', c='benzini sarart,', **NEAR, focus=4, wash=(P.rgb('#efe6b8'), [(0, 0.0, 'lin'), (0.8, 0.45, 'hold')]),
         a=[dict(k='dumrul', pos=DK, hl=snap(0.2, HIP_L, (-20, -150)), hr=snap(0.2, HIP_R, (20, -150)), kl='open', kr='open', bl='down', br='down', expr=[(0, 'smug'), (0.2, 'fear')], sink=[(0, 0, 'hold'), (0.2, 0, 'fast'), (0.3, 6, 'hold')])]),
    dict(n='Geniş: Azrail süzülür', c='canını hırıldat, al.”', **HV, rays=0.6, hold=0.4,
         a=[dict(AZ, hl=(-58, -120), hr=(58, -120), expr='anger', up=[(0, 0.5, 'hold'), (0.25, 0.9, 'slow'), (0.9, -9.0, 'hold')], tilt=10)]),
]


# ----------------------------------------------------------------------------- zaman çizelgesi ve kare
def path(slug, ext):
    return f'{AUDIO}/{ORDER.index(slug) + 1:02d}-{slug}.{ext}'


_tl = {}


def timeline(slug):
    """Sesin harf zamanlamasından çekim sınırları (kare) ve altyazı başlangıçları."""
    if slug in _tl: return _tl[slug]
    shots = SCENES[slug]; d = json.load(open(path(slug, 'json'))); al = d['alignment']; st = al['character_start_times_seconds']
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
