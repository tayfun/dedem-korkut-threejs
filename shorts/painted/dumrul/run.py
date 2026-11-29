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
        p = X.path(slug, 'json'); say = X.SPOKEN.get(slug, X.TEXT[slug])
        if os.path.exists(p) and json.load(open(p))['text'] == X.TEXT[slug] and json.load(open(p)).get('spoken', X.TEXT[slug]) == say: continue
        print(slug, len(say), 'harf', '%.1f sn' % tts.synth(say, VOICE, X.path(slug, 'mp3'), model=MODEL), flush=True)
        if say != X.TEXT[slug]: retime(p, X.TEXT[slug], say)


def retime(p, text, say):
    """Okunuş metniyle üretilen harf zamanlamasını altyazı metnine eşler (eklenen noktalama atılır)."""
    import json, difflib
    d = json.load(open(p)); al = d['alignment']; keys = [k for k in al if isinstance(al[k], list) and len(al[k]) == len(say)]
    keep = [j for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, text, say, autojunk=False).get_opcodes() if tag == 'equal' for j in range(j1, j2)]
    assert len(keep) == len(text), 'okunuş metni altyazıdan yalnızca eklenen noktalamayla ayrılabilir'
    for k in keys: al[k] = [al[k][j] for j in keep]
    d['text'], d['spoken'] = text, say; json.dump(d, open(p, 'w'), ensure_ascii=False)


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


PARTS = 'shorts/out/boyali-parts'


def nframes(p):
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-count_packets', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', p], capture_output=True, text=True)
    return int(r.stdout.strip() or 0)


def film(out, slugs, jobs=10, card=True, only_sound=False, redo=()):
    """Bölümler ayrı ayrı çizilip shorts/out/boyali-parts/ içinde saklanır; kare sayısı tutan bölüm yeniden çizilmez (redo ile zorlanır).
    Ses kurgusu her seferinde yeniden kurulur: yalnızca ses değiştiyse film bir iki dakikada birleşir."""
    warm(); os.makedirs(PARTS, exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        parts = []
        for slug in slugs:
            n = X.frames(slug); wav = f'{d}/{slug}.wav'
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', X.path(slug, 'mp3'), '-af', f'adelay={int(X.LEAD * 1000)}:all=1,apad', '-t', f'{n / X.FPS:.4f}', '-ar', '44100', '-ac', '1', wav], check=True)
            parts.append(wav)
        mixed = soundmix(parts, slugs, d, card)
        if only_sound: os.replace(mixed, out); print('ses', out); return
        vids = []; k = 0
        for slug in slugs:
            n = X.frames(slug); p = f'{PARTS}/{slug}.mp4'; vids.append(p); k += n
            if slug not in redo and os.path.exists(p) and nframes(p) == n: continue
            print('çiziliyor', slug, n, 'kare', flush=True); os.makedirs(f'{d}/{slug}')
            with Pool(jobs) as pool: list(pool.imap_unordered(_frame, [(slug, f, f'{d}/{slug}/{f:06d}.jpg') for f in range(n)], chunksize=4))
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(X.FPS), '-i', f'{d}/{slug}/%06d.jpg', '-c:v', 'libx264', '-crf', '12', '-preset', 'fast', '-pix_fmt', 'yuv420p', p], check=True)
        if card:
            from ... import credits
            credits.render(f'{d}/card.mp4'); vids.append(f'{d}/card.mp4')
        ins = sum((['-i', v] for v in vids), [])
        flt = ''.join(f'[{i}:v]fps={X.FPS},format=yuv420p,setsar=1[v{i}];' for i in range(len(vids))) + ''.join(f'[v{i}]' for i in range(len(vids))) + f'concat=n={len(vids)}:v=1:a=0[v]'
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error'] + ins + ['-i', mixed, '-filter_complex', flt, '-map', '[v]', '-map', f'{len(vids)}:a', '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-pix_fmt', 'yuv420p',
                        '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], check=True)
    print('bitti', out, '%.1f sn' % (k / X.FPS + (5 if card else 0)))


def small(src, out, mb=24.0):
    """İki geçişli sıkıştırma: dosya mb megabaytın altında kalır."""
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', src], capture_output=True, text=True).stdout)
    vb = int(mb * 8000 / dur - 128 - 12)
    with tempfile.TemporaryDirectory() as d:
        for n, extra in ((1, ['-an', '-f', 'mp4', '/dev/null']), (2, ['-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', out])):
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-c:v', 'libx264', '-preset', 'slow', '-b:v', f'{vb}k', '-pass', str(n), '-passlogfile', f'{d}/p', '-pix_fmt', 'yuv420p'] + extra, check=True)
    print('küçük', out, '%.1f MB' % (os.path.getsize(out) / 1e6))


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'sheet': sheet(sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 0.6)
    elif cmd == 'strip': strip(sys.argv[2], int(sys.argv[3]))
    elif cmd == 'voice': voice()
    elif cmd == 'sound': film(sys.argv[2], list(X.ORDER), only_sound=True)
    elif cmd == 'small': small(sys.argv[2], sys.argv[3])
    elif cmd == 'over': over(float(sys.argv[2]) if len(sys.argv) > 2 else 0.6)
    else: film(sys.argv[2], sys.argv[3:] or list(X.ORDER), card=len(sys.argv) == 3)
