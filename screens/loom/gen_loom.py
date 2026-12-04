#!/usr/bin/env python3
"""Loom's screen: the frame loom (pass 01 v2) seen low, down the shed (pass 02 v4, the owner's pick after a plan view
was tried beside it), stripped to the parts that play, with every keyframe the protocol asks for.

The model (world x across the fourteen warps, z from the cloth's front edge at 0 to the back beam at 15, y up):

  warps     one per destination, from the fell to the back beam; a pinned warp threads through its source's shaft
  shafts    one bar per source at z 4.4, 5.8, 7.2, 8.6; a shaft lifts by amount x its source's value, and the warps
            pinned to it rise with it (a warp pinned to several follows the highest)
  cloth     the fell and four picks in front of it, one per source, wavering by the amount (height) and the speed
            (wavelength), so both show in a still frame; Outline's pick swells and falls back over Release
  reed      the batten, one thin frame: it swings in to the fell on each note and back after (the note response, at
            every setting)

There's no loom frame, beams, rails or posts: they were drawn at first and made the screen too busy.

    python3 gen_loom.py frames      # frames/*.svg
    python3 gen_loom.py budget      # changed nodes per frame, from the device's node model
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


SPAN = 470.0          # the pick's length in the units its wavelengths are measured in
PICK_POINTS = 31      # one ribbon of 62 points on the device: a mutable path holds 64


def wl(speed, lo, hi):
    """a source's speed as a wavelength along the pick: faster is shorter"""
    return hi * (lo / hi) ** speed


def pick_curve(k, s):
    """source k's pick as exactly PICK_POINTS (u, v) points, v in -1..1. Every shape is piecewise linear, so its
    corners are its points and the drawing is exact; the wavelength floors keep the corners within the count (the
    triangle and Random have two corners a cycle, the square four). display.cpp computes the same corners."""
    corners = []
    if k == 0:                                   # triangle
        lam, ph = wl(s['speed'][0], 34, 170), s['phase'][0]
        t0 = math.floor(ph * 2) / 2
        corners.append((0.0, subject_pass.lfo_tri(ph)))
        t = t0 + 0.5
        while (t - ph) * lam < SPAN:
            u = (t - ph) * lam
            if u > 0: corners.append((u, subject_pass.lfo_tri(t)))
            t += 0.5
    elif k == 1:                                 # square with sloped edges
        lam, ph, e = wl(s['speed'][1], 66, 330), s['phase'][1], 0.2
        def sq(t):
            f = t % 1.0
            return -1 + 2 * f / e if f < e else 1.0 if f < 0.5 else 1 - 2 * (f - 0.5) / e if f < 0.5 + e else -1.0
        corners.append((0.0, sq(ph)))
        c = math.floor(ph)
        while (c - ph) * lam < SPAN:
            for f in (0.0, e, 0.5, 0.5 + e):
                u = (c + f - ph) * lam
                if 0 < u < SPAN: corners.append((u, sq(c + f + 1e-9)))
            c += 1
    elif k == 2:                                 # Random: steps that glide over their first sixth
        lam, ph, g = wl(s['speed'][2], 34, 170), s['phase'][2], 0.18
        steps = subject_pass.rnd_steps(40)
        val = lambda t: (lambda i, f: steps[(i + 1) % 40] if f > g else steps[i % 40] + (steps[(i + 1) % 40] - steps[i % 40]) * f / g)(int(t), t - int(t))
        corners.append((0.0, val(ph)))
        i = math.floor(ph)
        while (i - ph) * lam < SPAN:
            for f in (0.0, g):
                u = (i + f - ph) * lam
                if 0 < u < SPAN: corners.append((u, val(i + f + 1e-9)))
            i += 1
    else:                                        # Outline: rises fast, holds, falls back over Release
        fall = 40 + 380 * s['release']
        corners = [(0.0, -1.0), (14.0, 1.0), (60.0, 1.0)]
        corners += [(60 + fall, -1.0)] if 60 + fall < SPAN else [(SPAN, 1 - 2 * (SPAN - 60) / fall)]
    if corners[-1][0] < SPAN:
        end = {0: lambda: subject_pass.lfo_tri(SPAN / wl(s['speed'][0], 34, 170) + s['phase'][0])}.get(k)
        corners.append((SPAN, end() if end else corners[-1][1]))
    while len(corners) > PICK_POINTS:            # past the floor: drop the corner that bends least
        bend = [abs((corners[j + 1][1] - corners[j - 1][1]) * (corners[j][0] - corners[j - 1][0]) /
                    max(1e-6, corners[j + 1][0] - corners[j - 1][0]) + corners[j - 1][1] - corners[j][1])
                for j in range(1, len(corners) - 1)]
        corners.pop(1 + bend.index(min(bend)))
    while len(corners) < PICK_POINTS:            # pad: split the longest straight run
        j = max(range(len(corners) - 1), key=lambda j: corners[j + 1][0] - corners[j][0])
        a, b = corners[j], corners[j + 1]
        corners.insert(j + 1, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2))
    return corners


def release_caption(x):
    """Release as display.cpp writes it, on the voice's curve (10 ms x 400^x), never more than four characters"""
    ms = 10 * 400 ** x
    return f'{ms:.0f}ms' if ms < 99.5 else f'{ms / 1000:.1f}s'


# ---------------- the header: one row, swapped, never stacked ----------------
PAGE_TITLES = [['lfo 1', 'lfo 2', 'random', 'outline'], ['speed 1', 'speed 2', 'rnd rate', 'release']]
SHIFT_TITLES = [['pins 1', 'pins 2', 'pins rnd', 'pins out'], ['shape', 'spread', 'ripple', 'echo']]


def header(page_values, line=0, shift=None, pin_labels=None):
    """the stock-sized header in one row: the page the encoders are on, or with Shift held that page's Shift entries
    (shift = the eight Shift values; pins as pattern indices, tone as 0..1). A press or Shift swaps the row's texts in
    one frame; nothing is stacked under it."""
    if shift is None:
        titles = PAGE_TITLES[line]
        vals = page_values[4 * line:4 * line + 4]
        values = [f'{round(v * 100)}' for v in vals]
        if line == 1:
            values[3] = release_caption(page_values[7])
    else:
        titles = SHIFT_TITLES[line]
        if line == 0:
            values = [pin_labels[int(p)] if pin_labels else str(int(p)) for p in shift[:4]]
        else:
            values = [f'{round(v * 100)}' for v in shift[4:]]
    out = ['<g id="preview_header">']
    for i in range(8):
        out.append(f'<rect x="{60 * i}" y="0" width="60" height="20" fill="{subject_pass.HDR[i]}" stroke="none"/>')
    for k in range(4):
        col = '#CBCBCB' if k < 2 else '#000000'
        out.append(f'<text transform="matrix(1 0 0 1 {5 + 120 * k} 10)" fill="{col}" stroke="none" '
                   f'font-family="UniversNextPro-Light" font-size="10px">{titles[k]}</text>')
        out.append(f'<text transform="matrix(1 0 0 1 {65 + 120 * k} 17.44)" fill="{col}" stroke="none" '
                   f'font-family="UniversNextPro-Light" font-size="20px">{values[k]}</text>')
    out.append('</g>')
    return out


def with_header(svg_text, head):
    """swap the pass helper's two-row header for `head`"""
    lines = svg_text.split('\n')
    a = lines.index('<g id="preview_header">')
    b = lines.index('</g>', a)
    lines[a:b + 1] = head
    return '\n'.join(lines)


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
    if not note:     # nothing sounding: the device holds each shaft at its source's mean, a still pose for the amount
        v1 = v2 = vr = 0.0
    return {'amt': list(c[:4]), 'speed': list(c[4:7]), 'release': c[7], 'pins': pins,
            'val': [v1, v2, vr, env], 'note': note, 'phase': [0.35, 0.1, 0.6], 'beat': 0.9 if note else 0.0}


def lifts(s):
    """how high each shaft stands: LFOs and Random swing about half their amount; Outline rises from down with the note"""
    return [1.8 * s['amt'][k] * (s['val'][k] if k == 3 else 0.5 + 0.5 * s['val'][k]) for k in range(4)]


def scene(s):
    """the loom as primitives: (kind, world points, role). Kept to what plays: warps, four shafts as single bars, the
    fell, one bar for the batten and the four picks. No frame, rails, posts or beams; a still loom is a few quiet lines."""
    L = lifts(s)
    prims = []
    # the cloth woven so far: the fell and four picks, one per source
    prims.append(('line', [(-W - 0.3, 0.0, FELL), (W + 0.3, 0.0, FELL)], 'fell'))
    for k in range(4):
        z0 = 0.35 + 0.55 * k
        amp = 0.15 + 0.33 * s['amt'][k]         # a faint weave at amount 0, so a speed is still readable
        pts = [(-W + 2 * W * u / SPAN, 0.0, z0 + amp * v) for u, v in pick_curve(k, s)]
        prims.append(('line', pts, 'pick_on' if s['amt'][k] > 0 else 'pick'))
    # the batten: one thin frame, the reed, swinging to the fell on a note
    zb = FELL + 0.3 + 2.4 * (1 - s['beat'])
    prims.append(('body', [(-W - 0.8, 0.7, zb), (W + 0.8, 0.7, zb), (W + 0.8, 0.15, zb), (-W - 0.8, 0.15, zb)],
                  'batten_on' if s['beat'] > 0 else 'batten'))
    # shafts: one bar each, at the height their source lifts them
    for k in range(4):
        prims.append(('line', [(-W - 0.6, L[k] + 1.2, SHAFT_Z[k]), (W + 0.6, L[k] + 1.2, SHAFT_Z[k])],
                      'shaft_on' if s['amt'][k] > 0 else 'shaft'))
    # warps, and an eye on every shaft a warp is pinned to
    for i, x in enumerate(WARPS):
        best = None
        for k in range(4):
            if i in s['pins'][k] and (best is None or L[k] > L[best]):
                best = k
        if best is not None and L[best] > 0:
            zk, y = SHAFT_Z[best], L[best] + 1.2
            prims.append(('line', [(x, 0.0, FELL), (x, y, zk)], 'warp_up'))
            prims.append(('line', [(x, y, zk), (x, 0.0, BACK)], 'warp_up'))
        else:
            prims.append(('line', [(x, 0.0, FELL), (x, 0.0, BACK)], 'warp'))
        for k in range(4):
            if i in s['pins'][k]:
                prims.append(('eye', [(x, L[k] + 1.2, SHAFT_Z[k])], 'eye_up' if k == best and L[k] > 0 else 'eye'))
    return prims


VIEWS = {
    # pass 02 v4: low and centred, from above the cloth down the shed; the lifted warps brightest
    'shed': dict(P=lambda: frames_pass.perspective((0.0, 6.5, -7.0), (0.0, 0.0, 7.0), 320, 240, 88), bright='warp_up'),
}
STYLE = dict(frames_pass.STYLE, fell=(1.0, G[3]), batten=(1.0, G[4]), batten_on=(1.5, G[6]), pick=(1.0, G[3]), pick_on=(1.2, G[5]),
             shaft=(1.0, G[2]), shaft_on=(1.2, G[4]), warp=(1.0, G[2]), shaft0=(1.5, G[7]))

BOX = (1.0, 22.0, 479.0, 218.0)    # the drawing's area: the one-row header ends at y 20


def draw(view, s):
    cfg = VIEWS[view]
    saved = frames_pass.scene, frames_pass.STYLE, frames_pass.VARIANTS, frames_pass.BOX
    frames_pass.BOX = BOX
    frames_pass.scene = scene
    frames_pass.STYLE = STYLE
    frames_pass.VARIANTS = dict(frames_pass.VARIANTS, **{view: cfg})
    try:
        return frames_pass.draw(view, s)
    finally:
        frames_pass.scene, frames_pass.STYLE, frames_pass.VARIANTS, frames_pass.BOX = saved


def write_frames():
    for view in VIEWS:
        out = HERE / 'frames'
        out.mkdir(parents=True, exist_ok=True)
        for old in out.glob('*.svg'):
            old.unlink()
        def put(name, c, note=False, pins=None):
            st = make_state(c, pins, note)
            line = 1 if name.startswith(('c5', 'c6', 'c7', 'c8')) else 0   # the page that control is on
            (out / f'{name}.svg').write_text(with_header(draw(view, st).svg(st), header(c, line)))
        put('rest', DEFAULTS)
        put('playing', DEFAULTS, note=True)
        for n in range(8):
            for v in (0.0, 0.5, 1.0):
                c = list(DEFAULTS); c[n] = v
                put(f'c{n + 1}-{int(v * 100):03d}', c, note=(n == 7))   # Release only shows after a note
        # the pins at work: the illustration from the passes
        pins = [{1, 2, 3}, {10, 12}, {13}, {0}]
        put('pinned', [0.5, 0.45, 0.6, 0.5, 0.5, 0.6, 0.45, 0.5], note=True, pins=pins)
    print('wrote frames/')


# ---------------- redraw budget: the device's node model, simulated ----------------
#
# Nodes: picks are the four mutable paths; each warp is two segment nodes (fell to shaft, shaft to back beam) turned
# and scaled; each shaft one node; the reed one; the fell one; twelve eyes (four sources x at most three pins).
# Policies the estimate depends on, and display.cpp must follow:
#   - a shaft shows its source low-passed at 3 Hz, so a fast source holds the shed open at its mean instead of
#     flickering (the pick shows the speed), and its lift snaps to whole pixels;
#   - shafts 0 and 2 update on even frames, 1 and 3 on odd ones, so at most two shafts' warps move in a frame;
#   - picks redraw only when a control that shapes them turns (amount, speed, Release), never with time.
def budget(seconds=10.0, fps=60, bpm=120):
    P = VIEWS['shed']['P']()
    px_per_unit = [abs(P((0.0, 1.0, z))[0][1] - P((0.0, 0.0, z))[0][1]) for z in SHAFT_Z]

    def run(c, pins, notes):
        a = math.exp(-2 * math.pi * 3.0 / fps)
        vis, shown, prev = [0.0] * 4, [0] * 4, None
        counts = []
        step = 60.0 / bpm / 4
        for f in range(int(seconds * fps)):
            t = f / fps
            note_on = notes and (t % step) < step * 0.5
            st = make_state(c, pins, note_on, t)
            if notes:
                since = t % step
                st['beat'] = max(0.0, 1 - since / 0.15)
                st['val'][3] = 0.85 if note_on else 0.85 * math.exp(-(since - step * 0.5) / max(0.01, 4 * c[7] ** 2))
            for k in range(4):
                vis[k] = a * vis[k] + (1 - a) * st['val'][k]
                if k % 2 == f % 2:
                    lift = 1.8 * c[k] * (vis[k] if k == 3 else 0.5 + 0.5 * vis[k])
                    shown[k] = round(lift * px_per_unit[k])
            state = {}
            for k in range(4):
                state[('shaft', k)] = shown[k]
            for i in range(14):
                owners = [k for k in range(4) if i in pins[k]]
                best = max(owners, key=lambda k: shown[k], default=None)
                h = (best, shown[best]) if best is not None and shown[best] > 0 else None
                state[('warp', i, 0)] = h
                state[('warp', i, 1)] = h
                for k in owners:
                    state[('eye', i, k)] = shown[k]
            state[('reed',)] = round(st['beat'] * 40)
            if prev is not None:
                counts.append(sum(1 for key in state if state[key] != prev.get(key)))
            prev = state
        return sum(counts) / len(counts), max(counts)

    rest = list(DEFAULTS)
    heavy = [1.0, 1.0, 1.0, 1.0, 0.5, 0.6, 0.45, 0.5]
    pins = [{1, 2, 3}, {10, 11, 12}, {13, 4, 5}, {0, 6, 7}]
    cases = [('at rest', rest, [set()] * 4, False),
             ('playing, defaults', rest, [set()] * 4, True),
             ('playing, Pinned preset-like (pins below, amounts 50)', [0.5, 0.45, 0.6, 0.5, 0.5, 0.6, 0.45, 0.5], [{1, 2, 3}, {10, 12}, {13}, {0}], True)]
    for sp in (0.0, 0.25, 0.5, 0.75, 1.0):
        c = list(heavy); c[4] = c[5] = c[6] = sp
        cases.append((f'playing, all four at 100 on three pins each, speeds {int(sp * 100)}', c, pins, True))
    for name, c, pn, notes in cases:
        avg, peak = run(c, pn, notes)
        print(f'| {name} | avg {avg:.1f} · peak {peak} |')


if __name__ == '__main__':
    if sys.argv[1:] == ['frames']:
        write_frames()
    elif sys.argv[1:] == ['budget']:
        budget()
    else:
        sys.exit(__doc__)
