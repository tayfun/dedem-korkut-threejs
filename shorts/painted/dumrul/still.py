"""Tek kare ve 1:1 kırpımlar:  python -m shorts.painted.dumrul.still plate out.jpg [--crop x,y ...]"""
import sys, time
import numpy as np
from .. import comp as C
from . import sets as S

if __name__ == '__main__':
    what, out = sys.argv[1], sys.argv[2]
    t = time.time()
    if what == 'plate': img = C.finish(S.plate(S.camera()))
    else:
        from . import shots
        img = shots.still(what, int(sys.argv[3]), float(sys.argv[4]) if len(sys.argv) > 4 and not sys.argv[4].startswith('-') else 0.6)
    print('%.1f sn' % (time.time() - t))
    C.save(out, img)
    for i, a in enumerate(sys.argv):
        if a == '--crop':
            x, y = map(int, sys.argv[i + 1].split(','))
            C.save(out.replace('.jpg', f'-{x}-{y}.jpg'), img[y:y + 450, x:x + 600])
