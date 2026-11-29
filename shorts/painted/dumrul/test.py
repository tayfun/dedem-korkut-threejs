"""Görünüm denemesini videoya döker:  python -m shorts.painted.dumrul.test out.mp4 [iş sayısı]"""
import os, subprocess, sys, tempfile
from multiprocessing import Pool
import cv2
from .. import comp as C
from . import shots, sets as S


def job(a):
    f, d = a
    cv2.setNumThreads(1)
    C.save(f'{d}/{f:05d}.jpg', shots.frame('film', f), 95)
    return f


if __name__ == '__main__':
    out = sys.argv[1]; jobs = int(sys.argv[2]) if len(sys.argv) > 2 else 10
    S.plate(S.camera())                                   # dokular bir kez boyanıp önbelleğe yazılsın
    n = shots.timeline()[0][-1]
    with tempfile.TemporaryDirectory() as d:
        with Pool(jobs) as p:
            for f in p.imap_unordered(job, [(f, d) for f in range(n)]):
                if f % 24 == 0: print('kare', f, '/', n, flush=True)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(shots.FPS), '-i', f'{d}/%05d.jpg', '-i', 'shorts/deli_dumrul/audio/01-kopru.mp3',
                        '-af', f'adelay={int(shots.LEAD * 1000)}:all=1,afade=t=out:st={shots.END - 0.3}:d=0.3', '-t', f'{n / shots.FPS:.3f}', '-c:v', 'libx264', '-crf', '17', '-preset', 'medium',
                        '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out], check=True)
    print('bitti', out, '%.2f sn' % (n / shots.FPS))
