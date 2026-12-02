#!/usr/bin/env python3
"""Loom's pin patterns: the one list both definition.json and the engine read.

Each source (LFO 1, LFO 2, Random, Outline) has a Shift row entry that scrolls through up to 128 pin patterns. A
pattern is a set of destinations that source is pinned to, like a row of pins on a patch matrix. The OP-XY stores
one 7-bit choice per entry, so a source can't hold any of the 2^14 combinations; this list is the 128 I'd reach for:

  off, then every single destination (14), then every pair (91), then 22 hand-picked triples.

Singles come first, in the order they sit on the voice (level, oscillators, pitch, colour, speeds, filters, echo,
arp), so the first turns from off are the plainest moves. Pairs follow in the same order, grouped by their first
destination. Triples last: the ones that make a gesture (all three oscillators, both filters and the echo, ...).

    python3 gen_pins.py     # rewrites pins.h and the four pin entries' labels in definition.json
"""
import itertools
import json
from collections import OrderedDict
from pathlib import Path

HERE = Path(__file__).resolve().parent

# destination index -> (code in the C++, its name alone, its two letters in a pair or triple, what it moves).
# The header holds seven characters, so a single reads as a word, a pair as two codes joined by +, and a triple as
# three codes run together: "cut1", "c1+dl", "c1c2dl".
DESTS = [
    ('vol', 'vol', 'vo', 'the voice level'),
    ('lo', 'low', 'lo', 'the low oscillator, an octave down'),
    ('mid', 'mid', 'md', 'the two oscillators at the note'),
    ('hi', 'high', 'hi', 'the high oscillator, an octave up'),
    ('pit', 'pitch', 'pt', 'pitch, up to an octave either way'),
    ('spr', 'spread', 'sp', 'the detune spread between the middle pair'),
    ('nse', 'noise', 'ns', 'noise'),
    ('rt1', 'speed1', 's1', "LFO 1's speed"),
    ('rt2', 'speed2', 's2', "LFO 2's speed"),
    ('rtr', 'rndspd', 'sr', "Random's speed"),
    ('cu1', 'cut1', 'c1', 'filter 1 cutoff (low-pass)'),
    ('cu2', 'cut2', 'c2', 'filter 2 cutoff (high-pass)'),
    ('dly', 'echo', 'dl', 'the echo time'),
    ('arp', 'arp', 'ar', 'which oscillator sounds: steps through them'),
]
CODE = {d[0]: i for i, d in enumerate(DESTS)}

TRIPLES = [
    'lo mid hi', 'cu1 cu2 dly', 'pit cu1 dly', 'vol cu1 cu2', 'arp cu1 dly', 'arp pit cu1', 'pit spr cu1',
    'nse cu1 cu2', 'lo hi cu1', 'vol pit dly', 'spr cu2 dly', 'rt1 rt2 rtr', 'arp spr cu2', 'vol nse cu1',
    'pit cu2 dly', 'lo mid cu1', 'mid hi cu2', 'spr nse dly', 'vol arp dly', 'pit spr dly', 'nse cu2 dly',
    'vol lo hi',
]


def patterns():
    out = [('off', ())]
    out += [(d[1], (i,)) for i, d in enumerate(DESTS)]
    out += [(f'{DESTS[a][2]}+{DESTS[b][2]}', (a, b)) for a, b in itertools.combinations(range(len(DESTS)), 2)]
    for t in TRIPLES:
        idx = tuple(sorted(CODE[c] for c in t.split()))
        out.append((''.join(DESTS[i][2] for i in idx), idx))
    labels = [l for l, _ in out]
    assert len(out) == 128, len(out)
    assert len(set(labels)) == len(labels), 'duplicate pattern'
    assert len({m for _, m in out}) == len(out), 'duplicate destination set'
    assert all(len(l) <= 7 for l in labels), 'a label must fit the header (seven characters)'
    return out


def main():
    pats = patterns()
    masks = [sum(1 << i for i in m) for _, m in pats]
    lines = ['// Written by gen_pins.py: the 128 pin patterns a source can hold, as destination bit masks. Do not edit.',
             '#pragma once', '', 'namespace loom {', '']
    for i, (c, _, _, desc) in enumerate(DESTS):
        lines.append(f'const unsigned D_{c.upper()} = {i};   // {desc}')
    lines += ['', f'const unsigned DESTINATIONS = {len(DESTS)};', f'const unsigned PATTERNS = {len(pats)};', '',
              'const unsigned short PIN_MASK[PATTERNS] = {']
    for k in range(0, len(masks), 8):
        lines.append('    ' + ', '.join(f'0x{m:04x}' for m in masks[k:k + 8]) + ',')
    lines += ['};', '', '// what the header shows for each pattern (the same words as the enum labels in definition.json)',
              'const char PIN_LABEL[PATTERNS][8] = {']
    for k in range(0, len(pats), 8):
        lines.append('    ' + ', '.join(f'"{l}"' for l, _ in pats[k:k + 8]) + ',')
    lines += ['};', '', '}', '']
    (HERE / 'pins.h').write_text('\n'.join(lines))

    path = HERE / 'definition.json'
    d = json.loads(path.read_text(), object_pairs_hook=OrderedDict)
    for entry in d['shift'][:4]:
        entry['mapping']['labels'] = [l for l, _ in pats]
    path.write_text(json.dumps(d, indent=2) + '\n')
    print(f'{len(pats)} patterns: off, {len(DESTS)} singles, {len(DESTS) * (len(DESTS) - 1) // 2} pairs, '
          f'{len(TRIPLES)} triples')


if __name__ == '__main__':
    main()
