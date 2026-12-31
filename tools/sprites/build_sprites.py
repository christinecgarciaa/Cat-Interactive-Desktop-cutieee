"""Builds every Pixel Buddy frame + src/assets/animations.json.
    pip install pillow numpy scipy && python tools/sprites/build_sprites.py
All character art faces RIGHT unless the animation name says otherwise."""
import json, math, os, shutil
import numpy as np
from PIL import Image
from rig import *
from effects import EFFECTS

ASSETS = os.path.join(HERE, '..', '..', 'src', 'assets')
sin = lambda t: math.sin(2 * math.pi * t)
cos = lambda t: math.cos(2 * math.pi * t)

# scale, centre x, floor y for each pose, tuned so the head stays the same size on screen
FIT = {'hero': (.345, 81, 165), 'front': (.56, 33, 105), 'content': (.6, 33, 95), 'curious': (.58, 36, 99),
       'excited': (.57, 46, 105), 'yawn': (.6, 42, 93), 'sad': (.62, 35, 92), 'surprised': (.57, 33, 102),
       'sleep': (.68, 45, 57), 'stretch': (.6, 43, 98), 'relaxed': (.57, 37, 102), 'wave': (.63, 42, 88),
       'playcursor': (.63, 44, 88), 'playtoy': (.62, 50, 94), 'pounce': (.62, 46, 88), 'groom': (.63, 34, 92),
       'cry': (.7, 32, 80), 'treat': (.65, 40, 89), 'loafmeow': (.74, 40, 63), 'loaf': (.76, 35, 58),
       'dance': (.68, 35, 85), 'jumpup': (.66, 45, 86), 'crouch': (.7, 44, 61), 'jump': (.62, 36, 95),
       'happy': (.6, 35, 94)}
EYES = {'hero': [(97, 65, 11, 10), (137, 61.5, 10, 9.5)], 'curious': [(30.5, 42, 7, 6.5), (51, 34, 6, 6.5)],
        'wave': [(31, 36, 6, 6), (52.5, 36, 6, 6)], 'front': [(17, 37, 6, 6), (38, 37, 6, 6)],
        'surprised': [(23.5, 39, 7, 6.5), (45, 36, 5.5, 6.5)], 'dance': [(26, 28, 5.5, 5), (45, 25.5, 5, 5)],
        'crouch': [(65, 44, 5, 5), (77.5, 45.5, 3, 4.5)], 'pounce': [(12, 67.5, 5, 5), (31, 68, 6, 5.5)],
        'playtoy': [(50, 41, 6.5, 6), (33, 37, 3.5, 5)], 'excited': [(46, 39, 6.5, 6.5), (63, 31, 4.5, 6.5)],
        'cry': [(20.5, 32, 6, 6), (40.5, 31, 6, 6)], 'run': [(58, 28.5, 6, 5.5), (72, 28, 3, 6)],
        'sad': [(23, 45, 6.5, 5), (44.5, 42, 6, 5.5)]}


def show(pose, layers, **k):
    s, cx, base = FIT[pose]
    return render(layers, k.pop('s', s), k.pop('cx', cx), k.pop('base', base), **k)


# ------------------------------------------------------------------ rigs
TAIL = [(0, 74), (55, 74), (55, 100), (50, 108), (42, 125), (40, 140), (44, 150), (50, 160), (0, 166)]


def hero(blink=0, breath=0, gaze=(0, 0), tilt=0, nod=0, earL=0, earR=0, tail=0, curl=0, say=0, squash=0, smile=0, mirror=False, lean=0, **k):
    """The main sitting pose: everything the idle set needs."""
    img = lids(grab('hero'), EYES['hero'], blink, smile)
    img = mouth(img, 120, 83, 5, say)
    t, b = split(img, TAIL)
    head = above(92, 9)
    body = [
        shift(E(118, 68, 30, 20, .7), gaze[0], gaze[1]),
        rot(E(74, 20, 15, 20, .45), 82, 46, earL), rot(E(141, 18, 15, 20, .5), 136, 42, earR),
        rot(head, 108, 94, tilt), shift(head, 0, nod),
        shift(lambda x, y: smooth((165 - y) / 75), lean, -breath),
        zoom(E(92, 125, 45, 30, .5), 92, 125, 1 + breath * .008, 1)]
    return show('hero', [(t, [bend(46, 150, tail, 60), rot(above(122, 14), 20, 122, curl)]), (b, body)],
                sy=1 - squash, sx=1 + squash * .6, mirror=mirror, **k)


def sitter(pose, blink=0, breath=0, tilt=0, nod=0, sway=0, neck=50, smile=0, ops=(), paint=None, squash=0, ears=0, **k):
    """Any one-piece seated pose: breathing, nodding, tilting, plus optional extra warps."""
    img = grab(pose)
    if pose in EYES:
        img = lids(img, EYES[pose], blink, smile)
    if paint:
        img = paint(img)
    s, cx, base = FIT[pose]; head = above(neck, 5)
    body = list(ops) + ([zoom(above(18, 5), cx, 24, 1 + ears * .012, 1 - ears * .02)] if ears else [])
    body += [rot(head, cx, neck, tilt), shift(head, sway, nod), shift(lambda x, y: smooth((base - y) / (base - neck + 1)), 0, -breath)]
    return show(pose, [(img, body)], sy=1 - squash, sx=1 + squash * .6, **k)


def side_body(blink=0):
    b = lids(grab('run'), EYES['run'][:1], blink)
    for p in ([(0, 49), (6, 49), (13, 59), (32, 61), (32, 84), (0, 84)], [(28, 57.5), (44, 56), (47, 53.5), (52, 72), (26, 72)],
              [(49, 54), (55, 52), (56.5, 47.5), (61, 46.5), (80, 48), (76, 68), (47, 66)]):
        b = erase(b, p)
    return split(fill(b, [(28, 45), (46, 46), (46, 58), (28, 58)], (228, 210, 194)), [(0, 0), (29, 0), (29, 33), (21, 36), (0, 36)])


def side(paws, bob=0, pitch=0, tail=0, head=(0, 0), blink=0, floor=75, dy=0, ears=0, s=.7, mirror=False, knee=1.0, hips=None):
    """Four-legged side rig. paws = [far hind, far fore, near hind, near fore] as (dx, lift)."""
    t, b = side_body(blink)
    lvl = 9 + pitch
    body = [shift(E(56, 26, 22, 22, .5), *head), rot(lambda x, y: np.ones_like(x), 38, 45, lvl), shift(lambda x, y: np.ones_like(x), 0, bob)]
    if ears:
        body.insert(0, rot(E(45, 14, 7, 11, .5), 48, 24, -ears))
    c, sn = math.cos(math.radians(lvl)), math.sin(math.radians(lvl))

    def hip(x, y):
        u, v = x - 38, y - 45
        return 38 + u * c - v * sn, 45 + u * sn + v * c + bob
    H = [hip(20, 51), hip(54, 46), hip(15, 50), hip(48, 49)]
    far, near = blank(), blank()
    for i, (dx, lift) in enumerate(paws):
        hx, hy = H[i]; px, py = hx + dx, floor - 5 - lift
        hind = i % 2 == 0
        kx = (hx + px) / 2 + (-2.5 if hind else 1.0) * knee + lift * (.3 if hind else .5); ky = (hy + py) / 2 + (1 if hind else 0)
        layer = far if i < 2 else near
        layer = leg(layer, [(hx, hy), (kx, ky), (px, py)], 9.5 if hind else 8.5, far=i < 2, cap=i >= 2)
        if i < 2: far = layer
        else: near = layer
    return render([(t, [bend(24, 36, tail, 26)] + body[-2:]), (far, []), (b, body), (near, [])], s, 41, floor, dy=dy, mirror=mirror)


def gait(p, stride, lift, duty=.6):
    """Paw offset for phase p: planted and sliding back, then swinging forward."""
    p %= 1
    if p < duty:
        return stride * (1 - 2 * p / duty), 0
    q = (p - duty) / (1 - duty)
    return -stride * math.cos(math.pi * q), lift * math.sin(math.pi * q)


def walk(p, mirror=False, **k):
    paws = [gait(p + d, 8, 5) for d in (.5, .75, 0, .25)]
    return side(paws, bob=-.8 * abs(sin(p)), tail=10 * sin(p), head=(0, .8 * cos(2 * p)), mirror=mirror, **k)


def run(p, mirror=False, low=0, tail=0, stride=15, **k):
    paws = [gait(p + d, stride, 8, .42) for d in (.08, .55, 0, .47)]
    return side(paws, bob=2.0 * sin(p + .1) + low, pitch=6 * cos(p + .1), tail=-25 + tail + 14 * sin(p), ears=8, mirror=mirror, dy=-1.5 * max(0, sin(p + .35)), **k)


STAND = [(3, 0), (2, 0), (0, 0), (0, 0)]


def pounce(wig=0, low=0, tail=0, blink=0, **k):
    img = lids(grab('pounce'), EYES['pounce'], blink)
    t, b = split(img, [(60, 0), (90, 0), (90, 24), (78, 30), (69, 28), (60, 20)])
    rump = lambda x, y: smooth((x - 40) / 30) * smooth((84 - y) / 30)
    return show('pounce', [(t, [bend(74, 29, tail, 24), shift(rump, wig, low)]), (b, [shift(rump, wig, low)])], mirror=True, **k)


def crouch(tail=0, blink=0, breath=0, head=0, **k):
    img = lids(grab('crouch'), EYES['crouch'], blink)
    t, b = split(img, [(0, 0), (32, 0), (32, 22), (17, 28), (12, 36), (0, 40)])
    return show('crouch', [(t, [bend(14, 34, tail, 28)]), (b, [shift(E(30, 32, 18, 12, .8), 0, -breath), shift(E(64, 38, 18, 18, .4), 0, head)])], **k)


def leap(pose, spin=0, front=0, hind=0, tail=0, **k):
    ops = {'jumpup': [rot(E(70, 52, 17, 14, .35), 54, 48, front), rot(E(26, 76, 16, 12, .4), 28, 62, hind), rot(E(10, 48, 9, 18, .4), 14, 62, tail)],
           'jump': [rot(E(56, 54, 14, 11, .4), 40, 52, front), rot(E(16, 82, 16, 14, .4), 16, 66, hind)]}[pose]
    return show(pose, [(grab(pose), ops)], spin=spin, **k)


def dance(armL=0, armR=0, legL=0, legR=0, blink=0, smile=0, spin=0, squash=0, **k):
    img = lids(grab('dance'), EYES['dance'], blink, smile)
    ops = [rot(E(9, 45, 13, 9, .4), 21, 47, armL), rot(E(61, 42, 13, 11, .4), 50, 46, armR),
           rot(E(24, 78, 8, 10, .5), 26, 68, legL), rot(E(45, 78, 8, 10, .5), 43, 68, legR)]
    return show('dance', [(img, ops)], spin=spin, sy=1 - squash, **k)


def sleep(b=0, head=0, eye=0, say=0, tail=0, **k):
    img = grab('sleep')
    if eye:
        for cx, cy in ((16, 35.5), (35, 35.5)):
            img = ell(img, cx, cy, 5.5, 1.2 + 2.8 * eye, (43, 33, 33)); img = ell(img, cx, cy + .6, 4.5, .4 + 2.4 * eye, (76, 126, 172))
            img = ell(img, cx, cy + .3, 2.2, .4 + 2.4 * eye, (24, 22, 28))
    img = mouth(img, 24, 49, 3, say)
    back = both(lambda x, y: smooth((x - 48) / 8), lambda x, y: smooth((50 - y) / 34))
    return show('sleep', [(img, [shift(back, 0, -b), shift(E(26, 30, 24, 24, .25), 0, head), rot(E(62, 50, 12, 8, .5), 76, 46, tail)])], mirror=True, **k)


def stretch(reach=0, tail=0, head=0, **k):
    img = grab('stretch')
    img = erase(img, [(24, 10), (50, 10), (52, 25), (46, 30), (24, 34)])  # the sheet drew a second tail
    t, b = split(img, [(58, 0), (80, 0), (80, 24), (72, 32), (62, 29), (58, 20)])
    rump = lambda x, y: smooth((90 - y) / 60) * smooth((x - 24) / 30)
    return show('stretch', [(t, [bend(67, 30, tail, 26), shift(rump, reach * .4, -reach)]), (b, [shift(rump, reach * .4, -reach), shift(E(26, 76, 24, 24, .25), -reach * .5, head)])], mirror=True, **k)


def yawn(o=1.0, tilt=0, **k):
    ops = [zoom(E(31.5, 36, 10, 11, .6), 31.5, 30, .55 + .45 * o, .25 + .75 * o), rot(above(48, 5), 32, 48, tilt)]
    return show('yawn', [(grab('yawn'), ops)], **k)


def arched(shake=0, hump=0, tail=0, hiss=0, **k):
    """Halloween-cat arch. The sheet's version has no face, so graft on the glaring head."""
    b = grab('puffed')
    t, b = split(b, [(0, 0), (24, 0), (26, 40), (24, 52), (0, 52)])
    h = grab('sad')
    h = split(h, [(0, 0), (66, 0), (66, 46), (57, 52), (49, 57), (36, 59.5), (20, 58.5), (11, 52), (0, 42)])[0]
    for cx, cy, d in ((23, 41, 1), (44.5, 38, -1)):  # scowl
        pts = [(cx - 8, cy - 3 - 2.4 * d), (cx + 8, cy - 3 + 2.4 * d), (cx + 8, cy - .2 + 2.4 * d), (cx - 8, cy - .2 - 2.4 * d)]
        h = fill(h, pts, (46, 34, 34))
    h = mouth(h, 35.5, 54, 4.5, hiss)
    b = erase(b, [(82, 18), (100, 18), (100, 58), (76, 58), (80, 40)])
    hop = [zoom(above(22, 5), 32, 26, 1.12, .72), place(.72, 57 + shake, 14)]
    up = lambda x, y: smooth((60 - y) / 40)
    return render([(t, [bend(24, 46, tail, 40)]), (b, [shift(up, 0, -hump)]), (h, hop)], .6, 52, 78, **k)


def loaf(breath=0, nod=0, smile=0, **k):
    return show('loaf', [(grab('loaf'), [shift(E(34, 26, 26, 20, .4), 0, nod), shift(lambda x, y: smooth((56 - y) / 30), 0, -breath)])], **k)


def bored(drop=0, blink=.5, tail=0):
    return crouch(tail=tail, blink=blink, head=drop)


def beg(arm, say=0, nod=0, blink=0):
    """Sitting up with one paw asking."""
    img = lids(grab('hero'), EYES['hero'], blink); img = mouth(img, 120, 83, 5, say)
    t, b = split(img, TAIL)
    b = leg(b, [(122, 124), (136, 122 - arm * .4), (146, 116 - arm)], 17)
    return show('hero', [(t, [bend(46, 150, arm, 60)]), (b, [shift(above(92, 9), 0, nod)])])


def wash(px, py, tilt=0, nod=0):
    """Eyes shut, a licked paw sweeping over the cheek and ear."""
    b = leg(grab('content'), [(44, 74), (55, 66), (px, py)], 11, paw=1.0)
    return show('content', [(b, [rot(above(50, 5), 33, 50, tilt), shift(above(50, 5), 0, nod)])])


def scratching(k_):
    b = grab('relaxed'); a = 5 * k_
    b = leg(b, [(18, 84), (10, 68 + a * .4), (22 + a * .3, 50 + a)], 13, paw=.9)
    return show('relaxed', [(b, [rot(above(50, 5), 45, 50, -9 + 1.2 * k_)])], cx=34)


def yarn(roll=0, dx=0, arm=0, tail=0, blink=0, nod=0):
    img = lids(grab('playtoy'), EYES['playtoy'], blink)
    ball, b = split(img, [(17 + 13 * cos(a / 24), 82.5 + 12.6 * sin(a / 24)) for a in range(24)])
    one = lambda x, y: np.ones_like(x)
    b = leg(b, [(33, 70), (28, 74 + arm * .3), (24, 71 + arm)], 8)
    b = erase(b, [(12, 62), (20, 62), (20, 72), (12, 76)])
    t, b = split(b, [(74, 0), (100, 0), (100, 40), (90, 52), (84, 50), (80, 42), (76, 20)])
    return show('playtoy', [(t, [bend(86, 50, tail, 45)]), (ball, [rot(one, 17, 82.5, roll), shift(one, dx, 0)]), (b, [shift(above(50, 6), 0, nod)])], mirror=True, cx=48)


def treat(size=1.0, nod=0, blink=0, tail=0):
    img = grab('treat')
    y, x = np.mgrid[:img.shape[0], :img.shape[1]] - OFF
    c = img[..., :3]; orange = (c[..., 0] - c[..., 2] > 62) & (x < 30) & (y > 24) & (y < 52)
    orange = nd.binary_closing(orange, iterations=2) & (x < 28)
    snack, body = img.copy(), img.copy(); snack[..., 3] *= orange; body[..., 3] *= ~orange
    body = erase(body, [(0, 24), (18, 24), (21, 33), (25, 45), (27, 49), (26, 56), (24, 64), (18, 60), (0, 52)])
    body = leg(body, [(33, 60), (21, 57), (22, 48)], 10)
    t, body = split(body, [(60, 40), (80, 40), (80, 82), (59, 80), (60, 66)])
    lay = [(t, [bend(62, 74, tail, 28)]), (body, [shift(E(38, 26, 24, 22, .3), 0, nod)])]
    if size > 0:
        lay.insert(1, (snack, [place(size, 28 * (1 - size), 41 * (1 - size))]))
    return show('treat', lay, mirror=True)


def bat(arm, blink=0, tail=0, pose='playcursor', nod=0, sway=0):
    img = grab(pose)
    if pose == 'wave':
        img = lids(img, EYES['wave'], blink, .6)
    sh = {'playcursor': (30, 58), 'wave': (29, 58)}[pose]
    ops = [rot(E(13, 46, 14, 14, .45), *sh, arm), rot(E(80, 64, 10, 14, .4), 76, 76, tail), shift(above(50, 5), sway, nod)]
    return show(pose, [(img, ops)], mirror=True)


# ------------------------------------------------------------------ animation table
ANIMS = {}


def anim(name, group, fps, frames, loop=False, priority=1, effect=None, at=(0, 0), hold=None, faces='right', **extra):
    ANIMS[name] = dict(group=group, fps=fps, loop=loop, priority=priority, frames=frames, faces=faces,
                       **({'effect': effect, 'effectOffset': list(at)} if effect else {}), **({'hold': hold} if hold else {}), **extra)


R = range
# IDLE
anim('sit', 'idle', 6, [hero(breath=b, tail=t) for b, t in ((0, 0), (0, 2), (1.5, 4), (3, 4), (3, 2), (1.5, 0))], loop=True, priority=0, hold=[4, 2, 2, 4, 2, 2])
anim('breathe', 'idle', 6, [hero(breath=1.5 + 1.8 * -cos(i / 8), squash=.006 * cos(i / 8), tail=5 * sin(i / 8)) for i in R(8)], loop=True, priority=0, hold=[3, 1, 1, 2, 3, 1, 1, 2])
anim('blink', 'idle', 12, [hero(blink=b) for b in (0, .45, 1, 1, .5, 0)], priority=0)
anim('look_left', 'idle', 8, [hero(gaze=(x, 0), tilt=-t, tail=-x * .6, blink=b) for x, t, b in ((-3, 0, .5), (-9, 2, 0), (-13, 4, 0), (-13, 4, 0), (-13, 4, 1), (-13, 4, 0), (-7, 2, 0), (0, 0, 0))], priority=0, hold=[1, 1, 3, 3, 1, 3, 1, 1])
anim('look_right', 'idle', 8, [hero(gaze=(x, 0), tilt=t, tail=x, blink=b) for x, t, b in ((2, 0, .5), (5, 2, 0), (8, 4, 0), (8, 5, 0), (8, 5, 1), (8, 4, 0), (4, 2, 0), (0, 0, 0))], priority=0, hold=[1, 1, 3, 3, 1, 3, 1, 1])
anim('look_up', 'idle', 8, [hero(gaze=(0, y), nod=n, tail=-y) for y, n in ((-3, 0), (-7, -2), (-10, -4), (-10, -4), (-10, -3), (-5, -1), (0, 0))], priority=0, hold=[1, 1, 3, 2, 3, 1, 1])
anim('look_down', 'idle', 8, [hero(gaze=(0, y), nod=n, blink=b) for y, n, b in ((3, 1, 0), (7, 4, .2), (9, 6, .35), (9, 6, .35), (9, 5, .35), (5, 2, .15), (0, 0, 0))], priority=0, hold=[1, 1, 3, 2, 3, 1, 1])
anim('head_tilt', 'idle', 8, [hero(tilt=t, blink=b, earR=e) for t, b, e in ((4, 0, 0), (8, 0, 4), (12, 0, 6), (12, 1, 6), (12, 0, 6), (6, 0, 3), (0, 0, 0))], priority=0, hold=[1, 1, 4, 1, 4, 1, 1])
anim('ear_twitch', 'idle', 12, [hero(earL=l, earR=r) for l, r in ((-9, 0), (-15, 0), (-4, 0), (-14, 0), (0, 0), (0, 12), (0, 19), (0, 0))], priority=0)
anim('tail_flick', 'idle', 10, [hero(tail=t, curl=c) for t, c in ((1, 8), (2, 20), (2, 10), (1, -15), (0, -34), (-1, -22), (0, 8), (0, 0))], priority=0)
# MOVEMENT
for d, m in (('right', False), ('left', True)):
    anim(f'walk_{d}', 'movement', 10, [walk(i / 8, m) for i in R(8)], loop=True, faces=d, move=True)
    anim(f'run_{d}', 'movement', 12, [run(i / 6, m) for i in R(6)], loop=True, faces=d, move=True)
anim('jump', 'movement', 10, [crouch(tail=-10, head=1), crouch(tail=-30, head=3), leap('jumpup', dy=-2, front=8), leap('jumpup', dy=-6, front=-4, hind=14, tail=-14),
     leap('jump', dy=-4, front=-6), leap('jump', dy=-5, spin=18, front=6, hind=6, s=.58)], priority=2)
anim('fall', 'movement', 10, [leap('jump', dy=-6, spin=s, front=f, hind=h, s=.55) for s, f, h in ((30, 4, 4), (34, 12, 10), (36, 6, 14), (33, -4, 8))], loop=True, priority=2)
anim('land', 'movement', 10, [leap('jump', spin=40, front=12, hind=4, s=.55, ground=True), crouch(tail=-24, head=3), crouch(tail=-8, head=1, blink=1), hero(squash=.12, blink=1), hero(squash=.05, blink=.4), hero(squash=-.02)], priority=2)
anim('turn_around', 'movement', 10, [side(STAND, tail=8), side(STAND, tail=20, head=(-4, 0), s=.68), sitter('front', sway=2, s=.51), sitter('front', sway=-2, s=.51, mirror=True), side(STAND, tail=20, head=(-4, 0), s=.68, mirror=True), side(STAND, tail=8, mirror=True)], priority=1, flips=True)
# EMOTIONS
anim('happy', 'emotions', 8, [sitter('happy', nod=-n, sway=w, squash=q) for n, w, q in ((0, 0, .05), (2, 1, 0), (3, 2, -.03), (1, 1, 0), (0, 0, .05), (2, -1, 0), (3, -2, -.03), (1, -1, 0))], loop=True, priority=2, effect='sparkles')
anim('content', 'emotions', 6, [sitter('content', breath=b, tilt=t) for b, t in ((0, 0), (1, 1), (2, 2), (2.4, 3), (2, 2), (1, 1))], loop=True, priority=1, hold=[3, 1, 1, 3, 1, 1])
anim('curious', 'emotions', 8, [sitter('curious', tilt=t, nod=n, blink=b) for t, n, b in ((-12, 2, 0), (-5, 1, 0), (0, 0, 0), (3, -1, 0), (3, -1, 1), (3, -1, 0), (0, 0, 0), (-4, 0, 0))], priority=2, effect='question', at=(3, 0), hold=[1, 1, 2, 3, 1, 3, 2, 1])


def _excited(i):
    a = sin(i / 6)
    return show('excited', [(grab('excited'), [rot(E(78, 60, 10, 12, .4), 69, 72, 16 * a), rot(E(12, 66, 11, 18, .35), 20, 88, -10 * a), rot(above(55, 5), 46, 55, 5 * cos(i / 6)), shift(above(55, 5), 0, a)])], dy=-3 * abs(sin(i / 6)), base=105)


anim('excited', 'emotions', 10, [_excited(i) for i in R(6)], loop=True, priority=2, effect='sparkles')
anim('sleepy', 'emotions', 6, [hero(blink=b, nod=n, tilt=t) for b, n, t in ((.4, 0, 0), (.55, 2, 1), (.7, 5, 2), (1, 9, 4), (1, 11, 5), (1, 10, 5), (.3, 1, 0), (.45, 0, 0))], loop=True, priority=1, hold=[2, 2, 2, 2, 3, 2, 1, 3])
anim('sad', 'emotions', 6, [sitter('cry', nod=n, blink=b, ears=6) for n, b in ((0, 0), (1, 0), (2, 0), (3, .5), (3, 1), (3, .5), (2, 0), (1, 0))], loop=True, priority=2, effect='tears', hold=[2, 1, 2, 1, 2, 1, 2, 2])
anim('angry', 'emotions', 10, [arched(shake=s, hump=h, tail=t, hiss=o) for s, h, t, o in ((0, 0, 0, 0), (0, 2, -8, 0), (1, 4, -14, 3), (-1, 4, -10, 4), (1, 4, -14, 4), (-1, 4, -10, 3), (0, 3, -6, 0), (0, 1, 0, 0))], loop=True, priority=2, effect='angry_mark')
anim('surprised', 'emotions', 10, [sitter('surprised', squash=q, dy=d, ops=[zoom(E(e[0], e[1], 9, 9, .4), e[0], e[1], z, z) for e in EYES['surprised']]) for q, d, z in ((.06, 0, 1), (-.05, -3, 1.12), (-.04, -4, 1.22), (0, -1, 1.22), (.03, 0, 1.2), (0, 0, 1.2), (0, 0, 1.12), (0, 0, 1))], priority=3, effect='surprise', hold=[1, 1, 1, 1, 1, 4, 2, 1])
anim('confused', 'emotions', 8, [sitter('curious', tilt=t, mirror=m, blink=b) for t, m, b in ((-8, False, 0), (0, False, 0), (3, False, 0), (-8, False, 1), (-8, True, 1), (0, True, 0), (3, True, 0), (-8, True, 1))], priority=2, effect='question', at=(0, 0), hold=[1, 1, 4, 1, 1, 1, 4, 1])
anim('bored', 'emotions', 6, [bored(d, b, t) for d, b, t in ((0, .45, 0), (1, .5, 12), (2, .55, 22), (2, .55, 8), (2, 1, -4), (2, .55, 0), (1, .5, 14), (0, .45, 6))], loop=True, priority=1, hold=[3, 1, 1, 1, 2, 3, 1, 2])
anim('affectionate', 'emotions', 8, [sitter('happy', sway=4 * sin(i / 8), tilt=9 * sin(i / 8), nod=1.5 * -cos(2 * i / 8)) for i in R(8)], loop=True, priority=2, effect='hearts')
anim('playful', 'emotions', 10, [pounce(wig=2.5 * sin(i / 4), low=-1.5 * abs(cos(i / 4)), tail=22 * sin(i / 8), blink=1 if i == 6 else 0) for i in R(8)], loop=True, priority=2)
anim('scared', 'emotions', 12, [sitter('surprised', sway=.8 * w, nod=n, squash=.1 + .02 * n, ears=14 + 2 * n, cx=33 + w) for w, n in ((0, 0), (1, 1), (-1, 1), (1, 2), (0, 2), (-1, 0))], loop=True, priority=3, effect='sweat')
anim('grumpy', 'emotions', 6, [sitter('sad', blink=b, nod=n, sway=w, tilt=t, ears=7) for b, n, w, t in ((.3, 1, 0, 0), (.35, 1, 0, 0), (.45, 2, 1, -2), (.45, 2, 2, -4), (1, 2, 2, -4), (.45, 2, 2, -4), (.35, 1, 1, -2))], loop=True, priority=2, hold=[3, 1, 1, 3, 1, 3, 1])
# REST AND SLEEP
anim('sleeping', 'sleep', 6, [sleep(b=b, head=h) for b, h in ((0, 0), (1.2, 0), (2.4, -.6), (3, -1), (2.2, -.6), (1, 0))], loop=True, priority=1, effect='zzz', hold=[4, 2, 2, 4, 2, 2])
anim('snoring', 'sleep', 6, [sleep(b=b, head=h, say=m, tail=t) for b, h, m, t in ((0, 0, .8, 0), (2, -1, 1.6, 0), (4, -2, 2.8, 4), (4.6, -2.4, 3.2, 8), (3, -1, 1.8, 4), (1, 0, 1, 0))], loop=True, priority=1, effect='snore_bubble', hold=[2, 1, 2, 3, 1, 2])
anim('stretching', 'sleep', 8, [side(STAND, tail=0), pounce(low=2, blink=1), stretch(-3, -8, 2), stretch(0, 0, 1), stretch(3, 10, 0), stretch(5, 16, 0), stretch(4, 6, 0), stretch(0, 0, 0), side(STAND, blink=1)], priority=2, hold=[1, 1, 1, 1, 1, 5, 2, 1, 1])
anim('yawning', 'sleep', 8, [hero(blink=.5), hero(blink=1, nod=-2, say=3), yawn(.35), yawn(.7, -2), yawn(1, -4), yawn(1.05, -5), yawn(.6, -2), hero(blink=1, say=3), hero(blink=.4)], priority=2, hold=[1, 1, 1, 1, 3, 3, 1, 1, 2])
def _roll(spin, a=0, blink=0, flat=0):
    return dance(spin=spin, armL=a, armR=-a, legL=a, legR=-a, blink=blink, smile=.6, squash=flat, ground=True)


anim('rolling_over', 'sleep', 8, [sleep(head=2), _roll(70, 0, 1), _roll(92, 12), _roll(100, -14, 1), _roll(88, 14, 1), _roll(102, -12), _roll(180, 10, 0, .3), _roll(262, -8), _roll(280, 6, 1), crouch(blink=1, tail=-10)], priority=2, hold=[1, 1, 2, 2, 2, 2, 1, 1, 2, 2])
anim('relaxed', 'sleep', 6, [sitter('relaxed', breath=b, tilt=t) for b, t in ((0, 0), (1, 0), (2, 1), (2.6, 2), (2, 1), (1, 0))], loop=True, priority=1, hold=[3, 1, 1, 3, 1, 1])
anim('waking_up', 'sleep', 6, [sleep(), sleep(head=-1, eye=.3), sleep(head=-2, eye=.8), sleep(head=-1), sleep(head=-3, eye=1), crouch(blink=.5, tail=-10), crouch(tail=6), hero(blink=.6, nod=4), hero(blink=1), hero()], priority=2, hold=[1, 2, 2, 1, 2, 1, 1, 1, 1, 1])
# INTERACTIONS
anim('paw_wave', 'interactions', 10, [bat(a, blink=b, tail=t, pose='wave') for a, b, t in ((0, 0, 0), (12, 0, 4), (20, 0, 0), (8, 0, -4), (-8, 0, 0), (0, 1, 4), (14, 1, 0), (6, 0, -4))], priority=2, repeat=2)
anim('play_cursor', 'interactions', 12, [bat(a, tail=t, nod=n) for a, t, n in ((-14, 0, 1), (-4, 8, 0), (12, 12, -1), (26, 6, -1), (14, 0, 0), (-6, -8, 1), (-18, -4, 2), (-10, 0, 1))], priority=2, repeat=2)
anim('chase_cursor', 'interactions', 12, [run(i / 8, low=2.5, tail=-12 * sin(2 * i / 8), stride=12, floor=74) for i in R(8)], loop=True, priority=2, move=True)
anim('play_yarn', 'interactions', 10, [yarn(roll=r, dx=x, arm=a, tail=t, nod=n, blink=b) for r, x, a, t, n, b in ((0, 0, 0, 0, 0, 0), (0, 0, -7, 6, -1, 0), (12, 0, -3, 10, 0, 0), (-30, -3, 2, 6, 1, 0), (-55, -5, 0, 0, 1, 0), (-40, -4, -5, -6, 0, 0), (-15, -1, -7, -8, -1, 1), (0, 0, -2, -4, 0, 0))], priority=2, repeat=2)
anim('pounce', 'interactions', 10, [pounce(wig=2, tail=10), pounce(wig=-2, tail=-8), pounce(wig=2, low=3, tail=14), leap('jumpup', dy=-3, front=-6), leap('jump', dy=-5, spin=14, s=.58), leap('jump', dy=-3, spin=36, front=10, hind=6, s=.55), pounce(low=5, tail=-10), pounce(tail=8)], priority=2)


def _groom(i):
    a = sin((i + .3) / 6); out = 1 + a
    return sitter('groom', nod=1.6 * a, tilt=2 * a, ops=[shift(E(53, 58, 9, 11, .5), 0, -2.2 * a)], paint=lambda m: ell(m, 48, 50.5 + out, 3.2, 1.6 + 1.1 * out, (226, 112, 116)))


anim('groom', 'interactions', 8, [_groom(i) for i in R(6)], priority=2, repeat=3)
anim('clean_face', 'interactions', 10, [wash(*w) for w in ((52, 54, 0, 1), (53, 48, 2, 3), (52, 42, 4, 4), (50, 36, 7, 5), (47, 38, 8, 6), (46, 43, 6, 5), (48, 49, 3, 3), (50, 54, 1, 2))], priority=2, repeat=2)
anim('scratch', 'interactions', 12, [scratching(k) for k in (0, -1, .4, -1.2, .6, -.8)], priority=2, repeat=3)
anim('petted', 'interactions', 8, [sitter('content', nod=n, tilt=t, squash=q, ears=e) for n, t, q, e in ((1, 0, 0, 4), (3, 3, .03, 10), (5, 5, .06, 14), (5, 2, .06, 14), (5, -3, .06, 14), (4, -5, .04, 10), (2, -2, .01, 6))], loop=True, priority=3, effect='hearts')
anim('ask_food', 'interactions', 8, [beg(a, m, n, b) for a, m, n, b in ((0, 0, 0, 0), (6, 3, -1, 0), (13, 6, -3, 0), (13, 7, -3, 0), (8, 3, -1, 0), (4, 0, 0, 1), (10, 0, 0, 0), (4, 0, 0, 0))], priority=2, effect='food_bubble', repeat=2)
anim('receive_treat', 'interactions', 8, [treat(z, n, tail=t) for z, n, t in ((1, 0, 0), (1, 2, 5), (.88, 0, 8), (.88, 2, 5), (.7, 0, 0), (.7, 2, -5), (.5, 0, -8), (.5, 2, -4), (.3, 0, 0), (0, 2, 5), (0, 0, 8), (0, 1, 3))], priority=3, effect='hearts')
# EXTRAS used by the app
anim('held', 'movement', 8, [dance(armL=a, armR=-a, legL=l, legR=l, blink=b, dy=-1) for a, l, b in ((0, 8, 0), (6, 3, 0), (10, -5, 0), (4, -9, 0), (-4, -4, 1), (-6, 4, 0))], loop=True, priority=5)
anim('meow', 'interactions', 10, [hero(say=s, nod=n, blink=b) for s, n, b in ((0, 0, 0), (3, -1, .2), (7, -3, .5), (9, -4, 1), (8, -3, 1), (4, -1, .4), (0, 0, 0))], priority=2, hold=[1, 1, 1, 2, 2, 1, 1])
anim('purr', 'sleep', 8, [loaf(breath=1 - cos(i / 8), nod=.7 * (i % 2)) for i in R(8)], loop=True, priority=1, effect='notes', at=(0, 4))


# played automatically in between: from -> {to or *: bridge}
TRANSITIONS = {'sleeping': {'snoring': None, '*': 'waking_up'}, 'snoring': {'sleeping': None, '*': 'waking_up'}, 'fall': {'*': 'land'}, 'held': {'*': 'land'}}


def main():
    for g in ('idle', 'movement', 'emotions', 'sleep', 'interactions', 'effects'):
        shutil.rmtree(os.path.join(ASSETS, g), ignore_errors=True)
    out = {'frameSize': SIZE, 'displayScale': 2, 'animations': {}, 'effects': {}}

    def save(group, name, frames):
        d = os.path.join(ASSETS, group, name); os.makedirs(d); names = []
        for i, f in enumerate(frames):
            assert f.shape == (SIZE, SIZE, 4) and set(np.unique(f[..., 3])) <= {0, 255}, name
            Image.fromarray(f, 'RGBA').save(os.path.join(d, f'{name}_{i:02d}.png'), optimize=True)
            names.append(f'{group}/{name}/{name}_{i:02d}.png')
        return names
    for n, a in ANIMS.items():
        fr = [f.result() for f in a.pop('frames')]; g = a.pop('group')
        if len(a.get('hold', fr)) != len(fr):
            raise ValueError(f'{n}: hold/frames mismatch')
        clipped = [i for i, f in enumerate(fr) if f[0, :, 3].any() or f[:, 0, 3].any() or f[:, -1, 3].any()]
        if clipped: print('touches canvas edge:', n, clipped)
        out['animations'][n] = {'status': 'ready', 'category': g, **a, 'frames': save(g, n, fr)}
    for n, (fps, fr) in EFFECTS.items():
        out['effects'][n] = {'status': 'ready', 'category': 'effects', 'fps': fps, 'loop': True, 'frames': save('effects', n, fr)}
    lines = lambda d: ',\n'.join(f'    {json.dumps(k)}: {json.dumps(v)}' for k, v in d.items())
    with open(os.path.join(ASSETS, 'animations.json'), 'w') as f:
        f.write('{\n  "frameSize": 64,\n  "displayScale": 2,\n  "transitions": ' + json.dumps(TRANSITIONS) + ',\n  "animations": {\n' + lines(out['animations']) + '\n  },\n  "effects": {\n' + lines(out['effects']) + '\n  }\n}\n')
    print(len(ANIMS), 'animations,', len(EFFECTS), 'effects,', sum(len(a['frames']) for t in ('animations', 'effects') for a in out[t].values()), 'frames')


if __name__ == '__main__':
    main()
