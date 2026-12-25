import sys

from PIL import Image, ImageDraw, ImageFont

out, *items = sys.argv[1:]
ims = [Image.open(p).convert('RGB') for p in items]
ims = [im.resize((780, int(im.height * 780 / im.width))) for im in ims]
H = max(im.height for im in ims) + 70
W = 780 * len(ims) + 40 * (len(ims) + 1)
c = Image.new('RGB', (W, H), 'white'); d = ImageDraw.Draw(c)
f = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf', 30)
for i, (im, p) in enumerate(zip(ims, items)):
    x = 40 + i * 820; c.paste(im, (x, 60)); d.text((x, 14), p.split('/')[-1], fill='#123C46', font=f)
    d.rectangle([x - 1, 59, x + 780, 60 + im.height], outline='#C8D3D4', width=2)
c.save(out)
