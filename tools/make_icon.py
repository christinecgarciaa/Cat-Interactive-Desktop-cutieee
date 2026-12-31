"""Icon + tray image from the sitting sprite's face."""
import os
from PIL import Image
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
s = Image.open(os.path.join(R, 'src/assets/idle/sit/sit_00.png'))
x0, y0, x1, y1 = s.getbbox()
head = s.crop((x1 - 34, y0 - 1, x1 + 1, y0 + 34))           # 35x35 around the head
px = head.load()
for y in range(27, 35):                                     # trim body corners below the cheeks
    for x in range(35):
        if y > 28 and (abs(x - 17) > 17 - (y - 28) * 2): px[x, y] = (0, 0, 0, 0)
solid = {(x, y) for x in range(35) for y in range(35) if px[x, y][3]}
for x, y in solid:                                          # and close the outline under the chin
    if y > 26 and any(q not in solid for q in ((x - 1, y), (x + 1, y), (x, y + 1))): px[x, y] = (43, 33, 33, 255)
os.makedirs(os.path.join(R, 'build'), exist_ok=True)
big = Image.new('RGBA', (37, 37)); big.paste(head, (1, 1))
sizes = {}
for n in (16, 20, 24, 32, 40, 48, 64, 128, 256):
    k = max(1, -(-n // 37)) * (1 if n >= 37 else 8)
    sizes[n] = big.resize((37 * k, 37 * k), 0).resize((n, n), Image.BOX if n >= 37 else Image.LANCZOS)
sizes[256].save(os.path.join(R, 'build/icon.ico'), sizes=[(n, n) for n in sizes], append_images=[sizes[n] for n in sizes if n != 256])
sizes[256].save(os.path.join(R, 'build/icon.png'))
sizes[32].save(os.path.join(R, 'src/assets/tray.png'))
print(Image.open(os.path.join(R, 'build/icon.ico')).info['sizes'])
