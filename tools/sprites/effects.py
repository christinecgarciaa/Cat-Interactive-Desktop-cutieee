"""Hand-placed 64x64 overlay effects, drawn from little ASCII pixel maps."""
import numpy as np
from scipy import ndimage as nd

C = {'k': (43, 33, 33), 'r': (240, 86, 118), 'R': (196, 48, 84), 'w': (255, 255, 255), 'b': (74, 144, 226), 'B': (38, 84, 160),
     'y': (255, 214, 82), 'Y': (232, 160, 32), 'c': (150, 214, 248), 'C': (74, 158, 222), 'x': (222, 48, 48), 'X': (150, 24, 32),
     'o': (232, 150, 70), 'g': (206, 214, 226), 'p': (240, 132, 190)}
S = {
    'heart': [' RR RR ', 'RrrRrrR', 'RrwrrrR', 'RrrrrrR', ' RrrrR ', '  RrR  ', '   R   '],
    'heart_s': [' R R ', 'RrRrR', 'RrrrR', ' RrR ', '  R  '],
    'z_l': ['bbbbbb', 'bbbbbb', '   bb ', '  bb  ', ' bb   ', 'bbbbbb', 'bbbbbb'],
    'z_m': ['bbbbb', '   b ', '  b  ', ' b   ', 'bbbbb'],
    'z_s': ['bbbb', '  b ', ' b  ', 'bbbb'],
    'q': [' BBBBB ', 'BbbbbbB', 'BbBBbbB', ' BBBbbB', '  BbbB ', '  BbB  ', '  BBB  ', '       ', '  BBB  ', '  BbB  ', '  BBB  '],
    'bang': [' XXX ', 'XxxxX', 'XxxxX', 'XxxxX', ' XxX ', ' XxX ', ' XXX ', '     ', ' XXX ', ' XxX ', ' XXX '],
    'star_l': ['   Y   ', '   Y   ', '  YyY  ', 'YYywyYY', '  YyY  ', '   Y   ', '   Y   '],
    'star_m': ['  Y  ', ' YyY ', 'YywyY', ' YyY ', '  Y  '],
    'star_s': [' Y ', 'YwY', ' Y '],
    'drop': ['  C  ', '  C  ', ' CcC ', 'CcccC', 'CwccC', 'CcccC', ' CCC '],
    'vein': ['  X   X  ', '  x   x  ', 'Xxx   xxX', '         ', '         ', '         ', 'Xxx   xxX', '  x   x  ', '  X   X  '],
    'vein_s': [' X X ', 'Xx xX', '     ', 'Xx xX', ' X X '],
    'tear': [' C ', 'CwC', 'CcC', ' C '],
    'tear_s': ['C', 'c', 'C'],
    'splash': ['C   C', ' cCc '],
    'note': ['  BBBB', '  BbbB', '  B  B', '  B  B', ' BB BB', 'BbBBbB', ' B  B '],
    'note_s': ['  BB', '  BB', '  B ', 'BBB ', 'BbB '],
    'bubble': ['  kkkkkkkkkkk  ', ' kwwwwwwwwwwwk ', 'kwwwwwwwwwwwwwk', 'kwwwwwCCCwwCwwk', 'kwwwCcccccCcCwk', 'kwwCckccccccCwk', 'kwwwCcccccCcCwk', 'kwwwwwCCCwwCwwk', ' kwwwwwwwwwwwk ', '  kkkkkkkkkkk  ', '   kwk         ', '  kk           '],
    'line': ['x', 'x', 'x'],
}


def frame(*items):
    f = np.zeros((64, 64, 4), 'uint8')
    for name, x, y in items:
        ink = np.zeros((64, 64), bool)
        for j, row in enumerate(S[name]):
            for i, ch in enumerate(row):
                if ch != ' ' and 0 <= x + i < 64 and 0 <= y + j < 64:
                    f[y + j, x + i] = (*C[ch], 255); ink[y + j, x + i] = True
        if name[0] == 'z':  # letters get a dark rim so they read on any wallpaper
            rim = nd.binary_dilation(ink) & ~ink
            f[rim] = (*C['B'], 255)
    return f


def bubble(r, x=48, y=40):
    f = np.zeros((64, 64, 4), 'uint8'); yy, xx = np.mgrid[:64, :64]; d = np.hypot(xx - x, yy - y)
    f[d <= r] = (*C['C'], 255); f[d <= r - 1] = (*C['c'], 255)
    if r > 3: f[int(y - r / 2), int(x - r / 2)] = (*C['w'], 255); f[int(y - r / 2), int(x - r / 2) + 1] = (*C['w'], 255)
    return f


EFFECTS = {
    'hearts': (8, [frame(('heart_s', 2, 22), ('heart_s', 57, 12)), frame(('heart', 1, 18), ('heart_s', 57, 8)), frame(('heart', 1, 14), ('heart_s', 58, 5), ('heart_s', 56, 26)),
                   frame(('heart', 2, 10), ('heart', 56, 22)), frame(('heart', 1, 6), ('heart', 56, 18)), frame(('heart_s', 2, 3), ('heart', 57, 15))]),
    'zzz': (4, [frame(('z_s', 38, 24)), frame(('z_s', 39, 22), ), frame(('z_s', 38, 24), ('z_m', 45, 15)), frame(('z_s', 39, 22), ('z_m', 46, 14)), frame(('z_s', 38, 24), ('z_m', 45, 15), ('z_l', 52, 4)), frame(('z_s', 39, 22), ('z_m', 46, 14), ('z_l', 53, 3))]),
    'sparkles': (8, [frame(('star_s', 3, 8), ('star_m', 56, 20)), frame(('star_m', 2, 7), ('star_l', 55, 19)), frame(('star_l', 1, 6), ('star_m', 56, 20), ('star_s', 58, 4)), frame(('star_m', 2, 7), ('star_s', 57, 21), ('star_m', 57, 3)), frame(('star_s', 3, 8), ('star_l', 56, 2), ('star_s', 3, 30)), frame(('star_m', 57, 3), ('star_m', 2, 29))]),
    'question': (6, [frame(('q', 53, 7)), frame(('q', 53, 5)), frame(('q', 53, 4)), frame(('q', 53, 5))]),
    'sweat': (8, [frame(('drop', 55, 8)), frame(('drop', 56, 10)), frame(('drop', 56, 13)), frame(('drop', 57, 17), ('tear_s', 5, 10)), frame(('drop', 57, 22), ('tear_s', 4, 13)), frame(('tear_s', 3, 17))]),
    'angry_mark': (6, [frame(('vein_s', 7, 4)), frame(('vein', 4, 2)), frame(('vein', 5, 1)), frame(('vein', 4, 2))]),
    'tears': (8, [frame(('tear_s', 23, 34), ('tear_s', 38, 34)), frame(('tear', 22, 35), ('tear_s', 38, 36)), frame(('tear', 21, 39), ('tear', 38, 36)), frame(('tear', 20, 44), ('tear', 39, 40)), frame(('tear', 19, 50), ('tear', 40, 45)), frame(('splash', 17, 60), ('tear', 41, 51), ('tear_s', 23, 32)), frame(('splash', 41, 60), ('tear_s', 23, 33), ('tear_s', 38, 32))]),
    'surprise': (10, [frame(('bang', 56, 8)), frame(('bang', 56, 3), ('line', 2, 6)), frame(('bang', 56, 2), ('line', 1, 4), ('line', 4, 2)), frame(('bang', 56, 3), ('line', 2, 5))]),
    'snore_bubble': (6, [bubble(r) for r in (2, 3, 4, 5, 6, 4)]),
    'food_bubble': (4, [frame(('bubble', 48, 2)), frame(('bubble', 48, 1)), frame(('bubble', 48, 0)), frame(('bubble', 48, 1))]),
    'notes': (6, [frame(('note_s', 52, 16)), frame(('note', 53, 11), ('note_s', 4, 14)), frame(('note', 55, 6), ('note_s', 3, 10)), frame(('note_s', 57, 3), ('note_s', 2, 6))]),
}
