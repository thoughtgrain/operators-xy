#!/usr/bin/env python3
"""Loom's frames pass: five rest-frame variants of the chosen subject (pass 01, v2: a frame loom in hidden-line 3D).

One model of the loom, five cameras and compositions. The world: x across the loom (the fourteen warps, one per
destination, from -7 to 7), z from the front beam (0) to the back beam (20), y up. Four shafts hang across the warps
at z 6, 8, 10 and 12, one per source; a warp pinned to a source threads through that shaft's heddle eye, and the shaft
lifts it by amount x the source's value. In front of the fell (z 0 .. 2.6) the cloth already woven carries four picks,
one per source, each wavering along the cloth as its source does over time: its height is the amount, its wavelength
the speed, so speed shows even in a still frame.

Each variant writes rest.svg (the defaults: nothing pinned, nothing lifted) and pinned.svg (the illustration from
pass 01: LFO 1 at 50 on low+mid+high, LFO 2 at 45 on cut1+echo, Random at 60 on arp, Outline at 50 on vol).

    python3 gen.py
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / '01-subject'))
from gen import Svg, ribbon, state, source_shape, G, DESTS, D  # noqa: E402  (the subject pass's helpers and state)

W = 7.0
WARPS = [-W + 2 * W * i / 13 for i in range(14)]
SHAFT_Z = [6.0, 8.0, 10.0, 12.0]
FELL = 2.6


def lifts(s):
    out = []
    for k in range(4):
        v = s['val'][k]
        out.append(max(0.0, 1.8 * s['amt'][k] * (0.5 + 0.5 * v)) if s['amt'][k] > 0 else 0.0)
    return out


def scene(s):
    """the loom as primitives: (kind, world points, role); roles pick weight and grey per variant"""
    L = lifts(s)
    prims = []
    # beams: front and back, as boxes seen as their top and front faces
    for z, r in ((0.0, 0.55), (20.0, 0.45)):
        prims.append(('body', [(-W - 1.4, r, z - r), (W + 1.4, r, z - r), (W + 1.4, r, z + r), (-W - 1.4, r, z + r)], 'beam'))
        prims.append(('body', [(-W - 1.4, r, z - r), (W + 1.4, r, z - r), (W + 1.4, -r, z - r), (-W - 1.4, -r, z - r)], 'beam'))
    # side rails
    for x in (-W - 1.6, W + 1.6):
        prims.append(('line', [(x, -0.6, 0.0), (x, -0.6, 20.0)], 'rail'))
    # the cloth woven so far: its two edges and four picks
    for x in (-W - 0.3, W + 0.3):
        prims.append(('line', [(x, 0.0, 0.2), (x, 0.0, FELL)], 'cloth'))
    prims.append(('line', [(-W - 0.3, 0.0, FELL), (W + 0.3, 0.0, FELL)], 'fell'))
    for k in range(4):
        z0 = 0.5 + 0.55 * k
        amp = 0.22 * s['amt'][k]
        pts = []
        for i in range(61):
            x = -W + 2 * W * i / 60
            v = source_shape(k, s, (x + W) / (2 * W) * 470)
            if k == 3:
                v = v * 2 - 1
            pts.append((x, 0.0, z0 + amp * v))
        prims.append(('line', pts, 'pick0' if k == 0 else 'pick'))
    # shafts: two bars and two posts each
    for k in range(4):
        z, y = SHAFT_Z[k], L[k]
        for yy in (y + 2.4, y - 1.6):
            prims.append(('body', [(-W - 0.9, yy + 0.18, z), (W + 0.9, yy + 0.18, z), (W + 0.9, yy - 0.18, z), (-W - 0.9, yy - 0.18, z)],
                          'shaft0' if k == 0 else 'shaft'))
        for x in (-W - 0.9, W + 0.9):
            prims.append(('line', [(x, y - 1.6, z), (x, y + 2.4, z)], 'post'))
    # warps: from the fell to the eye of the highest shaft lifting them, then to the back beam
    for i, x in enumerate(WARPS):
        best = None
        for k in range(4):
            if i in s['pins'][k] and (best is None or L[k] > L[best]):
                best = k
        if best is not None and L[best] > 0:
            zk, y = SHAFT_Z[best], L[best]
            prims.append(('line', [(x, 0.0, FELL), (x, y, zk)], 'warp_up'))
            prims.append(('line', [(x, y, zk), (x, 0.0, 20.0)], 'warp_up'))
        else:
            prims.append(('line', [(x, 0.0, FELL), (x, 0.0, 20.0)], 'warp'))
        # every pin shows as an eye on its shaft, lifted or not
        for k in range(4):
            if i in s['pins'][k]:
                prims.append(('eye', [(x, L[k], SHAFT_Z[k])], 'eye_up' if k == best and L[k] > 0 else 'eye'))
    return prims


# ---------------- cameras ----------------

def perspective(cam, at, f, cx, cy):
    fx, fy, fz = (at[0] - cam[0], at[1] - cam[1], at[2] - cam[2])
    n = math.sqrt(fx * fx + fy * fy + fz * fz); fx, fy, fz = fx / n, fy / n, fz / n
    rx, rz = fz, -fx; n = math.hypot(rx, rz); rx, rz = rx / n, rz / n
    ux, uy, uz = fy * rz, fz * rx - fx * rz, -fy * rx
    def P(p):
        dx, dy, dz = p[0] - cam[0], p[1] - cam[1], p[2] - cam[2]
        X, Y, Z = dx * rx + dz * rz, dx * ux + dy * uy + dz * uz, dx * fx + dy * fy + dz * fz
        return (cx + f * X / Z, cy - f * Y / Z), Z
    return P


def parallel(yaw, pitch, scale, cx, cy, mid=10.0):
    """an orthographic camera: yaw about y, then pitch down; depth for ordering"""
    cy_, sy = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)
    def P(p):
        x, y, z = p[0], p[1] - 0.5, p[2] - mid      # about the loom's middle (or the part the frame centres on)
        x1, z1 = x * cy_ + z * sy, -x * sy + z * cy_
        y2, z2 = y * cp - z1 * sp, y * sp + z1 * cp
        return (cx + scale * x1, cy - scale * y2), z2
    return P


VARIANTS = {
    # v1 · column-affine, near-plan: the loom turned so its four shafts stand under the four encoders
    'v1': dict(P=lambda: parallel(0.0, math.radians(76), 26.0, 240, 128, mid=7.0), bright='shaft0'),
    # v2 · off-axis diagonal, a section along the warp: the shed in profile, the shafts brightest
    'v2': dict(P=lambda: parallel(math.radians(72), math.radians(14), 20.0, 236, 150), bright='shafts'),
    # v3 · full-bleed three-quarter isometric: the loom runs off every edge, the shed in the black between
    'v3': dict(P=lambda: parallel(math.radians(-38), math.radians(32), 25.0, 250, 128), bright='warp_up'),
    # v4 · centred hero, low angle: the camera at the cloth looking down the shed, the lifted warps brightest
    'v4': dict(P=lambda: perspective((0.0, 5.5, -3.0), (0.0, 0.0, 11.0), 260, 240, 150), bright='warp_up'),
    # v5 · low horizon, front elevation: the shafts stacked, the warps' ends crowding toward the back
    'v5': dict(P=lambda: perspective((0.0, 6.0, -20.0), (0.0, 1.0, 10.0), 560, 240, 128), bright='eye_up'),
}

STYLE = {   # role -> (weight, grey) before the variant's bright role is applied
    'beam': (1.5, G[4]), 'rail': (1.0, G[2]), 'cloth': (1.0, G[3]), 'fell': (1.2, G[4]), 'pick': (1.2, G[4]),
    'pick0': (1.2, G[5]), 'shaft': (1.2, G[4]), 'shaft0': (1.5, G[5]), 'post': (1.0, G[3]), 'warp': (1.0, G[4]),
    'warp_up': (1.5, G[6]), 'eye': (1.0, G[5]), 'eye_up': (1.2, G[6]),
}


BOX = (1.0, 40.0, 479.0, 218.0)


def clip_line(pts):
    """split a polyline into the runs inside the body (Liang-Barsky per segment)"""
    x0b, y0b, x1b, y1b = BOX
    runs, cur = [], []
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        dx, dy = bx - ax, by - ay
        t0, t1 = 0.0, 1.0
        ok = True
        for pp, qq in ((-dx, ax - x0b), (dx, x1b - ax), (-dy, ay - y0b), (dy, y1b - ay)):
            if pp == 0:
                if qq < 0: ok = False
            else:
                t = qq / pp
                if pp < 0: t0 = max(t0, t)
                else: t1 = min(t1, t)
        if not ok or t0 > t1:
            if cur: runs.append(cur); cur = []
            continue
        a_ = (ax + dx * t0, ay + dy * t0); b_ = (ax + dx * t1, ay + dy * t1)
        if not cur or math.hypot(cur[-1][0] - a_[0], cur[-1][1] - a_[1]) > 0.01:
            if cur: runs.append(cur)
            cur = [a_]
        cur.append(b_)
        if t1 < 1.0:
            runs.append(cur); cur = []
    if cur: runs.append(cur)
    return runs


def clip_poly(pts):
    """Sutherland-Hodgman against the body box"""
    x0b, y0b, x1b, y1b = BOX
    edges = [(lambda q: q[0] >= x0b, lambda a, b: (x0b, a[1] + (b[1] - a[1]) * (x0b - a[0]) / (b[0] - a[0]))),
             (lambda q: q[0] <= x1b, lambda a, b: (x1b, a[1] + (b[1] - a[1]) * (x1b - a[0]) / (b[0] - a[0]))),
             (lambda q: q[1] >= y0b, lambda a, b: (a[0] + (b[0] - a[0]) * (y0b - a[1]) / (b[1] - a[1]), y0b)),
             (lambda q: q[1] <= y1b, lambda a, b: (a[0] + (b[0] - a[0]) * (y1b - a[1]) / (b[1] - a[1]), y1b))]
    out = list(pts)
    for inside, cut in edges:
        src, out = out, []
        for i, q in enumerate(src):
            prev = src[i - 1]
            if inside(q):
                if not inside(prev): out.append(cut(prev, q))
                out.append(q)
            elif inside(prev):
                out.append(cut(prev, q))
        if not out: break
    return out


def draw(name, s):
    cfg = VARIANTS[name]
    P = cfg['P']()
    svg = Svg()
    prims = scene(s)
    items = []
    for kind, pts, role in prims:
        sp = [P(p) for p in pts]
        depth = sum(z for _, z in sp) / len(sp)
        items.append((depth, kind, [q for q, _ in sp], role))
    items.sort(key=lambda t: -t[0])          # far first
    for depth, kind, pts, role in items:
        w, col = STYLE[role]
        if cfg['bright'] == role or (cfg['bright'] == 'shafts' and role.startswith('shaft')):
            col, w = G[7], max(w, 1.5)
        if kind == 'body':
            poly = []
            for q in clip_poly(pts):
                if not poly or math.hypot(q[0] - poly[-1][0], q[1] - poly[-1][1]) >= 0.3:
                    poly.append(q)
            while len(poly) > 2 and math.hypot(poly[0][0] - poly[-1][0], poly[0][1] - poly[-1][1]) < 0.3:
                poly.pop()
            area = 0.5 * abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1]))) if len(poly) >= 3 else 0
            if area >= 4.0:
                svg.body(poly, col, w)
            elif len(poly) >= 2:   # a face seen edge-on: draw it as the line it looks like
                a_, b_ = max(((a, b) for a in poly for b in poly), key=lambda ab: math.hypot(ab[0][0] - ab[1][0], ab[0][1] - ab[1][1]))
                if math.hypot(a_[0] - b_[0], a_[1] - b_[1]) > 1:
                    svg.line([a_, b_], w, col)
        elif kind == 'eye':
            x, y = pts[0]
            if BOX[0] + 3 < x < BOX[2] - 3 and BOX[1] + 3 < y < BOX[3] - 3:
                svg.body([(x, y - 2.6), (x + 1.6, y), (x, y + 2.6), (x - 1.6, y)], col, 1.0)
        else:
            for run in clip_line(pts):
                dedup = [run[0]]
                for q in run[1:]:
                    if math.hypot(q[0] - dedup[-1][0], q[1] - dedup[-1][1]) >= 0.5:
                        dedup.append(q)
                if len(dedup) >= 2:
                    svg.line(dedup, w, col)
    return svg


if __name__ == '__main__':
    for name in VARIANTS:
        out = HERE / name
        out.mkdir(exist_ok=True)
        for kind in ('rest', 'pinned'):
            st = state(kind)
            (out / f'{kind}.svg').write_text(draw(name, st).svg(st))
    print('wrote', ', '.join(VARIANTS))
