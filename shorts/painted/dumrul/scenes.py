"""Deli Dumrul (boyalı, iki dakikalık kurgu) — on dört bölümün metni ve çekim listeleri.
Metin onaylanan kısaltmadır: her cümle özgün anlatıdan alınmıştır, uydurma yok. At hep gittiği yöne bakar (sola giderken çevrilmez, sağa giderken flip)."""
from .shots import snap, chain, fx_palm, fx_hits, fx_rain, fx_dove, FLAG_KIND
from .. import paint as P
from . import sets as S

AUDIO = 'shorts/painted/dumrul/audio'
ORDER = ['kopru', 'ovunme', 'oba', 'soru', 'buyruk', 'guvercin', 'at', 'aman', 'dua', 'ana-baba', 'es', 'ikinci-dua', 'bagis', 'dede']
TEXT = dict(zip(ORDER, [
    'Deli Dumrul derler bir er vardı. Kuru bir çayın üstüne köprü yaptırmıştı. Geçenden otuz üç akçe alır, geçmeyenden döve döve kırk akçe alırdı.',
    '“Benden deli, benden güçlü er var mı ki çıksın, benimle savaşsın?” derdi.',
    'Bir gün köprüsünün yamacına bir oba konmuştu. O obada iyi bir yiğit öldü. “Al kanatlı Azrail canını aldı” dediler.',
    'Dumrul, “Azrail dediğiniz kimdir ki adamın canını alır? Ya kadir Allah, Azrail’i gözüme göster; savaşayım, yiğidin canını kurtarayım!” dedi.',
    'Dumrul’un sözü Hak Teala’ya hoş gelmedi. Azrail’e buyurdu: “Var, o deli kavatın canını al.”',
    'Azrail çıkageldi. Dumrul kara kılıcını sıyırıp saldırdı; Azrail bir güvercin oldu, uçtu gitti.',
    'Dumrul evine dönerken Azrail atının gözüne göründü. At ürktü, Dumrul’u yere vurdu; ak göğsünün üstüne Azrail basıp kondu.',
    '“Bre Azrail, aman! Canımı alma!” Azrail dedi: “Bana ne yalvarırsın? Allah’a yalvar.”',
    'Dumrul, “Canımı alacaksan sen al, Azrail’e bırakma” dedi. Bu söz Hak Teala’ya hoş geldi: “Deli Dumrul can yerine can bulsun, kendi canı azat olsun.”',
    'Babasına vardı, can diledi. Babası dedi: “Dünya şirin, can aziz; canıma kıyamam.” Anası da canını vermedi.',
    'Eşine vardı. Kadın dedi: “Göz açıp gördüğüm, gönül verip sevdiğim koç yiğidim! Benim canım senin canına kurban olsun!”',
    'Dumrul yoldaşına kıyamadı, Allah’a yalvardı: “Alırsan ikimizin canını birlikte al, bırakırsan birlikte bırak!”',
    'Hak Teala’ya hoş geldi. Azrail ananın babanın canını aldı; Deli Dumrul yüz kırk yıl daha yoldaşıyla yaşadı.',
    'Dedem Korkut gelip boy boyladı: “Kadir Tanrı seni namerde muhtaç etmesin.”']))

# Okunuş, altyazıdan yalnızca noktalamada ayrılabilir. "Kadir Tanrı" tek öbektir: virgül ondan sonra durur ki ses "Kadir"den sonra duraklayıp bir kişiye seslenir gibi okumasın.
SPOKEN = {'dede': 'Dedem Korkut gelip boy boyladı: “Kadir Tanrı, seni namerde muhtaç etmesin.”'}


def sway(a, b, n=4, u0=0.0, u1=1.0):
    """İki poz arasında tutularak gidip gelme (ağıt, kahkaha)."""
    return [(u0 + (u1 - u0) * i / n, a if i % 2 == 0 else b, 'hold') for i in range(n + 1)]


def M(i, pos, up_=False, **kw):
    """Yas tutan kadın: eller yüzde ya da havada, sallanır."""
    base = dict(k=f'mourner{i}', pos=pos, expr='grief', kl='open', kr='open', hl=(-14, -168) if up_ else (-9, -150), hr=(14, -168) if up_ else (9, -150), tilt=sway(-7, 7, 5), lean=sway(-0.25, 0.25, 5), sink=sway(0, 5, 5))
    base.update(kw); return base


T = S.TOP
DK, DL = (0.3, 11.2, T), (0.3, 10.45, T)             # Dumrul köprünün ortasında; alttan bakılan çekimlerde ön kenarda
FLAG = dict(k='flag', pos=(3.9, 11.2, T))
HIP_L, HIP_R, DOWN_L, DOWN_R = (-41, -96), (41, -96), (-44, -84), (44, -84)
UP_L, UP_R = (-52, -196), (52, -196)
LOW = dict(eye=((-1.1, 5.6, 1.15), (-1.0, 5.9, 1.2)), at=(0.45, 10.4, 5.05), fov=42)
DECK2 = dict(eye=((-4.9, 7.2, 5.5), (-4.6, 7.5, 5.5)), at=(-0.5, 11.2, 4.8), fov=40)
NEAR = dict(eye=((-0.8, 7.9, 5.45), (-0.7, 8.2, 5.45)), at=(0.3, 11.2, 5.5), fov=30)
HV = dict(eye=(0.0, 0.0, 60.0), at=((0.0, 40.0, 80.0), (0.0, 40.0, 86.0)), fov=50)        # gökler: yalnızca bulut ve ışık
AZ = dict(k='azrail', noshadow=True, kl='open', kr='open', light=(-3.0, 2.2), hl=(-34, -100), hr=(34, -100))
AZH = dict(AZ, pos=(0.0, 9.0, 62.3))
OB = dict(set='oba')
BIER = (-12.4, 14.6, T)
D = lambda pos, **kw: dict(dict(k='dumrul', pos=pos, hl=HIP_L, hr=HIP_R), **kw)
SCENES = {}

SCENES['kopru'] = [
    dict(n='Geniş: köprü ve sahibi', c='Deli Dumrul derler|bir er vardı.', eye=((-2.5, -1.2, 1.35), (-2.25, 0.5, 1.4)), at=((0.7, 10.4, 3.25), (0.6, 10.4, 3.5)), reeds=True,
         a=[FLAG, D(DK, hl=snap(0.3, DOWN_L, HIP_L), hr=snap(0.3, DOWN_R, HIP_R), sink=[(0, 0, 'hold'), (0.26, 0, 'lin'), (0.3, 4, 'fast'), (0.35, -1.5, 'lin'), (0.4, 0, 'hold')],
                    puff=[(0, 0, 'hold'), (0.3, 0, 'fast'), (0.35, 1.3, 'lin'), (0.42, 1.0, 'hold')], tilt=[(0, 0, 'hold'), (0.3, 0, 'fast'), (0.37, -4, 'hold')], expr=[(0, 'neutral'), (0.33, 'smug')])]),
    dict(n='Eşya: çatlamış çay yatağı', c='Kuru bir çayın üstüne', eye=((-1.6, 0.6, 0.75), (-1.2, 1.5, 0.75)), at=((0.4, 6.0, 0.0), (0.6, 6.9, 0.0)), fov=50, hal=0.18),
    dict(n='Alt açı: köprüsünün üstünde', c='köprü yaptırmıştı.', **LOW, hal=0.24,
         a=[FLAG, D(DL, hr=chain(snap(0.2, HIP_R, (52, -104), 0.06), [(0.32, (9, -128), 'lin'), (0.4, (13, -124), 'hold')]), br='down',
                    puff=[(0, 1.0, 'hold'), (0.3, 1.0, 'fast'), (0.38, 1.5, 'lin'), (0.5, 1.15, 'hold')], tilt=[(0, -4, 'hold'), (0.3, -4, 'fast'), (0.4, 3, 'hold')], turn=0.4, expr='smug')]),
    dict(n='İkili: bezirgân köprüde', c='Geçenden', **DECK2,
         a=[FLAG, D((0.5, 11.3, T), hl=snap(0.25, HIP_L, (-58, -112)), kl=[(0, 'fist'), (0.25, 'open')], turn=-0.8, expr='smug', puff=1.0),
            dict(k='trav', pos=[(0, (-3.6, 11.1, T), 'lin'), (0.7, (-1.5, 11.1, T), 'hold')], walk=[(0, True), (0.7, False)], hl=(-12, -108), hr=(14, -106), bl='down', br='down', kl='open', kr='open', expr='fear', turn=0.8,
                 sink=[(0, 0, 'hold'), (0.7, 0, 'fast'), (0.8, 7, 'hold')])]),
    dict(n='Eşya: otuz üç akçe', c='otuz üç akçe alır,', eye=(-4.6, 7.5, 5.5), at=(-0.5, 11.2, 4.8), fov=40, focus=16, fx=fx_palm(33)),
    dict(n='Tepki: çayın içinden geçen', c='geçmeyenden', eye=((-2.3, 2.3, 1.3), (-2.1, 2.9, 1.3)), at=(0.3, 9.0, 2.5), fov=52,
         a=[FLAG, D((0.9, 10.5, T), hr=snap(0.45, HIP_R, (58, -196)), turn=-0.9, tilt=[(0, 0, 'hold'), (0.4, 0, 'fast'), (0.5, -9, 'hold')], expr=[(0, 'neutral'), (0.4, 'anger')], lean=[(0, 0, 'hold'), (0.4, 0, 'fast'), (0.5, -0.5, 'hold')]),
            dict(k='trav', pos=[(0, (-2.7, 7.4, 0), 'lin'), (1, (0.9, 7.9, 0), 'hold')], walk=True, hl=(-12, -108), hr=(14, -106), bl='down', br='down', kl='open', kr='open', expr='fear', sink=6, turn=0.8)]),
    dict(n='Yakın: döve döve', c='döve döve', eye=(-0.2, 3.3, 1.4), at=(0.45, 7.8, 1.2), fov=44, shake=0.03, fx=fx_hits((-0.3, 7.8, 1.45), (0.3, 0.7)),
         a=[D((1.2, 7.9, 0), hl=[(0, (-34, -206), 'hold'), (0.22, (-28, -212), 'fast'), (0.3, (-66, -128), 'hold'), (0.45, (-66, -128), 'lin'), (0.6, (-30, -210), 'hold'), (0.64, (-28, -212), 'fast'), (0.7, (-66, -128), 'hold')],
              expr='anger', turn=-0.9, lean=[(0, 0.2, 'hold'), (0.22, 0.2, 'fast'), (0.3, -0.7, 'hold'), (0.45, -0.7, 'lin'), (0.6, 0.2, 'hold'), (0.64, 0.2, 'fast'), (0.7, -0.7, 'hold')], puff=1.0),
            dict(k='trav', pos=(-0.35, 7.8, 0), hl=(-17, -176), hr=(17, -176), kl='open', kr='open', expr='fear', sink=[(0, 12, 'hold'), (0.28, 12, 'fast'), (0.33, 26, 'lin'), (0.5, 14, 'hold'), (0.68, 14, 'fast'), (0.73, 28, 'hold')], tilt=10)]),
    dict(n='Yakın: kırk akçe', c='kırk akçe alırdı.', eye=((0.8, 4.2, 1.45), (0.85, 4.6, 1.45)), at=(1.2, 7.9, 1.42), fov=32, focus=5, fx=fx_rain(40, (1.2, 7.85, 1.56)), hold=0.3,
         a=[D((1.2, 7.9, 0), hr=snap(0.2, HIP_R, (44, -150)), kr=[(0, 'fist'), (0.2, 'open')], expr='joy', puff=1.2, tilt=-5, noshadow=True)]),
]

FLEX = dict(eye=((-4.6, 6.4, 5.2), (-4.3, 6.7, 5.2)), at=(-1.1, 11.2, 4.85), fov=48)
SCENES['ovunme'] = [
    dict(n='Geniş: pazı gösterir', c='“Benden deli,|benden güçlü', **FLEX,
         a=[FLAG, D(DK, hl=snap(0.12, HIP_L, (-52, -178)), hr=snap(0.12, HIP_R, (52, -178)), expr=[(0, 'smug'), (0.12, 'anger')], puff=[(0, 1, 'hold'), (0.12, 1, 'fast'), (0.2, 1.6, 'lin'), (0.3, 1.3, 'hold'), (0.52, 1.3, 'fast'), (0.6, 1.7, 'lin'), (0.7, 1.4, 'hold')],
                    sink=[(0, 0, 'hold'), (0.08, 5, 'fast'), (0.16, -2, 'lin'), (0.24, 0, 'hold'), (0.5, 4, 'fast'), (0.58, -2, 'lin'), (0.66, 0, 'hold')]),
            dict(k='trav', pos=(-2.6, 11.3, T), hl=(-12, -108), hr=(14, -106), bl='down', br='down', kl='open', kr='open', expr='fear', turn=0.9, sink=[(0, 4, 'hold'), (0.14, 4, 'fast'), (0.2, 12, 'hold')])]),
    dict(n='Yakın: haykırış', c='er var mı ki çıksın,', **NEAR, shake=0.012, focus=4,
         a=[D(DK, hl=(-52, -178), hr=(52, -178), expr='anger', puff=1.5, tilt=[(0, -6, 'hold'), (0.3, 6, 'hold'), (0.6, -5, 'hold')], turn=[(0, -0.6, 'hold'), (0.3, 0.6, 'hold'), (0.6, -0.4, 'hold')])]),
    dict(n='İkili: yumruk havada', c='benimle savaşsın?” derdi.', eye=((-4.3, 6.7, 5.2), (-4.6, 6.4, 5.2)), at=(-1.3, 11.2, 4.85), fov=48, hold=0.3,
         a=[FLAG, D(DK, hr=snap(0.15, (52, -178), (60, -204)), expr='anger', puff=1.4, lean=[(0, 0, 'hold'), (0.15, 0, 'fast'), (0.24, -0.5, 'hold')], turn=-0.8),
            dict(k='trav', pos=[(0, (-2.6, 11.3, T), 'hold'), (0.2, (-2.6, 11.3, T), 'slow'), (1.0, (-7.5, 11.4, T), 'hold')], walk=[(0, False), (0.2, True)], flip=True, hl=(-17, -176), hr=(17, -176), kl='open', kr='open', expr='fear', turn=0.9)]),
]

CROWD = [dict(k='bier', pos=BIER, dead=True), M(0, (-14.2, 15.6, T), True), M(1, (-12.6, 16.0, T), sink=24)]
SCENES['oba'] = [
    dict(n='Geniş: oba', c='Bir gün köprüsünün yamacına|bir oba konmuştu.', **OB, eye=((-9.0, -3.0, 6.1), (-9.4, -0.5, 5.9)), at=(-13.0, 18.0, 5.0), fov=52,
         a=[dict(k='extra', pos=(-10.6, 13.0, T), hl=HIP_L, hr=DOWN_R, turn=-0.5), dict(k='mourner0', pos=(-14.6, 15.0, T), hl=DOWN_L, hr=DOWN_R, turn=0.6),
            dict(k='boy', pos=[(0, (-15.5, 12.0, T), 'lin'), (1, (-11.8, 11.4, T), 'hold')], walk=True, hl=(-40, -130), hr=(40, -130), expr='joy')]),
    dict(n='Geniş: yiğit ölür, ışık söner', c='O obada iyi bir yiğit|öldü.', **OB, eye=((-10.4, 8.4, 5.3), (-10.7, 8.0, 5.6)), at=(-12.2, 14.6, 4.6), fov=42, dim=[(0, 0.0, 'lin'), (0.5, 0.0, 'lin'), (0.9, 0.26, 'hold')], rays=[(0, 0.7, 'lin'), (0.55, 0.0, 'hold')],
         a=[dict(k='bier', pos=BIER, dead=[(0, False), (0.5, True)]),
            M(1, (-13.0, 15.4, T), sink=28, lean=0, tilt=[(0, 0, 'hold'), (0.5, 0, 'fast'), (0.6, 14, 'hold')], hl=[(0, (-9, -150), 'hold'), (0.5, (-9, -150), 'fast'), (0.6, (-30, -186), 'hold')], hr=[(0, (9, -150), 'hold'), (0.5, (9, -150), 'fast'), (0.6, (30, -186), 'hold')])]),
    dict(n='Geniş: al kanatlı Azrail', c='“Al kanatlı Azrail|canını aldı” dediler.', **OB, eye=((-11.2, 5.6, 5.4), (-11.3, 5.2, 5.2)), at=(-12.4, 15.0, 7.2), fov=54, rays=0.25, hold=0.3,
         a=[dict(k='bier', pos=BIER, dead=True), M(0, (-14.2, 15.6, T), True, tilt=-10, lean=0), M(2, (-10.6, 15.4, T), hl=(-6, -150), hr=snap(0.2, (9, -150), (34, -196)), tilt=8, lean=0),
            dict(AZ, pos=(-12.4, 13.6, T), up=[(0, 3.3, 'lin'), (1, 3.7, 'hold')])]),
]

WIDE4 = dict(eye=((-9.2, 4.6, 6.0), (-9.5, 5.1, 5.9)), at=(-10.4, 14.4, 5.0), fov=56)
RP = (-9.0, 13.2, T)                                  # atlı Dumrul'un durduğu yer; at sola (obaya) bakar
RC = dict(eye=((-7.8, 8.6, 6.3), (-7.9, 8.9, 6.3)), at=(-9.1, 13.2, 6.2), fov=32)
RID = dict(k='rider', who='dumrul', hl=(-40, -118), hr=(40, -118))
SCENES['soru'] = [
    dict(n='Geniş: dörtnala gelir', c='Dumrul, “Azrail dediğiniz|kimdir ki', **OB, **WIDE4,
         a=CROWD + [dict(RID, pos=[(0, (-2.5, 12.4, T), 'lin'), (0.42, (-8.2, 13.1, T), 'fast'), (0.5, RP, 'hold')], gallop=[(0, True), (0.45, False)], expr=[(0, 'anger'), (0.5, 'smug')], turn=-0.7)]),
    dict(n='Yakın: yumruk', c='adamın canını alır?', **OB, **RC, focus=4, shake=0.01, a=[dict(RID, pos=RP, hr=snap(0.15, (40, -118), (54, -190)), expr='anger', puff=1.3, turn=-0.5)]),
    dict(n='Geniş: göğe seslenir', c='Ya kadir Allah,', **OB, eye=((-9.4, 7.0, 4.9), (-9.3, 7.4, 4.8)), at=(-9.0, 13.2, 7.0), fov=50, rays=[(0, 0.0, 'lin'), (0.4, 0.75, 'hold')],
         a=[dict(RID, pos=RP, hl=snap(0.1, (-40, -118), UP_L), hr=snap(0.1, (40, -118), UP_R), kl='open', kr='open', expr='anger', tilt=-8)]),
    dict(n='Çok yakın: gözler', c='Azrail’i gözüme göster;', **OB, eye=(-8.4, 10.6, 6.5), at=(-9.05, 13.2, 6.5), fov=20, focus=6, a=[dict(RID, pos=RP, expr='anger', turn=[(0, -0.9, 'hold'), (0.5, 0.9, 'hold')])]),
    dict(n='Geniş: kılıcı savurur', c='savaşayım,|yiğidin canını kurtarayım!” dedi.', **OB, **WIDE4, hold=0.3,
         a=CROWD + [dict(RID, pos=RP, kr='sword', hr=[(0, (50, -150), 'hold'), (0.1, (30, -196), 'fast'), (0.2, (72, -140), 'hold'), (0.45, (34, -198), 'fast'), (0.55, (40, -200), 'hold')],
                         lean=[(0, 0, 'hold'), (0.1, 0.3, 'fast'), (0.2, -0.4, 'hold'), (0.45, 0.0, 'hold')], expr='anger', puff=1.3)]),
]

SCENES['buyruk'] = [
    dict(n='Geniş: gök kararır', c='Dumrul’un sözü|Hak Teala’ya|hoş gelmedi.', **HV, dim=[(0, 0.0, 'lin'), (0.7, 0.3, 'hold')], rays=[(0, 0.3, 'lin'), (0.5, 0.9, 'hold')]),
    dict(n='Geniş: Azrail huzurda', c='Azrail’e buyurdu:', **HV, rays=0.8, a=[dict(AZH, hl=(-12, -110), hr=(12, -110), bl='down', br='down', tilt=14, expr='blink')]),
    dict(n='Geniş: Azrail süzülür', c='“Var, o deli kavatın|canını al.”', **HV, rays=0.6, hold=0.3,
         a=[dict(AZH, hl=snap(0.15, (-12, -110), (-58, -120)), hr=snap(0.15, (12, -110), (58, -120)), expr=[(0, 'neutral'), (0.3, 'anger')], tilt=[(0, 14, 'hold'), (0.12, 14, 'fast'), (0.2, -4, 'hold'), (0.5, 10, 'hold')],
                 up=[(0, 0.0, 'hold'), (0.2, 0.0, 'fast'), (0.35, 0.6, 'hold'), (0.5, 0.9, 'slow'), (0.95, -9.0, 'hold')])]),
]

AZP = (-0.9, 12.3, T)
DECK3 = dict(eye=((-4.6, 5.6, 5.6), (-4.3, 5.9, 5.6)), at=(0.4, 11.2, 5.2), fov=50)
SCENES['guvercin'] = [
    dict(n='İkili: Azrail köprüye iner', c='Azrail çıkageldi.', **DECK3,
         a=[FLAG, D((1.9, 10.3, T), expr=[(0, 'smug'), (0.3, 'fear')], turn=-0.8, sink=[(0, 0, 'hold'), (0.3, 0, 'fast'), (0.4, 7, 'hold')], hl=snap(0.3, HIP_L, (-30, -140)), kl=[(0, 'fist'), (0.3, 'open')]),
            dict(AZ, pos=AZP, up=[(0, 5.0, 'fast'), (0.4, 0.5, 'lin'), (0.55, 0.0, 'hold')], turn=0.6)]),
    dict(n='İkili: kılıcını sıyırıp saldırır', c='Dumrul kara kılıcını|sıyırıp saldırdı;', **DECK3,
         a=[FLAG, D([(0, (1.9, 10.3, T), 'hold'), (0.45, (1.9, 10.3, T), 'fast'), (0.62, (0.3, 10.4, T), 'hold')], kl=[(0, 'fist'), (0.15, 'sword')], hl=[(0, (-41, -96), 'hold'), (0.12, (-41, -96), 'fast'), (0.22, (-50, -200), 'hold'), (0.45, (-44, -206), 'fast'), (0.6, (-74, -128), 'hold')],
                    expr='anger', turn=-0.9, lean=[(0, 0, 'hold'), (0.45, 0.3, 'fast'), (0.6, -0.8, 'hold')], puff=1.2),
            dict(AZ, pos=AZP, turn=0.6)]),
    dict(n='İkili: güvercin olur', c='Azrail bir güvercin oldu,', **DECK3, fx=fx_dove((AZP[0], AZP[1], T + 1.5), 0.0, (300, 300)),
         a=[FLAG, D((0.3, 10.4, T), kl='sword', hl=(-74, -128), expr='fear', turn=-0.9, lean=-0.8)]),
    dict(n='Geniş: uçtu gitti', c='uçtu gitti.', eye=(0.0, 11.2, 5.6), at=((5.0, 60.0, 9.0), (6.0, 60.0, 17.0)), fov=52, fx=fx_dove((2.0, 30.0, 9.0), 0.0, (880, -260)), hold=0.3),
]

RR = dict(eye=((10.4, 2.6, 5.7), (10.8, 3.0, 5.6)), at=(11.2, 11.4, 5.1), fov=52)       # sağ yakadaki yol
HP = (10.6, 11.4, T)                                  # atın ürktüğü yer
AZR = (14.0, 11.7, T)
LIE = dict(k='dumrul', pos=(13.7, 11.0, T), rot=-90, up=0.3, hl=(-44, -150), hr=(44, -150), kl='open', kr='open', noshadow=True)     # yere serilmiş Dumrul: baş solda
SCENES['at'] = [
    dict(n='Geniş: evine döner', c='Dumrul evine dönerken', **RR,
         a=[dict(RID, flip=True, pos=[(0, (8.0, 11.3, T), 'lin'), (1, (10.0, 11.4, T), 'hold')], gallop=True, expr='smug', turn=0.6)]),
    dict(n='İkili: Azrail atın gözüne görünür', c='Azrail atının gözüne|göründü.', **RR,
         a=[dict(RID, flip=True, pos=[(0, (10.0, 11.4, T), 'fast'), (0.2, HP, 'hold')], gallop=[(0, True), (0.2, False)], expr='smug', turn=0.6), dict(AZ, pos=AZR, up=[(0, 5.0, 'fast'), (0.45, 0.6, 'hold')], flip=True, turn=0.6)]),
    dict(n='Yakın: at şaha kalkar', c='At ürktü,', eye=(10.0, 4.6, 5.4), at=(10.9, 11.4, 5.6), fov=42, shake=0.02,
         a=[dict(RID, flip=True, pos=HP, rot=[(0, 0, 'fast'), (0.3, -30, 'hold')], expr='fear', hl=snap(0.2, (-40, -118), (-50, -180)), hr=snap(0.2, (40, -118), (50, -180)), kl='open', kr='open'), dict(AZ, pos=AZR, up=0.6, flip=True, turn=0.6)]),
    dict(n='Geniş: yere vurur', c='Dumrul’u yere vurdu;', **RR, fx=fx_hits((12.0, 11.0, T + 0.4), (0.42,)),
         a=[dict(k='horse', flip=True, pos=[(0, HP, 'hold'), (0.3, HP, 'lin'), (1, (7.0, 11.6, T), 'hold')], rot=[(0, -30, 'fast'), (0.25, 0, 'hold')], gallop=[(0, False), (0.3, True)]),
            dict(LIE, rot=[(0, -20, 'fast'), (0.42, -90, 'hold')], up=[(0, 2.2, 'slow'), (0.42, 0.3, 'hold')], expr='fear'), dict(AZ, pos=AZR, up=0.6, flip=True, turn=0.6)]),
    dict(n='Geniş: göğsüne konar', c='ak göğsünün üstüne|Azrail basıp kondu.', eye=((11.2, 5.0, 4.9), (11.4, 5.4, 4.8)), at=(12.4, 11.0, 5.0), fov=46, hold=0.3,
         a=[dict(LIE, expr='fear'), dict(AZ, pos=[(0, AZR, 'fast'), (0.45, (12.3, 11.2, T), 'hold')], up=[(0, 0.6, 'lin'), (0.2, 1.6, 'fast'), (0.45, 0.5, 'hold')], flip=True)]),
]

GR = dict(eye=((11.4, 5.4, 4.8), (11.5, 5.7, 4.75)), at=(12.4, 11.0, 5.0), fov=46)
AZC = dict(AZ, pos=(12.3, 11.2, T), up=0.5, flip=True)
SCENES['aman'] = [
    dict(n='İkili: “aman!”', c='“Bre Azrail, aman!|Canımı alma!”', **GR,
         a=[dict(LIE, expr='fear', hl=sway((-44, -150), (-60, -170), 4), hr=sway((44, -150), (60, -170), 4)), dict(AZC)]),
    dict(n='Yakın: Azrail', c='Azrail dedi:|“Bana ne yalvarırsın?', eye=(11.6, 6.6, 6.2), at=(12.3, 11.2, 6.75), fov=34, focus=4, a=[dict(AZC, tilt=[(0, 8, 'hold'), (0.4, -4, 'hold')])]),
    dict(n='Geniş: göğü gösterir', c='Allah’a yalvar.”', eye=((11.4, 5.4, 4.6), (11.4, 5.4, 4.5)), at=(12.4, 11.0, 6.4), fov=50, rays=[(0, 0.0, 'lin'), (0.5, 0.7, 'hold')], hold=0.3,
         a=[dict(LIE, expr='fear'), dict(AZC, hr=snap(0.15, (34, -100), (38, -218)), kr='fist')]),
]

KN = D((12.6, 11.0, T), sink=30, noshadow=False)            # diz çökmüş Dumrul
AZS = dict(AZ, pos=(14.2, 11.5, T), flip=True)
SCENES['dua'] = [
    dict(n='Geniş: diz çöker, göğe döner', c='Dumrul, “Canımı alacaksan|sen al,', eye=((11.6, 5.0, 4.7), (11.7, 5.3, 4.6)), at=(12.9, 11.0, 5.9), fov=48, rays=0.6,
         a=[dict(KN, hl=snap(0.15, HIP_L, UP_L), hr=snap(0.15, HIP_R, UP_R), kl='open', kr='open', expr='grief', tilt=-8), dict(AZS)]),
    dict(n='İkili: Azrail’i gösterir', c='Azrail’e bırakma” dedi.', eye=(11.6, 5.3, 4.9), at=(13.3, 11.2, 5.3), fov=46,
         a=[dict(KN, hl=UP_L, hr=snap(0.2, UP_R, (72, -140)), kl='open', kr='open', expr='grief', turn=0.8), dict(AZS)]),
    dict(n='Geniş: ışık çoğalır', c='Bu söz Hak Teala’ya|hoş geldi:', **HV, rays=[(0, 0.4, 'lin'), (0.6, 1.0, 'hold')]),
    dict(n='Yakın: huzmenin altında', c='“Deli Dumrul|can yerine can bulsun,', eye=((11.9, 6.4, 4.9), (12.0, 6.8, 4.9)), at=(12.6, 11.0, 5.3), fov=36, rays=0.8, focus=3,
         a=[dict(KN, hl=(-20, -150), hr=(20, -150), kl='open', kr='open', bl='down', br='down', expr=[(0, 'grief'), (0.5, 'neutral')], tilt=-6)]),
    dict(n='Geniş: Azrail geri çekilir', c='kendi canı azat olsun.”', eye=(11.6, 5.3, 4.9), at=(13.3, 11.2, 5.3), fov=46, rays=0.4, hold=0.3,
         a=[dict(KN, hl=(-20, -150), hr=(20, -150), kl='open', kr='open', bl='down', br='down', expr='joy'), dict(AZS, pos=[(0, (14.2, 11.5, T), 'slow'), (1, (15.6, 11.8, T), 'hold')], tilt=10, hl=(-12, -110), hr=(12, -110), bl='down', br='down')]),
]

FA, MO = (-12.6, 15.4, T), (-14.3, 15.9, T)
OW = dict(eye=((-10.2, 6.8, 5.7), (-10.5, 7.3, 5.6)), at=(-12.0, 15.2, 5.0), fov=50)
FAT = dict(k='father', pos=FA, hl=(-34, -96), hr=(34, -96))
MOT = dict(k='mother', pos=MO, hl=(-9, -120), hr=(9, -120), bl='down', br='down', kl='open', kr='open')
SCENES['ana-baba'] = [
    dict(n='Geniş: babasına varır', c='Babasına vardı,|can diledi.', **OB, **OW,
         a=[dict(FAT, turn=0.7), dict(MOT, turn=0.8), D([(0, (-8.4, 14.2, T), 'lin'), (0.45, (-10.8, 14.8, T), 'hold')], walk=[(0, True), (0.45, False)], expr='grief', turn=-0.8,
                                                         hl=[(0, HIP_L, 'hold'), (0.5, HIP_L, 'fast'), (0.6, (-58, -120), 'hold')], kl=[(0, 'fist'), (0.5, 'open')], sink=[(0, 0, 'hold'), (0.5, 0, 'fast'), (0.62, 16, 'hold')])]),
    dict(n='Yakın: baba', c='Babası dedi:|“Dünya şirin, can aziz;', **OB, eye=(-11.2, 10.6, 5.5), at=(-12.6, 15.4, 5.45), fov=30, focus=4, a=[dict(FAT, expr='grief', hl=(-12, -118), hr=(12, -118), bl='down', br='down', kl='open', kr='open', tilt=sway(4, -3, 3))]),
    dict(n='İkili: yüz çevirir', c='canıma kıyamam.”', **OB, **OW,
         a=[dict(FAT, expr='grief', turn=[(0, 0.7, 'hold'), (0.25, -0.9, 'hold')], tilt=[(0, 0, 'hold'), (0.25, 8, 'hold')], flip=[(0, False), (0.25, True)]), dict(MOT, turn=0.8), D((-10.8, 14.8, T), expr='grief', turn=-0.8, hl=(-58, -120), kl='open', sink=16)]),
    dict(n='Geniş: ana da vermez', c='Anası da|canını vermedi.', **OB, eye=((-10.9, 7.9, 5.6), (-11.2, 7.2, 5.9)), at=(-12.6, 15.2, 5.0), fov=50, hold=0.3,
         a=[dict(FAT, expr='grief', turn=-0.9, tilt=8), dict(MOT, expr='grief', hl=(-9, -150), hr=(9, -150), turn=[(0, 0.8, 'hold'), (0.3, -0.9, 'hold')], tilt=[(0, 0, 'hold'), (0.3, 10, 'hold')]),
            D((-10.8, 14.8, T), expr='grief', hl=DOWN_L, hr=DOWN_R, sink=[(0, 16, 'lin'), (0.5, 4, 'hold')], tilt=[(0, 0, 'hold'), (0.5, 10, 'hold')]), dict(AZ, pos=(-8.2, 16.4, T), up=0.4)]),
]

WF = (-18.4, 16.6, T)                                 # eşin durduğu yer: kendi otağlarının önü
WW = dict(eye=((-15.6, 8.6, 5.7), (-15.9, 9.0, 5.6)), at=(-17.6, 16.4, 5.0), fov=46)
WIFE = dict(k='wife', pos=WF, hl=(-32, -98), hr=(32, -98), kl='open', kr='open')
BOYS = [dict(k='boy', pos=(-19.3, 15.6, T), hl=(-36, -96), hr=(36, -96), expr='neutral'), dict(k='boy', pos=(-20.2, 16.2, T), hl=(-36, -96), hr=(36, -96), expr='neutral', flip=True)]
SCENES['es'] = [
    dict(n='Geniş: eşine varır', c='Eşine vardı.', **OB, **WW, a=BOYS + [dict(WIFE, turn=0.8), D([(0, (-13.6, 15.6, T), 'lin'), (0.8, (-16.4, 16.2, T), 'hold')], walk=[(0, True), (0.8, False)], expr='grief', turn=-0.8, hl=DOWN_L, hr=DOWN_R)]),
    dict(n='Yakın: eş', c='Kadın dedi:|“Göz açıp gördüğüm,|gönül verip sevdiğim|koç yiğidim!', **OB, eye=((-17.2, 11.4, 5.55), (-17.3, 11.8, 5.55)), at=(-18.4, 16.6, 5.5), fov=30, focus=4,
         a=[dict(WIFE, expr=[(0, 'neutral'), (0.25, 'grief')], hl=[(0, (-32, -98), 'hold'), (0.25, (-32, -98), 'fast'), (0.35, (-12, -124), 'hold')], hr=[(0, (32, -98), 'hold'), (0.25, (32, -98), 'fast'), (0.35, (12, -124), 'hold')], bl='down', br='down', tilt=sway(-3, 4, 4))]),
    dict(n='Geniş: canını sunar', c='Benim canım|senin canına|kurban olsun!”', **OB, **WW, hold=0.3,
         a=BOYS + [dict(WIFE, expr='grief', turn=0.8, hl=snap(0.15, (-12, -124), (-56, -150)), hr=snap(0.15, (12, -124), (56, -150)), pos=[(0, WF, 'hold'), (0.15, WF, 'fast'), (0.3, (-17.9, 16.5, T), 'hold')]),
                   D((-16.4, 16.2, T), expr=[(0, 'grief'), (0.3, 'fear')], turn=-0.8, hl=DOWN_L, hr=DOWN_R), dict(AZ, pos=(-14.0, 17.4, T), up=0.4)]),
]

SCENES['ikinci-dua'] = [
    dict(n='İkili: araya girer', c='Dumrul yoldaşına|kıyamadı,', **OB, **WW,
         a=BOYS + [dict(WIFE, expr='grief', turn=0.8, pos=(-17.9, 16.5, T), hl=(-56, -150), hr=(56, -150)),
                   D([(0, (-16.4, 16.2, T), 'hold'), (0.2, (-16.4, 16.2, T), 'fast'), (0.4, (-16.9, 16.0, T), 'hold')], expr='anger', turn=[(0, -0.8, 'hold'), (0.25, 0.9, 'hold')], hl=snap(0.25, DOWN_L, (-70, -150)), hr=snap(0.25, DOWN_R, (70, -150)), kl='open', kr='open', puff=1.2),
                   dict(AZ, pos=[(0, (-14.0, 17.4, T), 'lin'), (0.5, (-15.2, 16.9, T), 'hold')], up=0.4)]),
    dict(n='Geniş: Allah’a yalvarır', c='Allah’a yalvardı:', **OB, eye=((-15.9, 9.4, 4.9), (-15.9, 9.6, 4.8)), at=(-17.2, 16.2, 6.6), fov=50, rays=[(0, 0.0, 'lin'), (0.5, 0.75, 'hold')],
         a=[dict(WIFE, pos=(-17.9, 16.5, T), expr='grief'), D((-16.9, 16.0, T), hl=snap(0.12, (-70, -150), UP_L), hr=snap(0.12, (70, -150), UP_R), kl='open', kr='open', expr='grief', tilt=-8)]),
    dict(n='İkili: el ele', c='“Alırsan ikimizin canını|birlikte al,', **OB, eye=((-16.2, 10.0, 5.5), (-16.3, 10.4, 5.5)), at=(-17.4, 16.3, 5.2), fov=38, rays=0.5,
         a=[dict(WIFE, pos=(-18.0, 16.5, T), expr='grief', hr=(40, -100), turn=0.4), D((-16.8, 16.3, T), hl=(-44, -100), hr=UP_R, kl='open', kr='open', expr='grief', tilt=-6)]),
    dict(n='Yakın: ikisi birden', c='bırakırsan|birlikte bırak!”', **OB, eye=((-16.6, 11.6, 5.6), (-16.7, 12.0, 5.6)), at=(-17.4, 16.4, 5.45), fov=34, rays=0.6, focus=3, hold=0.3,
         a=[dict(WIFE, pos=(-18.0, 16.5, T), expr='grief', hr=(40, -100), tilt=6), D((-16.8, 16.3, T), hl=(-44, -100), hr=HIP_R, kl='open', expr='grief', tilt=-6)]),
]

SCENES['bagis'] = [
    dict(n='Geniş: ışık ısınır', c='Hak Teala’ya|hoş geldi.', **HV, rays=[(0, 0.5, 'lin'), (0.6, 1.0, 'hold')], wash=(P.rgb('#ffe9b0'), [(0, 0.0, 'lin'), (1, 0.14, 'hold')])),
    dict(n='Geniş: Azrail ana babanın ardında', c='Azrail ananın babanın|canını aldı;', **OB, eye=((-10.9, 7.6, 5.7), (-11.1, 7.2, 5.9)), at=(-13.2, 15.6, 5.3), fov=48, dim=[(0, 0.0, 'lin'), (0.5, 0.0, 'lin'), (0.95, 0.22, 'hold')],
         a=[dict(AZ, pos=(-13.4, 17.2, T), up=[(0, 2.6, 'fast'), (0.4, 0.5, 'hold')], hl=snap(0.45, (-34, -100), (-70, -130)), hr=snap(0.45, (34, -100), (70, -130))),
            dict(FAT, expr=[(0, 'neutral'), (0.5, 'blink')], sink=[(0, 0, 'hold'), (0.5, 0, 'lin'), (0.9, 26, 'hold')], tilt=[(0, 0, 'hold'), (0.5, 0, 'lin'), (0.9, 16, 'hold')]),
            dict(MOT, expr=[(0, 'neutral'), (0.55, 'blink')], sink=[(0, 0, 'hold'), (0.55, 0, 'lin'), (0.95, 26, 'hold')], tilt=[(0, 0, 'hold'), (0.55, 0, 'lin'), (0.95, -16, 'hold')])]),
    dict(n='Geniş: yüz kırk yıl', c='Deli Dumrul|yüz kırk yıl daha|yoldaşıyla yaşadı.', **OB, **WW, hold=0.3,
         a=[dict(BOYS[0], expr='joy', hl=sway((-36, -96), (-40, -150), 6), hr=sway((36, -96), (40, -150), 6)), dict(BOYS[1], expr='joy'), dict(WIFE, pos=(-18.0, 16.5, T), expr='joy', hr=(40, -100), turn=0.4),
            D((-16.8, 16.3, T), hl=(-44, -100), kl='open', expr='joy', puff=sway(1.0, 1.4, 6), tilt=-4)]),
]

DE = (-1.6, 11.2, T)
SCENES['dede'] = [
    dict(n='Geniş: Dede Korkut köprüde', c='Dedem Korkut gelip|boy boyladı:', eye=((-4.9, 6.2, 5.4), (-4.6, 6.6, 5.3)), at=(-0.8, 11.2, 4.9), fov=46,
         a=[FLAG, dict(k='dede', pos=[(0, (-4.4, 11.1, T), 'lin'), (0.45, DE, 'hold')], walk=[(0, True), (0.45, False)], hl=(-20, -128), hr=(18, -92), bl='down', br='down', kl='open', kr='open', expr='joy', turn=0.5, tilt=sway(-3, 3, 5)),
            D((0.6, 11.3, T), expr='joy', turn=-0.6, puff=1.0), dict(k='wife', pos=(1.8, 11.5, T), hl=(-32, -98), hr=(32, -98), kl='open', kr='open', expr='joy', turn=-0.6)]),
    dict(n='Yakın: yom', c='“Kadir Tanrı seni|namerde muhtaç etmesin.”', eye=((-2.6, 7.4, 5.5), (-2.5, 7.8, 5.5)), at=(-1.6, 11.2, 5.5), fov=30, focus=4, rays=0.3, hold=1.0,
         a=[dict(k='dede', pos=DE, hl=(-20, -128), hr=snap(0.3, (18, -92), (44, -170)), bl='down', kl='open', kr='open', expr='joy', tilt=sway(-3, 3, 5))]),
]

for _s in ORDER:
    _t = ' '.join(x['c'].replace('|', ' ') for x in SCENES[_s])
    assert _t == TEXT[_s], f'{_s}: altyazı onaylanan metinle aynı değil\n{_t}\n{TEXT[_s]}'
