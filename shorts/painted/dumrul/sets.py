"""Deli Dumrul — mekân: kuru çayın üstündeki taş köprü. Metre cinsinden kurulur, tek güneşle aydınlanır.
Dünya: çay yatağı z=0, |x|<3.4; yamaçlar 2.4 m yükselir; köprü y=10..10.8 arasında, üstü z=3.9, kemer yarıçapı 2.6.
Güneş köprünün ardında, sağ yukarıda: ön yüz gölgede, kemerden geçen ışık yatağa düşer."""
import math, os
import numpy as np, cv2
from .. import paint as P, comp as C
from ..paint import rgb, mix, smooth, F
from ..cam import Camera3D

W, H = 1080, 1920
SUN = np.array([-0.30, -0.62, -0.72]); SUN /= np.linalg.norm(SUN)
BED, BANK, TOP, RAD, Y0, Y1, HALF = 3.4, 6.0, 3.9, 2.6, 10.0, 12.4, 9.0
BH = TOP                 # yamaçların yüksekliği: köprünün üstü iki yakayla aynı düzlükte
CACHE = 'shorts/out/cache'

SKY = [(0.0, rgb('#5f95c6')), (0.45, rgb('#8fbbd6')), (0.8, rgb('#c9dccf')), (1.0, rgb('#f0e2bd'))]
CLOUD = [rgb('#7f7da6'), rgb('#a99bb8'), rgb('#e6cdbd'), rgb('#fff3da')]          # derin, gölge, yarım, ışık
MUD, MUD_D, CRACK = rgb('#dcc49c'), rgb('#c9ad86'), rgb('#74584f')
SHADOW = rgb('#8a7b97')                                                         # yerdeki gölge: mor, gri değil
EARTH, EARTH_D, GRASS, GRASS_D = rgb('#d6b47e'), rgb('#b08f66'), rgb('#cdb663'), rgb('#7a7a4c')
STONE = [rgb('#7c7696'), rgb('#6a6689'), rgb('#8a8199'), rgb('#77708a'), rgb('#8f8a9f')]      # gölgedeki taşlar
STONE_LIT, SOFFIT = rgb('#ecd7b4'), rgb('#474261')


_mem = {}


def cached(name, fn):
    """Boyanan doku bir kez diske, bir kez de işlemin belleğine yazılır."""
    if name in _mem: return _mem[name]
    os.makedirs(CACHE, exist_ok=True)
    p = f'{CACHE}/{name}.npy'
    if os.path.exists(p): a = np.load(p).astype(F)
    else: a = fn(); np.save(p, a.astype(np.float16))
    _mem[name] = a; return a


def part(name, tex, lo=None, hi=None):
    """Dokunun bir şeridi dışındaki satırları boşaltılmış kopyası (bellekte tutulur)."""
    if name not in _mem:
        t = tex.copy()
        if lo is not None: t[:lo] = 0
        if hi is not None: t[hi:] = 0
        _mem[name] = t
    return _mem[name]


def in_shadow(x, y, z=0.0):
    """Dünya noktası köprünün gölgesinde mi? Işın güneşe doğru geri izlenir, köprü gövdesine çarparsa gölgedir."""
    x, y = np.asarray(x, np.float64), np.asarray(y, np.float64)
    out = np.zeros(np.broadcast(x, y).shape, bool)
    for yw in (Y0, Y1):
        t = (y - yw) / SUN[1]
        qx, qz = x - t * SUN[0], z - t * SUN[2]
        out |= (t > 0) & (np.abs(qx) < HALF) & (qz < TOP) & ~((qx * qx + qz * qz < RAD * RAD) & (qz > 0))
    return out


# ----------------------------------------------------------------------------- gök ve bulutlar
def cumulus(h, w, x, y, k, seed):
    """Küme bulut: lobların yükseklik alanı, tek güneşten dört tonlu ışık, düzçe ve gölgeli taban. Döner: RGBA (önceden çarpılmış)."""
    rng = np.random.default_rng(seed)
    lobes = [(x + i * 62 * k + rng.normal(0, 10) * k, y - rng.uniform(0, 26) * k, rng.uniform(58, 86) * k) for i in range(-3, 4)]
    for _ in range(26):
        bx, by, br = lobes[rng.integers(0, 7)]
        a = rng.uniform(-2.9, -0.25); r = rng.uniform(26, 60) * k
        lobes.append((bx + math.cos(a) * br * 0.9, by + math.sin(a) * br * 0.9 * rng.uniform(0.8, 1.5), r))
    Y, X = np.mgrid[0:h, 0:w].astype(F)
    Hc = np.zeros((h, w), F)
    for cx, cy, r in lobes: Hc = np.maximum(Hc, np.sqrt(np.maximum(r * r - (X - cx) ** 2 - (Y - cy) ** 2, 0)))
    base = y + 34 * k + 10 * k * P.noise(h, w, (90, 40), seed + 3)
    a = smooth(Hc / (5 * k + 2)) * smooth((base - Y) / (34 * k))                      # taban yumuşar, kenar kaybolur
    g = cv2.GaussianBlur(Hc, (0, 0), 9 * k + 2)
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3) / 8 * 0.5; gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3) / 8 * 0.5
    lam = (-gx * 0.40 + gy * 0.75 + 0.60) / np.sqrt(gx * gx + gy * gy + 1)          # güneş yukarıda, biraz sağda
    lam = lam - 0.75 * smooth((Y - (base - 95 * k)) / (95 * k)) + 0.06 * P.fbm(h, w, seed + 9, ((50, 40), (16, 14)))
    band = (lam > -0.05).astype(np.int32) + (lam > 0.2) + (lam > 0.42)
    col = np.zeros((h, w, 3), F)
    for i in range(4): col[band == i] = CLOUD[i]
    col = mix(cv2.GaussianBlur(col, (0, 0), 5 * k + 2), col, 0.3)
    ok = a > 0.02
    out = P.strokes(col.copy(), int(ok.sum() / 240), seed + 1, col, (22 * k + 8, 60 * k + 12), (9 * k + 3, 20 * k + 5), P.flow(Hc + 40 * a, 5), 0.5, ok.astype(F), band, jit=0.02)
    out = P.strokes(out, int(ok.sum() / 500), seed + 2, col, (10, 26), (4, 8), P.flow(Hc, 3), 0.6, ok.astype(F), None, op=(0.4, 0.8), jit=0.03)
    return C.premul(out, a)


def sky():
    """Gök, uzak sırtlar, bulutlar; kareden büyük boyanır (kamera oynayınca kaydırılır). Ufuk çizgisi resimde y=HOR."""
    def make():
        h, w = H + 400, W + 400
        Y, X = np.mgrid[0:h, 0:w].astype(F)
        g = P.ramp((Y / HOR_P) + 0.0 * X, SKY)
        g = P.strokes(g.copy(), 2600, 11, g, (120, 300), (26, 60), 0.05, 0.12, None, None, op=(0.35, 0.7), jit=0.012)
        for x, y, k, sd in ((330, 560, 1.75, 5), (1210, 380, 1.25, 8), (1010, 1010, 0.8, 13), (160, 1090, 0.62, 21), (690, 1190, 0.42, 34)):
            g = C.over(g, cumulus(h, w, x, y, k, sd))
        # uzak sıradağlar: hava perspektifiyle soluk mavi; yakın sırtlar sıcak
        for i, (y0, amp, c0, c1, sd) in enumerate(((HOR_P - 150, 70, '#9fb3cc', '#b3c2d2', 41), (HOR_P - 86, 46, '#a9aaba', '#c2b9b3', 42), (HOR_P - 40, 26, '#b7a987', '#cdbb8e', 43))):
            ridge = y0 + amp * P.noise(1, w, (260 - i * 60, 1), sd)[0] + amp * 0.35 * P.noise(1, w, (60, 1), sd + 7)[0]
            m = smooth((Y - ridge[None, :]) / 2.5)
            col = mix(rgb(c0), rgb(c1), smooth((Y - ridge[None, :]) / 120)[..., None])
            lit = P.noise(h, w, (90, 30), sd + 3)[..., None] * 0.03 + 1
            layer = P.strokes((col * lit).astype(F), 1500, sd + 1, (col * lit).astype(F), (40, 110), (9, 22), 0.5 - i * 0.12, 0.35, (m > 0.5).astype(F), None, jit=0.03, region=(0, int(y0 - amp * 2), w, HOR_P + 40))
            g = g * (1 - m[..., None]) + layer * m[..., None]
        return P.tooth(g, 3)
    return cached('kopru-sky-v5', make)


HOR_P = 1420          # gök resminde ufkun satırı


# ----------------------------------------------------------------------------- düzlemler (UV dokuları)
def bed_tex(ya, yb, ppm, name):
    """Çatlamış balçık (y=ya..yb arası şerit): her kil pulu ayrı tonda, kenarı kıvrık; iri çatlakların içinde kılcal çatlaklar.
    Desen dünya koordinatında üretilir: yakın şerit yüksek çözünürlükte boyanır, uzak şeritle dikişsiz birleşir.
    Köprünün gölgesi ve kemerden düşen ışık güneşten hesaplanır."""
    def make():
        h, w = int((yb - ya) * ppm), int(2 * BED * ppm)
        V, U = np.mgrid[0:h, 0:w].astype(np.float64)
        x, y = U / ppm - BED, V / ppm + ya
        d, tone, idn = P.crevice_w(x / 0.36, y / 0.36, 5, 0.42)
        d3, _, _ = P.crevice_w(x / 0.085, y / 0.085, 15, 0.4)
        big = P.wfbm(x / 2.2, y / 2.2, 7).astype(F)
        base = mix(MUD_D, MUD, smooth(0.5 + 0.4 * big)[..., None]) * (1 + (tone - 0.5) * 0.13)[..., None]
        base = base * (0.90 + 0.12 * smooth(d / 0.45))[..., None]                 # pulun kenarı kıvrılıp gölgelenir
        base = mix(base, rgb('#b9a66e'), (smooth(P.wfbm(x / 0.9, y / 0.9, 19).astype(F) - 0.45) * 0.5)[..., None])      # kurumuş yosun lekeleri
        sh = C.blur(in_shadow(x, y).astype(F), max(0.8, ppm / 40))[..., None]
        shc = SHADOW / MUD * 0.97
        lit = (base * (1 - sh) + base * shc * sh).astype(F)
        k = ppm / 48
        lab = (idn % 2147483647).astype(np.int32)
        out = P.strokes(lit.copy(), int(h * w / (520 * k * k)), 8, lit, (16 * k, 44 * k), (6 * k, 13 * k), 1.571, 0.6, None, lab, jit=0.03)
        if k > 2: out = P.strokes(out, int(h * w / (900 * k)), 9, lit, (10 * k, 30 * k), (2.5 * k, 5 * k), 1.571, 0.9, None, lab, op=(0.3, 0.7), jit=0.04)
        hair = (1 - smooth(d3 / 0.07)) * 0.35 * smooth((d - 0.05) / 0.3)
        crack = np.maximum((1 - smooth(d / (0.028 + 0.03 * smooth(0.5 + big)))) * 0.85, hair)[..., None]
        ck = mix(CRACK, CRACK * shc, sh)
        out = out * (1 - crack) + ck * crack
        return C.premul(P.tooth(out, 4), np.ones((h, w), F))
    return cached(name, make)


def slope_tex(side, ppm=44):
    """Yamaç: toprak, aşağı akan fırça izleri, kuru ot öbekleri, taşlar. side=-1 sol, +1 sağ."""
    def make():
        L = math.hypot(BANK - BED, BH)
        h, w = int(66 * ppm), int(L * ppm)
        V, U = np.mgrid[0:h, 0:w].astype(F)
        up = (U / w) if side > 0 else (1 - U / w)                              # 0 dipte, 1 tepede
        lit = 0.80 if side > 0 else 1.0                                        # sağ yamaç güneşe yan durur
        g = mix(EARTH_D, EARTH, smooth(0.45 + 0.4 * P.fbm(h, w, 20 + side))[..., None]) * lit
        grass = smooth((up - 0.62 + 0.18 * P.fbm(h, w, 23 + side, ((60, 60), (20, 20)))) / 0.2)[..., None]
        g = mix(g, mix(GRASS_D, GRASS, smooth(0.5 + 0.4 * P.fbm(h, w, 24 + side))[..., None]) * lit, grass)
        x = (BED + (BANK - BED) * up) * side; y = V / ppm - 6
        sh = cv2.GaussianBlur(in_shadow(x, y, BH * up).astype(F), (0, 0), 1.5)[..., None]
        g = g * (1 - sh) + g * (SHADOW / MUD) * sh
        out = P.strokes(g.copy(), int(h * w / 700), 25 + side, g, (26, 70), (8, 18), 0.0, 0.35, None, None, jit=0.045)
        out = P.strokes(out, int(h * w / 500), 26 + side, g, (12, 30), (3, 6), 0.0, 0.5, grass[..., 0], None, jit=0.07)
        rng = np.random.default_rng(27 + side)
        for _ in range(140):                                                    # taşlar: her biri ayrı
            cx, cy, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(4, 13)
            pts = np.array([[cx + math.cos(a) * r * rng.uniform(0.7, 1.2), cy + math.sin(a) * r * rng.uniform(0.9, 1.6)] for a in np.linspace(0, 6.28, 8)[:-1]], np.int32)
            c = STONE_LIT * rng.uniform(0.72, 0.98) * lit
            if in_shadow(np.float32((BED + (BANK - BED) * (cx / w if side > 0 else 1 - cx / w)) * side), np.float32(cy / ppm - 6)): c = c * (SHADOW / MUD)
            cv2.fillPoly(out, [pts], c.tolist(), cv2.LINE_AA)
            cv2.fillPoly(out, [pts + [0, int(r * 0.5)]], (c * 0.74).tolist(), cv2.LINE_AA); cv2.fillPoly(out, [(pts - [0, 1])], c.tolist(), cv2.LINE_AA)
        return C.premul(P.tooth(out, 5), np.ones((h, w), F))
    return cached(f'kopru-slope{side}-v4', make), ppm


def wall_tex(ppm=260):
    """Köprünün ön yüzü: sıra sıra, her biri ayrı renkte kesme taş; kemer taşları ışınsal. Ön yüz gölgededir; yatağın yansıttığı sıcak ışık alttan vurur."""
    def make():
        h, w = int(TOP * ppm), int(2 * HALF * ppm)
        rng = np.random.default_rng(31)
        lab = np.zeros((h, w), np.int32); guide = np.zeros((h, w, 3), F); n = 1
        V, U = np.mgrid[0:h, 0:w].astype(F)
        x0, z0 = U / ppm - HALF, TOP - V / ppm
        x = x0 + 0.014 * P.noise(h, w, 60, 61) + 0.006 * P.noise(h, w, 16, 62)    # taş kenarları cetvelle çizilmiş gibi durmasın
        z = z0 + 0.014 * P.noise(h, w, 60, 63) + 0.006 * P.noise(h, w, 16, 64)
        rr = np.hypot(x, z)
        bounce = smooth(1 - z0 / 2.6)[..., None]                                 # alttan gelen sıcak yansıma
        y = 0.0
        while y < TOP:
            ch = rng.uniform(0.30, 0.46) if y > 0.24 else 0.24                    # en üstte korkuluk sırası
            xx = -HALF - rng.uniform(0, 0.5)
            while xx < HALF:
                bw = rng.uniform(0.5, 1.15)
                m = (x >= xx + 0.012) & (x < xx + bw - 0.012) & ((TOP - z) >= y + 0.012) & ((TOP - z) < y + ch - 0.012)
                lab[m] = n; guide[m] = mix(STONE[0], STONE[rng.integers(0, 5)], 0.6) * rng.uniform(0.94, 1.05) * (1.1 if y < 0.24 else 1.0); n += 1
                xx += bw
            y += ch
        ring = (rr >= RAD) & (rr < RAD + 0.5)                                    # kemer taşları
        ang = np.arctan2(z, x); k = np.floor(ang / (math.pi / 19)).astype(np.int32)
        gap = np.abs((ang / (math.pi / 19)) % 1 - 0.5) > 0.46
        tone = rng.uniform(0.92, 1.12, 40).astype(F)
        lab[ring] = 5000 + k[ring]; guide[ring] = (STONE[2] * 1.06)[None] * tone[np.clip(k[ring], 0, 39)][:, None]
        lab[ring & gap] = 0; lab[(rr >= RAD + 0.488) & (rr < RAD + 0.512)] = 0
        mortar = lab == 0
        guide[mortar] = rgb('#5b5576')
        guide = guide * (1 + 0.05 * P.fbm(h, w, 32)[..., None])
        guide = mix(guide, guide * rgb('#f3d2b0') / rgb('#9a90a8') , bounce * 0.42)
        streak = smooth(P.noise(h, w, (26, 240), 33) - 0.3)[..., None] * smooth(1 - (TOP - z) / 2.2)[..., None]      # üstten süzülen yağmur izi
        guide = guide * (1 - 0.16 * streak)
        moss = (smooth(P.fbm(h, w, 34, ((70, 50), (22, 18))) - 0.55) * smooth(1 - z / 1.5))[..., None]
        guide = mix(guide, rgb('#6e7a58') * (0.9 + 0.2 * bounce), moss * 0.75)
        out = P.strokes(guide.copy(), int(h * w / 2700), 35, guide, (52, 120), (17, 34), 0.0, 0.35, (~mortar).astype(F), lab, jit=0.028)
        out = P.strokes(out, int(h * w / 7000), 36, guide, (20, 52), (5, 12), 0.2, 0.7, (~mortar).astype(F), lab, op=(0.3, 0.6), jit=0.035)
        edge = cv2.dilate(mortar.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=4).astype(F)[..., None] * (~mortar)[..., None]
        out = out * (1 - 0.10 * edge)                                            # taşın derze bakan kenarı koyulur
        rim = smooth(1 - (TOP - z) / 0.035)[..., None]                           # üst kenarda güneşin yaladığı ince ışık
        out = mix(out, STONE_LIT, rim * 0.95)
        a = ((np.hypot(x0, z0) >= RAD) | (z0 < 0)).astype(F)
        return C.premul(P.tooth(out, 6), cv2.GaussianBlur(a, (0, 0), 0.8))
    return cached('kopru-wall-v6', make), ppm


def soffit_tex(ppm=60):
    """Kemerin içi: arka ağız; koyu, serin. Arka ağzın dışı kemer karnı olarak görünür."""
    def make():
        h, w = int(TOP * ppm), int(2 * HALF * ppm)
        V, U = np.mgrid[0:h, 0:w].astype(F)
        x, z = U / ppm - HALF, TOP - V / ppm
        rr = np.hypot(x, z)
        g = mix(SOFFIT, SOFFIT * 1.5, smooth(1 - z / 2.4)[..., None]) * (1 + 0.06 * P.fbm(h, w, 51)[..., None])
        g = mix(g, rgb('#d9b98f'), (smooth((x + 0.4) / 2.6) * smooth(1 - z / 1.4))[..., None] * 0.35)       # sağdan giren güneşin karna vuran yansıması
        out = P.strokes(g.copy(), int(h * w / 300), 52, g, (14, 34), (5, 10), np.arctan2(x, z).astype(F), 0.3, None, None, jit=0.06)
        return C.premul(out, cv2.GaussianBlur((rr >= RAD - 0.02).astype(F), (0, 0), 0.6))
    return cached('kopru-soffit-v3', make), ppm


def deck_tex(ppm=200):
    """Köprünün üstü: güneş alan, aşınmış kaldırım taşları."""
    def make():
        h, w = int((Y1 - Y0) * ppm), int(2 * HALF * ppm)
        V, U = np.mgrid[0:h, 0:w].astype(np.float64)
        x, y = U / ppm - HALF, V / ppm + Y0
        d, tone, idn = P.crevice_w(x / 0.3, y / 0.3, 71, 0.3)
        g = mix(rgb('#cdb596'), rgb('#e9d6b2'), smooth(0.5 + 0.4 * P.wfbm(x / 1.5, y / 1.5, 72).astype(F))[..., None]) * (1 + (tone - 0.5) * 0.16)[..., None]
        g = (g * (0.9 + 0.12 * smooth(d / 0.4))[..., None]).astype(F)
        edge = smooth(1 - np.minimum(y - Y0, Y1 - y) / 0.22)[..., None]           # iki kenarda korkuluk taşı: biraz koyu
        g = g * (1 - 0.14 * edge)
        out = P.strokes(g.copy(), int(h * w / 2600), 73, g, (40, 100), (14, 28), 0.0, 0.5, None, (idn % 2147483647).astype(np.int32), jit=0.03)
        crack = (1 - smooth(d / 0.05))[..., None] * 0.8
        out = out * (1 - crack) + rgb('#8a7468') * crack
        return C.premul(P.tooth(out, 7), np.ones((h, w), F))
    return cached('kopru-deck-v1', make), ppm


def top_tex(side, ppm=14):
    """Yakanın üstü: kuru bozkır otu, köprüye inen toprak yol. side=-1 sol, +1 sağ; u dışa doğru artar."""
    def make():
        h, w = int(150 * ppm), int(70 * ppm)
        V, U = np.mgrid[0:h, 0:w].astype(np.float64)
        x, y = (BANK + U / ppm) * side, V / ppm - 30
        g = mix(GRASS_D, GRASS, smooth(0.5 + 0.45 * P.wfbm(x / 9, y / 9, 81 + side).astype(F))[..., None])
        g = mix(g, EARTH, (smooth(P.wfbm(x / 3, y / 3, 83 + side).astype(F) - 0.2) * 0.6)[..., None])
        mid = (Y0 + Y1) / 2 + 1.2 * P.vnoise(x / 14, y * 0 + 3.0, 85)
        road = smooth(1 - (np.abs(y - mid) - 1.0) / 0.9)[..., None]
        g = mix(g, rgb('#dcc49c') * (1 + 0.05 * P.wfbm(x / 1.2, y / 1.2, 86).astype(F))[..., None], road)
        g = g.astype(F)
        out = P.strokes(g.copy(), int(h * w / 110), 87 + side, g, (8, 22), (3, 7), 1.571, 0.5, None, None, jit=0.05)
        out = P.strokes(out, int(h * w / 200), 88 + side, g * 1.08, (5, 12), (1.5, 3), 1.4, 0.4, (1 - road[..., 0]).astype(F), None, op=(0.4, 0.8), jit=0.08)
        return C.premul(P.tooth(out, 8), np.ones((h, w), F))
    return cached(f'kopru-top{side}-v1', make), ppm


def yurt_tex(seed=0, band='#b5382f', ppm=110):
    """Otağ: keçe gövde ve kubbe, işlemeli kuşak, kapı. Güneş arkada sağda: sol yan mor gölgede, sağ kenar ışıkta. Taban ortası dokunun alt ortasıdır."""
    def make():
        w, h = int(5.6 * ppm), int(3.7 * ppm)
        Y, X = np.mgrid[0:h, 0:w].astype(F)
        x, z = (X - w / 2) / ppm, (h - Y) / ppm
        wall = (np.abs(x) < 2.5 + 0.02 * P.noise(h, w, 30, seed + 1)) & (z < 1.7)
        dome_h = 1.7 + 1.75 * np.sqrt(np.clip(1 - (x / 2.62) ** 2, 0, 1)) ** 1.25
        dome = (z >= 1.7) & (z < dome_h) & (np.abs(x) < 2.62)
        a = (wall | dome).astype(F)
        lit_ = smooth((x + 1.4) / 2.6)[..., None]
        felt, felt_s = rgb('#f6ead0'), rgb('#b9a9b6')
        g = mix(felt_s, felt, lit_ * 0.85) * (1 + 0.05 * P.fbm(h, w, seed + 2)[..., None])
        g = mix(g, g * rgb('#f3d2b0') / rgb('#b9a8b0'), smooth(1 - z / 1.2)[..., None] * 0.3)                 # yerden sıcak yansıma
        bandm = ((z > 1.55) & (z < 1.95) & (np.abs(x) < 2.6))[..., None]
        g = np.where(bandm, mix(rgb(band) * 0.62, rgb(band), lit_), g)
        zig = (np.abs(((x * 3.2) % 1) - 0.5) * 0.3 + 1.66 < z) & (z < 1.84) & bandm[..., 0]
        g[zig] = mix(rgb('#b98a45'), rgb('#e6bd62'), lit_[zig])
        door = (np.abs(x + 0.3) < 0.48) & (z < 1.5)
        g[door] = rgb('#3b3450'); frame = (np.abs(x + 0.3) < 0.58) & (z < 1.6) & ~door; g[frame] = mix(rgb(band) * 0.6, rgb(band), 0.5)
        ribs = (np.abs(((x / np.maximum(0.2, (dome_h - z + 0.4))) * 2.2) % 1 - 0.5) < 0.03) & dome
        g[ribs] *= 0.86
        lab = (bandm[..., 0].astype(np.int32) + door * 2 + frame * 3 + dome * 4)
        ang = np.where(dome, np.arctan2(1.2, -x * 1.2), 1.571).astype(F)
        out = P.strokes(g.astype(F).copy(), int(h * w / 420), seed + 3, g.astype(F), (18, 46), (6, 13), ang, 0.35, a, lab, jit=0.035)
        rim = smooth((x - 2.2) / 0.25)[..., None] * a[..., None]
        out = mix(out, rgb('#fff1d2'), rim * 0.8)
        cap = (np.hypot(x, (z - 3.45) * 2.4) < 0.42)
        out[cap] = rgb('#5a4648'); a = np.maximum(a, cap.astype(F))
        return C.premul(P.tooth(out, seed + 4), cv2.GaussianBlur(a, (0, 0), 0.7))
    return cached(f'yurt-{seed}-v3', make), ppm


OBA = [((-21.0, 27.0, TOP), 0, '#b5382f', 1.0), ((-13.5, 24.0, TOP), 1, '#3f6f8a', 1.15), ((-18.5, 19.5, TOP), 2, '#6c8a4a', 0.95), ((-8.5, 30.0, TOP), 3, '#b5382f', 0.9)]      # obanın otağları: sol yakada


def sprite(img, cam, tex, ppm, pos, k=1.0):
    """Boyalı levhayı dünyadaki yerine diker: taban ortası pos, ölçek kameradan."""
    xy, z = cam.project([pos])
    if z[0] < 0.5: return img
    sc = cam.f / z[0] / ppm * k; th, tw = tex.shape[:2]
    M = np.array([[sc, 0, xy[0][0] - tw / 2 * sc], [0, sc, xy[0][1] - th * sc]], F)
    if xy[0][0] + tw * sc < 0 or xy[0][0] - tw * sc > W: return img
    return C.over(img, np.clip(cv2.warpAffine(tex, M, (W, H), flags=cv2.INTER_AREA if sc < 1 else cv2.INTER_CUBIC, borderValue=0), 0, 1))


# ----------------------------------------------------------------------------- kare kurucu
BASE = dict(eye=(-2.5, -1.2, 1.35), target=(0.7, 10.4, 3.25), fov=58)
HAZE = (rgb('#d9dccb'), 14.0, 0.016)


def camera(eye=None, target=None, fov=None):
    return Camera3D(eye or BASE['eye'], target or BASE['target'], fov or BASE['fov'], W, H)


def sky_at(cam):
    """Gök resmini kameranın bakışına göre keser: ufuk çizgisi yerine oturur, yukarı bakınca gök yukarı kayar."""
    hy = cam.project([[cam.eye[0] + (cam.R[2][0]) * 1e6, cam.eye[1] + abs(cam.R[2][1]) * 1e6 + 1e6, cam.eye[2]]])[0][0][1]
    s = sky()
    k = cam.f / camera().f
    hh = int(H / k); ww = int(W / k)
    if HOR_P - hy / k < -300:                                   # dimdik yukarı bakış: yalnızca gök (ufkun üstü kareye yayılır)
        ox = int((s.shape[1] - ww) / 2)
        return cv2.resize(s[0:int(HOR_P - 190), ox:ox + ww], (W, H), interpolation=cv2.INTER_CUBIC)
    oy = int(np.clip(HOR_P - hy / k, 0, s.shape[0] - H / k))
    ox = int(np.clip(200 + (W - ww) / 2 + cam.R[2][0] * 260, 0, s.shape[1] - ww))
    crop = s[oy:oy + hh, ox:ox + ww]
    return cv2.resize(crop, (W, H), interpolation=cv2.INTER_CUBIC) if (hh, ww) != (H, W) else crop.copy()


def _blank():
    return np.zeros((H, W, 4), F)


def _on(dst, src):
    return dst * (1 - src[..., 3:4]) + src


_last = {}
WORLD = dict(oba=False)       # oba konduysa sol yakada otağlar durur


def layers(cam):
    """Kamera kıpırdamıyorsa katmanlar yeniden kurulmaz."""
    key = (tuple(np.round(cam.eye, 5)), tuple(np.round(cam.R.ravel(), 6)), round(cam.f, 3), WORLD['oba'])
    if _last.get('key') != key: _last['key'] = key; _last['val'] = _layers(cam)
    a, b, c = _last['val']
    return a.copy(), b.copy(), c.copy()


def _layers(cam):
    """Kareyi derinlik sırasıyla üç katmanda verir: (arka RGB, köprü gövdesi RGBA, ön RGBA).
    Köprünün üstündeki ve ardındaki oyuncular arka ile gövde arasına, yatağın ön yarısındakiler gövde ile ön arasına, en öndekiler hepsinin üstüne konur.
    Kamera köprünün üstündeyken her şey arka katmandadır."""
    (wt, wp), (st, sp_) = wall_tex(), soffit_tex()
    L = math.hypot(BANK - BED, BH); e = ((BANK - BED) / L, 0, BH / L)
    sl = [(slope_tex(-1), (-BANK, -6, BH), (e[0], 0, -e[2])), (slope_tex(1), (BED, -6, 0), e)]
    img = sky_at(cam)
    high = cam.eye[2] > TOP + 0.2
    img = C.over(img, cam.warp_plane(bed_tex(Y0, 70, 40, 'kopru-bedfar-v8'), (-BED, Y0, 0), (1, 0, 0), (0, 1, 0), 40, HAZE))
    for j, ((tx, pp), p0, e1) in enumerate(sl):
        img = C.over(img, cam.warp_plane(part(f'slope-far{j}', tx, lo=int((Y1 + 6) * pp)), p0, e1, (0, 1, 0), pp, HAZE))
    img = C.over(img, cam.warp_plane(st, (-HALF, Y1, TOP), (1, 0, 0), (0, 0, -1), sp_))
    body = cam.warp_plane(wt, (-HALF, Y0, TOP), (1, 0, 0), (0, 0, -1), wp)
    front = _blank()
    front = _on(front, cam.warp_plane(bed_tex(3.0, Y0 + 0.02, 300, 'kopru-bedmid-v8'), (-BED, 3.0, 0), (1, 0, 0), (0, 1, 0), 300))
    front = _on(front, cam.warp_plane(bed_tex(-1.5, 3.02, 600, 'kopru-bednear-v8'), (-BED, -1.5, 0), (1, 0, 0), (0, 1, 0), 600))
    for j, ((tx, pp), p0, e1) in enumerate(sl):
        front = _on(front, cam.warp_plane(part(f'slope-near{j}', tx, hi=int((Y0 + 6) * pp)), p0, e1, (0, 1, 0), pp))
    if not high: return img, body, front
    img = C.over(C.over(img, body), front)
    for side in (-1, 1):
        tx, pp = top_tex(side)
        img = C.over(img, cam.warp_plane(tx, (BANK * side, -30, TOP), (side, 0, 0), (0, 1, 0), pp, HAZE))
    dt, dp = deck_tex()
    img = C.over(img, cam.warp_plane(dt, (-HALF, Y0, TOP), (1, 0, 0), (0, 1, 0), dp))
    if WORLD['oba']:
        for pos, sd, band, kk in sorted(OBA, key=lambda o: -cam.project([o[0]])[1][0]):
            img = ground_shadow(img, cam, pos, 3.2 * kk, 2.3 * kk, 0.55)
            tx, pp = yurt_tex(sd, band); img = sprite(img, cam, tx, pp, pos, kk)
    return img, _blank(), _blank()


def plate(cam):
    a, b, c = layers(cam)
    return C.over(C.over(a, b), c)


def ground_shadow(img, cam, pos, hgt=1.9, r=0.42, amt=0.5):
    """Oyuncunun yere düşen gölgesi: güneşin yönünde uzanır, mor ve yumuşak kenarlıdır."""
    p = np.asarray(pos, np.float64); tip = p + np.array([SUN[0], SUN[1], 0]) * (hgt / -SUN[2]) * 0.8
    u = (tip - p) / (np.linalg.norm(tip - p) + 1e-9); n = np.array([-u[1], u[0], 0])
    ring = [p + n * r * math.cos(a) - u * r * abs(math.sin(a)) for a in np.linspace(0, math.pi, 7)] + [tip - n * r * 0.8 * math.cos(a) + u * r * abs(math.sin(a)) for a in np.linspace(0, math.pi, 7)]
    xy, z = cam.project(np.array(ring))
    if (z < 0.1).any(): return img
    m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.round(xy * 8).astype(np.int32)], 255, cv2.LINE_AA, 3)
    m = cv2.GaussianBlur(m.astype(F) / 255, (0, 0), 2.5)[..., None] * amt
    return img * (1 - m) + img * (SHADOW / MUD) * m
