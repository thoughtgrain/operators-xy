#!/usr/bin/env python3
"""Loom's screen: the frame loom (pass 01 v2), drawn from the two views the owner is taking forward (pass 02 v1, the
steep plan, and v4, low down the shed), with every keyframe the protocol asks for.

The model (world x across the fourteen warps, z from the front beam at 0 to the back beam at 20, y up):

  warps     one per destination, from the fell to the back beam; a pinned warp threads through its source's shaft
  shafts    one per source at z 6, 8, 10, 12; a shaft lifts by amount x its source's value, and its warps rise with it
  cloth     already woven, in front of the fell: four picks, one per source, wavering along the cloth by the amount
            (height) and the speed (wavelength), so both show in a still frame; Outline's pick swells for Release
  batten    the reed that beats each pick in: it swings to the fell when a note starts and back after (the note
            response, at every setting)

    python3 gen_loom.py frames      # frames/<view>/*.svg for both views
"""
import math
import sys
from pathlib import Path

import importlib.util

HERE = Path(__file__).resolve().parent


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


subject_pass = _load('gen', HERE / 'passes' / '01-subject' / 'gen.py')        # the helpers pass 02 imports as `gen`
frames_pass = _load('frames_gen', HERE / 'passes' / '02-frames' / 'gen.py')  # the model, cameras and clipping
Svg, G = subject_pass.Svg, subject_pass.G

W = 7.0
WARPS = [-W + 2 * W * i / 13 for i in range(14)]
SHAFT_Z = [4.4, 5.8, 7.2, 8.6]      # the four shafts, close behind the batten so a plan can hold cloth and shafts
BACK = 15.0                         # the back beam
FELL = 2.4

NAMES = ['lfo1', 'lfo2', 'random', 'outline', 'speed1', 'speed2', 'rndrate', 'release']
DEFAULTS = [0, 0, 0, 0, 0.5, 0.6, 0.45, 0.5]
DESTS = ['vol', 'low', 'mid', 'high', 'pitch', 'spread', 'noise', 'speed1', 'speed2', 'rndspd', 'cut1', 'cut2', 'echo', 'arp']


def make_state(c, pins=None, note=False, t=0.6):
    """the drawing's state for controls c (eight, 0..1) and pins (four sets of destination indices) at time t"""
    pins = pins or [set(), set(), set(), set()]
    f1 = 0.02 * 2 ** (10 * c[4])
    f2 = 0.02 * 2 ** (10 * c[5])
    fr = 0.1 * 2 ** (8.2 * c[6])
    ph1, ph2, phr = (t * f1 + 0.35) % 1, (t * f2 + 0.1) % 1, t * fr + 0.6
    v1 = 4 * ph1 - 1 if ph1 < 0.5 else 3 - 4 * ph1
    v2 = 1.0 if ph2 < 0.5 else -1.0
    vr = [0.3, -0.7, 0.8, -0.2, 0.5, -0.9][int(phr) % 6]
    env = 0.85 if note else 0.0
    return {'amt': list(c[:4]), 'speed': list(c[4:7]), 'release': c[7], 'pins': pins,
            'val': [v1, v2, vr, env], 'note': note, 'phase': [0.35, 0.1, 0.6], 'beat': 0.9 if note else 0.0}


def lifts(s):
    return [max(0.0, 1.8 * s['amt'][k] * (0.5 + 0.5 * s['val'][k])) if s['amt'][k] > 0 else 0.0 for k in range(4)]


def scene(s):
    """the loom as primitives: (kind, world points, role)"""
    L = lifts(s)
    prims = []
    # breast beam (under the cloth, which runs over it) and back beam
    prims.append(('body', [(-W - 1.4, -0.05, -0.55), (W + 1.4, -0.05, -0.55), (W + 1.4, -1.1, -0.55), (-W - 1.4, -1.1, -0.55)], 'beam'))
    r = 0.45
    prims.append(('body', [(-W - 1.4, r, BACK - r), (W + 1.4, r, BACK - r), (W + 1.4, r, BACK + r), (-W - 1.4, r, BACK + r)], 'beam'))
    prims.append(('body', [(-W - 1.4, r, BACK - r), (W + 1.4, r, BACK - r), (W + 1.4, -r, BACK - r), (-W - 1.4, -r, BACK - r)], 'beam'))
    for x in (-W - 1.6, W + 1.6):
        prims.append(('line', [(x, -0.6, -0.4), (x, -0.6, BACK)], 'rail'))
    # the cloth woven so far: its edges, the fell, and four picks, one per source
    for x in (-W - 0.3, W + 0.3):
        prims.append(('line', [(x, 0.0, -0.3), (x, 0.0, FELL)], 'cloth'))
    prims.append(('line', [(-W - 0.3, 0.0, FELL), (W + 0.3, 0.0, FELL)], 'fell'))
    for k in range(4):
        z0 = 0.15 + 0.55 * k
        amp = 0.2 + 0.32 * s['amt'][k]          # a weave at every amount, so the speeds always show
        pts = []
        for i in range(61):
            x = -W + 2 * W * i / 60
            u = (x + W) / (2 * W) * 470
            if k == 3:   # Outline's pick: a swell that rises fast and falls back over Release, across the cloth
                fall = 40 + 380 * s['release']
                v = (u / 14 if u < 14 else (1.0 if u < 60 else max(0.0, 1 - (u - 60) / fall))) * 2 - 1
            else:
                v = subject_pass.source_shape(k, s, u)
            pts.append((x, 0.0, z0 + amp * v))
        prims.append(('line', pts, 'pick0' if k == 0 else 'pick'))
    # the batten: swings from FELL + 1.4 to the fell on a note
    zb = FELL + 0.25 + 1.15 * (1 - s['beat'])
    for y0, y1 in ((1.9, 1.55), (-0.3, -0.6)):
        prims.append(('body', [(-W - 1.0, y0, zb), (W + 1.0, y0, zb), (W + 1.0, y1, zb), (-W - 1.0, y1, zb)], 'batten'))
    for x in (-W - 1.0, W + 1.0):
        prims.append(('line', [(x, -0.6, zb), (x, 1.9, zb)], 'post'))
    # shafts
    for k in range(4):
        z, y = SHAFT_Z[k], L[k]
        for yy in (y + 2.4, y - 1.6):
            prims.append(('body', [(-W - 0.9, yy + 0.18, z), (W + 0.9, yy + 0.18, z), (W + 0.9, yy - 0.18, z), (-W - 0.9, yy - 0.18, z)],
                          'shaft0' if k == 0 else 'shaft'))
        for x in (-W - 0.9, W + 0.9):
            prims.append(('line', [(x, y - 1.6, z), (x, y + 2.4, z)], 'post'))
    # warps, and an eye on every shaft a warp is pinned to
    for i, x in enumerate(WARPS):
        best = None
        for k in range(4):
            if i in s['pins'][k] and (best is None or L[k] > L[best]):
                best = k
        if best is not None and L[best] > 0:
            zk, y = SHAFT_Z[best], L[best]
            prims.append(('line', [(x, 0.0, FELL), (x, y, zk)], 'warp_up'))
            prims.append(('line', [(x, y, zk), (x, 0.0, BACK)], 'warp_up'))
        else:
            prims.append(('line', [(x, 0.0, FELL), (x, 0.0, BACK)], 'warp'))
        for k in range(4):
            if i in s['pins'][k]:
                prims.append(('eye', [(x, L[k], SHAFT_Z[k])], 'eye_up' if k == best and L[k] > 0 else 'eye'))
    return prims


VIEWS = {
    # pass 02 v1: a steep plan from above the cloth, the shafts stacked across the width, LFO 1's shaft brightest
    'plan': dict(P=lambda: frames_pass.parallel(0.0, math.radians(-72), 17.0, 240, 128, mid=4.3), bright='shaft0'),
    # pass 02 v4: low and centred, from above the cloth down the shed; the lifted warps brightest
    'shed': dict(P=lambda: frames_pass.perspective((0.0, 6.0, -5.0), (0.0, 0.0, 7.5), 215, 240, 120), bright='warp_up'),
}
STYLE = dict(frames_pass.STYLE, batten=(1.5, G[5]), pick=(1.2, G[5]), pick0=(1.5, G[6]))


def draw(view, s):
    cfg = VIEWS[view]
    saved = frames_pass.scene, frames_pass.STYLE, frames_pass.VARIANTS
    frames_pass.scene = scene
    frames_pass.STYLE = STYLE
    frames_pass.VARIANTS = dict(frames_pass.VARIANTS, **{view: cfg})
    try:
        return frames_pass.draw(view, s)
    finally:
        frames_pass.scene, frames_pass.STYLE, frames_pass.VARIANTS = saved


def write_frames():
    for view in VIEWS:
        out = HERE / 'frames' / view
        out.mkdir(parents=True, exist_ok=True)
        for old in out.glob('*.svg'):
            old.unlink()
        def put(name, c, note=False, pins=None):
            st = make_state(c, pins, note)
            (out / f'{name}.svg').write_text(draw(view, st).svg(st))
        put('rest', DEFAULTS)
        put('playing', DEFAULTS, note=True)
        for n in range(8):
            for v in (0.0, 0.5, 1.0):
                c = list(DEFAULTS); c[n] = v
                put(f'c{n + 1}-{int(v * 100):03d}', c, note=(n == 7))   # Release only shows after a note
        # the pins at work: the illustration from the passes
        pins = [{1, 2, 3}, {10, 12}, {13}, {0}]
        put('pinned', [0.5, 0.45, 0.6, 0.5, 0.5, 0.6, 0.45, 0.5], note=True, pins=pins)
    print('wrote', ', '.join(f'frames/{v}' for v in VIEWS))


if __name__ == '__main__':
    if sys.argv[1:] == ['frames']:
        write_frames()
    else:
        sys.exit(__doc__)
