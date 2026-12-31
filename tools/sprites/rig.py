"""Puppet rig: cuts poses out of the reference sheet, bends them, and renders
crisp 64x64 frames (binary alpha, shared palette, 1px dark outline)."""
import os
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

HERE = os.path.dirname(os.path.abspath(__file__))
SIZE, BASE, PAD, SS = 64, 62, 40, 4
OUTLINE = np.array([43, 33, 33])
# (top, left) of each pose on the reference sheet
POSES = {
    'hero': (6, 23), 'front': (44, 220), 'content': (220, 118), 'curious': (216, 198), 'excited': (210, 282),
    'yawn': (223, 382), 'sad': (224, 476), 'surprised': (214, 672), 'sleep': (257, 770), 'stretch': (219, 864),
    'relaxed': (214, 1048), 'wave': (369, 26), 'playcursor': (368, 119), 'playtoy': (362, 211), 'pounce': (368, 321),
    'groom': (364, 502), 'puffed': (516, 414), 'cry': (511, 613), 'treat': (504, 963), 'loafmeow': (647, 28),
    'loaf': (655, 129), 'dance': (627, 232), 'jumpup': (626, 315), 'crouch': (650, 430), 'run': (71, 971),
    'jump': (43, 1050), 'happy': (220, 30),
}


# ---------------------------------------------------------------- extraction
def _load_sheet():
    im = Image.open(os.path.join(HERE, 'reference-sheet.webp')).convert('RGBA')
    bg = Image.new('RGBA', im.size, (236, 236, 240, 255))
    bg.alpha_composite(im)
    c = np.array(bg.convert('RGB')).astype(float)
    solid = np.array(im)[..., 3] > 200
    lum, sat = c.mean(2), c.max(2) - c.min(2)
    bglike = (lum > 150) & (c[..., 0] - c[..., 2] < 9) & (sat < 22)
    fg = ~nd.binary_propagation(~solid, mask=~solid | bglike)
    fg = nd.binary_opening(fg, structure=np.ones((2, 2)))
    return c, nd.label(fg)[0]


SHEET, LABELS = _load_sheet()
BOXES = {(s[0].start, s[1].start): (i, s) for i, s in enumerate(nd.find_objects(LABELS), 1)}


def _biggest(m):
    lab, k = nd.label(m, np.ones((3, 3)))
    return m if k < 2 else lab == 1 + np.argmax(nd.sum(m, lab, range(1, k + 1)))


_cache = {}


def grab(name):
    """Pose as float RGBA with PAD px margin; coordinates below are pose-local."""
    if name in _cache:
        return _cache[name].copy()
    i, s = BOXES[POSES[name]]
    m, rgb = LABELS[s] == i, SHEET[s]
    if name == 'hero':  # the name plate touches the feet
        m = m[:160].copy(); rgb = rgb[:160]
        m &= ~((rgb[..., 2] > rgb[..., 0] + 4) & (rgb.mean(2) > 130) & (np.arange(160)[:, None] > 150))
        m[158:] = False
    if name == 'cry':  # drop the painted puddle
        m = m & ~((rgb[..., 2] > rgb[..., 0] + 10) & (np.arange(m.shape[0])[:, None] > 60))
        m = _biggest(nd.binary_opening(m, iterations=1))
    if name != 'treat':  # keep the lynx-point blue visible once an eye is only 4px wide
        blue = np.clip((rgb[..., 2] - rgb[..., 0] - 4) / 14, 0, 1)[..., None] * (rgb.mean(2) > 55)[..., None]
        rgb = rgb + blue * (np.array([-14, 14, 34]))
    full = m.copy()
    lum, sat = rgb.mean(2), rgb.max(2) - rgb.min(2)
    for _ in range(4):  # peel leftover drop shadow, stop at the dark outline
        m = m & ~(m & ~nd.binary_erosion(m) & (lum > 105) & (sat < 30))
    m = _biggest(m)
    m = nd.binary_closing(np.pad(m, 8), iterations=4)[8:-8, 8:-8] & full
    o = np.zeros(m.shape + (4,)); o[..., :3] = rgb; o[..., 3] = m
    p = PAD
    _cache[name] = np.pad(o, ((p, p), (p, p), (0, 0)))
    return _cache[name].copy()


# coordinates in this file were read off crops with a 4px margin
OFF = PAD - 4


# ---------------------------------------------------------------- painting (source resolution)
def polymask(shape, pts):
    im = Image.new('L', (shape[1], shape[0]))
    ImageDraw.Draw(im).polygon([(x + OFF, y + OFF) for x, y in pts], fill=1)
    return np.array(im).astype(bool)


def split(img, pts):
    """(part inside polygon, rest)"""
    m = polymask(img.shape, pts)
    a, b = img.copy(), img.copy()
    a[..., 3] *= m; b[..., 3] *= ~m
    return a, b


def erase(img, pts):
    return split(img, pts)[1]


def fill(img, pts, rgb):
    m = nd.gaussian_filter(polymask(img.shape, pts).astype(float), 1.2)[..., None]
    img = img.copy(); img[..., :3] = img[..., :3] * (1 - m) + np.array(rgb) * m
    return img


def _grid(img):
    y, x = np.mgrid[:img.shape[0], :img.shape[1]].astype(float)
    return x - OFF, y - OFF


def lids(img, eyes, t, smile=0.0, width=1.5):
    """Close eyes by t (0 open .. 1 shut). eyes = [(cx, cy, rx, ry)]"""
    if t <= 0:
        return img
    img = img.copy(); x, y = _grid(img)
    for cx, cy, rx, ry in eyes:
        d = ((x - cx) / (rx + 2)) ** 2 + ((y - cy) / (ry + 2)) ** 2
        ring = (d > 1.15) & (d < 1.9) & (img[..., 3] > 0) & (img[..., :3].mean(2) > 150)
        fur = img[ring][:, :3].mean(0) if ring.any() else np.array([214, 194, 176])
        edge = cy - ry - 2 + t * (2 * ry + 2)
        curve = edge + ((smile or -.55) if t >= 1 else .2) * ry * ((x - cx) / rx) ** 2 - (ry * .35 if t >= 1 else 0)
        lid = (d <= 1.0) & ((y < curve) | (t >= 1))
        soft = np.clip((1.0 - d) * 4, 0, 1)[lid][:, None] if t >= 1 else 1
        img[lid, :3] = fur * .97 * soft + np.minimum(img[lid, :3] + 60, fur) * (1 - soft)
        w = width * rx / 6
        line = (np.abs(y - curve) <= w * .8) & (np.abs(x - cx) <= rx * 1.05)
        img[line, :3] = (48, 36, 34)
    return img


def ell(img, cx, cy, rx, ry, rgb, solid=False):
    img = img.copy(); x, y = _grid(img)
    m = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1
    img[m, :3] = rgb
    if solid:
        img[m, 3] = 1
    return img


def mouth(img, cx, cy, rx, ry):
    if ry <= 0:
        return img
    img = ell(img, cx, cy, rx + rx * .3, ry + rx * .3, (52, 32, 32))
    img = ell(img, cx, cy, rx, ry, (120, 52, 54))
    return ell(img, cx, cy + ry * .4, rx * .7, ry * .5, (214, 122, 118))


def blank():
    return np.zeros((230, 230, 4))


def leg(img, pts, w=9, far=False, cap=True, paw=1.0):
    """Tube leg through pts (hip..paw) in the style of the sheet. Drawn onto img."""
    z = 4; H, W = img.shape[:2]
    P = [((x + OFF) * z, (y + OFF) * z) for x, y in pts]
    base = (150, 131, 120) if far else (216, 196, 178)
    toe = (178, 158, 146) if far else (229, 212, 196)
    stripe = (122, 105, 97) if far else (176, 154, 139)

    def tube(extra):
        m = Image.new('L', (W * z, H * z)); d = ImageDraw.Draw(m); r = (w / 2 + extra) * z
        d.line(P, fill=255, width=int(2 * r), joint='curve')
        for x, y in P[1:]:
            d.ellipse([x - r, y - r, x + r, y + r], fill=255)
        x, y = P[0]; d.ellipse([x - r, y - r, x + r, y + r], fill=255)
        x, y = P[-1]; q = r * 1.12 * paw
        d.ellipse([x - q * .9, y - q * .9, x + q * 1.25, y + q * .85], fill=255)
        return np.array(m.resize((W, H), Image.BOX)) / 255.
    outer, inner = tube(1.6), tube(0)
    x, y = _grid(img)
    if cap:  # let the hip melt into the body instead of outlining it
        d = np.hypot(x - pts[0][0], y - pts[0][1])
        melt = smooth((d - w * .25) / (w * .75))
        outer, inner = np.where(d < w * .95, inner, outer) * melt, inner * np.maximum(melt, 1e-3)
        inner = np.where(d < w * .95, 1, inner)
    a = np.array(pts, float); tip = a[-1]; tot = np.hypot(*(a[-1] - a[0])) + 1e-6
    dist = np.hypot(x - tip[0], y - tip[1])
    col = np.empty(img.shape[:2] + (3,)); col[:] = base
    col[(dist > w * .95) & (dist < w * 1.25) | (dist > w * 1.65) & (dist < w * 1.95) & (tot > w * 2)] = stripe
    col[dist < w * .75] = toe
    col = col * inner[..., None] + np.array(OUTLINE) * (1 - inner[..., None])
    o = outer[..., None]
    img = img.copy()
    img[..., :3] = np.where(img[..., 3:] > 0, img[..., :3] * (1 - o) + col * o, col)
    img[..., 3] = np.maximum(img[..., 3], outer)
    return img


# ---------------------------------------------------------------- warps (inverse maps on pose-local coords)
def smooth(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)


def E(cx, cy, rx, ry, f=.6):
    return lambda x, y: smooth((1 + f - np.hypot((x - cx) / rx, (y - cy) / ry)) / f)


def above(y0, f=6):
    return lambda x, y: smooth((y0 + f - y) / (2 * f))


def left(x0, f=4):
    return lambda x, y: smooth((x0 + f - x) / (2 * f))


def both(a, b):
    return lambda x, y: a(x, y) * b(x, y)


def _inverse(D):
    def inv(x, y):
        X, Y = x, y
        for _ in range(6):
            dx, dy = D(X, Y); X, Y = x - dx, y - dy
        return X, Y
    return inv


def shift(w, dx, dy):
    return _inverse(lambda x, y: (dx * w(x, y), dy * w(x, y)))


def rot(w, px, py, deg):
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg))

    def D(x, y):
        u, v, k = x - px, y - py, w(x, y)
        return k * (u * c - v * s - u), k * (u * s + v * c - v)
    return _inverse(D)


def zoom(w, px, py, sx, sy):
    return _inverse(lambda x, y: ((x - px) * (sx - 1) * w(x, y), (y - py) * (sy - 1) * w(x, y)))


def bend(px, py, deg, R):
    """Bend a limb: rotation grows with distance from the root (exact inverse)."""
    def inv(x, y):
        u, v = x - px, y - py
        a = -np.radians(deg) * np.clip(np.hypot(u, v) / R, 0, 1)
        return px + u * np.cos(a) - v * np.sin(a), py + u * np.sin(a) + v * np.cos(a)
    return inv


def place(s, ox, oy, px=0, py=0, deg=0):
    """Put another pose's coordinate frame at (ox, oy) scaled by s, spun about its (px, py)."""
    a = -np.radians(deg)

    def inv(x, y):
        u, v = (x - ox) / s, (y - oy) / s
        return px + u * np.cos(a) - v * np.sin(a), py + u * np.sin(a) + v * np.cos(a)
    return inv


# ---------------------------------------------------------------- rendering
def _adjust(rgb):
    m = rgb.mean(-1, keepdims=True)
    return np.clip(((m + (rgb - m) * 1.22) - 128) * 1.13 + 130, 0, 255)


def _palette():
    px = []
    for n in ('hero', 'front', 'treat', 'sleep', 'run'):
        o = grab(n); q = _adjust(o[o[..., 3] > 0][:, :3]); s = q[:, 0] - q[:, 2]
        px.append(q[(s > 4) & (s < 70)])
    px = np.concatenate(px).astype('uint8')
    pal = Image.fromarray(px[None]).quantize(20, method=0, kmeans=3).getpalette()[:60]
    accents = [(23, 20, 26), (28, 50, 80), (52, 98, 142), (92, 154, 200), (160, 210, 236), (255, 255, 255),
               (232, 176, 170), (212, 142, 140), (176, 92, 90), (122, 50, 54), (222, 62, 52), (164, 36, 40),
               (246, 120, 98), (226, 146, 66), (176, 98, 38), (250, 190, 104)]
    return np.vstack([np.array(pal).reshape(-1, 3), accents, OUTLINE[None]]).astype(float)


PAL = None


POOL = ThreadPoolExecutor(os.cpu_count())


def render(*a, **k):
    """Queue a frame; scipy drops the GIL while sampling, so frames render in parallel."""
    global PAL
    if PAL is None:
        PAL = _palette()
    return POOL.submit(_render, *a, **k)


def _render(layers, s, cx, base, dx=0, dy=0, mirror=False, spin=0, sx=1, sy=1, ground=False):
    """layers: [(rgba, [inverse warps])], back to front. (cx, base) lands on (32, BASE)."""
    n = SS
    g = (np.arange(SIZE * n) + .5) / n
    gx, gy = np.meshgrid(g, g)
    if mirror:
        gx = SIZE - gx
    X = (gx - 32 - dx) / (s * sx); Y = (gy - BASE - dy) / (s * sy)
    if spin:
        # spin about the body centre
        h = -base * .5; a = -np.radians(spin); u, v = X, Y - h
        X, Y = u * np.cos(a) - v * np.sin(a), u * np.sin(a) + v * np.cos(a) + h
    X, Y = X + cx, Y + base
    acc = np.zeros(gx.shape + (4,))
    for img, ops in layers:
        x, y = X, Y
        for op in reversed(ops):
            x, y = op(x, y)
        smp = np.zeros_like(acc)
        hit = nd.map_coordinates(img[..., 3], [y + OFF, x + OFF], order=1, output=np.float32) > 0
        at = [y[hit] + OFF, x[hit] + OFF]
        for k in range(4):
            smp[hit, k] = nd.map_coordinates(img[..., k] * img[..., 3] if k < 3 else img[..., 3], at, order=1)
        acc = smp + acc * (1 - smp[..., 3:])
    acc = acc.reshape(SIZE, n, SIZE, n, 4).mean((1, 3))
    al = acc[..., 3]; m = al > .5
    if ground and m.any():  # rest the lowest pixel on the floor line
        k = BASE - 1 - np.where(m.any(1))[0].max()
        acc = nd.shift(acc, (k, 0, 0), order=0); al = acc[..., 3]; m = al > .5
    m = _biggest(m)
    rgb = _adjust(acc[..., :3] / np.maximum(al, 1e-6)[..., None])
    idx = np.empty(m.shape, int)
    idx[:] = ((rgb[:, :, None] - PAL) ** 2 @ np.array([.9, 1.2, .9])).argmin(-1)
    out = PAL[idx]
    edge = m & ~nd.binary_erosion(m, border_value=1)
    out[edge] = OUTLINE
    return np.dstack([out, m * 255]).astype('uint8')
