"""Sel (cel) çizimi: 2x örneklenmiş PyCairo yüzeyi, Catmull-Rom eğriler, basınçla kalınlaşıp incelen mürekkep çizgisi, çizimden çizime titreme."""
import math
import numpy as np, cv2, cairo

F = np.float32
INK = (0.21, 0.13, 0.13)          # sıcak koyu çizgi; saf kara değil


def spl(pts, closed=False, seg=10):
    """Catmull-Rom eğrisi → sık nokta dizisi."""
    P = np.asarray(pts, np.float64)
    if len(P) < 3: return P
    Q = np.vstack([P[-1], P, P[:2]]) if closed else np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    t = np.linspace(0, 1, seg, endpoint=False)[:, None]
    out = []
    for i in range(len(Q) - 3):
        a, b, c, d = Q[i], Q[i + 1], Q[i + 2], Q[i + 3]
        out.append(0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
    out = np.vstack(out)
    return out if closed else np.vstack([out, P[-1]])


def boil(pts, amp, seed):
    """Yeniden çizim titremesi: denetim noktalarını çizim numarasına göre oynatır."""
    P = np.asarray(pts, np.float64)
    return P + np.random.default_rng(seed).normal(0, amp, P.shape)


def xf(pts, x=0, y=0, s=1.0, rot=0.0, flip=False, q=None):
    """Yerelden ekrana. q = (en, boy) çarpanı: ezilme ve uzama, döndürmeden önce gövdenin kendi ekseninde uygulanır."""
    P = np.asarray(pts, np.float64) * [(-1 if flip else 1), 1]
    if q is not None: P = P * q
    c, n = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return (P @ np.array([[c, n], [-n, c]])) * s + [x, y]


def noise1(t, seed, freq=6.0):
    rng = np.random.default_rng(seed)
    k = rng.standard_normal(int(freq) + 3)
    x = np.asarray(t) * freq
    i = np.floor(x).astype(int); f = x - i; f = f * f * (3 - 2 * f)
    return k[i] * (1 - f) + k[i + 1] * f


class Cel:
    """Bir karelik sel katmanı. Dolgu düz renktir; gölge tek ve sert kenarlıdır; çizgi kalem basıncıyla değişir."""

    def __init__(self, w, h, ss=2):
        self.w, self.h, self.ss = w, h, ss
        self.surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w * ss, h * ss)
        self.cx = cairo.Context(self.surf); self.cx.scale(ss, ss); self.cx.set_antialias(cairo.ANTIALIAS_BEST)
        self.tf = None           # (x, y, s, rot, flip): yerel birimlerden ekrana
        self.d = 0               # çizim numarası (titreme tohumu)
        self.wob = 0.0           # titreme genliği (yerel birim)
        self._n = 0

    def _pts(self, pts, closed, smooth):
        P = np.asarray(pts, np.float64)
        if self.wob:
            self._n += 1; P = boil(P, self.wob, self.d * 7919 + self._n)
        if smooth: P = spl(P, closed)
        return xf(P, *self.tf) if self.tf else P

    def _path(self, pts, closed=True, smooth=True):
        P = self._pts(pts, closed, smooth)
        self.cx.new_path(); self.cx.move_to(*P[0])
        for p in P[1:]: self.cx.line_to(*p)
        if closed: self.cx.close_path()

    def fill(self, pts, col, alpha=1.0, smooth=True):
        self._path(pts, True, smooth); self.cx.set_source_rgba(*col, alpha); self.cx.fill()

    def shade(self, pts, col, within, alpha=1.0, smooth=True):
        """Sert kenarlı gölge/ışık lekesi; within biçiminin dışına taşmaz."""
        self.cx.save()
        n, w = self._n, self.wob
        self.wob = 0; self._path(within, True, smooth); self.cx.clip(); self.wob = w; self._n = n
        self._path(pts, True, smooth); self.cx.set_source_rgba(*col, alpha); self.cx.fill(); self.cx.restore()

    def line(self, pts, w=2.4, col=INK, closed=False, taper=(0.3, 0.3), press=0.3, seed=0, smooth=True, alpha=1.0):
        """Basınçlı mürekkep çizgisi: uçlarda incelir, boyunca kalınlığı oynar."""
        P = self._pts(pts, closed, smooth)
        if closed: P = np.vstack([P, P[0]])
        if len(P) < 2: return
        seg = np.hypot(*np.diff(P, axis=0).T); t = np.concatenate([[0], np.cumsum(seg)]) / max(1e-6, seg.sum())
        s = (self.tf[2] if self.tf else 1.0)
        wd = w * max(0.55, min(1.6, s ** 0.5 * 1.25)) * (1 + press * noise1(t, abs(seed + len(pts) * 31 + int(P[0][0] * 3))))
        if not closed:
            a, b = taper
            if a > 0: wd = wd * np.clip(0.15 + 0.85 * t / a, 0, 1)
            if b > 0: wd = wd * np.clip(0.15 + 0.85 * (1 - t) / b, 0, 1)
        dv = np.gradient(P, axis=0); nrm = np.stack([-dv[:, 1], dv[:, 0]], 1); nrm /= (np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-9)
        L, Rr = P + nrm * wd[:, None] / 2, P - nrm * wd[:, None] / 2
        self.cx.new_path(); self.cx.move_to(*L[0])
        for p in L[1:]: self.cx.line_to(*p)
        for p in Rr[::-1]: self.cx.line_to(*p)
        self.cx.close_path(); self.cx.set_source_rgba(*col, alpha); self.cx.fill()

    def rgba(self):
        """Önceden çarpılmış float32 RGBA, 1x."""
        a = np.frombuffer(self.surf.get_data(), np.uint8).reshape(self.h * self.ss, self.w * self.ss, 4)
        a = cv2.resize(a, (self.w, self.h), interpolation=cv2.INTER_AREA).astype(F) / 255
        return a[..., [2, 1, 0, 3]]
