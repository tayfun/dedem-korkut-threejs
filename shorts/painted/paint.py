"""Guaj motoru: gürültü, kıl izli fırça darbeleri, etiketle kesilen yeniden boyama, kâğıt dişi.
Renkler ekran uzayında float32 RGB (0..1). Her şey tohumludur; aynı tohum aynı resmi verir."""
import math
import numpy as np, cv2

F = np.float32


def rgb(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], F) / 255


def mix(a, b, t):
    return a + (b - a) * t


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def ramp(t, stops):
    """t (0..1 dizisi) → renk; stops: [(konum, renk), ...] artan konumla."""
    t = np.asarray(t, F)
    out = np.zeros(t.shape + (3,), F) + stops[0][1]
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        k = smooth((t - p0) / max(1e-6, p1 - p0))[..., None]
        out = np.where((t >= p0)[..., None], mix(c0, c1, k), out)
    return out


def noise(h, w, scale, seed):
    """Bikübik büyütülmüş Gauss gürültüsü; scale = (sx, sy) piksel."""
    sx, sy = (scale, scale) if np.isscalar(scale) else scale
    rng = np.random.default_rng(seed)
    g = rng.standard_normal((int(h / sy) + 4, int(w / sx) + 4)).astype(F)
    up = cv2.resize(g, (int((g.shape[1]) * sx), int((g.shape[0]) * sy)), interpolation=cv2.INTER_CUBIC)
    oy, ox = int(sy * 1.5), int(sx * 1.5)
    return up[oy:oy + h, ox:ox + w]


def fbm(h, w, seed, scales=((72, 68), (26, 29), (10.5, 9.5), (4.5, 4.8)), gain=0.55):
    """Çok oktavlı, sıfır ortalamalı, birim varyanslı gürültü."""
    out = np.zeros((h, w), F); a = 1.0
    for i, s in enumerate(scales):
        out += a * noise(h, w, s, seed * 131 + i); a *= gain
    return (out - out.mean()) / (out.std() + 1e-6)


def mottle(img, seed, amt=0.035):
    """Düz dolguyu kıran guaj alacası (izotropik)."""
    h, w = img.shape[:2]
    return img * (1 + amt * fbm(h, w, seed))[..., None]


def tooth(img, seed, amt=0.018):
    """Soğuk pres kâğıt dişi: ince, izotropik."""
    h, w = img.shape[:2]
    n = noise(h, w, 1.6, seed) * 0.6 + noise(h, w, 3.4, seed + 1) * 0.4
    return img * (1 + amt * n)[..., None]


def flow(field, sigma=6.0):
    """Bir yükseklik/ışıklılık alanının eş yükselti yönü (radyan): darbeler biçimi izlesin diye."""
    g = cv2.GaussianBlur(field.astype(F), (0, 0), sigma)
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    return np.arctan2(gx, -gy)


def strokes(img, n, seed, color, length=(40, 110), width=(8, 20), angle=0.0, ajit=0.25, mask=None, lab=None, op=(0.55, 0.95),
            jit=0.035, bend=0.12, dry=0.55, region=None, tint=None):
    """Kıl izli düz fırça darbeleri. color: RGB | (h,w,3) kılavuz resim (darbe rengini merkezinden alır) | fn(x, y).
    angle: radyan ya da (h,w) alan. mask: yerleştirme olasılığı (h,w). lab: etiket haritası; darbe kendi etiketinin dışına taşmaz."""
    h, w = img.shape[:2]
    rng = np.random.default_rng(seed)
    guide = color.copy() if isinstance(color, np.ndarray) and color.ndim == 3 else None
    x0, y0, x1, y1 = region or (0, 0, w, h)
    k = tries = 0
    while k < n and tries < n * 40:
        tries += 1
        cx, cy = rng.uniform(x0, x1), rng.uniform(y0, y1)
        ix, iy = min(w - 1, int(cx)), min(h - 1, int(cy))
        if mask is not None and rng.random() > mask[iy, ix]: continue
        k += 1
        L = rng.uniform(*length); Wd = rng.uniform(*width)
        a = (float(angle[iy, ix]) if isinstance(angle, np.ndarray) else angle) + rng.normal(0, ajit)
        ux, uy = math.cos(a), math.sin(a)
        b = rng.uniform(-bend, bend)
        pad = Wd * 0.5 + abs(b) * L * 0.5 + 2
        hx = abs(ux) * L / 2 + abs(uy) * pad + 2; hy = abs(uy) * L / 2 + abs(ux) * pad + 2
        xa, xb = max(0, int(cx - hx)), min(w, int(cx + hx) + 1); ya, yb = max(0, int(cy - hy)), min(h, int(cy + hy) + 1)
        if xb <= xa or yb <= ya: continue
        X = np.arange(xa, xb, dtype=F) - cx; Y = (np.arange(ya, yb, dtype=F) - cy)[:, None]
        al = (X * ux + Y * uy) / L + 0.5
        q = ((-X * uy + Y * ux) - b * L * (4 * (al - 0.5) ** 2 - 1) * 0.5) / Wd + 0.5
        nb = max(5, int(Wd / 2.2))
        prof = rng.uniform(0.5, 1.0, nb + 2).astype(F)
        br = prof[np.clip((q * nb).astype(np.int32), 0, nb + 1)]
        A = np.clip((0.5 - np.abs(q - 0.5)) * Wd + 0.5, 0, 1)
        A *= np.clip((al + br * 0.05) * L * 0.6, 0, 1) * np.clip((1 - al + (br - 0.75) * 0.25) * L * 0.25, 0, 1)
        A *= np.clip(1 - np.maximum(al - dry, 0) / (1 - dry + 1e-6) * (1.25 - br) * 2.2, 0, 1)        # kuru fırça: sona doğru kıllar ayrılır
        if lab is not None: A *= (lab[ya:yb, xa:xb] == lab[iy, ix])
        col = guide[iy, ix] if guide is not None else (color(cx, cy) if callable(color) else color)
        col = np.asarray(col, F) * (1 + rng.normal(0, jit)) + rng.normal(0, jit * 0.5, 3).astype(F)
        if tint is not None: col = col * tint
        A = (A * rng.uniform(*op))[..., None]
        img[ya:yb, xa:xb] = img[ya:yb, xa:xb] * (1 - A) + (col * (1 + (br - 0.75) * 0.10)[..., None]) * A
    return img


def repaint(guide, seed, lab=None, angle=0.0, passes=((0.9, (70, 160), (22, 40)), (1.6, (30, 80), (9, 18)), (1.2, (12, 34), (4, 8))), mask=None, jit=0.04, ajit=0.3):
    """Kılavuz resmi guajla yeniden boyar: iriden inceye darbeler, renk kılavuzdan, kenar etiketten.
    passes: (yoğunluk [darbe / 1000 px²], uzunluk, genişlik)."""
    h, w = guide.shape[:2]
    out = guide.copy()
    for i, (dens, ln, wd) in enumerate(passes):
        n = int(dens * h * w / 1000 / (0.5 * (ln[0] + ln[1]) * 0.5 * (wd[0] + wd[1]) / 1000) * 0.55)
        strokes(out, n, seed * 17 + i, guide, ln, wd, angle, ajit, mask, lab, jit=jit)
    return out


def hash2(ix, iy, seed):
    """Tam sayı kafes noktası → [0,1) (dünya uzayında, çözünürlükten bağımsız gürültü için)."""
    h = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + seed * 2147483647) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFFFF).astype(F) / F(0x1000000)


def vnoise(x, y, seed):
    """Dünya koordinatında değer gürültüsü, [-1, 1]."""
    ix, iy = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    fx, fy = (x - ix).astype(F), (y - iy).astype(F)
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b, c, d = hash2(ix, iy, seed), hash2(ix + 1, iy, seed), hash2(ix, iy + 1, seed), hash2(ix + 1, iy + 1, seed)
    return ((a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy) * 2 - 1


def wfbm(x, y, seed, octaves=4, gain=0.55):
    out = 0; a = 1.0; f = 1.0
    for i in range(octaves):
        out = out + a * vnoise(x * f, y * f, seed + i * 17); a *= gain; f *= 2.1
    return out


def crevice_w(x, y, seed, warp=0.3):
    """Dünya koordinatında (hücre birimi) çatlak ağı: (d2 - d1, hücre tonu [0,1), hücre kimliği). Hangi çözünürlükte örneklenirse örneklensin aynı desen."""
    x = x + warp * vnoise(x * 0.8, y * 0.8, seed + 5); y = y + warp * vnoise(x * 0.8 + 9, y * 0.8, seed + 6)
    cx, cy = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    d1 = np.full(x.shape, 9.0, F); d2 = np.full(x.shape, 9.0, F); tone = np.zeros(x.shape, F); idn = np.zeros(x.shape, np.int64)
    for oy in (-1, 0, 1):
        for ox in (-1, 0, 1):
            ax, ay = cx + ox, cy + oy
            d = np.hypot(ax + 0.06 + 0.88 * hash2(ax, ay, seed) - x, ay + 0.06 + 0.88 * hash2(ax, ay, seed + 1) - y).astype(F)
            nearer = d < d1
            d2 = np.where(nearer, d1, np.minimum(d2, d)); tone = np.where(nearer, hash2(ax, ay, seed + 2), tone); idn = np.where(nearer, ay * 100003 + ax, idn); d1 = np.where(nearer, d, d1)
    return d2 - d1, tone, idn


def crevice(h, w, cell, seed, warp=0.35):
    """Düzensiz çatlak ağı: sarsılmış tohumlu Voronoi'de ikinci en yakın eksi en yakın uzaklık (hücre biriminde) ve hücre kimliği."""
    rng = np.random.default_rng(seed)
    gy, gx = int(h / cell) + 3, int(w / cell) + 3
    jx = rng.uniform(0.15, 0.85, (gy, gx)).astype(F); jy = rng.uniform(0.15, 0.85, (gy, gx)).astype(F)
    X = (np.arange(w, dtype=F)[None, :] + warp * cell * noise(h, w, cell * 1.3, seed + 5)) / cell + 1
    Y = (np.arange(h, dtype=F)[:, None] + warp * cell * noise(h, w, cell * 1.3, seed + 6)) / cell + 1
    cx, cy = np.floor(X).astype(np.int32), np.floor(Y).astype(np.int32)
    d1 = np.full((h, w), 9.0, F); d2 = np.full((h, w), 9.0, F); idn = np.zeros((h, w), np.int32)
    for oy in (-1, 0, 1):
        for ox in (-1, 0, 1):
            ax, ay = np.clip(cx + ox, 0, gx - 1), np.clip(cy + oy, 0, gy - 1)
            d = np.hypot(ax + jx[ay, ax] - X, ay + jy[ay, ax] - Y)
            nearer = d < d1
            d2 = np.where(nearer, d1, np.minimum(d2, d)); idn = np.where(nearer, ay * gx + ax, idn); d1 = np.where(nearer, d, d1)
    return d2 - d1, idn
