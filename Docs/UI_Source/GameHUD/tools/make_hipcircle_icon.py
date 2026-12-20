# make_hipcircle_icon.py - hip-circle (허리 돌리기) pictures drawn by Claude (12/06, HANDOFF.md 36). Computer Python 3 + Pillow.
#   python3 tools/make_hipcircle_icon.py      (from Docs/UI_Source/GameHUD; writes textures/ and _meta.json)
# Why: the mockup's warm-up icon was the old arm-circle warm-up (arrows at the hands); on the white card the arrows looked like
# stretched arms (user 12/06 16:00). New picture (user picked "B" of three): stick figure in the card-icon style (white, round head,
# thick round strokes), hands on the waist with the elbows out, an ORANGE ring with an arrow head around the hips - the ring's back
# half is hidden by the body, its front half cuts a small gap through the legs (passes in front).
#   T_GH_Card_HipCircle.png  79 x 102  action card icon ('태엽 감기! / 허리 돌리기 5회'; the card keeps the icon's own size)
#   T_GH_Step_Warmup.png     52 x 48   tutorial start '준비운동' step icon (canvas size kept = the widget box, figure 48 high, centred)
# Then run tools/make_warmup_panel_tex.py: it makes the yellow panel icon T_GH_Icon_HipCircle from the new card icon.
import os, json, math
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); TEX = os.path.join(os.path.dirname(HERE), 'textures')
S = 4                                   # drawn 4x bigger, then reduced (smooth edges)
W, H = 100 * S, 102 * S
WHITE = (255, 255, 255, 255)
ORANGE = (255, 168, 38, 255)            # the mockup's orange motion arrows

def _seg(d, pts, sw):
    d.line(pts, fill=WHITE, width=sw, joint='curve')
    for x, y in (pts[0], pts[-1]):
        d.ellipse((x - sw / 2, y - sw / 2, x + sw / 2, y + sw / 2), fill=WHITE)

def _ring(cx, cy, rx, ry, a0, a1, n=80):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n)))
            for i in range(n + 1)]

def _head(d, p_prev, p_end, size, col):
    ang = math.atan2(p_end[1] - p_prev[1], p_end[0] - p_prev[0])
    pts = [(p_end[0] + math.cos(ang) * size * 0.9, p_end[1] + math.sin(ang) * size * 0.9),
           (p_end[0] + math.cos(ang + 2.3) * size * 0.75, p_end[1] + math.sin(ang + 2.3) * size * 0.75),
           (p_end[0] + math.cos(ang - 2.3) * size * 0.75, p_end[1] + math.sin(ang - 2.3) * size * 0.75)]
    d.polygon(pts, fill=col)

def draw(ring_w=5.0):
    """the figure on a 100 x 102 grid, 4x; ring_w = ring thickness in grid px (thicker for the small step icon)"""
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    sw, rw = int(9.5 * S), int(ring_w * S)
    cx, cy, rx, ry = 50 * S, 63 * S, 34 * S, 9 * S
    d.line(_ring(cx, cy, rx, ry, 200, 340), fill=ORANGE, width=rw, joint='curve')          # back half (behind the body)
    d.ellipse((38 * S, 1 * S, 62 * S, 25 * S), fill=WHITE)                                  # head
    _seg(d, [(50 * S, 28 * S), (50 * S, 60 * S)], sw)                                       # body
    _seg(d, [(50 * S, 33 * S), (30 * S, 45 * S), (42 * S, 58 * S)], sw)                     # arms, hands on the waist
    _seg(d, [(50 * S, 33 * S), (70 * S, 45 * S), (58 * S, 58 * S)], sw)
    _seg(d, [(50 * S, 60 * S), (37 * S, 97 * S)], sw)                                       # legs
    _seg(d, [(50 * S, 60 * S), (63 * S, 97 * S)], sw)
    front = _ring(cx, cy, rx, ry, 170, 15)                                                  # front half: gap, ring, arrow head
    gap = Image.new('L', (W, H), 0); ImageDraw.Draw(gap).line(front, fill=255, width=rw + 5 * S, joint='curve')
    a = im.getchannel('A'); a.paste(0, mask=gap); im.putalpha(a)
    d = ImageDraw.Draw(im)
    d.line(front, fill=ORANGE, width=rw, joint='curve')
    _head(d, front[-3], front[-1], 9 * S, ORANGE)
    return im

def fit(big, h, canvas=None):
    """reduce to h px high (tight crop first); canvas=(w, h) pads it, centred"""
    big = big.crop(big.getbbox())
    w = round(big.width * h / big.height)
    small = big.resize((w, h), Image.LANCZOS)
    if canvas is None:
        return small
    out = Image.new('RGBA', canvas, (0, 0, 0, 0))
    out.alpha_composite(small, ((canvas[0] - w) // 2, (canvas[1] - h) // 2))
    return out

if __name__ == '__main__':
    card = fit(draw(5.0), 102)
    step = fit(draw(6.5), 48, (52, 48))
    card.save(os.path.join(TEX, 'T_GH_Card_HipCircle.png')); step.save(os.path.join(TEX, 'T_GH_Step_Warmup.png'))
    mp = os.path.join(TEX, '_meta.json')
    meta = json.load(open(mp, encoding='utf-8')) if os.path.exists(mp) else {}
    meta['T_GH_Card_HipCircle'] = {'src': 'tools/make_hipcircle_icon.py (drawn, 12/06)', 'box': None, 'offset': None, 'size_px': list(card.size)}
    meta['T_GH_Step_Warmup'] = {'src': 'tools/make_hipcircle_icon.py (drawn, 12/06)', 'box': None, 'offset': None, 'size_px': list(step.size)}
    json.dump(meta, open(mp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('ok', card.size, step.size)
