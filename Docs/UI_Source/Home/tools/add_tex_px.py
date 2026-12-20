# add_tex_px.py - layout specs from spec_*.py (x/spec_WBP_*.json) + texture pixel sizes (x/out/<tex>.png) -> spec folder
# that build_home_ui.py reads (Docs/UI_Source/Home/spec). Usage: python add_tex_px.py [x/] [spec/]
import json, os, sys
from PIL import Image
src = sys.argv[1] if len(sys.argv) > 1 else 'x/'
dst = sys.argv[2] if len(sys.argv) > 2 else 'spec/'
os.makedirs(dst, exist_ok=True)
for f in sorted(os.listdir(src)):
    if f.startswith('spec_WBP_') and f.endswith('.json'):
        d = json.load(open(src + f, encoding='utf-8'))
        n = 0
        for e in d['els']:
            if e['type'] == 'img':
                e['tex_px'] = list(Image.open(src + 'out/' + e['tex'] + '.png').size); n += 1
        d['tex_sizes'] = {t[:-4]: list(Image.open(src + 'out/' + t).size) for t in sorted(os.listdir(src + 'out/')) if t.startswith('T_UI_') and t.endswith('.png')}
        open(dst + f, 'w', encoding='utf-8').write(json.dumps(d, ensure_ascii=False, indent=0))
        print(f, len(d['els']), 'elements,', n, 'images')
