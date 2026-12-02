#!/usr/bin/env python3
"""Loom's subject pass: five candidate subjects, each drawn as a 480 x 220 frame from one model of the machine.

Every variant draws the same state, so they can be compared side by side:

  rest.svg     the defaults: every amount and every pin off, no note
  pinned.svg   an illustration (not a preset): LFO 1 at 50 on low+mid+high, LFO 2 at 45 on cut1+echo, Random at 60
               on arp, Outline at 50 on vol, a note held, the sources caught at one moment

    python3 gen.py      # writes v1..v5/rest.svg and v1..v5/pinned.svg
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = {1: '#323232', 2: '#4B4B4B', 3: '#646464', 4: '#7D7D7D', 5: '#969696', 6: '#AFAFAF', 7: '#CDCDCD'}
HDR = ['#000000', '#323232', '#4B4B4B', '#646464', '#7D7D7D', '#969696', '#AFAFAF', '#CDCDCD']

DESTS = ['vol', 'low', 'mid', 'high', 'pitch', 'spread', 'noise', 'speed1', 'speed2', 'rndspd', 'cut1', 'cut2', 'echo', 'arp']
D = {n: i for i, n in enumerate(DESTS)}


# ---------------- the state each frame shows ----------------

def state(kind):
    s = {'amt': [0.0, 0.0, 0.0, 0.0], 'speed': [0.5, 0.6, 0.45], 'release': 0.5, 'pins': [set(), set(), set(), set()],
         'val': [0.0, 0.0, 0.0, 0.0], 'note': False, 'phase': [0.0, 0.0, 0.0]}
    if kind == 'pinned':
        s['amt'] = [0.5, 0.45, 0.6, 0.5]
        s['pins'] = [{D['low'], D['mid'], D['high']}, {D['cut1'], D['echo']}, {D['arp']}, {D['vol']}]
        s['val'] = [0.6, 1.0, -0.45, 0.85]
        s['note'] = True
        s['phase'] = [0.35, 0.1, 0.6]
    return s


def lfo_tri(t):
    t %= 1.0
    return 4 * t - 1 if t < 0.5 else 3 - 4 * t


def rnd_steps(n, seed=7):
    out, x = [], seed
    for _ in range(n):
        x = (x * 1103515245 + 12345) & 0x7fffffff
        out.append((x / 0x7fffffff) * 2 - 1)
    return out


def wavelength(speed, lo=34, hi=170):
    """a source's speed as a drawn wavelength: faster is shorter"""
    return hi * (lo / hi) ** speed


# ---------------- SVG ----------------

class Svg:
    def __init__(self):
        self.o = []
        self.n = 0

    def path(self, pts, fill, stroke, w, closed=True):
        d = 'M ' + ' L '.join(f'{x:.2f} {y:.2f}' for x, y in pts) + (' Z' if closed else '')
        self.o.append(f'<path id="loom_node_{self.n}" d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{w}"/>')
        self.n += 1

    def line(self, pts, w, col):
        """a polyline as closed ribbons of at most 31 points along (62 around), sharing their joins"""
        i = 0
        while i < len(pts) - 1:
            chunk = pts[i:i + 31]
            self.path(ribbon(chunk, w), col, col, 0.25)
            i += 30

    def body(self, pts, edge, w, fill='#000000'):
        """a solid body: black (or given) fill, outline in a grey; split if over 60 points"""
        if len(pts) > 60:
            step = math.ceil(len(pts) / 60)
            pts = pts[::step]
        self.path(pts, fill, edge, w)

    def svg(self, s, page=0):
        head = ['<svg xmlns="http://www.w3.org/2000/svg" width="480" height="220" viewBox="0 0 480 220">',
                '<g id="preview_canvas"><rect x="0" y="0" width="480" height="220" fill="#000000" stroke="none"/></g>',
                '<g id="preview_header">']
        for i in range(8):
            head.append(f'<rect x="{60 * i}" y="0" width="60" height="20" fill="{HDR[i]}" stroke="none"/>')
        top = ['lfo 1', 'lfo 2', 'random', 'outline']
        low = ['speed 1', 'speed 2', 'rnd rate', 'release']
        tv = [f'{round(a * 100)}' for a in s['amt']]
        lv = [f'{round(v * 100)}' for v in s['speed']] + ['200ms']
        for k in range(4):
            col = '#CBCBCB' if k < 2 else '#000000'
            head.append(f'<text transform="matrix(1 0 0 1 {5 + 120 * k} 10)" fill="{col}" stroke="none" font-family="UniversNextPro-Light" font-size="10px">{top[k]}</text>')
            head.append(f'<text transform="matrix(1 0 0 1 {65 + 120 * k} 17.44)" fill="{col}" stroke="none" font-family="UniversNextPro-Light" font-size="20px">{tv[k]}</text>')
            head.append(f'<text transform="matrix(1 0 0 1 {5 + 120 * k} 33)" fill="#5A5A5A" stroke="none" font-family="UniversNextPro-Light" font-size="10px">{low[k]}</text>')
            head.append(f'<text transform="matrix(1 0 0 1 {65 + 120 * k} 33)" fill="#707070" stroke="none" font-family="UniversNextPro-Light" font-size="13px">{lv[k]}</text>')
        head.append('</g>')
        return '\n'.join(head + self.o + ['</svg>']) + '\n'


def ribbon(pts, w):
    left, right = [], []
    for k, (x, y) in enumerate(pts):
        ax, ay = pts[max(0, k - 1)]
        bx, by = pts[min(len(pts) - 1, k + 1)]
        dx, dy = bx - ax, by - ay
        n = math.hypot(dx, dy) or 1
        nx, ny = -dy / n * w / 2, dx / n * w / 2
        left.append((x + nx, y + ny))
        right.append((x - nx, y - ny))
    return left + right[::-1]


def circle(cx, cy, r, n=40, a0=0.0, a1=2 * math.pi, ry=None):
    ry = r if ry is None else ry
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + ry * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def ring(svg, cx, cy, r, w, col, ry=None, n=44):
    """a circle as two half-ribbons with a hair's gap, so each is one open-ended subpath"""
    g = 0.06
    svg.line(circle(cx, cy, r, n // 2, g, math.pi - g, ry), w, col)
    svg.line(circle(cx, cy, r, n // 2, math.pi + g, 2 * math.pi - g, ry), w, col)


def hatch(svg, poly_fn, x0, x1, y0, y1, col, gap=4.0):
    """45-degree hairlines clipped to a region given as a function inside(x, y)"""
    c = x0 - (y1 - y0)
    while c < x1:
        seg, cur = [], []
        steps = int((y1 - y0) / 0.5)
        for i in range(steps + 1):
            y = y1 - i * 0.5
            x = c + (y1 - y)
            if poly_fn(x, y):
                cur.append((x, y))
            elif cur:
                seg.append(cur)
                cur = []
        if cur:
            seg.append(cur)
        for sg in seg:
            if len(sg) >= 3:
                svg.line([sg[0], sg[-1]], 1.0, col)
        c += gap * math.sqrt(2)


# ---------------- the sources, as shapes over a span ----------------

def source_shape(k, s, x):
    """source k's value at position x across the screen (the drawn wave), -1..1 (Outline 0..1)"""
    if k == 0:
        return lfo_tri(x / wavelength(s['speed'][0]) + s['phase'][0])
    if k == 1:
        t = (x / wavelength(s['speed'][1]) + s['phase'][1]) % 1.0
        edge = 0.06
        if t < edge: return -1 + 2 * t / edge
        if t < 0.5: return 1
        if t < 0.5 + edge: return 1 - 2 * (t - 0.5) / edge
        return -1
    if k == 2:
        lam = wavelength(s['speed'][2], 24, 120)
        steps = rnd_steps(40)
        i = int(x / lam + s['phase'][2])
        f = (x / lam + s['phase'][2]) - i
        a, b = steps[i % 40], steps[(i + 1) % 40]
        return b if f > 0.18 else a + (b - a) * f / 0.18
    # Outline: a swell that rises fast and falls over Release
    rise, hold = 14, 250
    fall = 30 + 300 * s['release']
    if x < rise: return x / rise
    if x < hold: return 1.0
    return max(0.0, 1 - (x - hold) / fall)


# ======================================================================================================
# v1 · Four threads through the reed, close up (one detail at large scale, detailed line art)
# ======================================================================================================

def v1(s):
    svg = Svg()
    xs = [26 + 33 * i for i in range(14)]           # the 14 dents, one per destination
    rows = [72, 106, 140, 174]                       # the four threads, one per source
    # the reed: its wires run off the top and bottom of the body, its two baulks implied by the frame's edge
    svg.line([(6, 46), (474, 46)], 1.0, G[2])
    svg.line([(6, 208), (474, 208)], 1.0, G[2])
    for i, x in enumerate(xs):
        lit = any(i in p and a > 0 for p, a in zip(s['pins'], s['amt']))
        svg.line([(x, 42), (x, 212)], 1.2 if lit else 1.0, G[4] if lit else G[2])
    # the threads: each its own source's shape, height = amount, wavelength = speed; at amount 0 it lies straight
    for k, y0 in enumerate(rows):
        amp = 3 + 12 * s['amt'][k] if s['amt'][k] > 0 else 0
        pts = []
        for i in range(157):
            x = 6 + 3 * i
            v = source_shape(k, s, x)
            if k == 3:
                v = v * 2 - 1
            pts.append((x, y0 - amp * v))
        svg.line(pts, 1.5, G[6] if k == 0 else G[5])
        # a pin: the thread wraps once round each dent it's pinned to
        for d in s['pins'][k]:
            x = xs[d]
            v = source_shape(k, s, x)
            if k == 3:
                v = v * 2 - 1
            y = y0 - amp * v
            ring(svg, x, y, 4.5, 1.5, G[7], n=24)
    return svg


# ======================================================================================================
# v2 · A frame loom in three-quarter view (the object in the name, hidden-line 3D)
# ======================================================================================================

def project(p, cam=(9.0, 8.0, -12.0), at=(0.0, 0.5, 9.0), f=360.0, cx=240.0, cy=132.0):
    """one camera for the whole scene: world x right, y up, z away from the viewer"""
    fx, fy, fz = (at[0] - cam[0], at[1] - cam[1], at[2] - cam[2])
    n = math.sqrt(fx * fx + fy * fy + fz * fz); fx, fy, fz = fx / n, fy / n, fz / n
    rx, ry, rz = fz, 0.0, -fx; n = math.sqrt(rx * rx + rz * rz); rx, rz = rx / n, rz / n
    ux, uy, uz = fy * rz - fz * ry, fz * rx - fx * rz, fx * ry - fy * rx   # up = forward x right
    dx, dy, dz = p[0] - cam[0], p[1] - cam[1], p[2] - cam[2]
    X, Y, Z = dx * rx + dy * ry + dz * rz, dx * ux + dy * uy + dz * uz, dx * fx + dy * fy + dz * fz
    return (cx + f * X / Z, cy - f * Y / Z), Z


def v2(s):
    svg = Svg()
    P = lambda p: project(p)[0]
    W = 7.0                                   # half the warp's width
    warps = [-W + 2 * W * i / 13 for i in range(14)]
    shafts_z = [6.0, 8.0, 10.0, 12.0]         # four shafts, one per source, front to back
    # how high each source's shaft is lifted: amount x its value now (Outline 0..1, the others centred)
    lift = []
    for k in range(4):
        v = s['val'][k] if k < 3 else s['val'][3]
        lift.append(max(0.0, 1.6 * s['amt'][k] * (0.5 + 0.5 * v)) if s['amt'][k] > 0 else 0.0)
    def warp_lift(i):
        return max([lift[k] for k in range(4) if i in s['pins'][k]] + [0.0])
    # back beam, then warps, then shafts front to back drawn back to front, then the front beam (painter's order)
    def beam(z, r=0.45):
        top = [P((-W - 1.2, r, z)), P((W + 1.2, r, z)), P((W + 1.2, -r, z)), P((-W - 1.2, -r, z))]
        svg.body(top, G[5], 1.5)
        svg.line([P((-W - 1.2, 0, z)), P((W + 1.2, 0, z))], 1.0, G[3])
    beam(20.0)
    # side rails of the frame
    for x in (-W - 1.4, W + 1.4):
        svg.line([P((x, -0.5, 0.0)), P((x, -0.5, 20.0))], 1.5, G[4])
    for k in reversed(range(4)):
        z = shafts_z[k]
        y = lift[k]
        frame = [P((-W - 0.8, y + 2.6, z)), P((W + 0.8, y + 2.6, z)), P((W + 0.8, y - 1.8, z)), P((-W - 0.8, y - 1.8, z))]
        svg.line(frame + [frame[0]], 1.2, G[4] if k else G[5])
    for i, x in enumerate(warps):
        L = warp_lift(i)
        zs = [k for k in range(4) if i in s['pins'][k] and lift[k] == L and L > 0]
        if zs:
            zk = shafts_z[zs[0]]
            pts = [P((x, 0, 0.0)), P((x, L, zk)), P((x, 0, 20.0))]
            svg.line(pts, 1.5, G[7])
            e = P((x, L, zk))
            ring(svg, e[0], e[1], 2.2, 1.0, G[7], ry=3.2, n=16)
        else:
            svg.line([P((x, 0, 0.0)), P((x, 0, 20.0))], 1.0, G[5])
    beam(0.0, 0.6)
    return svg


# ======================================================================================================
# v3 · The dobby: four cams lifting pegged bars (the mechanism, bold closed outlines)
# ======================================================================================================

def v3(s):
    svg = Svg()
    cams_x = [60, 180, 300, 420]              # one cam under each encoder
    shaft_y = 184
    rails = [22 + 33.5 * i for i in range(14)]
    bars_y = [126, 136, 146, 156]
    # the camshaft
    svg.body([(8, shaft_y - 2), (472, shaft_y - 2), (472, shaft_y + 2), (8, shaft_y + 2)], G[4], 1.0)
    lifts = []
    for k, cx in enumerate(cams_x):
        a = s['amt'][k]
        rot = 2 * math.pi * (s['phase'][k] if k < 3 else 0.0)
        pts = []
        for i in range(48):
            th = 2 * math.pi * i / 48
            u = (th / (2 * math.pi) + 0.25) % 1.0
            if k == 0: lobe = 1 - abs(2 * u - 1)                     # a point: the triangle
            elif k == 1: lobe = 1.0 if u < 0.5 else 0.0             # two dwells: the square
            elif k == 2: lobe = (rnd_steps(6)[int(u * 6)] + 1) / 2   # six uneven flats: the steps
            else: lobe = math.exp(-((u - 0.2) / (0.05 + 0.25 * s['release'])) ** 2)   # a long tail: the release
            r = 14 + 12 * a * lobe
            pts.append((cx + r * math.cos(th + rot), shaft_y + r * math.sin(th + rot)))
        svg.body(pts + [pts[0]], G[5], 2.0)
        ring(svg, cx, shaft_y, 3.5, 1.2, G[5], n=16)
        top = min(y for _, y in pts)
        lifts.append(shaft_y - 14 - top)
        # the follower: a rod from the cam's top to its bar
        by = bars_y[k] - lifts[-1] * 0.6
        svg.body([(cx - 2.5, by + 3), (cx + 2.5, by + 3), (cx + 2.5, top - 1), (cx - 2.5, top - 1)], G[4], 1.0)
    # the four bars, each riding on its follower, with a peg where it's pinned to a rail
    for k in range(4):
        by = bars_y[k] - lifts[k] * 0.6
        svg.body([(10, by - 2.5), (470, by - 2.5), (470, by + 2.5), (10, by + 2.5)], G[6] if k == 0 else G[4], 1.2)
    # the rails: each sits on the highest bar pegged to it
    for i, x in enumerate(rails):
        pegged = [k for k in range(4) if i in s['pins'][k] and s['amt'][k] > 0]
        base = min([bars_y[k] - lifts[k] * 0.6 for k in pegged] + [bars_y[0] - 6]) - 4
        top = 52 if not pegged else 52 - (bars_y[0] - 6 - 4 - base)
        svg.body([(x - 4, top), (x + 4, top), (x + 4, base), (x - 4, base)], G[7] if pegged else G[3], 2.0 if pegged else 1.2)
        for k in pegged:
            ring(svg, x, bars_y[k] - lifts[k] * 0.6, 3.0, 1.5, G[7], n=16)
    return svg


# ======================================================================================================
# v4 · The cloth in section (the material, seen close, as a cutaway)
# ======================================================================================================

def v4(s):
    svg = Svg()
    xs = [28 + 32.6 * i for i in range(14)]
    cy, r = 128, 9
    # the four picks, back to front: each crosses over the ends it's pinned to, by its amount times its source
    # there, and under the rest; behind ones are darker and sit a little higher, as a cutaway shows the layers
    for k in reversed(range(4)):
        off = -9 * (3 - k) * 0.5
        col = [G[6], G[5], G[4], G[3]][k]
        pts = []
        for j in range(0, 475, 2):
            x = 6 + j * 468 / 474
            # nearest ends either side, eased between them
            i = min(13, max(0, int((x - xs[0]) / 32.6)))
            def h(ii):
                pinned = ii in s['pins'][k] and s['amt'][k] > 0
                v = source_shape(k, s, xs[ii])
                if k == 3: v = v * 2 - 1
                return -(r + 4 + 22 * s['amt'][k] * (0.6 + 0.4 * v)) if pinned else (r + 4)
            t = 0.5 - 0.5 * math.cos(math.pi * min(1, max(0, (x - xs[i]) / 32.6)))
            y = cy + off + h(i) * (1 - t) + h(min(13, i + 1)) * t if x >= xs[0] else cy + off + h(0)
            pts.append((x, y))
        svg.line(pts, 1.5, col)
    # the warp ends, cut: solid bodies with a hatched section face; pinned ones outlined bright
    for i, x in enumerate(xs):
        pinned = any(i in p and a > 0 for p, a in zip(s['pins'], s['amt']))
        svg.body(circle(x, cy, r, 40)[:-1], G[7] if pinned else G[4], 1.5 if pinned else 1.0)
        hatch(svg, lambda px, py, x=x: (px - x) ** 2 + (py - cy) ** 2 < (r - 2) ** 2, x - r, x + r, cy - r, cy + r,
              G[5] if pinned else G[3], gap=3.2)
    # the cut line of the cloth, top and bottom: the section's edge, implied
    svg.line([(6, 60), (474, 60)], 1.0, G[2])
    svg.line([(6, 196), (474, 196)], 1.0, G[2])
    return svg


# ======================================================================================================
# v5 · The voice, exploded (one scene with one subject in it, an exploded view)
# ======================================================================================================

def v5(s):
    svg = Svg()
    cam = (-6.0, 7.0, -16.0)
    at = (6.5, 0.0, 0.0)
    P = lambda p: project(p, cam=cam, at=at, f=330, cx=250, cy=150)[0]
    # the parts along the axis (world x), each a disc in the y-z plane: radius, which destinations it answers to
    parts = [(0.0, 2.2, ['low']), (1.6, 1.8, ['mid', 'spread']), (2.8, 1.8, ['mid']), (4.2, 1.3, ['high', 'pitch']),
             (5.6, 1.6, ['noise']), (7.2, 2.0, ['cut1']), (8.6, 2.0, ['cut2']), (10.2, 1.6, ['echo']), (11.8, 1.1, ['vol'])]
    # the axis, dashed in hairline: the exploded view's centre line
    for i in range(14):
        x0, x1 = -1 + i * 1.0, -1 + i * 1.0 + 0.55
        svg.line([P((x0, 0, 0)), P((x1, 0, 0))], 1.0, G[2])
    pin_of = {}
    for k in range(4):
        for d in s['pins'][k]:
            pin_of.setdefault(DESTS[d], []).append(k)
    for x, R, names in parts:
        hit = any(n in pin_of and any(s['amt'][k] > 0 for k in pin_of[n]) for n in names)
        rim = [P((x, R * math.sin(2 * math.pi * i / 48), R * math.cos(2 * math.pi * i / 48))) for i in range(48)]
        svg.body(rim, G[7] if hit else G[4], 1.5 if hit else 1.2)
        inner = [P((x, 0.35 * R * math.sin(2 * math.pi * i / 24), 0.35 * R * math.cos(2 * math.pi * i / 24))) for i in range(24)]
        svg.body(inner, G[3], 1.0)
    # the four pins above, one per source, each with leader lines down to the parts it's pinned to
    pins_x = [1.5, 4.5, 7.5, 10.5]
    for k in range(4):
        a = s['amt'][k]
        bob = 0.4 * s['val'][k] * a
        h = 5.2 - 2.0 * a + bob
        tip = P((pins_x[k], h, 0))
        head = P((pins_x[k], h + 1.1, 0))
        svg.body([(tip[0] - 3, head[1]), (tip[0] + 3, head[1]), (tip[0] + 3, tip[1] - 6), (tip[0], tip[1]),
                  (tip[0] - 3, tip[1] - 6)], G[6] if k == 0 else G[5], 1.5)
        for d in s['pins'][k]:
            for x, R, names in parts:
                if DESTS[d] in names and a > 0:
                    end = P((x, R, 0))
                    n = 14
                    for i in range(n):
                        if i % 2: continue
                        p0 = (tip[0] + (end[0] - tip[0]) * i / n, tip[1] + (end[1] - tip[1]) * i / n)
                        p1 = (tip[0] + (end[0] - tip[0]) * (i + 1) / n, tip[1] + (end[1] - tip[1]) * (i + 1) / n)
                        svg.line([p0, p1], 1.0, G[5])
    return svg


VARIANTS = {'v1': v1, 'v2': v2, 'v3': v3, 'v4': v4, 'v5': v5}

if __name__ == '__main__':
    for name, fn in VARIANTS.items():
        out = HERE / name
        out.mkdir(exist_ok=True)
        for kind in ('rest', 'pinned'):
            st = state(kind)
            (out / f'{kind}.svg').write_text(fn(st).svg(st))
    print('wrote', ', '.join(VARIANTS))
