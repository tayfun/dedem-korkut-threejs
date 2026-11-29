"""Deli Dumrul — kadro (sel çizimleri). Ölçü santimetredir: ayak tabanı (0,0), yukarı eksi y. Her poz yeniden çizilir:
kol ve bacak, eklem konumlarından kurulan eğri biçimlerdir (döndürülen katı parça yok). Renk düzdür, gölge tek ve sert kenarlıdır."""
import math
import numpy as np
from ..ink import spl, INK
from ..paint import rgb

c = lambda h: tuple(float(v) for v in rgb(h))
SKIN, SKIN_S = c('#f2bb90'), c('#c98a7a')
BEARD, BEARD_S, BEARD_H = c('#3a2c30'), c('#261d27'), c('#5a4648')
FUR, FUR_S = c('#7a5640'), c('#4f3842')
CAPR, CAPR_S = c('#b83d30'), c('#7e2b3b')
COAT, COAT_S = c('#4a4870'), c('#2f2d4c')
SASH, SASH_S = c('#b5382f'), c('#7f2a3a')
STRAP, STRAP_S, BRASS = c('#96623c'), c('#62403a'), c('#e6bd62')
CUFF, CUFF_S = c('#dcae52'), c('#a37848')
PANT, PANT_S = c('#75634f'), c('#4d4046')
BOOT, BOOT_S = c('#56392f'), c('#35262c')
WHITE, WHITE_S = c('#f6ecd8'), c('#b9a9b4')

A = lambda *p: np.array(p, np.float64)


def limb(a, b, cc, w0, w1, w2):
    """Üç eklemden geçen uzuv: orta çizgi eğridir, kalınlık boyunca değişir. Kapalı biçimin denetim noktalarını döndürür."""
    m = spl([a, b, cc], seg=4)
    t = np.linspace(0, 1, len(m)); w = np.interp(t, [0, 0.5, 1], [w0, w1, w2])
    d = np.gradient(m, axis=0); n = np.stack([-d[:, 1], d[:, 0]], 1); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    return np.vstack([m + n * w[:, None], (m - n * w[:, None])[::-1]])


def capsule(a, b, w0, w1):
    """İki eklem arasında yuvarlak uçlu, incelen parça (üst kol, ön kol)."""
    u = (b - a) / (np.linalg.norm(b - a) + 1e-9); n = A(-u[1], u[0])
    return np.array([a + n * w0, (a + b) / 2 + n * (w0 + w1) / 2 * 1.04, b + n * w1, b + u * w1 * 0.7, b - n * w1, (a + b) / 2 - n * (w0 + w1) / 2 * 1.04, a - n * w0, a - u * w0 * 0.7])


def ik(sh, hand, l1, l2, side, prefer='out'):
    """İki kemikli kol: omuz ve el verilir, dirsek bulunur. İki çözümden dirseği dışa (ya da 'down': aşağı) açılanı seçilir."""
    d = hand - sh; L = float(np.clip(np.linalg.norm(d), 1e-3, l1 + l2 - 0.5))
    a = (l1 * l1 - l2 * l2 + L * L) / (2 * L); h = math.sqrt(max(l1 * l1 - a * a, 0.0))
    u = d / np.linalg.norm(d)
    e = [sh + u * a + A(-u[1], u[0]) * h * b for b in (1, -1)]
    key = (lambda q: q[1]) if prefer == 'down' else (lambda q: side * q[0] + 0.25 * q[1])
    return max(e, key=key)


def lag(cel, pts, y0, y1, amt=1.0):
    """Ardından gelme: sarkan parçanın noktaları, gövdenin son hareketine göre geride kalır; y0'da bağlı, y1'e doğru serbest."""
    P = np.asarray(pts, np.float64); L = getattr(cel, 'lag', None)
    if L is None: return P
    return P + np.clip((P[:, 1] - y0) / (y1 - y0), 0, 1)[:, None] * L * amt


def lit(cel, pts, col, col_s, v=None, w=2.2, smooth=True, line=True, seed=0):
    """Düz dolgu + tek sert gölge (biçimin ışıktan uzağa kaydırılmış kopyasıyla kesişimi) + mürekkep çizgisi."""
    pts = np.asarray(pts, np.float64); v = cel.light if v is None else v
    cel.fill(pts, col, smooth=smooth)
    cel.shade(pts + v, col_s, pts, smooth=smooth)
    if line: cel.line(pts, w, closed=True, smooth=smooth, seed=seed)


def hand(cel, p, kind, side, ang=0.0):
    """El: 'fist' yumruk, 'open' açık avuç (parmaklar yukarı), 'hip' kalçaya dayalı."""
    ca, sa = math.cos(ang), math.sin(ang)
    R = lambda q: np.asarray(q, np.float64) * [side, 1] @ np.array([[ca, sa], [-sa, ca]]) + p
    if kind == 'open':
        palm = R([(-6, 5), (-7.5, -3), (-6, -11), (-3.4, -15.5), (-0.6, -15.5), (0.6, -17), (3.6, -17), (4.4, -15), (7, -14), (8.2, -8), (8.6, -3), (12.5, -5), (13, -1.5), (8, 5), (1, 8)])
        lit(cel, palm, SKIN, SKIN_S, w=1.9, seed=3)
        for q in ((-1.0, -8.5), (2.4, -9), (5.8, -7.5)): cel.line(R([q, (q[0] * 0.9, -4.5)]), 1.0, SKIN_S, taper=(0.1, 0.6), seed=5)
    else:
        if kind == 'sword':                                                           # kara kılıç: eğri namlu, haç balçak
            bl = R([(-2.5, -8), (2.5, -8), (5, -50), (10, -84), (17, -104), (8, -86), (0, -52)])
            cel.fill(bl, c('#3b3a4d')); cel.shade(bl + A(-2.2, 0), c('#8f93b0'), bl); cel.line(bl, 1.6, closed=True, seed=15)
            gd = R([(-11, -9), (11, -9), (11, -5), (-11, -5)]); cel.fill(gd, BRASS, smooth=False); cel.line(gd, 1.3, closed=True, smooth=False, seed=16)
        fist = R([(-7, -3), (-5, -8), (1, -9.5), (7, -7), (9, 0), (7, 6), (0, 8), (-6, 5)])
        lit(cel, fist, SKIN, SKIN_S, w=1.9, seed=4)
        for k in range(3): cel.line(R([(-3 + k * 4, -8.5), (-2.4 + k * 4, -3)]), 1.2, seed=6 + k)
        cel.line(R([(-6, 0), (0, 2.2), (7, 0.5)]), 1.3, seed=9)


def head(cel, o, turn=0.0, tilt=0.0, expr='neutral'):
    """Baş: geniş çene, göğse inen kara sakal, pala bıyık, çatık kaş, kürklü al börk. o: boyun kökü."""
    E = dict(neutral=(0.0, 0.85, 'line'), smug=(-0.25, 0.6, 'grin'), anger=(0.75, 0.8, 'roar'), fear=(-0.7, 1.25, 'o'), blink=(0.0, 0.0, 'line'), grief=(-0.6, 0.45, 'frown'), joy=(-0.3, 0.3, 'grin'))[expr]
    brow, opn, mth = E
    ca, sa = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    T = lambda q: (np.asarray(q, np.float64) @ np.array([[ca, sa], [-sa, ca]])) + o + [0, -22]
    tx = turn * 3.0
    for sx in (-1, 1):                                                    # kulaklar
        lit(cel, T([(sx * 16, -9), (sx * 20.5, -11), (sx * 21.5, -4), (sx * 19, 1), (sx * 16, 0)]), SKIN, SKIN_S, w=1.6, seed=11)
    skull = T([(0, -19), (10, -18), (16.5, -11), (17.5, -1), (15, 9), (8, 16), (0, 18), (-8, 16), (-15, 9), (-17.5, -1), (-16.5, -11), (-10, -18)])
    lit(cel, skull, SKIN, SKIN_S, w=2.0, seed=12)
    cel.shade(T([(-19, -22), (19, -22), (19, -10.5), (8, -9.5), (-8, -9.5), (-19, -10.5)]), SKIN_S, skull)        # börkün alna düşen gölgesi
    beard = T(lag(cel, [(-18.5, -3), (-22.5, 9), (-20, 21), (-13, 31), (-6.5, 29), (0, 37), (6.5, 29), (13, 31), (20, 21), (22.5, 9), (18.5, -3), (14, 6), (7 + tx, 5), (tx, 7), (-7 + tx, 5), (-14, 6)], 8, 37))
    lit(cel, beard, BEARD, BEARD_S, w=2.2, seed=13)
    for k, (x0, y0, x1, y1) in enumerate(((-13, 12, -11, 25), (-5, 13, -5, 26), (4, 13, 5, 26), (12, 12, 11, 24), (-1, 20, 0, 32))):                 # sakalda ışık tutamları
        cel.line(T(lag(cel, [(x0, y0), ((x0 + x1) / 2 + 0.8, (y0 + y1) / 2), (x1, y1)], 8, 37)), 1.5, BEARD_H, taper=(0.3, 0.7), seed=20 + k)
    mx, my = tx, 12.5
    if mth == 'grin':
        m = T([(mx - 8, my - 2.5), (mx, my - 1), (mx + 8, my - 2.5), (mx + 6, my + 3.5), (mx, my + 5), (mx - 6, my + 3.5)])
        cel.fill(m, WHITE); cel.line(m, 1.6, closed=True, seed=31)
        for k in (-3.6, 0, 3.6): cel.line(T([(mx + k, my - 1.6), (mx + k, my + 4.4)]), 1.0, seed=32)
    elif mth == 'roar':
        m = T([(mx - 8, my - 3), (mx, my - 4), (mx + 8, my - 3), (mx + 7, my + 6), (mx, my + 9), (mx - 7, my + 6)])
        cel.fill(m, c('#5a1f2a')); cel.shade(T([(mx - 9, my - 5), (mx + 9, my - 5), (mx + 7, my - 0.5), (mx - 7, my - 0.5)]), WHITE, m)
        cel.shade(T([(mx - 5, my + 9), (mx - 4, my + 5), (mx + 4, my + 5), (mx + 5, my + 9)]), c('#c9584f'), m); cel.line(m, 1.6, closed=True, seed=33)
    elif mth == 'o':
        m = T([(mx - 4, my - 1), (mx, my - 3), (mx + 4, my - 1), (mx + 4, my + 4), (mx, my + 6), (mx - 4, my + 4)])
        cel.fill(m, c('#5a1f2a')); cel.line(m, 1.5, closed=True, seed=34)
    elif mth == 'frown': cel.line(T([(mx - 6, my + 3), (mx, my), (mx + 6, my + 3)]), 1.8, seed=35)
    else: cel.line(T([(mx - 6, my + 0.5), (mx, my + 1.6), (mx + 6, my + 0.2)]), 1.8, seed=36)
    for sx in (-1, 1):                                                    # pala bıyık
        mu = T([(tx, 3.5), (tx + sx * 7, 1.8), (tx + sx * 14, 4.5), (tx + sx * 19.5, 10.5), (tx + sx * 13, 9.5), (tx + sx * 7, 7.5), (tx, 7.8)])
        cel.fill(mu, BEARD); cel.line(mu, 1.6, closed=True, seed=40 + sx)
    nose = T([(tx - 2.5, -4), (tx + 1.5, -4.5), (tx + 4.8, 0.5), (tx + 5.4, 3.6), (tx + 1, 5.6), (tx - 3.8, 4.6), (tx - 4.8, 1.5)])
    cel.fill(nose, SKIN); cel.shade(nose + A(-2.2, 1.2), SKIN_S, nose)
    cel.line(T([(tx + 1.5, -4.5), (tx + 4.8, 0.5), (tx + 5.4, 3.6), (tx + 1, 5.6), (tx - 3.8, 4.6)]), 1.8, taper=(0.5, 0.3), seed=45)
    for sx in (-1, 1):                                                    # gözler ve kaşlar
        ex, ey = sx * 8.2 + tx * 0.7, -3.6
        if opn > 0.05:
            ry = 3.4 * opn
            eye = T([(ex - 4.3, ey), (ex - 2, ey - ry), (ex + 2, ey - ry), (ex + 4.3, ey), (ex + 2, ey + ry * 0.8), (ex - 2, ey + ry * 0.8)])
            cel.fill(eye, WHITE); cel.shade(T([(ex - 5, ey - 4), (ex + 5, ey - 4), (ex + 5, ey - ry * 0.35), (ex - 5, ey - ry * 0.35)]), WHITE_S, eye)
            px = ex + turn * 1.3
            cel.shade(T([(px - 2.1, ey - 2.1), (px + 2.1, ey - 2.1), (px + 2.1, ey + 2.1), (px - 2.1, ey + 2.1)]), c('#2a1c20'), eye)
            cel.line(T([(ex - 4.6, ey + 0.4), (ex - 2, ey - ry - 0.2), (ex + 2, ey - ry - 0.2), (ex + 4.6, ey + 0.4)]), 2.0, seed=50 + sx)
            cel.line(T([(ex - 3.4, ey + ry * 0.8 + 0.3), (ex + 3.4, ey + ry * 0.8 + 0.3)]), 0.9, seed=52 + sx)
        else: cel.line(T([(ex - 4.4, ey), (ex, ey + 1.4), (ex + 4.4, ey)]), 2.0, seed=54 + sx)
        b0 = (ex - sx * 6.4, ey - 4.6 + brow * 3.4); b1 = (ex + sx * 1, ey - 6.6 + abs(brow) * 0.5); b2 = (ex + sx * 7.4, ey - 5.2 - brow * 2.2)
        bw = T([b0, b1, b2, (b2[0], b2[1] + 1.4), (b1[0], b1[1] + 3.0), (b0[0], b0[1] + 3.4)])
        cel.fill(bw, BEARD); cel.line(bw, 1.2, closed=True, seed=56 + sx)
    dome = T([(-17, -19), (-15, -33), (-6, -40.5), (5, -41.5), (14, -36), (17.5, -19)])
    lit(cel, dome, CAPR, CAPR_S, w=2.0, seed=60)
    band = [(-21, -13.5)] + [(-21 + i * 3.5 + (0.8 if i % 2 else -0.6), -11.6 + (1.8 if i % 2 else 0)) for i in range(1, 12)] + [(21, -13.5), (20.5, -22)] + [(20.5 - i * 3.4, -23.5 - (1.6 if i % 2 else 0)) for i in range(1, 12)] + [(-20.5, -22)]
    lit(cel, T(band), FUR, FUR_S, w=2.0, smooth=False, seed=61)
    for k in range(9): cel.line(T([(-17 + k * 4.2, -20.5), (-16.4 + k * 4.2, -15)]), 1.1, FUR_S, taper=(0.2, 0.8), seed=62 + k)
    cel.fill(T([(3, -43.5), (6, -44.5), (7.5, -41.5), (4.5, -40)]), BRASS); cel.line(T([(3, -43.5), (6, -44.5), (7.5, -41.5), (4.5, -40)]), 1.2, closed=True, seed=75)


DUMRUL = dict(k=1.0, sw=39, cw=41, belly=0, coat=(COAT, COAT_S), sash=(SASH, SASH_S), cuff=(CUFF, CUFF_S), pant=(PANT, PANT_S), boot=(BOOT, BOOT_S), straps=True, buckle=True, head=None, back=None)


def human(cel, sp, hl=(-41, -96), hr=(41, -96), kl='fist', kr='fist', expr='neutral', turn=0.0, tilt=0.0, puff=0.0, lean=0.0, sink=0.0, bl='out', br='out', step=None):
    """Bütün figür; sp kişinin ölçü ve renkleridir. hl/hr: sol/sağ elin yeri (ekrana göre); kl/kr el biçimi; puff göğsü şişirir;
    lean gövdeyi yana yatırır; sink dizleri kırıp gövdeyi indirir (cm); bl/br dirseklerin açıldığı yan; step yürüyüş evresi (radyan)."""
    COAT, COAT_S = sp['coat']; SASH, SASH_S = sp['sash']; CUFF, CUFF_S = sp['cuff']; PANT, PANT_S = sp['pant']; BOOT, BOOT_S = sp['boot']
    bw = sp['belly']
    p = puff; dy = sink + (abs(math.sin(step)) * -3.0 if step is not None else 0)
    if sp['back']: sp['back'](cel, lean, dy)
    sh = lambda x, y: (x + lean * (-y) * 0.01 * 14, y + dy if y < -44 else y)        # yatma: yukarı çıktıkça kayar
    S = lambda pts: np.array([sh(x, y) for x, y in pts], np.float64)
    long = sp.get('long', False)
    for sx in (-1, 1):                                                               # bacak ve çizme
        hipx = sx * 15; fx = sx * (15 if long else 21)
        up = max(0.0, math.sin(step + (0 if sx < 0 else math.pi))) * 7 if step is not None else 0.0      # yürürken ayak sırayla kalkar
        lit(cel, limb(A(*sh(hipx, -84)), A(sx * 19 + (sx * dy * 0.5), -44 + dy * 0.5 - up * 0.6), A(fx, -26 - up), 12.5, 11, 9.5), PANT, PANT_S, seed=80 + sx)
        boot = [(fx - sx * 9.5, -33 - up), (fx + sx * 9.5, -33 - up), (fx + sx * 9, -9 - up), (fx + sx * 21, -5 - up), (fx + sx * 21.5, -up), (fx - sx * 10, -up)]
        lit(cel, np.array(boot, np.float64), BOOT, BOOT_S, seed=82 + sx)
        cel.line([(fx - sx * 9, -27 - up), (fx + sx * 9, -26 - up)], 1.3, seed=84)
    sw, cw = sp['sw'] + 3 * p, sp['cw'] + 7 * p
    torso = S([(-13, -153), (13, -153), (sw - 4, -150), (sw + 2, -140), (cw + 1, -122), (cw - 3 + bw, -104), (37 + bw, -92), (40 + bw, -78), (46 + bw * 0.6, -50), (30, -44), (0, -42), (-30, -44), (-46 - bw * 0.6, -50), (-40 - bw, -78), (-37 - bw, -92), (-cw + 3 - bw, -104), (-cw - 1, -122), (-sw - 2, -140), (-sw + 4, -150)])
    if long:                                                                         # yere inen etek
        torso = np.vstack([torso[:8], S([(48 + bw * 0.6, -8), (30, -3), (0, -2), (-30, -3), (-48 - bw * 0.6, -8)]), torso[13:]])
    torso = lag(cel, torso, -80, -4 if long else -44, 0.5 if long else 0.35) * [1, 0] + torso * [0, 1]              # etek gövdenin ardından savrulur (yalnız yana)
    lit(cel, torso, COAT, COAT_S, w=2.6, seed=90)
    cel.line(S([(0, -150), (2, -120), (0, -96)]), 1.4, taper=(0.1, 0.4), seed=91); cel.line(S([(0, -86), (-2, -64), (0, -43)]), 1.4, taper=(0.3, 0.1), seed=92)
    hw = 46 + bw * 0.6; hy = 42 if long else 0
    hem = S([(-hw, -50), (-30, -44), (0, -42), (30, -44), (hw, -50), (hw - 0.5, -56.5), (30, -51), (0, -49), (-30, -51), (-hw + 0.5, -56.5)]) + [0, hy]
    if long: hem = hem + [0, 0]
    cel.fill(hem, CUFF); cel.shade(hem + cel.light, CUFF_S, hem); cel.line(S([(-hw + 0.5, -56.5), (-30, -51), (0, -49), (30, -51), (hw - 0.5, -56.5)]) + [0, hy], 1.3, seed=93)
    for sx in ((-1, 1) if sp['straps'] else ()):                                     # çapraz zımbalı kayışlar
        st = S([(sx * 30, -151), (sx * 38, -146), (-sx * 30, -97), (-sx * 37, -103)])
        lit(cel, st, STRAP, STRAP_S, w=1.6, smooth=False, seed=94 + sx)
        for k in range(5):
            q = A(*sh(sx * (28 - k * 13.4), -143 + k * 10.2)); cel.fill([q + (-1.7, 0), q + (0, -1.7), q + (1.7, 0), q + (0, 1.7)], BRASS)
    sash = S([(-37.5 - bw, -98), (0, -95 + bw * 0.3), (37.5 + bw, -98), (39.5 + bw, -84), (0, -80 + bw * 0.3), (-39.5 - bw, -84)])
    lit(cel, sash, SASH, SASH_S, w=2.0, seed=97)
    if sp['buckle']:
        bk = S([(-7, -96), (7, -96), (7, -82), (-7, -82)]); cel.fill(bk, BRASS, smooth=False); cel.line(bk, 1.5, closed=True, smooth=False, seed=98)
    for sx, hnd, kind, bend in ((-1, hl, kl, bl), (1, hr, kr, br)):                   # kollar: omuz → dirsek → el
        s0 = A(*sh(sx * (sw - 3), -143)); hp = A(*hnd) + (lean * 14 * (-hnd[1]) * 0.01, dy if hnd[1] < -44 else 0)
        el = ik(s0, hp, 33, 31, sx, bend)
        u = (hp - el) / (np.linalg.norm(hp - el) + 1e-9); n = A(-u[1], u[0])
        lit(cel, capsule(s0, el, 12.5 + 1.5 * p, 10.5), COAT, COAT_S, w=2.4, seed=100 + sx)
        lit(cel, capsule(el, hp - u * 7, 10.5, 8.6), COAT, COAT_S, w=2.4, seed=101 + sx)
        cf = np.array([hp - u * 13 + n * 9.6, hp - u * 5 + n * 9, hp - u * 5 - n * 9, hp - u * 13 - n * 9.6])
        lit(cel, cf, CUFF, CUFF_S, w=1.7, smooth=False, seed=103 + sx)
        hand(cel, hp, kind, sx, math.atan2(u[0], -u[1]) if kind == 'open' else math.atan2(u[1], u[0]) * 0.4)
    if sp.get('front'): sp['front'](cel, lean, dy)
    (sp['head'] or head)(cel, A(*sh(0, -150)), turn, tilt, expr)


def dumrul(cel, **pose):
    human(cel, DUMRUL, **pose)


# ----------------------------------------------------------------------------- bezirgân (köprüden geçen yolcu)
TROBE, TROBE_S = c('#7f9a62'), c('#56684f')
TURB, TURB_S = c('#f1e4c8'), c('#b9a8b0')
SACK, SACK_S = c('#b99a6a'), c('#86694f')
EXPR = dict(neutral=(0.0, 0.85, 'line'), smug=(-0.25, 0.6, 'grin'), anger=(0.75, 0.8, 'roar'), fear=(-0.7, 1.25, 'o'), blink=(0.0, 0.0, 'line'), grief=(-0.6, 0.45, 'frown'), joy=(-0.3, 0.3, 'grin'))


def face(cel, T, expr, turn, ey=-3.6, ex0=8.2, brow_col=BEARD, my=12.5, mw=1.0):
    """Ortak yüz takımı: gözler, kaşlar, ağız. T yerelden ekrana çevirir."""
    brow, opn, mth = EXPR[expr]; tx = turn * 3.0
    for sx in (-1, 1):
        ex = sx * ex0 + tx * 0.7
        if opn > 0.05:
            ry = 3.4 * opn
            eye = T([(ex - 4.3, ey), (ex - 2, ey - ry), (ex + 2, ey - ry), (ex + 4.3, ey), (ex + 2, ey + ry * 0.8), (ex - 2, ey + ry * 0.8)])
            cel.fill(eye, WHITE); px = ex + turn * 1.3
            cel.shade(T([(px - 2.1, ey - 2.1), (px + 2.1, ey - 2.1), (px + 2.1, ey + 2.1), (px - 2.1, ey + 2.1)]), c('#2a1c20'), eye)
            cel.line(T([(ex - 4.6, ey + 0.4), (ex - 2, ey - ry - 0.2), (ex + 2, ey - ry - 0.2), (ex + 4.6, ey + 0.4)]), 2.0, seed=50 + sx)
        else: cel.line(T([(ex - 4.4, ey), (ex, ey + 1.4), (ex + 4.4, ey)]), 2.0, seed=54 + sx)
        b0 = (ex - sx * 6.0, ey - 5.2 + brow * 3.4); b1 = (ex + sx * 1, ey - 7.4 + abs(brow) * 0.5); b2 = (ex + sx * 7.0, ey - 5.6 - brow * 2.2)
        cel.line(T([b0, b1, b2]), 2.6, brow_col, taper=(0.15, 0.4), seed=56 + sx)
    mx = tx
    if mth in ('roar', 'o'):
        r = 5.0 * mw if mth == 'roar' else 3.6 * mw
        m = T([(mx - r, my - 2), (mx, my - 3.4), (mx + r, my - 2), (mx + r * 0.9, my + r * 0.9), (mx, my + r * 1.25), (mx - r * 0.9, my + r * 0.9)])
        cel.fill(m, c('#5a1f2a')); cel.line(m, 1.5, closed=True, seed=34)
    elif mth == 'grin':
        m = T([(mx - 6 * mw, my - 2), (mx, my - 0.6), (mx + 6 * mw, my - 2), (mx + 4.5 * mw, my + 3), (mx, my + 4.2), (mx - 4.5 * mw, my + 3)])
        cel.fill(m, WHITE); cel.line(m, 1.5, closed=True, seed=31)
    elif mth == 'frown': cel.line(T([(mx - 5 * mw, my + 2.6), (mx, my), (mx + 5 * mw, my + 2.6)]), 1.8, seed=35)
    else: cel.line(T([(mx - 5 * mw, my + 0.4), (mx, my + 1.4), (mx + 5 * mw, my + 0.2)]), 1.8, seed=36)


def trav_head(cel, o, turn=0.0, tilt=0.0, expr='fear'):
    """Tombul, yuvarlak yüz; ince sarkık bıyık, çifte gerdan, koca ak sarık."""
    ca, sa = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    T = lambda q: (np.asarray(q, np.float64) @ np.array([[ca, sa], [-sa, ca]])) + o + [0, -20]
    tx = turn * 3.0
    for sx in (-1, 1): lit(cel, T([(sx * 18, -6), (sx * 22.5, -8), (sx * 23, -1), (sx * 20.5, 4), (sx * 18, 3)]), SKIN, SKIN_S, w=1.6, seed=11)
    skull = T([(0, -18), (11, -17), (18.5, -9), (20, 2), (17, 13), (9, 20), (0, 22), (-9, 20), (-17, 13), (-20, 2), (-18.5, -9), (-11, -17)])
    lit(cel, skull, SKIN, SKIN_S, w=2.0, seed=12)
    cel.line(T([(-9, 16.5), (0, 19), (9, 16.5)]), 1.3, SKIN_S, seed=14)                       # gerdan
    nose = T([(tx - 3, -1), (tx + 3, -1.4), (tx + 5, 4), (tx, 6.4), (tx - 5, 4)])
    cel.fill(nose, SKIN); cel.shade(nose + A(-2, 1.2), SKIN_S, nose); cel.line(T([(tx + 3, -1.4), (tx + 5, 4), (tx, 6.4), (tx - 4, 4.6)]), 1.7, taper=(0.5, 0.3), seed=45)
    face(cel, T, expr, turn, ey=-4.0, ex0=8.6, my=12.5, mw=0.9)
    for sx in (-1, 1): cel.line(T([(tx + sx * 1, 8), (tx + sx * 8, 8.4), (tx + sx * 13, 15)]), 2.6, BEARD, taper=(0.1, 0.7), seed=40 + sx)
    tb = T([(-22, -9), (-24, -22), (-15, -34), (0, -39), (15, -35), (24, -23), (22, -9), (10, -13), (0, -11.5), (-10, -13)])
    lit(cel, tb, TURB, TURB_S, w=2.1, seed=60)
    for k in range(4): cel.line(T([(-21 + k * 2, -13 - k * 5), (0, -17 - k * 5.4), (21 - k * 2, -14 - k * 5)]), 1.2, TURB_S, taper=(0.2, 0.3), seed=62 + k)
    lit(cel, T([(-3, -40), (3, -41), (4, -36), (-2, -35)]), SASH, SASH_S, w=1.4, seed=70)


def _sack(cel, lean, dy):
    """Sırttaki çuval: omzun üstünden görünür."""
    s = np.array([(-58, -150 + dy), (-66, -118 + dy), (-58, -84 + dy), (-34, -78 + dy), (-20, -110 + dy), (-22, -150 + dy), (-36, -166 + dy), (-50, -164 + dy)], np.float64)
    lit(cel, s, SACK, SACK_S, w=2.2, seed=120)
    cel.line([(-40, -160 + dy), (-36, -168 + dy), (-30, -160 + dy)], 1.6, seed=121)


TRAV = dict(k=0.84, sw=33, cw=38, belly=9, coat=(TROBE, TROBE_S), sash=(c('#c9a45a'), c('#8f6f4c')), cuff=(TURB, TURB_S), pant=(PANT, PANT_S), boot=(c('#7a5a44'), c('#4d3a3c')), straps=False, buckle=False, head=trav_head, back=_sack)
CAST = dict(dumrul=DUMRUL, trav=TRAV)


def coin(cel, x, y, r, seed=0, tilt=1.0):
    """Akçe: eğik altın pul, tek sert gölge."""
    pts = np.array([(x + math.cos(a) * r, y + math.sin(a) * r * tilt) for a in np.linspace(0, 6.283, 9)[:-1]])
    cel.fill(pts, BRASS); cel.shade(pts + [-r * 0.28, r * 0.22], c('#b98a45'), pts); cel.line(pts, 1.5, closed=True, seed=seed)
    cel.line([(x - r * 0.4, y - r * 0.1 * tilt), (x, y - r * 0.45 * tilt), (x + r * 0.4, y - r * 0.1 * tilt)], 1.0, c('#fff0c0'), seed=seed + 1)


# ----------------------------------------------------------------------------- öbür kişiler: ortak baş kurucu
SCARF = [(c('#e9dfe8'), c('#a99bb8')), (c('#c9a45a'), c('#8f6f4c')), (c('#9fb0c6'), c('#6f7a9c'))]
WHT, WHT_S = c('#f3ece0'), c('#b3a6b6')


def mk_head(w=17.0, h=19.0, s=1.0, beard=None, must=False, hat=None, hair=BEARD, nose=1.0, lash=False, eye=1.0, hcol=None):
    """Kişiye özgü baş: ölçüler, sakal ('short' | 'long' | 'point'), bıyık, başlık ('bork' | 'scarf' | 'tall' | 'kalpak' | 'hood' | 'turban' | 'cap')."""
    hc, hs = hcol or (CAPR, CAPR_S)

    def fn(cel, o, turn=0.0, tilt=0.0, expr='neutral'):
        ca, sa = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
        T = lambda q: ((np.asarray(q, np.float64) * s) @ np.array([[ca, sa], [-sa, ca]])) + o + [0, -(h + 1) * s * ca]
        tx = turn * 3.0
        if hat == 'scarf': lit(cel, T(lag(cel, [(-w - 5, -6), (-w - 4, -h - 5), (0, -h - 10), (w + 4, -h - 5), (w + 5, -6), (w + 14, 30), (0, 38), (-w - 14, 30)], 0, 38, 0.8)), hc, hs, w=2.1, seed=58)
        if hat == 'hood': lit(cel, T([(-w - 7, 6), (-w - 8, -h - 2), (0, -h - 15), (w + 8, -h - 2), (w + 7, 6), (w + 12, 30), (0, 36), (-w - 12, 30)]), hc, hs, w=2.2, seed=58)
        if hat in (None, 'bork', 'cap', 'kalpak') and hair:
            hp = T([(-w - 1.5, 4), (-w - 2, -h * 0.7), (0, -h - 2), (w + 2, -h * 0.7), (w + 1.5, 4), (w - 1, -4), (-w + 1, -4)]); cel.fill(hp, hair); cel.line(hp, 1.6, closed=True, seed=57)
        for sx in (-1, 1): lit(cel, T([(sx * (w - 1), -6), (sx * (w + 3.5), -8), (sx * (w + 4), -1), (sx * (w + 1.5), 4), (sx * (w - 1), 3)]), SKIN, SKIN_S, w=1.5, seed=11)
        skull = T([(0, -h), (w * 0.6, -h * 0.94), (w * 0.96, -h * 0.5), (w, 0), (w * 0.86, h * 0.5), (w * 0.5, h * 0.9), (0, h), (-w * 0.5, h * 0.9), (-w * 0.86, h * 0.5), (-w, 0), (-w * 0.96, -h * 0.5), (-w * 0.6, -h * 0.94)])
        lit(cel, skull, SKIN, SKIN_S, w=2.0, seed=12)
        if beard:
            bc, bs = (WHT, WHT_S) if hair == WHT else (hair, BEARD_S)
            L = dict(short=10, long=34, point=24)[beard]
            b = T(lag(cel, [(-w - 0.5, 1), (-w - 2, h * 0.6), (-w * 0.6, h + L * 0.55), (0, h + L) if beard != 'short' else (0, h + L * 0.7), (w * 0.6, h + L * 0.55), (w + 2, h * 0.6), (w + 0.5, 1), (w * 0.7, 7), (tx, 9), (-w * 0.7, 7)], h * 0.5, h + L, 1.2))
            lit(cel, b, bc, bs, w=2.0, seed=13)
        n0 = 4.4 * nose
        ns = T([(tx - n0 * 0.6, -2), (tx + n0 * 0.5, -2.4), (tx + n0, 3.6 * nose), (tx + n0 * 0.9, 6 * nose), (tx, 7 * nose), (tx - n0, 5 * nose)])
        cel.fill(ns, SKIN); cel.shade(ns + A(-1.8, 1.0), SKIN_S, ns); cel.line(T([(tx + n0 * 0.5, -2.4), (tx + n0, 3.6 * nose), (tx + n0 * 0.9, 6 * nose), (tx, 7 * nose)]), 1.6, taper=(0.5, 0.3), seed=45)
        face(cel, lambda q: T(q), expr, turn, ey=-4.2, ex0=w * 0.46, brow_col=(hair or BEARD) if hair != WHT else c('#8d8598'), my=12.2, mw=0.85)
        if lash:
            for sx in (-1, 1): cel.line(T([(sx * w * 0.46 + sx * 4.4, -4.2), (sx * w * 0.46 + sx * 7.4, -6.6)]), 1.5, seed=48 + sx)
        if expr == 'grief':
            for sx in (-1, 1): cel.fill(T([(sx * w * 0.46 - 1.4, 1.5), (sx * w * 0.46 + 1.4, 1.5), (sx * w * 0.46 + 1.8, 7), (sx * w * 0.46, 9.5), (sx * w * 0.46 - 1.8, 7)]), c('#cfe2f2'))
        if must:
            for sx in (-1, 1): cel.line(T([(tx, 8), (tx + sx * 6, 7.6), (tx + sx * 12, 12.5)]), 3.0, hair if hair != WHT else WHT_S, taper=(0.1, 0.7), seed=40 + sx)
        if hat in ('bork', 'kalpak'):
            hh = 22 if hat == 'bork' else 34
            lit(cel, T([(-w - 0.5, -h * 0.72), (-w * 0.85, -h - hh * 0.7), (-w * 0.3, -h - hh), (w * 0.4, -h - hh), (w * 0.85, -h - hh * 0.7), (w + 0.5, -h * 0.72)]), hc, hs, w=2.0, seed=60)
            band = [(-w - 3.5, -h * 0.5)] + [(-w - 3.5 + i * (2 * w + 7) / 10, -h * 0.4 + (1.6 if i % 2 else 0)) for i in range(1, 10)] + [(w + 3.5, -h * 0.5), (w + 3, -h * 0.98)] + [(w + 3 - i * (2 * w + 6) / 10, -h * 1.06 - (1.4 if i % 2 else 0)) for i in range(1, 10)] + [(-w - 3, -h * 0.98)]
            lit(cel, T(band), FUR, FUR_S, w=1.9, smooth=False, seed=61)
        elif hat == 'cap': lit(cel, T([(-w - 1, -h * 0.55), (-w * 0.8, -h - 8), (0, -h - 13), (w * 0.8, -h - 8), (w + 1, -h * 0.55), (0, -h * 0.8)]), hc, hs, w=1.9, seed=60)
        elif hat == 'scarf': lit(cel, T([(-w - 2, -h * 0.35), (0, -h * 0.72), (w + 2, -h * 0.35), (w + 3, -h - 3), (0, -h - 9), (-w - 3, -h - 3)]), hc, hs, w=1.9, seed=60)
        elif hat == 'tall':
            lit(cel, T([(-w - 1, -h * 0.5), (-w * 0.7, -h - 26), (0, -h - 40), (w * 0.7, -h - 26), (w + 1, -h * 0.5), (0, -h * 0.75)]), CAPR, CAPR_S, w=2.0, seed=60)
            lit(cel, T([(-w - 2, -h * 0.4), (0, -h * 0.68), (w + 2, -h * 0.4), (w + 2, -h * 0.72), (0, -h), (-w - 2, -h * 0.72)]), BRASS, c('#b98a45'), w=1.7, seed=61)
            for sx in (-1, 1): cel.line(T(lag(cel, [(sx * (w - 2), 2), (sx * (w + 2), 40), (sx * (w - 1), 82)], 2, 82, 1.5)), 5.5, BEARD, taper=(0, 0.2), seed=63 + sx)      # örgüler
        elif hat == 'hood': lit(cel, T([(-w - 3, -h * 0.25), (-w * 0.5, -h * 0.9), (0, -h * 0.72), (w * 0.5, -h * 0.9), (w + 3, -h * 0.25), (w + 8, -h - 1), (0, -h - 15), (-w - 8, -h - 1)]), hc, hs, w=2.0, seed=60)
        elif hat == 'turban':
            tb = T([(-w - 4, -h * 0.5), (-w - 6, -h - 6), (-w * 0.6, -h - 20), (0, -h - 24), (w * 0.6, -h - 20), (w + 6, -h - 6), (w + 4, -h * 0.5), (0, -h * 0.72)])
            lit(cel, tb, WHT, WHT_S, w=2.1, seed=60)
            for q in range(3): cel.line(T([(-w - 3 + q * 2, -h * 0.7 - q * 6), (0, -h * 0.95 - q * 6.5), (w + 3 - q * 2, -h * 0.74 - q * 6)]), 1.2, WHT_S, taper=(0.2, 0.3), seed=62 + q)
    return fn


def _wings(cel, lean, dy):
    """Azrail'in al kanatları: omuzdan yukarı ve yana açılan üç sıra telek; her telek ayrı çizilir."""
    for sx in (-1, 1):
        root = A(sx * 22, -138 + dy)
        arm = np.array([root, root + (sx * 60, -64), root + (sx * 132, -92), root + (sx * 196, -58)])
        for row, (L0, col, cs) in enumerate(((150, c('#8e2733'), c('#5e1f33')), (104, c('#b5382f'), c('#7f2a3a')), (62, c('#d2553f'), c('#9a3338')))):
            n = 9 - row
            for i in range(n):
                t = (i + 0.5) / n; p = arm[0] * (1 - t) ** 3 + 3 * arm[1] * t * (1 - t) ** 2 + 3 * arm[2] * t * t * (1 - t) + arm[3] * t ** 3
                ang = math.radians(96 - sx * 0 + (t - 0.2) * 62) ; L = L0 * (0.62 + 0.5 * math.sin(t * 2.6))
                d = A(sx * math.cos(ang) * 1.0, math.sin(ang)); nrm = A(-d[1], d[0])
                wd = 11 + L * 0.06
                lg = (cel.lag if getattr(cel, 'lag', None) is not None else np.zeros(2)) * (0.5 + 1.4 * t)          # uçtaki telekler daha çok gecikir
                f = np.array([p - nrm * wd * 0.5 + lg * 0.3, p + d * L * 0.5 - nrm * wd + lg * 0.7, p + d * L + lg, p + d * L * 0.5 + nrm * wd + lg * 0.7, p + nrm * wd * 0.5 + lg * 0.3])
                lit(cel, f, col, cs, w=1.6, seed=200 + row * 20 + i + sx)
        if getattr(cel, 'lag', None) is not None: arm = arm + np.array([0.0, 0.2, 0.55, 1.0])[:, None] * cel.lag * 0.6
        lit(cel, np.vstack([arm + (0, -9), (arm + (0, 9))[::-1]]), c('#7b2433'), c('#521a2c'), w=1.9, seed=260 + sx)


AZ_ROBE = (c('#3f4f86'), c('#27305c'))
MOURN = [dict(k=0.92, sw=31, cw=34, belly=2, coat=cc, sash=(SASH, SASH_S), cuff=(WHT, WHT_S), pant=(PANT, PANT_S), boot=(BOOT, BOOT_S), straps=False, buckle=False, long=True, back=None,
              head=mk_head(15.5, 17.5, hat='scarf', hair=None, lash=True, nose=0.75, hcol=SCARF[i]))
         for i, cc in enumerate(((c('#5f6f9c'), c('#3c456f')), (c('#8a5a6a'), c('#5c3c52')), (c('#6f8a6a'), c('#4a5c52'))))]
CAST.update({
    'mourner0': MOURN[0], 'mourner1': MOURN[1], 'mourner2': MOURN[2],
    'extra': dict(k=0.95, sw=35, cw=37, belly=0, coat=(c('#8a6a4a'), c('#5c4640')), sash=(c('#5f6f9c'), c('#3c456f')), cuff=(CUFF, CUFF_S), pant=(PANT, PANT_S), boot=(BOOT, BOOT_S), straps=False, buckle=True, back=None,
                  head=mk_head(16, 18.5, must=True, hat='bork', hcol=(c('#4f6f8a'), c('#34496a')))),
    'boy': dict(k=0.56, sw=30, cw=32, belly=0, coat=(c('#c9a45a'), c('#8f6f4c')), sash=(SASH, SASH_S), cuff=(WHT, WHT_S), pant=(PANT, PANT_S), boot=(BOOT, BOOT_S), straps=False, buckle=False, back=None,
                head=mk_head(18, 18, s=1.45, hat='cap', nose=0.6, eye=1.2)),
    'azrail': dict(k=1.12, sw=30, cw=30, belly=-4, coat=AZ_ROBE, sash=(c('#27305c'), c('#1b2146')), cuff=AZ_ROBE, pant=AZ_ROBE, boot=(BOOT, BOOT_S), straps=False, buckle=False, long=True, back=_wings,
                   head=mk_head(14, 22, beard='point', hair=WHT, hat='hood', nose=1.5, hcol=AZ_ROBE)),
})
YOUTH = mk_head(15.5, 18, hat='bork', nose=0.8, hcol=(c('#4f6f8a'), c('#34496a')))


def bier(cel, dead=False):
    """Hasta yiğit yorganın altında; ölünce ak kefen. Baş solda, yer y=0."""
    lit(cel, [(-118, -2), (-116, -16), (-70, -20), (-66, -4)], WHT, WHT_S, w=1.8, seed=300)                       # yastık
    YOUTH(cel, A(-78, -22), 0.0, -84, 'blink')
    col = (WHT, WHT_S) if dead else (c('#d9a84e'), c('#a37848'))
    q = [(-72, -2), (-70, -30), (-30, -44), (30, -40), (76, -34), (100, -46), (108, -20), (104, -2)]
    lit(cel, q, *col, w=2.3, seed=301)
    cel.line([(-40, -40), (-30, -20), (-34, -4)], 1.3, seed=302); cel.line([(30, -38), (38, -18), (34, -4)], 1.3, seed=303)
    if not dead:
        for x in (-20, 10, 50): cel.line([(x, -40), (x + 6, -22), (x, -6)], 2.2, SASH, taper=(0.1, 0.1), seed=304 + x)


HORSE, HORSE_S, MANE = c('#efe6d6'), c('#a99bb0'), c('#3a2c30')


def horse(cel, g=None):
    """At: yandan, sola bakar. g: dörtnal evresi (None durur; 0/1 iki anahtar çizim: bacaklar toplanmış / açılmış). Nal y=0."""
    def leg(hx, hy, kx, ky, fx, fy, far):
        col = (HORSE_S, c('#857a94')) if far else (HORSE, HORSE_S)
        lit(cel, limb(A(hx, hy), A(kx, ky), A(fx, fy), 13, 8.5, 6), *col, w=2.0, seed=400 + int(hx))
        lit(cel, [(fx - 8, fy - 3), (fx + 6, fy - 4), (fx + 8, fy + 6), (fx - 10, fy + 6)], c('#3a2c30'), c('#261d27'), w=1.5, smooth=False, seed=410 + int(hx))
    if g is None: P4 = [(-58, -74, -60, -40, -62, -6), (62, -76, 74, -40, 70, -6)]
    elif g < 0.5: P4 = [(-58, -74, -30, -50, -8, -22), (62, -76, 40, -46, 22, -20)]                      # toplanmış
    else: P4 = [(-58, -74, -96, -56, -128, -30), (62, -76, 98, -50, 130, -22)]                            # açılmış
    for hx, hy, kx, ky, fx, fy in P4: leg(hx + 10, hy, kx + 10, ky, fx + 12, fy, True)
    tail = lag(cel, [(88, -112), (120, -118), (140, -84), (132, -40), (118, -58), (104, -88)], -118, -40, 1.6)
    lit(cel, tail, MANE, BEARD_S, w=1.9, seed=420)
    body = [(-84, -112), (-50, -128), (0, -122), (50, -126), (88, -114), (98, -86), (80, -62), (20, -56), (-40, -58), (-80, -64), (-98, -88)]
    lit(cel, body, HORSE, HORSE_S, w=2.5, seed=421)
    for hx, hy, kx, ky, fx, fy in P4: leg(hx, hy, kx, ky, fx, fy, False)
    neck = [(-96, -92), (-70, -124), (-76, -168), (-104, -196), (-128, -180), (-122, -130)]
    lit(cel, neck, HORSE, HORSE_S, w=2.3, seed=422)
    hd = [(-104, -200), (-88, -206), (-80, -186), (-108, -160), (-150, -130), (-168, -128), (-172, -144), (-150, -166), (-124, -190)]
    lit(cel, hd, HORSE, HORSE_S, w=2.2, seed=423)
    lit(cel, [(-96, -204), (-90, -226), (-82, -202)], HORSE, HORSE_S, w=1.6, seed=424)
    cel.fill([(-120, -178), (-114, -182), (-110, -176), (-116, -172)], c('#2a1c20')); cel.line([(-166, -136), (-152, -134)], 1.4, seed=425)
    mane = [(-100, -202), (-84, -190), (-66, -172), (-70, -150), (-60, -128), (-74, -124), (-80, -150), (-88, -176)]
    if getattr(cel, 'lag', None) is not None: mane = np.asarray(mane, np.float64) + np.array([0, 0.5, 1, 1, 1, 0.6, 0.4, 0.2])[:, None] * cel.lag * 0.9
    lit(cel, mane, MANE, BEARD_S, w=1.7, seed=426)
    lit(cel, [(-36, -126), (36, -124), (42, -78), (-40, -80)], SASH, SASH_S, w=1.9, seed=427)                           # eyer örtüsü
    cel.line([(-150, -158), (-118, -160), (-60, -118)], 1.8, SASH_S, taper=(0, 0), seed=428)                             # dizgin


def rider(cel, sp, g=None, **pose):
    """Atlı: binici atın sırtında; gövdesi atın ardından çizilir, yakın bacağı eyerden sarkar."""
    tf = cel.tf
    c_, s_ = math.cos(math.radians(tf[3])), math.sin(math.radians(tf[3]))
    cel.tf = (tf[0] + (0 * c_ + 66 * s_) * tf[2] * (-1 if tf[4] else 1), tf[1] - 66 * tf[2] * c_, tf[2] * sp['k'], tf[3], tf[4])
    human(cel, sp, **pose)
    cel.tf = tf
    horse(cel, g)
    cel.lag = None
    COAT, COAT_S = sp['coat']; BOOT, BOOT_S = sp['boot']
    lit(cel, [(-16, -128), (14, -130), (10, -92), (-22, -84), (-30, -100)], COAT, COAT_S, w=2.1, seed=430)
    lit(cel, [(-30, -98), (-12, -90), (-16, -52), (-44, -44), (-48, -54), (-30, -60)], BOOT, BOOT_S, w=2.0, seed=431)


def _veil(cel, lean, dy):
    """Duvak: başlığın ardından omuzlara ve sırta dökülür (gövdenin arkasında kalır)."""
    lit(cel, lag(cel, [(-20, -196 + dy), (20, -196 + dy), (46, -150 + dy), (56, -92 + dy), (50, -40 + dy), (-50, -40 + dy), (-56, -92 + dy), (-46, -150 + dy)], -190, -40, 1.3), WHT, WHT_S, w=2.0, seed=510)


def _kopuz(cel, lean, dy):
    """Kopuz: armudi gövde kucakta, sap sol omuza uzanır."""
    lit(cel, [(-34, -152 + dy), (-28, -156 + dy), (6, -112 + dy), (0, -106 + dy)], STRAP, STRAP_S, w=1.7, smooth=False, seed=500)
    lit(cel, [(-6, -118 + dy), (14, -122 + dy), (30, -104 + dy), (30, -84 + dy), (14, -70 + dy), (-6, -76 + dy), (-14, -96 + dy)], c('#b07a48'), c('#7a5240'), w=2.1, seed=501)
    cel.fill([(8, -100 + dy), (14, -104 + dy), (20, -98 + dy), (14, -92 + dy)], c('#3a2c30'))
    for q in range(3): cel.line([(-30 + q * 2, -152 + dy), (14 + q * 3, -84 + dy)], 0.9, WHT, taper=(0, 0), seed=503 + q)


CAST.update({
    'father': dict(k=0.9, sw=33, cw=35, belly=3, coat=(c('#8a7a6a'), c('#5c5058')), sash=(c('#5f6f9c'), c('#3c456f')), cuff=(WHT, WHT_S), pant=(PANT, PANT_S), boot=(BOOT, BOOT_S), straps=False, buckle=False, long=True, back=None,
                   head=mk_head(16, 19, beard='long', hair=WHT, must=True, hat='kalpak', nose=1.3, hcol=(c('#5a4648'), c('#3a2c38')))),
    'mother': dict(k=0.86, sw=32, cw=36, belly=5, coat=(c('#7a5670'), c('#523a56')), sash=(c('#c9a45a'), c('#8f6f4c')), cuff=(WHT, WHT_S), pant=(PANT, PANT_S), boot=(BOOT, BOOT_S), straps=False, buckle=False, long=True, back=None,
                   head=mk_head(16.5, 17.5, hat='scarf', hair=None, nose=0.95, hcol=(c('#f1e4c8'), c('#b9a8b0')))),
    'wife': dict(k=0.96, sw=30, cw=32, belly=0, coat=(c('#b5382f'), c('#7f2a3a')), sash=(c('#e6bd62'), c('#b98a45')), cuff=(c('#e6bd62'), c('#b98a45')), pant=(PANT, PANT_S), boot=(BOOT, BOOT_S), straps=False, buckle=False, long=True, back=_veil,
                 head=mk_head(14.5, 18.5, hat='tall', hair=None, lash=True, nose=0.7)),
    'dede': dict(k=1.0, sw=33, cw=35, belly=2, coat=(c('#efe6d2'), c('#b3a6b6')), sash=(c('#3f6f8a'), c('#2c4a66')), cuff=(c('#3f6f8a'), c('#2c4a66')), pant=(PANT, PANT_S), boot=(BOOT, BOOT_S), straps=False, buckle=False, long=True, back=None, front=_kopuz,
                 head=mk_head(15.5, 20, beard='long', hair=WHT, must=True, hat='turban', nose=1.2)),
})
