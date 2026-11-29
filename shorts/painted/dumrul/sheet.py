"""Görünüm denemesi: Dumrul'un model sayfası (kâğıt üstünde) — python -m shorts.painted.dumrul.sheet out.jpg"""
import sys
import numpy as np
from .. import comp as C, paint as P
from ..ink import Cel
from . import cast as K

if __name__ == '__main__':
    W, H = 1800, 1000
    cel = Cel(W, H); cel.wob = 0.25
    poses = [dict(expr='neutral'), dict(expr='smug', hl=(-42, -97), hr=(43, -97), puff=1, tilt=-4), dict(expr='anger', hr=(62, -196), kr='fist', turn=0.6, puff=0.6, lean=0.3),
             dict(expr='fear', hl=(-50, -186), hr=(50, -186), kl='open', kr='open', sink=6, tilt=5), dict(expr='grief', hl=(-20, -118), hr=(22, -116), kl='open', kr='open', bl='down', br='down', tilt=10, sink=4)]
    for i, p in enumerate(poses):
        cel.tf = (190 + i * 355, 930, 3.1, 0, False); cel.light = np.array([-2.6, 2.0]) if i != 1 else np.array([-13.0, 5.0]); cel.d = i
        K.dumrul(cel, **p)
    bg = P.tooth(P.mottle(np.zeros((H, W, 3), np.float32) + P.rgb('#e9dcc0'), 2, 0.02), 3)
    C.save(sys.argv[1], C.over(bg, cel.rgba()))
