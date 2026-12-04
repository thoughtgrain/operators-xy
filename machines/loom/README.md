# Loom

Four oscillators and two filters, moved by four sources through a matrix of pins. Each encoder is one source: turning
it sets how much that source moves things, and Shift plus the same encoder sets where it's pinned.

The idea comes from Cyma Forma's ALT, whose movement section is a pin matrix: four sources down the columns,
destinations across the rows, and a pin in a hole connects one to the other. I wanted that on the OP-XY without a
grid of holes, so each source gets one encoder, and Shift on that encoder turns through the patterns of pins that
source could hold.

## Controls

| Where | Encoder 1 | Encoder 2 | Encoder 3 | Encoder 4 |
| --- | --- | --- | --- | --- |
| Page 1 | **LFO 1**: how much it moves | **LFO 2** | **Random** | **Outline** |
| Page 2 (press) | **Speed 1**: 0.02 to 20 Hz | **Speed 2** | **Rnd Rate**: 0.1 to 30 Hz | **Release**: Outline's let-go, 10 ms to 4 s |
| Shift, page 1 | **Pins 1**: where LFO 1 is pinned | **Pins 2** | **Pins Rnd** | **Pins Out** |
| Shift, page 2 | **Shape**: triangle to saw | **Spread**: detune of the middle pair, 0 to 50 cents | **Ripple**: noise wobbling filter 1 | **Echo**: the echo's level and repeats |

Encoder N and Shift + encoder N are always the same source: how much, and where. A press switches both rows, with
Shift held or not.

**The sources.**

- **LFO 1** is a triangle.
- **LFO 2** is a square, softened over 1.5 ms so its edges don't click.
- **Random** steps to a new value at its rate and glides there over the first sixth of each step.
- **Outline** follows the note: it rises in 5 ms when the note starts and falls by Release once the note is let go. ALT's
  Outline follows a microphone, but an OP-XY voice can't hear anything. The echo's own copy of Outline does follow what
  the track plays, which is closer to the original.

**The destinations.** There are fourteen:

- **Levels:** `vol` (the voice), `low` (the oscillator an octave down), `mid` (the two at the note), `high` (the one an
  octave up), `noise`.
- **Pitch and detune:** `pitch` (an octave either way), `spread` (the detune between the middle pair).
- **Source speeds:** `speed1`, `speed2`, `rndspd`, the three sources' own speeds, two octaves either way.
- **Filters and echo:** `cut1` (the low-pass, four octaves either way), `cut2` (the high-pass), `echo` (the echo time, an
  octave either way).
- **Steps:** `arp` (which one oscillator sounds, stepping low to high).

A level moves between nothing and twice its resting level.

**The patterns.** Each source's Shift entry turns through 128 patterns:

- `off`
- each destination on its own (`cut1`)
- every pair, as two-letter codes joined by `+` (`c1+dl` is filter 1's cutoff and the echo time)
- 22 triples I picked for the gestures they make, as three codes run together (`lomdhi` is all three oscillator
  levels, `c1c2dl` both filters and the echo)

The two-letter codes are `vo lo md hi pt sp ns s1 s2 sr c1 c2 dl ar`, in the order above. The labels fit the header's
seven characters. `gen_pins.py` writes the list into both `definition.json` and `pins.h`, so the page and the engine
can't disagree.

Several sources pinned to the same destination add up. Two sources on `arp` choose the oscillator together. The
others duck by the sources' combined amount, and the chosen one rises to up to twice its level, so a full Arp is
about as loud as the four oscillators together.

## Why the page breaks one of open-xy's conventions

open-xy's [UX notes](https://github.com/etcetc000/open-xy/blob/staging/docs/ux.md#controls) say an engine page holds the
sound's own parameters, not "another envelope, LFO or modulation amount", because the OP-XY already has an LFO page.
Loom's page is nothing but modulation amounts, on purpose. The pins are the instrument, and the OP-XY's single track
LFO can't move fourteen things from four sources at once.

It keeps the other conventions:

- **Clean defaults.** Every amount and every pin starts at off, so a new sound is a plain, still tone.
- **The track LFO still works.** It reaches the eight page controls, so it can move a source's amount or speed.

## How it's built, and why

- **Signal path per voice.** Four oscillators:
  - an octave down;
  - two at the note, one detuned by Spread;
  - an octave up.

  Each morphs from triangle to saw by Shape. They're mixed with noise, then go through filter 1 (a low-pass 5.5 octaves
  above the note) and then filter 2 (a high-pass 1.5 octaves below it). Both filters track the note, so a pinned cutoff
  sweeps the same amount of harmonics at every pitch. Stock's envelope, filter and pan come after.
- **The sources run once a block, the sound per sample.** Every 1.45 ms each voice works out its sources and adds up
  the pins into one modulation value per destination. Everything those values move (levels, gain, noise) is ramped
  across the block, so nothing steps.
- **A source's speed can be pinned, even to itself.** A pin on a speed takes effect from the next block. That's what
  lets `speed1` on LFO 1 make a wobble that speeds up as it rises.
- **Each voice has its own sources.** Their phases start somewhere different for each voice, so a chord's notes drift
  apart instead of moving as one.
- **The oscillator steps are set per block.** They come from the block's first pitch, which keeps 64-bit multiplies
  out of the sample loop. A glide moves them every 1.45 ms.
- **The saw is band-limited.** It uses a polynomial BLEP whose reciprocal is worked out once a block. At Shape 0
  there's no saw to correct, so the loop skips it.
- **The noise only runs when it's needed.** That's when Ripple is up or a source is pinned to `noise`.
- **The echo lives on the track, not the voice.** It runs in the [track stage](https://github.com/etcetc000/open-xy/blob/staging/docs/api.md#track-stage)
  (SDK 1.24), once per track on the sum of its voices:
  - The line is 0.6 s of mono at half rate, 26.5 KB a track, so 212 KB of module memory for the eight.
  - It has its own LFOs and Random at the same speeds and pins, and an Outline that follows the track's level.
  - The time sits at 0.33 s and glides when a pin moves it, so a moving time bends the repeats' pitch like tape.
  - Each repeat goes through a gentle low-pass.
  - Turning Echo up from 0 clears the line first, so an old tail can't come back.
- **Integers only.** Divisions happen once a block, apart from the output's soft limit, which only runs on samples
  over three quarters of the declared peak.

## Presets

| Name | What it does |
| --- | --- |
| Plain | Everything off: the raw voice |
| Breath | LFO 1 on the level and filter 1, slowly |
| Steps | Random on `arp`: the oscillators taking turns, into a short echo |
| Tape | LFO 1 nudging pitch, LFO 2 on the echo time, so the repeats warble |
| Swell | Outline on filter 1: each note opens it, and it closes as you let go |
| Shimmer | LFO 1 across all three oscillator levels, Random on filter 2, with Ripple and Spread up |
| Tide | LFO 2 on filter 1 and the echo time, Outline on the level |

## Checks

```sh
python ../open-xy/sdk.py test --machine machines/loom
python3 machines/loom/gen_pins.py    # after changing the destinations or the triples
```

`tests/sound.cpp` checks these things:

- The state sizes match `definition.json`.
- At the defaults the voice sounds and holds still.
- Every one of the 128 patterns, on each source at full amount, at a low, middle and high note and slow and fast
  speeds, stays under the declared peak. So do all four sources at once on the busiest patterns with every tone
  control up.
- A pin on the level, a cutoff, pitch and `arp` audibly moves it.
- A pinned source at amount 0 does nothing.
- Outline lifts a held note and lets go after release.
- The echo leaves the track untouched at 0, repeats at 0.33 s, dies away, and is below the idle floor by its declared
  tail.

The host CPU estimate varies a lot from run to run, about 11,000 to 19,500 instructions per voice block against the
SDK's aim of 15,000. Only the device profile counts.

Device: pending. No hardware CPU record yet.

## Screen

The header is one row, like the stock one: the page the encoders are on. A press swaps it to the other page and Shift
swaps it to that page's Shift entries, so nothing ever stacks. open-xy's `page_header.hpp` shows the other page small
and grey under the bar; I don't call it, because operator-design's rule is one header. The artwork below it is still
the scaffold's placeholder.
The real screen is the next step, designed through operator-design's protocol into `screens/loom/`.
