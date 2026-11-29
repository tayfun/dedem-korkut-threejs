"""Deli Dumrul (boyalı) — ses kurgusu: ortam, kopuz, ışık tınısı ve çekimlere oturan efektler. Anlatı üstte kalır; taban o konuşurken kısılır.
Kodla üretilenler shorts/painted/sound.py içindedir; dört canlı ses (kişneme, ağıt, kanat, güvercin) ElevenLabs'ten gelir ve audio/sfx/ içinde saklanır."""
import os, zlib
import numpy as np
from .. import sound as Z
from . import shots as X

SFX = 'shorts/painted/dumrul/audio/sfx'
LIVE = dict(neigh=('A horse neighing loudly in fright, single whinny, outdoors, close', 2.5),
            wail=('Several women wailing and keening in mourning, sorrowful lament, outdoors, no music, no words', 4.0),
            wings=('Huge heavy feathered wings beating slowly, three powerful flaps, deep whooshing air', 3.0),
            dove=('A single dove taking off, quick soft wing flutter fading away', 2.0),
            coins=('Small silver coins dropped one by one into an open palm already holding coins, bright metallic clinks, close, dry, no reverb', 3.0),
            coinrain=('A big handful of small metal coins pouring and jingling down onto a pile of coins, bright, close, dry', 3.0))

# (bölüm, çekim sırası) → [(çekim içindeki an 0..1, ses, düzey dB, sağ-sol)]
CUES = {
    ('kopru', 3): [(0.0, 'steps:1.6', -16, -0.4)],
    ('kopru', 4): [(0.04, 'coins', -9, 0.1)],
    ('kopru', 5): [(0.0, 'steps:1.2', -18, -0.3), (0.45, 'whoosh', -12, 0.2)],
    ('kopru', 6): [(0.22, 'whoosh', -9, 0.1), (0.3, 'thud', -5, -0.1), (0.62, 'whoosh', -9, 0.1), (0.7, 'thud', -5, -0.1)],
    ('kopru', 7): [(0.0, 'coinrain', -10, 0.0)],
    ('ovunme', 0): [(0.12, 'whoosh', -12, 0.0), (0.52, 'thud', -14, 0.0)],
    ('ovunme', 2): [(0.15, 'whoosh', -10, 0.2), (0.2, 'steps:1.5', -16, -0.6)],
    ('oba', 1): [(0.5, 'wail', -11, -0.2)],
    ('oba', 2): [(0.0, 'wings', -9, 0.0)],
    ('soru', 0): [(0.0, 'gallop:0.45', -8, 0.5), (0.44, 'neigh', -12, 0.2)],
    ('soru', 1): [(0.15, 'whoosh', -11, 0.2)],
    ('soru', 4): [(0.02, 'metal', -11, 0.2), (0.1, 'whooshhi', -9, 0.3), (0.45, 'whooshhi', -9, 0.3)],
    ('buyruk', 0): [(0.2, 'rumble:0.8', -9, 0.0)],
    ('buyruk', 2): [(0.15, 'wings', -9, 0.0), (0.55, 'whoosh:0.8', -8, 0.0)],
    ('guvercin', 0): [(0.0, 'wings', -9, -0.4), (0.4, 'thud', -15, -0.3)],
    ('guvercin', 1): [(0.13, 'metal', -9, 0.3), (0.45, 'whooshhi', -7, 0.0)],
    ('guvercin', 2): [(0.0, 'whoosh', -12, -0.3), (0.02, 'dove', -8, -0.3)],
    ('guvercin', 3): [(0.0, 'dove', -12, 0.4)],
    ('at', 0): [(0.0, 'gallop:1.0', -9, -0.4)],
    ('at', 1): [(0.0, 'gallop:0.2', -9, 0.0), (0.05, 'wings', -10, 0.5)],
    ('at', 2): [(0.05, 'neigh', -8, 0.0)],
    ('at', 3): [(0.3, 'gallop:0.7', -11, -0.5), (0.42, 'thud', -3, 0.2)],
    ('at', 4): [(0.15, 'wings', -10, 0.0), (0.45, 'thud', -13, 0.0)],
    ('dua', 4): [(0.0, 'steps:1.5', -20, 0.5)],
    ('ana-baba', 0): [(0.0, 'steps:1.4', -17, 0.4)],
    ('es', 0): [(0.0, 'steps:1.0', -17, 0.4)],
    ('ikinci-dua', 0): [(0.22, 'whoosh', -12, 0.0)],
    ('bagis', 1): [(0.05, 'wings', -11, 0.0), (0.5, 'rumble:0.5', -12, 0.0)],
}

# Kopuz ezgileri (midi): ağır, la üstünde, dem sesiyle. (başlangıç sn, nota, uzunluk, güç)
def _phrase(seq, t0=0.0, step=0.52, vel=0.9):
    out = [(t0 + i * step * 2, 45, step * 4, 0.5) for i in range(int(len(seq) / 2) + 1)]                      # dem: la
    return out + [(t0 + i * step, m, step * 1.6, vel * (1.0 if i % 4 == 0 else 0.78)) for i, m in enumerate(seq) if m]

OPEN = [69, 0, 67, 69, 72, 71, 69, 0, 67, 65, 64, 0, 65, 67, 69, 0]
LOVE = [64, 0, 65, 67, 69, 0, 67, 65, 64, 0, 62, 64, 65, 0, 64, 0, 64, 65, 67, 69, 72, 0, 71, 69, 67, 0, 65, 64, 62, 0, 64, 0]
END = [69, 0, 72, 71, 69, 67, 69, 0, 65, 67, 69, 72, 74, 0, 72, 71, 69, 0, 67, 65, 64, 0, 65, 67, 69, 0, 69, 0, 0, 0, 57, 0]


def live():
    """Eksik canlı sesleri bir kez üretir (ElevenLabs)."""
    from ... import tts
    for name, (text, sec) in LIVE.items():
        p = f'{SFX}/{name}.mp3'
        if not os.path.exists(p): tts.sfx(text, p, sec); print('efekt', name, flush=True)


_cache = {}


def sound(name, seed):
    base, _, arg = name.partition(':'); a = float(arg) if arg else None
    if base in LIVE:
        if base not in _cache: _cache[base] = Z.load(f'{SFX}/{base}.mp3')
        return _cache[base]
    return dict(coin=lambda: Z.coin(seed), thud=lambda: Z.thud(1.0, seed), whoosh=lambda: Z.whoosh(a or 0.36, seed), whooshhi=lambda: Z.whoosh(0.3, seed, True), metal=lambda: Z.metal(seed),
                steps=lambda: None, gallop=lambda: None, rumble=lambda: None)[base]()


def build(slugs, voice, out, tail=5.0):
    """voice: anlatı (mono float32, filmle aynı uzunlukta). Ses kurgusunu kurup WAV yazar; düzeyleri döndürür."""
    live()
    off = {}; t = 0.0
    for s in slugs: off[s] = t; t += X.frames(s) / X.FPS
    total = t + tail; m = Z.Mix(total)
    m.add(Z.wind(total, 1), 0, -21, 0.0, 'bed')
    rng = np.random.default_rng(8)
    for i in range(int(total / 9)): m.add(Z.chirp(40 + i), 2.5 + i * 9 + rng.uniform(0, 5), -27 + rng.uniform(-3, 2), rng.uniform(-0.8, 0.8), 'bed')
    for s in slugs:
        cuts, _ = X.timeline(s)
        for i, shot in enumerate(X.SCENES[s]):
            t0, dur = off[s] + cuts[i] / X.FPS, (cuts[i + 1] - cuts[i]) / X.FPS
            if shot.get('rays'):                                              # ışık huzmesi olan her çekimde ışık tınısı
                k = shot['rays']; k = max(v[1] for v in k) if isinstance(k, list) else k
                m.add(Z.shimmer(dur + 0.5, 3 + i), t0 - 0.1, -22 + 8 * min(1.0, k), 0.0, 'bed')
            for j, (u, name, gain, pan) in enumerate(CUES.get((s, i), [])):
                base, _, arg = name.partition(':'); seed = zlib.crc32(f'{s}{i}{j}'.encode()) % 10000
                if base in ('steps', 'gallop', 'rumble'):
                    frac = float(arg) if arg else 1.0; d = max(0.3, (1 - u) * dur * frac if base != 'gallop' else dur * frac)
                    sig = Z.steps(d, seed) if base == 'steps' else Z.hooves(d, True, seed) if base == 'gallop' else Z.rumble(max(1.0, dur * frac), seed)
                else: sig = sound(name, seed)
                m.add(sig, t0 + u * dur, gain, pan)
    # müzik: açılış, eşin sözü ve ikinci dua, son (yüz kırk yıl, Dede Korkut, kapanış kartı). Azrail sahnelerinde kopuz susar.
    m.add(Z.kopuz(_phrase(OPEN), 9.5, 1), 0.0, -10, -0.1, 'bed')
    if 'es' in off: m.add(Z.kopuz(_phrase(LOVE, step=0.5, vel=0.8), 17.5, 2), off['es'] + 0.3, -12, 0.1, 'bed')
    if 'bagis' in off:
        cuts, _ = X.timeline('bagis'); t0 = off['bagis'] + cuts[2] / X.FPS
        m.add(Z.kopuz(_phrase(END, step=0.5), total - t0, 3), t0, -8, 0.0, 'bed')
    return m.render(voice, out)
