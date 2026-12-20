# draw candidate boxes on zoomed crops for checking
import sys, json
from PIL import Image, ImageDraw, ImageFont
F = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', 14, index=1)
def sheet(src, boxes, out, margin=10, zoom=3, cols=4):
    im = Image.open(src).convert('RGB')
    tiles = []
    for name, b in boxes:
        x0, y0, x1, y1 = b
        c = im.crop((x0 - margin, y0 - margin, x1 + margin, y1 + margin)).resize(((x1 - x0 + 2 * margin) * zoom, (y1 - y0 + 2 * margin) * zoom), Image.NEAREST)
        d = ImageDraw.Draw(c)
        d.rectangle([margin * zoom, margin * zoom, (x1 - x0 + margin) * zoom - 1, (y1 - y0 + margin) * zoom - 1], outline=(0, 255, 0))
        t = Image.new('RGB', (max(c.width, 160), c.height + 20), (40, 40, 40)); t.paste(c, (0, 20))
        ImageDraw.Draw(t).text((2, 1), '%s %s' % (name, b), font=F, fill=(255, 255, 0))
        tiles.append(t)
    rows = [tiles[i:i + cols] for i in range(0, len(tiles), cols)]
    W = max(sum(t.width for t in r) for r in rows); H = sum(max(t.height for t in r) for r in rows)
    s = Image.new('RGB', (W, H), (20, 20, 20)); y = 0
    for r in rows:
        x = 0
        for t in r:
            s.paste(t, (x, y)); x += t.width
        y += max(t.height for t in r)
    s.save(out)
    print(out, s.size)
if __name__ == '__main__':
    spec = json.load(open(sys.argv[1]))
    sheet(spec['src'], spec['boxes'], spec['out'], spec.get('margin', 8), spec.get('zoom', 3), spec.get('cols', 4))
