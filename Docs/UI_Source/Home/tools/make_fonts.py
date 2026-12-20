# subset Noto Sans CJK KR (Medium/Bold/Black) -> OTF for Unreal: Basic Latin, Latin-1 punctuation, Hangul syllables + jamo, a few symbols
from fontTools.ttLib import TTCollection
from fontTools import subset
import os
OUT = '/mnt/user-data/outputs/claude_upload/home/fonts/'
cps = set(range(0x20, 0x7F)) | set(range(0xA0, 0x100)) | set(range(0xAC00, 0xD7A4)) | set(range(0x3131, 0x318F)) | set(range(0x1100, 0x1200))
cps |= {0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2022, 0x2026, 0x00B7, 0x00D7, 0x2190, 0x2191, 0x2192, 0x2193, 0x25B6, 0x25C0, 0x2605, 0x2606, 0x2713, 0x00B0, 0x2192, 0x3001, 0x3002, 0x300C, 0x300D, 0x301C, 0xFF5E, 0x2665, 0x203B, 0x2116, 0x2122, 0x00A9}
for w in ['Medium', 'Bold', 'Black']:
    ttc = TTCollection('/usr/share/fonts/opentype/noto/NotoSansCJK-%s.ttc' % w)
    font = None
    for f in ttc.fonts:
        names = [n.toUnicode() for n in f['name'].names if n.nameID in (1, 4)]
        if any('KR' in n for n in names):
            font = f; break
    opts = subset.Options(); opts.layout_features = ['*']; opts.name_IDs = ['*']; opts.name_languages = ['*']; opts.notdef_outline = True; opts.glyph_names = False
    opts.hinting = False; opts.desubroutinize = False
    s = subset.Subsetter(opts); s.populate(unicodes=sorted(cps)); s.subset(font)
    fn = OUT + 'NotoSansKR-%s-Subset.otf' % w
    font.save(fn)
    print(fn, os.path.getsize(fn) // 1024, 'KB', len(font.getGlyphOrder()), 'glyphs')
