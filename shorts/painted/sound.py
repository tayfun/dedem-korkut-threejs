"""Kodla ses: rüzgâr, kuş, ışık tınısı, akçe, darbe, savruluş, nal, kılıç, kopuz (Karplus-Strong). 44.1 kHz, float32 mono; karıştırıcı stereo.
Her şey tohumludur. Canlı sesler (kişneme, ağıt, kanat) kodla inandırıcı olmadığı için dışarıdan gelir; onlar burada yalnızca yüklenir."""
import math, os, subprocess, tempfile
import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 44100
F = np.float32


def _n(dur): return int(dur * SR)
def noise(dur, seed): return np.random.default_rng(seed).standard_normal(_n(dur)).astype(F)
def tt(dur): return np.arange(_n(dur), dtype=F) / SR
def db(x): return 10 ** (x / 20)


def band(x, lo=None, hi=None, order=2):
    if lo and hi: sos = signal.butter(order, [lo, hi], 'bandpass', fs=SR, output='sos')
    elif lo: sos = signal.butter(order, lo, 'highpass', fs=SR, output='sos')
    else: sos = signal.butter(order, hi, 'lowpass', fs=SR, output='sos')
    return signal.sosfilt(sos, x).astype(F)


def fade(x, a=0.01, r=0.05):
    x = x.copy(); na, nr = min(len(x) // 2, _n(a)), min(len(x) // 2, _n(r))
    if na: x[:na] *= np.linspace(0, 1, na, dtype=F)
    if nr: x[-nr:] *= np.linspace(1, 0, nr, dtype=F)
    return x


def wind(dur, seed=1):
    """Bozkır rüzgârı: alçak geçiren gürültü, ağır ağır kabarıp iner; üstünde ince bir ıslık."""
    t = tt(dur); n = noise(dur, seed)
    slow = 0.55 + 0.45 * np.sin(2 * np.pi * (0.07 * t + 0.3 * np.sin(2 * np.pi * 0.023 * t)))
    low = band(n, hi=420, order=2) * slow
    whis = band(noise(dur, seed + 1), 900, 1700) * (0.25 + 0.25 * np.sin(2 * np.pi * 0.11 * t + 1.0)) * 0.35
    return fade((low * 1.6 + whis).astype(F), 1.5, 2.0)


def chirp(seed=0):
    """Uzakta bir kuş: iki üç kısa, inen-çıkan ıslık."""
    rng = np.random.default_rng(seed); out = np.zeros(_n(0.9), F)
    for i in range(rng.integers(2, 4)):
        d = rng.uniform(0.07, 0.13); t = tt(d); f0, f1 = rng.uniform(2600, 3600), rng.uniform(3200, 4800)
        s = np.sin(2 * np.pi * (f0 * t + (f1 - f0) * t * t / (2 * d))) * np.sin(np.pi * t / d) ** 2
        a = _n(0.05 + i * rng.uniform(0.16, 0.24)); out[a:a + len(s)] += s[: len(out) - a].astype(F)
    return out * 0.5


def shimmer(dur, seed=3):
    """İlahî ışığın tınısı: yüksek, ağır ağır titreyen üst üste sesler; sözsüz, ezgisiz."""
    t = tt(dur); out = np.zeros_like(t)
    for i, (f, a) in enumerate(((440, 0.5), (660, 0.4), (880, 0.34), (1320, 0.22), (1760, 0.14), (2640, 0.07))):
        out += a * np.sin(2 * np.pi * f * t * (1 + 0.0015 * math.sin(i)) + i) * (0.7 + 0.3 * np.sin(2 * np.pi * (0.35 + 0.11 * i) * t + i))
    out += band(noise(dur, seed), lo=6000) * 0.04
    return fade((out * 0.3).astype(F), min(1.0, dur * 0.35), min(1.2, dur * 0.4))


def coin(seed=0):
    """Akçe şıngırtısı: uyumsuz madenî tınılar, kısa."""
    rng = np.random.default_rng(seed); t = tt(0.28); out = np.zeros_like(t)
    base = rng.uniform(2300, 3100)
    for k, a in ((1.0, 1.0), (1.52, 0.7), (2.31, 0.5), (3.38, 0.35), (4.6, 0.2)):
        out += a * np.sin(2 * np.pi * base * k * t + rng.uniform(0, 6)) * np.exp(-t * rng.uniform(18, 34))
    out[: _n(0.004)] += noise(0.004, seed + 9) * 0.8
    return (out * 0.22).astype(F)


def thud(heavy=1.0, seed=0):
    """Darbe ya da düşüş: alçalan pes vuruş ve boğuk bir çarpma."""
    t = tt(0.45); f = 95 * np.exp(-t * 9) + 42
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)
    s += band(noise(0.45, seed), hi=900) * np.exp(-t * 26) * 0.9
    return fade((s * 0.8 * heavy).astype(F), 0.001, 0.1)


def whoosh(dur=0.36, seed=0, hi=False):
    """Savruluş: süzgeç merkezi kayan gürültü, çan biçimli zarf."""
    n = noise(dur, seed); t = tt(dur); out = np.zeros_like(n); seg = 12
    for i in range(seg):
        c = (500 if not hi else 1200) * (1 + 3.2 * math.sin(math.pi * (i + 0.5) / seg))
        a, b = int(len(n) * i / seg), int(len(n) * (i + 1) / seg)
        out[a:b] = band(n, c * 0.6, c * 1.6)[a:b]
    return (out * np.sin(np.pi * t / dur) ** 1.6 * 0.7).astype(F)


def metal(seed=0):
    """Kılıç kından çıkar: yükselen madenî hışırtı ve çınlama."""
    t = tt(0.7); n = band(noise(0.7, seed), 2500, 9000) * np.clip(t / 0.3, 0, 1) * np.exp(-np.maximum(t - 0.3, 0) * 9) * 0.5
    ring = sum(a * np.sin(2 * np.pi * f * t) for f, a in ((3120, 0.5), (4410, 0.35), (6230, 0.2))) * np.exp(-np.maximum(t - 0.28, 0) * 7) * (t > 0.26)
    return (n + ring * 0.25).astype(F)


def hoof(seed=0, soft=False):
    t = tt(0.09); s = band(noise(0.09, seed), 120, 900 if soft else 1500) * np.exp(-t * 55)
    return (s * 1.6 + np.sin(2 * np.pi * 110 * t) * np.exp(-t * 60) * 0.6).astype(F)


def hooves(dur, gallop=True, seed=0):
    """Nal sesleri: dörtnalda üçlü vuruş, yürüyüşte ikili."""
    out = np.zeros(_n(dur) + SR, F); stride = 0.44 if gallop else 0.62; pat = (0.0, 0.11, 0.2) if gallop else (0.0, 0.31)
    k = 0; rng = np.random.default_rng(seed)
    while k * stride < dur:
        for j, p in enumerate(pat):
            a = max(0, _n(k * stride + p + rng.uniform(-0.008, 0.008))); h = hoof(seed + k * 7 + j) * rng.uniform(0.75, 1.0)
            out[a:a + len(h)] += h
        k += 1
    return fade(out[: _n(dur)], 0.05, 0.25)


def steps(dur, seed=0):
    out = np.zeros(_n(dur) + SR, F); k = 0
    while k * 0.34 < dur:
        a = _n(k * 0.34); h = hoof(seed + k, soft=True) * 0.5; out[a:a + len(h)] += h; k += 1
    return fade(out[: _n(dur)], 0.02, 0.1)


def rumble(dur, seed=5):
    t = tt(dur)
    return fade((band(noise(dur, seed), 30, 110, 2) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.6 * t)) * 2.4).astype(F), dur * 0.3, dur * 0.4)


def pluck(freq, dur, seed=0, bright=0.5):
    """Tek tel (Karplus-Strong): gürültüyle dolu bir gecikme hattı, her turda yumuşayarak söner."""
    n = _n(dur); N = max(2, int(round(SR / freq)))
    buf = np.random.default_rng(seed).uniform(-1, 1, N).astype(np.float64)
    buf = np.convolve(buf, np.ones(3) / 3, 'same') * (1 - bright) + buf * bright
    out = np.empty(n, np.float64); reps = n // N + 1; cur = buf
    chunks = []
    for _ in range(reps):
        chunks.append(cur); cur = 0.996 * 0.5 * (cur + np.roll(cur, 1))
    out = np.concatenate(chunks)[:n]
    return out.astype(F)


def kopuz(notes, dur, seed=0):
    """Kopuz: çift telli tezene, gövde süzgeci, altta dem sesi. notes: [(saniye, midi, uzunluk, güç)]."""
    out = np.zeros(_n(dur) + SR * 3, F); hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    for i, (t0, m, d, v) in enumerate(notes):
        for det, dl, g in ((1.0, 0.0, 1.0), (1.004, 0.012, 0.6)):                 # çift tel: biri azıcık geç ve tiz
            s = pluck(hz(m) * det, d + 1.4, seed + i * 3 + int(det * 1000), 0.45) * v * g
            a = _n(t0 + dl); out[a:a + len(s)] += s[: len(out) - a]
    out = band(out, 110, 3800) + band(out, 180, 420) * 0.6                       # gövde
    return fade(out[: _n(dur)].astype(F) * 0.5, 0.01, 1.5)


def load(path):
    """Dış ses dosyası (mp3) → mono float32."""
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', path, '-ar', str(SR), '-ac', '1', f'{d}/a.wav'], check=True)
        sr, a = wavfile.read(f'{d}/a.wav')
    a = a.astype(F) / 32768
    return a / (np.abs(a).max() + 1e-6) * 0.7


class Mix:
    """Stereo karıştırıcı: iki kanal (taban: müzik ve ortam; efekt). Anlatı konuşurken taban kısılır."""

    def __init__(self, dur):
        self.n = _n(dur); self.bed = np.zeros((self.n, 2), F); self.fx = np.zeros((self.n, 2), F)

    def add(self, sig, t, gain=0.0, pan=0.0, bus='fx'):
        a = _n(t)
        if a >= self.n or a + len(sig) <= 0: return
        if a < 0: sig = sig[-a:]; a = 0
        sig = sig[: self.n - a] * db(gain)
        l, r = math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4)
        getattr(self, bus)[a:a + len(sig)] += np.stack([sig * l, sig * r], 1) * 1.414

    def render(self, voice, out):
        """voice: mono anlatı (aynı örnekleme). Taban, sesin zarfına göre kısılır; toplam tepe −1 dB'ye çekilir."""
        v = np.zeros(self.n, F); v[: min(self.n, len(voice))] = voice[: self.n]
        e = band(np.abs(v), hi=5, order=1); e = np.clip(e / (np.percentile(e[e > 1e-4], 60) + 1e-6), 0, 1)
        duck = (1 - 0.62 * e)[:, None]
        mix = np.stack([v, v], 1) + self.bed * duck + self.fx * (1 - 0.3 * e)[:, None]
        peak = np.abs(mix).max()
        if peak > db(-1): mix *= db(-1) / peak
        wavfile.write(out, SR, (mix * 32767).astype(np.int16))
        rms = lambda x: 20 * math.log10(float(np.sqrt((x ** 2).mean())) + 1e-9)
        return dict(peak_db=round(20 * math.log10(peak + 1e-9), 1), voice_rms=round(rms(v), 1), bed_rms=round(rms(self.bed * duck), 1), fx_rms=round(rms(self.fx), 1))
