#!/usr/bin/env python3
"""Loom's video preview, frames and sound from one score.

    python3 render.py score     # audio/score.txt: the score block by block, for ../audio/render.cpp
    python3 render.py frames    # frames into a scratch folder (see --out), 30 fps, from gen_loom.py's drawing
    python3 render.py all       # score, the engine's sound, frames, then loom-preview.mp4

The score (`SCORE` below) is the only place the timeline lives. The sound comes from Loom's engine code run on a
computer (../audio/render.cpp), so it's a simulation, not a recording from an OP-XY, and the video says so.

The drawing follows motion.md: the picks re-key with the controls, the shafts follow the display's own copy of the
sources low-passed at 3 Hz while notes are held and settle to their mean pose when they're not, Outline's shaft rises
with each note and falls over Release, and the reed strikes the fell on each note and eases back over 0.15 s.
"""
import argparse
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCREEN = HERE.parent
REPO = SCREEN.parent.parent
sys.path.insert(0, str(SCREEN))
import gen_loom  # noqa: E402

FPS = 30
SR = 44100
BLOCK = 64
AUDIO_NOTE = 'Audio: simulated (engine code run on a computer, not a device recording)'

DEF = json.loads((REPO / 'machines' / 'loom' / 'definition.json').read_text())
PIN_LABELS = DEF['shift'][0]['mapping']['labels']
CODES = ['vo', 'lo', 'md', 'hi', 'pt', 'sp', 'ns', 's1', 's2', 'sr', 'c1', 'c2', 'dl', 'ar']
NAMES = ['vol', 'low', 'mid', 'high', 'pitch', 'spread', 'noise', 'speed1', 'speed2', 'rndspd', 'cut1', 'cut2', 'echo', 'arp']


def pin_set(index):
    """the destinations a pin pattern holds, from its label"""
    label = PIN_LABELS[index]
    if label == 'off':
        return set()
    if label in NAMES:
        return {NAMES.index(label)}
    if '+' in label:
        return {CODES.index(c) for c in label.split('+')}
    return {CODES.index(label[i:i + 2]) for i in range(0, len(label), 2)}


# ---------------- the score ----------------
# Controls: the page's eight (amounts, speeds, Release) and the Shift row's eight (four pin patterns, as indices, then
# shape, spread, ripple, echo). Moves are (start, end, control, from, to); a value holds between moves.
PAGE_DEFAULTS = [0.0, 0.0, 0.0, 0.0, 0.5, 0.6, 0.45, 0.5]
SHIFT_DEFAULTS = [0, 0, 0, 0, 0.3, 0.2, 0.0, 0.0]
PIN = {'cut1': PIN_LABELS.index('cut1'), 'vol': PIN_LABELS.index('vol'), 'arp': PIN_LABELS.index('arp'),
       'high': PIN_LABELS.index('high')}

LENGTH = 26.5
MOVES = []          # (t0, t1, row, index, from, to) with row 'page' or 'shift'
SHIFT_HELD = [(1.6, 4.6)]
PAGE_PRESSES = [12.9, 21.3]
CHORDS = [(48, 55, 63), (44, 51, 60), (46, 53, 62), (43, 50, 58)]
NOTES = []          # (on, off, chord)


def _build():
    # pins, with Shift held on page 1: each encoder turns through the patterns to the one it lands on
    for k, (name, t0) in enumerate((('cut1', 1.9), ('vol', 2.5), ('arp', 3.1), ('high', 3.7))):
        MOVES.append((t0, t0 + 0.45, 'shift', k, 0, PIN[name]))
    # chords every second from 5 s, held 0.85 s, to the notes section
    t, c = 5.0, 0
    while t < 21.0:
        NOTES.append((t, t + 0.85, c % 4))
        t += 1.0
        c += 1
    # amounts: up to 100, back to 50 and left there, so the speeds after them can be heard
    t = 5.5
    for k in range(4):
        MOVES.append((t, t + 0.5, 'page', k, 0.0, 1.0))
        MOVES.append((t + 0.9, t + 1.3, 'page', k, 1.0, 0.5))
        t += 1.8
    # page 2 (the press at 12.9): speeds and Release, default -> 100 -> 0 -> default
    t = 13.2
    for k in range(4, 8):
        d = PAGE_DEFAULTS[k]
        MOVES.append((t, t + 0.5, 'page', k, d, 1.0))
        MOVES.append((t + 0.8, t + 1.4, 'page', k, 1.0, 0.0))
        MOVES.append((t + 1.6, t + 1.9, 'page', k, 0.0, d))
        t += 2.0
    # the notes section: a short note, then one long hold and its release
    NOTES.append((21.7, 21.95, 0))
    NOTES.append((22.2, 24.4, 1))


_build()


def controls_at(t):
    page, shift = list(PAGE_DEFAULTS), list(SHIFT_DEFAULTS)
    for t0, t1, row, i, a, b in sorted(MOVES):
        if t < t0:
            continue
        x = 1.0 if t >= t1 else (t - t0) / (t1 - t0)
        v = a + (b - a) * x
        if row == 'page':
            page[i] = round(v * 100) / 100           # one detent a percent: a pick re-keys per detent
        else:
            shift[i] = int(round(v)) if i < 4 else v
    return page, shift


def notes_at(t):
    """(held chord or None, time since the last note on, time since the last note off, any note ever)"""
    held, since_on, since_off, started = None, None, None, False
    for on, off, c in NOTES:
        if t >= on:
            started = True
            since_on = t - on
            if t < off:
                held = c
                since_off = None
            else:
                since_off = t - off
    return held, since_on, since_off, started


def page_at(t):
    """the page the encoders are on: each press swaps the header's one row in a frame"""
    return sum(1 for tp in PAGE_PRESSES if t >= tp) % 2


def shift_at(t):
    return any(a <= t < b for a, b in SHIFT_HELD)


# ---------------- sound: the score block by block ----------------
def write_score(path):
    blocks = int(LENGTH * SR) // BLOCK
    lines = [f'{blocks}']
    last = None
    for b in range(blocks):
        t = b * BLOCK / SR
        page, shift = controls_at(t)
        held, since_on, _, _ = notes_at(t)
        strike = 1 if since_on is not None and since_on < BLOCK / SR and held is not None else 0
        chord = CHORDS[held] if held is not None else (0, 0, 0)
        words = page + [(p + 0.5) / 128 for p in shift[:4]] + shift[4:]
        row = ' '.join(f'{w:.5f}' for w in words) + f' {1 if held is not None else 0} {strike} ' + ' '.join(map(str, chord))
        lines.append(row)
        last = row
    path.write_text('\n'.join(lines) + '\n')
    return blocks


# ---------------- frames ----------------


class Display:
    """the screen's state from frame to frame, per motion.md"""

    def __init__(self):
        self.vis = [0.0] * 4
        self.env = 0.0
        self.first = None

    def step(self, t, dt):
        page, shift = controls_at(t)
        held, since_on, since_off, started = notes_at(t)
        if started and self.first is None:
            self.first = t
        st = gen_loom.make_state(page, [pin_set(p) for p in shift[:4]], held is not None, 0.0)
        # the display's own sources, started at the first note
        ts = 0.0 if self.first is None else t - self.first
        f1 = 0.02 * 2 ** (10 * page[4]); f2 = 0.02 * 2 ** (10 * page[5]); fr = 0.1 * 2 ** (8.2 * page[6])
        ph1, ph2, phr = (ts * f1 + 0.35) % 1, (ts * f2 + 0.1) % 1, ts * fr + 0.6
        src = [4 * ph1 - 1 if ph1 < 0.5 else 3 - 4 * ph1, 1.0 if ph2 < 0.5 else -1.0,
               [0.3, -0.7, 0.8, -0.2, 0.5, -0.9][int(phr) % 6]]
        a = math.exp(-2 * math.pi * 3.0 * dt)
        for k in range(3):
            target = src[k] if held is not None else 0.0     # no note: settle to the mean pose
            self.vis[k] = a * self.vis[k] + (1 - a) * target
        # Outline: 5 ms up while held, down over Release after
        if held is not None:
            self.env = 1.0
        else:
            ms = 10 * 400 ** page[7]
            self.env *= math.exp(-dt / max(0.005, ms / 1000 / 3))
            if self.env < 0.004:
                self.env = 0.0
        st['val'] = [self.vis[0], self.vis[1], self.vis[2], self.env]
        # the reed: strikes the fell on a note and eases back over 0.15 s
        if since_on is not None and since_on < 0.15:
            x = since_on / 0.15
            st['beat'] = (1 - x) ** 2
        else:
            st['beat'] = 0.0
        return st, page, shift


def render_frames(out):
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    disp = Display()
    n = int(LENGTH * FPS)
    for i in range(n):
        t = i / FPS
        st, page, shift = disp.step(t, 1 / FPS)
        body = gen_loom.draw('shed', st)
        head = gen_loom.header(page, page_at(t), shift if shift_at(t) else None, PIN_LABELS)
        (out / f'{i:05d}.svg').write_text(gen_loom.with_header(body.svg(st), head))
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('what', choices=['score', 'frames', 'all'])
    ap.add_argument('--out', default=str(HERE / '_frames'), help='scratch folder for the frames')
    args = ap.parse_args()
    out = Path(args.out)
    audio = SCREEN / 'audio'
    if args.what in ('score', 'all'):
        print('score blocks', write_score(audio / 'score.txt'))
    if args.what in ('frames', 'all'):
        print('frames', render_frames(out))
    if args.what == 'all':
        sdk = REPO.parent / 'open-xy' / 'sdk' / 'include'
        exe = out / 'render'
        subprocess.run(['g++', '-O2', '-std=c++17', f'-I{REPO / "machines" / "loom"}', f'-I{sdk}',
                        str(audio / 'render.cpp'), '-o', str(exe)], check=True)
        wav = out / 'loom.wav'
        subprocess.run([str(exe), str(audio / 'score.txt'), str(wav)], check=True)
        raster = subprocess.run([sys.executable, str(REPO / 'operator-design' / 'opxy' / 'tools' / 'raster.py')],
                                capture_output=True, text=True).stdout.strip()
        if not raster:
            sys.exit('no SVG rasteriser found')
        for svg in sorted(out.glob('*.svg')):
            subprocess.run([raster, '-w', '480', '-h', '220', str(svg), '-o', str(svg.with_suffix('.png'))], check=True)
        mp4 = HERE / 'loom-preview.mp4'
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', str(out / '%05d.png'),
                        '-i', str(wav), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p',
                        '-c:a', 'aac', '-b:a', '192k', '-shortest', '-metadata', f'comment={AUDIO_NOTE}', str(mp4)],
                       check=True)
        big = HERE / 'loom-preview-2x.mp4'
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(mp4), '-vf', 'scale=960:440:flags=neighbor',
                        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'copy',
                        '-metadata', f'comment={AUDIO_NOTE}', str(big)], check=True)
        print('wrote', mp4.name, big.name)


if __name__ == '__main__':
    main()
