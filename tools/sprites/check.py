"""Contact sheet of every generated animation, for eyeballing: python check.py out.png [names...]"""
import json, os, sys
from PIL import Image, ImageDraw
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'src', 'assets')
cfg = json.load(open(os.path.join(R, 'animations.json')))
A = {**cfg['animations'], **cfg['effects']}
names = [n for n in (sys.argv[2:] or A) if n in A]
z = 2; cols = max(len(A[n]['frames']) for n in names)
im = Image.new('RGB', (cols * 130 + 90, len(names) * 132), (84, 140, 150)); d = ImageDraw.Draw(im)
for r, n in enumerate(names):
    d.text((2, r * 132 + 50), n, fill='white')
    for c, f in enumerate(A[n]['frames']):
        t = Image.open(os.path.join(R, f)).resize((128, 128), 0)
        d.rectangle([90 + c * 130, r * 132, 217 + c * 130, r * 132 + 127], outline=(110, 165, 175))
        im.paste(t, (90 + c * 130, r * 132), t)
im.save(sys.argv[1])
