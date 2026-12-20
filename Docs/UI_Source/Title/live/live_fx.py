# live_fx.py - where every effect of the living title sits and how it moves (2026-12-09 night, HANDOFF 49-8)
#   Writes live_layout.json (read by build_title_live.py in the editor and by preview_live.py here).
#   Places are 1080p px of the title picture (the Scene board is 1920x1080, scaled to fill the screen like the picture).
#   Pulse (lights, cat): v = Base + Amp * lerp(0.5+0.5*sin((T+Ph)*Spd), smooth random steps at FR per s, Flk)
#                        x (BlinkLow outside the first BlinkLen of every BlinkPeriod s, when BlinkPeriod > 0)
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
WARM = [1.0, 0.52, 0.16]
LAMP = [1.0, 0.62, 0.26]
BLUE = [0.12, 0.55, 1.0]


def glow(name, cx, cy, w, h, color, base, amp, spd=2.0, ph=0.0, fr=0.0, flk=0.0, bp=0.0, bl=1.0, blow=1.0, z=3):
    return {'name': name, 'kind': 'glow', 'x': cx - w / 2, 'y': cy - h / 2, 'w': w, 'h': h, 'z': z,
            'p': {'Color': color, 'Base': base, 'Amp': amp, 'Spd': spd, 'Ph': ph, 'FR': fr, 'Flk': flk,
                  'BlinkPeriod': bp, 'BlinkLen': bl, 'BlinkLow': blow}}


def smoke(name, x, y, w, h, ph, spd=0.045, op=0.42, tile=(1.6, 1.3), z=4, color=(0.82, 0.78, 0.76)):
    return {'name': name, 'kind': 'smoke', 'x': x, 'y': y, 'w': w, 'h': h, 'z': z,
            'p': {'Color': list(color), 'Opacity': op, 'Spd': spd, 'Ph': ph, 'TileX': tile[0], 'TileY': tile[1]}}


ITEMS = [
    # big soft light of the open door (breathes slowly)
    glow('GlowDoor', 958, 600, 620, 560, [1.0, 0.66, 0.32], 0.10, 0.07, spd=0.8, ph=0.0, z=1),
    # ceiling lamps: A steady, B has a loose contact (drops out briefly every 4.3 s)
    glow('GlowCeilA', 795, 88, 230, 150, LAMP, 0.30, 0.05, spd=1.3, ph=0.4, fr=3, flk=0.25, z=2),
    glow('GlowCeilB', 1126, 88, 230, 150, LAMP, 0.30, 0.06, spd=1.1, ph=2.2, fr=3, flk=0.3, bp=4.3, bl=0.93, blow=0.12, z=2),
    # blue lamps on the pillars: slow pulse, each at its own time
    glow('GlowBlueA', 617, 295, 140, 140, BLUE, 0.20, 0.22, spd=1.5, ph=0.0, z=2),
    glow('GlowBlueB', 1288, 326, 140, 140, BLUE, 0.20, 0.22, spd=1.5, ph=2.1, z=2),
    glow('GlowBlueC', 1727, 430, 130, 130, BLUE, 0.20, 0.22, spd=1.5, ph=4.0, z=2),
    glow('GlowBlueD', 436, 477, 130, 130, BLUE, 0.20, 0.22, spd=1.5, ph=1.1, z=2),
    # street lanterns along the rails: candle-like flicker
    glow('GlowLanternA', 563, 582, 160, 160, WARM, 0.26, 0.22, spd=3.1, ph=0.0, fr=8, flk=0.6, z=3),
    glow('GlowLanternB', 763, 552, 130, 130, WARM, 0.26, 0.22, spd=2.7, ph=1.7, fr=8, flk=0.6, z=3),
    glow('GlowLanternC', 1146, 552, 130, 130, WARM, 0.26, 0.22, spd=2.9, ph=3.3, fr=8, flk=0.6, z=3),
    glow('GlowLanternD', 713, 645, 86, 86, WARM, 0.24, 0.20, spd=3.4, ph=4.4, fr=9, flk=0.6, z=3),
    glow('GlowLanternE', 1192, 645, 86, 86, WARM, 0.24, 0.20, spd=3.0, ph=5.9, fr=9, flk=0.6, z=3),
    glow('GlowLanternF', 783, 693, 62, 62, WARM, 0.22, 0.18, spd=3.6, ph=2.6, fr=10, flk=0.6, z=3),
    glow('GlowLanternG', 1261, 721, 70, 70, WARM, 0.22, 0.18, spd=3.3, ph=0.9, fr=10, flk=0.6, z=3),
    # the little machine's screen (left, by the gears): busy flicker
    glow('GlowScreen', 435, 745, 120, 96, [1.0, 0.58, 0.18], 0.22, 0.30, spd=6.0, ph=0.5, fr=14, flk=0.85, z=3),
    # the black cat's eyes blink (dark lid over the eyes, ~0.13 s every 4.6 s)
    {'name': 'CatLid', 'kind': 'lid', 'z': 3, 'p': {'Base': 1.0, 'Amp': 0.0, 'BlinkPeriod': 4.6, 'BlinkLen': 0.03, 'BlinkLow': 0.0, 'Ph': 1.3}},
    # steam (rising, drifting); A/D behind the drone, B/C in front of the gears
    smoke('SmokeA', 150, 190, 300, 280, ph=0.0, z=4),
    smoke('SmokeD', 1700, 230, 200, 240, ph=5.0, op=0.30, z=4),
    smoke('SmokeB', 190, 470, 290, 230, ph=2.3, op=0.40, z=9),
    smoke('SmokeC', -60, 560, 330, 330, ph=7.1, op=0.45, tile=(1.4, 1.4), z=9),
    # dust in the drone's light beam and in the door light
    {'name': 'DustBeam', 'kind': 'dust', 'z': 5, 'mask': 'T_TitleLive_BeamMask',
     'p': {'Color': [1.0, 0.78, 0.45], 'Intensity': 1.1, 'Spd': 1.0}},
    {'name': 'DustDoor', 'kind': 'dust', 'x': 700, 'y': 330, 'w': 520, 'h': 470, 'z': 5, 'mask': 'T_TitleLive_Glow',
     'p': {'Color': [1.0, 0.8, 0.5], 'Intensity': 0.55, 'Spd': 0.7}},
    # moving pictures (own material: bob / tilt / breathe / turn)
    {'name': 'Drone', 'kind': 'sprite', 'z': 6, 'tex': 'T_TitleLive_Drone',
     'p': {'Bob': 7.0, 'BobSpd': 2.3, 'Sway': 3.0, 'SwaySpd': 1.1, 'Tilt': 1.6, 'TiltSpd': 1.7, 'Ph': 0.0,
           'Breath': 0.0, 'BreathX': 0.0, 'BreathSpd': 2.1, 'Follow': 0.0, 'Spin': 0.0, 'SpinSpd': 0.0, 'MinScale': 1.0, 'ShadeMin': 1.0,
           'BeaconR': 46.0, 'LampR': 34.0, 'BlinkPeriod': 1.2, 'BlinkLen': 0.5}},
    {'name': 'Bunny', 'kind': 'sprite', 'z': 7, 'tex': 'T_TitleLive_Bunny',
     'p': {'Bob': 0.0, 'BobSpd': 0.0, 'Sway': 0.0, 'SwaySpd': 0.0, 'Tilt': 0.0, 'TiltSpd': 0.0, 'Ph': 0.0,
           'Breath': 0.011, 'BreathX': 0.003, 'BreathSpd': 2.1, 'Follow': 0.0, 'Spin': 0.0, 'SpinSpd': 0.0, 'MinScale': 1.0, 'ShadeMin': 1.0,
           'BeaconR': 0.0, 'LampR': 0.0, 'BlinkPeriod': 1.0, 'BlinkLen': 1.0}},
    # the key bow: turning was taken out (user 12/10 00:46: everything natural except the turning key) - Spin 1.0 turns it again
    glow('GlowKey', 1650, 731, 200, 220, [1.0, 0.68, 0.22], 0.24, 0.10, spd=2.4, ph=0.0, z=8),
    {'name': 'KeyBow', 'kind': 'sprite', 'z': 8, 'tex': 'T_TitleLive_KeyBow',
     'p': {'Bob': 0.0, 'BobSpd': 0.0, 'Sway': 0.0, 'SwaySpd': 0.0, 'Tilt': 0.0, 'TiltSpd': 0.0, 'Ph': 0.0,
           'Breath': 0.0, 'BreathX': 0.0, 'BreathSpd': 2.1, 'Follow': 0.0, 'Spin': 0.0, 'SpinSpd': 2.2, 'MinScale': 0.06, 'ShadeMin': 0.5,
           'BeaconR': 0.0, 'LampR': 0.0, 'BlinkPeriod': 1.0, 'BlinkLen': 1.0}},
]
# the logo's light sweep (on the existing Logo image of the UI board)
SHINE = {'Period': 5.0, 'Dur': 0.9, 'Width': 0.11, 'Strength': 0.85, 'Slant': 0.35, 'Ph': 1.5}


def build(cut):
    out = []
    for it in ITEMS:
        it = json.loads(json.dumps(it))
        if it['kind'] == 'sprite':
            c = cut[it['name']]
            it.update({'x': c['x'], 'y': c['y'], 'w': c['w'], 'h': c['h']})
            it['p']['Size'] = [c['w'], c['h']]
            it['p']['Pivot'] = c['pivot']
            if it['name'] == 'Drone':
                it['p']['Beacon'] = c['beacon']; it['p']['Lamp'] = c['lamp']
            else:
                it['p']['Beacon'] = [0, 0]; it['p']['Lamp'] = [0, 0]
            if it['name'] == 'KeyBow':
                # the shaft rises with the bunny's breath: same breath clock, its own picture does not scale
                it['p']['Follow'] = round(cut['KeyBow']['follow'] * 0.011, 2)
        elif it['kind'] == 'lid':
            c = cut['CatLid']; it.update({'x': c['x'], 'y': c['y'], 'w': c['w'], 'h': c['h']})
        elif it['kind'] == 'dust' and 'x' not in it:
            c = cut['BeamDust']; it.update({'x': c['x'], 'y': c['y'], 'w': c['w'], 'h': c['h']})
        if it['kind'] == 'dust':
            it['p']['TileX'] = round(it['w'] / 512.0, 4); it['p']['TileY'] = round(it['h'] / 512.0, 4)
        out.append(it)
    out.sort(key=lambda d: d['z'])
    return {'canvas': [1920, 1080], 'items': out, 'shine': SHINE}


if __name__ == '__main__':
    cut = json.load(open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'live_cut.json')))
    lay = build(cut)
    dst = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, 'live_layout.json')
    json.dump(lay, open(dst, 'w'), indent=1)
    print(len(lay['items']), 'items ->', dst)
