"""Deli Dumrul (boyalı) — komutlar.

  python -m shorts.painted.dumrul.run sheet kopru [u]        sahnenin çekimlerinden birer kare → shorts/painted/dumrul/look/sheet-<sahne>.jpg
  python -m shorts.painted.dumrul.run strip kopru 3          bir çekimin art arda çizimleri (hareket denetimi)
  python -m shorts.painted.dumrul.run film out.mp4 kopru ovunme ...   sesli film (sahne verilmezse hazır olanların hepsi)"""
import os, subprocess, sys, tempfile
from multiprocessing import Pool
import numpy as np, cv2
from .. import comp as C
from . import shots as X, sets as S


def _still(a):
    cv2.setNumThreads(1); slug, i, u = a
    return cv2.resize(C.to8(X.still(slug, i, u)), (360, 640), interpolation=cv2.INTER_AREA)


def _frame(a):
    cv2.setNumThreads(1); slug, f, p = a
    C.save(p, X.frame(slug, f), 95); return f


def warm():
    S.plate(S.camera()); S.plate(S.camera((-4, 8, 5.5), (0, 11, 5)))
    S.WORLD['oba'] = True; S.plate(S.camera((-9, -3, 6), (-13, 18, 5))); S.WORLD['oba'] = False


def sheet(slug, u=0.6, jobs=10):
    warm(); n = len(X.SCENES[slug])
    with Pool(jobs) as p: ims = p.map(_still, [(slug, i, u) for i in range(n)])
    cols = min(n, 8); rows = (n + cols - 1) // cols
    out = np.full((rows * 650, cols * 370, 3), 230, np.uint8)
    for i, im in enumerate(ims): out[(i // cols) * 650 + 5:(i // cols) * 650 + 645, (i % cols) * 370 + 5:(i % cols) * 370 + 365] = im
    path = f'shorts/painted/dumrul/look/sheet-{slug}.jpg'; cv2.imwrite(path, cv2.cvtColor(out, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 88]); print(path)


def strip(slug, i, jobs=10):
    warm()
    with Pool(jobs) as p: ims = p.map(_still, [(slug, i, u) for u in np.linspace(0, 1, 10)])
    path = f'shorts/painted/dumrul/look/strip-{slug}-{i}.jpg'; cv2.imwrite(path, cv2.cvtColor(np.hstack(ims), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 85]); print(path)


def voice():
    """Eksik ya da metni değişmiş bölümleri Alp'in sesiyle üretir (ElevenLabs, eleven_v4)."""
    import json
    from ... import tts
    from ...deli_dumrul.voice import VOICE, MODEL
    os.makedirs(X.AUDIO, exist_ok=True)
    for slug in X.ORDER:
        p = X.path(slug, 'json')
        if os.path.exists(p) and json.load(open(p))['text'] == X.TEXT[slug]: continue
        print(slug, len(X.TEXT[slug]), 'harf', '%.1f sn' % tts.synth(X.TEXT[slug], VOICE, X.path(slug, 'mp3'), model=MODEL), flush=True)


def over(u=0.6, jobs=10):
    """Bütün filmin çekimlerinden birer küçük kare: genel bakış."""
    warm(); todo = [(s, i, u) for s in X.ORDER for i in range(len(X.SCENES[s]))]
    with Pool(jobs) as p: ims = p.map(_still, todo)
    ims = [cv2.resize(im, (198, 352), interpolation=cv2.INTER_AREA) for im in ims]; cols = 13; rows = (len(ims) + cols - 1) // cols
    out = np.full((rows * 358, cols * 204, 3), 230, np.uint8)
    for i, im in enumerate(ims): out[(i // cols) * 358 + 3:(i // cols) * 358 + 355, (i % cols) * 204 + 3:(i % cols) * 204 + 201] = im
    path = 'shorts/painted/dumrul/look/genel.jpg'; cv2.imwrite(path, cv2.cvtColor(out, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 86]); print(path, len(ims), 'çekim', '%.1f sn' % (sum(X.frames(s) for s in X.ORDER) / X.FPS))


def soundmix(parts, slugs, d, card=True):
    """Anlatıyı birleştirip düzeyini eşitler, üstüne ses kurgusunu bindirir; WAV yolunu döndürür."""
    from scipy.io import wavfile
    from . import soundtrack
    open(f'{d}/l.txt', 'w').write(''.join(f"file '{p}'\n" for p in parts))
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', f'{d}/l.txt', '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11', '-ar', '44100', '-ac', '1', f'{d}/voice.wav'], check=True)
    sr, v = wavfile.read(f'{d}/voice.wav')
    print('ses düzeyleri', soundtrack.build(slugs, v.astype(np.float32) / 32768, f'{d}/mix.wav', 5.0 if card else 0.5), flush=True)
    return f'{d}/mix.wav'


def film(out, slugs, jobs=10, card=True, only_sound=False):
    warm()
    with tempfile.TemporaryDirectory() as d:
        jobsl = []; k = 0; parts = []
        for slug in slugs:
            n = X.frames(slug)
            for f in range(n): jobsl.append((slug, f, f'{d}/{k:06d}.jpg')); k += 1
            wav = f'{d}/{slug}.wav'
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', X.path(slug, 'mp3'), '-af', f'adelay={int(X.LEAD * 1000)}:all=1,apad', '-t', f'{n / X.FPS:.4f}', '-ar', '44100', '-ac', '1', wav], check=True)
            parts.append(wav)
        mixed = soundmix(parts, slugs, d, card)
        if only_sound: os.replace(mixed, out); print('ses', out); return
        with Pool(jobs) as p:
            for j, _ in enumerate(p.imap_unordered(_frame, jobsl, chunksize=4)):
                if j % 100 == 0: print('kare', j, '/', k, flush=True)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(X.FPS), '-i', f'{d}/%06d.jpg', '-i', mixed,
                        '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', f'{d}/main.mp4'], check=True)
        if card:                                                             # kapanış kartı (ortak): 5 sn, sessiz
            from ... import credits
            credits.render(f'{d}/card.mp4')
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f'{d}/main.mp4', '-i', f'{d}/card.mp4', '-filter_complex', f'[1:v]fps={X.FPS},format=yuv420p[c];[0:v][c]concat=n=2:v=1:a=0[v]',
                            '-map', '[v]', '-map', '0:a', '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], check=True)
        else: os.replace(f'{d}/main.mp4', out)
    print('bitti', out, '%.1f sn' % (k / X.FPS + (5 if card else 0)))


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'sheet': sheet(sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 0.6)
    elif cmd == 'strip': strip(sys.argv[2], int(sys.argv[3]))
    elif cmd == 'voice': voice()
    elif cmd == 'sound': film(sys.argv[2], list(X.ORDER), only_sound=True)
    elif cmd == 'over': over(float(sys.argv[2]) if len(sys.argv) > 2 else 0.6)
    else: film(sys.argv[2], sys.argv[3:] or list(X.ORDER), card=len(sys.argv) == 3)
