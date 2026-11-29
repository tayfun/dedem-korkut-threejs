"""Birleştirme ve cila: üst üste bindirme, ışıma, huzme, disk bokeh, 35 mm bitiş. Zamanlama yardımcıları."""
import math
import numpy as np, cv2

F = np.float32


def over(dst, src):
    """Önceden çarpılmış RGBA'yı RGB'nin üstüne koyar."""
    return dst * (1 - src[..., 3:4]) + src[..., :3]


def premul(rgb, a):
    return np.dstack([rgb * a[..., None], a]).astype(F)


def lum(img):
    return img[..., 0] * 0.3 + img[..., 1] * 0.59 + img[..., 2] * 0.11


def blur(img, sigma):
    if sigma > 12:                                    # büyük bulanıklık küçültülmüş resimde yapılır
        k = int(sigma / 6); h, w = img.shape[:2]
        s = cv2.resize(img, (max(2, w // k), max(2, h // k)), interpolation=cv2.INTER_AREA)
        return cv2.resize(cv2.GaussianBlur(s, (0, 0), sigma / k), (w, h), interpolation=cv2.INTER_LINEAR)
    return cv2.GaussianBlur(img, (0, 0), sigma)


def screen(a, b):
    return 1 - (1 - np.clip(a, 0, 1)) * (1 - np.clip(b, 0, 1))


def disc(radius):
    r = int(math.ceil(radius)); y, x = np.mgrid[-r:r + 1, -r:r + 1]
    d = np.hypot(x, y); k = np.clip(radius + 0.5 - d, 0, 1) * (1 + 0.25 * smoothstep((d - radius * 0.7) / (radius * 0.3)))
    return (k / k.sum()).astype(F)


def smoothstep(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)


def bokeh(rgba, radius=7.8):
    return cv2.filter2D(rgba, -1, disc(radius), borderType=cv2.BORDER_REFLECT_101)


def finish(img, seed=0, hal=0.2, vig=0.12, grain=0.0, tint=(1.0, 0.93, 0.8), ca=0.0012, lift=0.012):
    """35 mm bitiş: çok ölçekli parlak ışıma, köşe renk sapması ve kararma, siyah kaldırma + tanh omuz, isteğe bağlı gren."""
    h, w = img.shape[:2]
    L = lum(img); hi = (np.clip(L - 0.72, 0, None) / 0.28)[..., None] * img
    glow = sum(blur(hi, s) * k for s, k in ((6.5, 0.5), (24, 0.3), (72, 0.2))) * np.asarray(tint, F)
    img = img + hal * glow * (1 - np.clip(img, 0, 1) * 0.6)
    if ca:
        M = lambda k: np.array([[k, 0, (1 - k) * w / 2], [0, k, (1 - k) * h / 2]], F)
        img = np.dstack([cv2.warpAffine(img[..., 0], M(1 + ca), (w, h), borderMode=cv2.BORDER_REFLECT_101), img[..., 1],
                         cv2.warpAffine(img[..., 2], M(1 - ca), (w, h), borderMode=cv2.BORDER_REFLECT_101)])
    ys, xs = np.mgrid[0:h, 0:w].astype(F)
    r2 = ((xs - w / 2) / (w / 2)) ** 2 * 0.55 + ((ys - h / 2) / (h / 2)) ** 2 * 0.75
    img = img * (1 - vig * r2 ** 1.3)[..., None]
    img = lift + (1 - lift) * img
    knee, ceil = 0.80, 0.965
    img = np.where(img > knee, knee + (ceil - knee) * np.tanh((img - knee) / (ceil - knee)), img)
    if grain:
        rng = np.random.default_rng(seed); L = lum(img)
        env = np.clip(1.12 - 0.95 * np.clip(L, 0, 1) ** 1.55, 0.12, 1.12)
        img = img + (cv2.GaussianBlur(rng.standard_normal((h, w)).astype(F), (0, 0), 0.7) * grain * env)[..., None]
    return np.clip(img, 0, 1)


def to8(img):
    return (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)


def save(path, img, q=93):
    cv2.imwrite(path, cv2.cvtColor(to8(img), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, q])


# ----------------------------------------------------------------------------- zamanlama: yumuşak yazılım geçişi yok; çizimler ikişer üçer karede değişir
def on(f, step=2):
    """Çizim numarası: kare ikişerli/üçerli tutulur."""
    return f // step


def keyed(d, keys, fast=2.4, arc=0.0):
    """Anahtar pozlar arası aralama. keys: [(çizim no, değer, 'hold'|'slow'|'fast'|'lin'), ...]; değer sayı ya da dizi.
    'fast' çıkışta hızlı (sona yığar), 'slow' çıkışta yavaş; 'hold' bir sonraki anahtara dek tutar.
    fast: kişinin temposu (büyükse çabuk oturur). arc: iki boyutlu değerlerde yol düz değil, yukarı bombeli bir kavis çizer."""
    if d <= keys[0][0]: return np.asarray(keys[0][1], np.float64)
    for (d0, v0, m), (d1, v1, _) in zip(keys, keys[1:]):
        if d0 <= d < d1:
            if m == 'hold': return np.asarray(v0, np.float64)
            t = (d - d0) / (d1 - d0)
            t = {'slow': t * t, 'fast': 1 - (1 - t) ** fast, 'lin': t}.get(m, t)
            a, b = np.asarray(v0, np.float64), np.asarray(v1, np.float64)
            out = a * (1 - t) + b * t
            if arc and a.shape == (2,):
                dv = b - a; n = np.array([-dv[1], dv[0]])
                if n[1] > 0: n = -n                                    # ekranda yukarı doğru bombe
                out = out + n * arc * np.sin(np.pi * t)
            return out
    return np.asarray(keys[-1][1], np.float64)
