# Loom · screen brief

> Copy to `screens/<machine-id>/brief.md`. Fill phase by phase; don't skip a gate. Protocol: `opxy/protocol.md`.

## 0 · Screen or stock page?

- Subject in one sentence: four sources and the fourteen things they're pinned to, crossing like threads (the pass below draws five ways of showing that).
- Not the stock page: the pins are the instrument, and the stock page can't show what's pinned to what.

## 1 · Intake

| | |
| --- | --- |
| Machine id | `loom` |
| Kind | synth (the SDK contract) |
| Category | engine (`opxy/categories.md`) |
| Colour | grey (default) / colour, allowed by this harness's MCP config: why this machine needs it, and the role table below |
| Sounds like | A plain four-oscillator voice (an octave down, two at the note, an octave up, triangle to saw) through a low-pass and a high-pass. Everything that moves comes from four sources pinned to fourteen destinations, so it ranges from still to swirling, stepping or breathing. |
| Controls | 8 on two pages (`press: page`), plus a Shift row of 8 (SDK 1.13): pins on page 1, tone on page 2 |
| Control source | new machine, after Cyma Forma's ALT pin matrix: `machines/loom/definition.json`, copied here |

### Colour roles (only when the harness allows colour)

Skip for grey machines. Two to four hues, each with one job; the grey column is what `panel.grayscale.svg.fragment` uses, and the last column is the cue that still separates them without colour.

| role | colour | its grey | cue besides colour |
| --- | --- | --- | --- |
| | | | |

### 1A · Port map (skip if an XY definition already exists)

| source control | source range / curve / default | XY slot | label | mapping | display | default | fate | notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| | | | | | | | keep / split / merge / drop | |

Integer conversion (e.g. OP-1 0..32767 from the top 15 bits of Q31): …

### 1B · Definition review

`python3 opxy/tools/lint_definition.py definition.json --machine-json machine.json` → 8 errors, 1 warning. The SDK
(`python ../open-xy/sdk.py test --machine machines/loom`, open-xy staging 9a6b1b8) passes the same file.

| finding | resolution |
| --- | --- |
| E fields: unknown `shift` | operator-design's linter predates synth Shift rows (SDK 1.13). open-xy is the authority and accepts it; the linter needs teaching (a training-mode fix in operator-design, not done here) |
| E preset ×7: presets name the Shift row's controls | Same cause: open-xy lets a preset set a Shift row's controls (api.md, A synth's Shift row) |
| W engine-scope: Release | Release is Outline's own fall, one of the four movement sources, not the track envelope; the engine-page conflict as a whole is explained in `machines/loom/README.md` |

| check | verdict | reason |
| --- | --- | --- |
| Names say what rises clockwise | yes | amounts, speeds and Release all rise clockwise |
| Header values in real units, ≤ ~5 chars | yes | amounts 0–100, Release in ms/s; pin patterns ≤ 7 characters by design (`gen_pins.py` asserts it) |
| Defaults plainest useful; presets sound good (by ear) | defaults yes; presets **pending device** | every amount and pin off: a still tone |
| Engine page holds only the sound's own parameters | no, on purpose | the pins are the instrument; README says why |
| Page 1 holds what's played most | yes | the four amounts |
| Port parity: nothing silently lost | n/a | a new machine; ALT's sensors, mic Outline and 1.5 s delay are left out, listed in the README |
| Saved sounds compatible (if released) | n/a | not released |
| `id` final | yes | `loom` (the user named it) |

### Captions

| # | label (≤ 8, lower) | range | unit | default | caption at 0 / 50 / 100 | est. width @20px | fits 53px? |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | lfo 1 | 0–100 | amount | 0 | 0 / 50 / 100 | 38 | yes |
| 2 | lfo 2 | 0–100 | amount | 0 | 0 / 50 / 100 | 38 | yes |
| 3 | random | 0–100 | amount | 0 | 0 / 50 / 100 | 38 | yes |
| 4 | outline | 0–100 | amount | 0 | 0 / 50 / 100 | 38 | yes |
| 5 | speed 1 | 0.02–20 Hz | amount | 50 | 0 / 50 / 100 | 38 | yes |
| 6 | speed 2 | 0.02–20 Hz | amount | 60 | 0 / 50 / 100 | 38 | yes |
| 7 | rnd rate | 0.1–30 Hz | amount | 45 | 0 / 50 / 100 | 38 | yes |
| 8 | release | 10 ms–4 s | time | 200ms | 10ms / 200ms / 4.0s | 64 | no at 20 px; on page 2 it shows at 13 px (≈ 42) |
| S1–4 | pins 1 … pins out | 128 patterns | name | off | off / cut1 / lomdhi | up to 90 | no at 20 px for 6–7 characters: **pending device** in the real font |
| S5–8 | shape, spread, ripple, echo | 0–100 | amount | 30 / 20 / 0 / 0 | 0 / 50 / 100 | 38 | yes |

Width estimate: characters × 0.64 × 20. Measured in Univers Next Pro Light: pending device.

Page 1 (played most): the four amounts · Page 2: the four speeds · Shift: pins (page 1), tone (page 2) · Repeated
controls: none.

Width estimate: characters × 0.64 × 20. Measured in Univers Next Pro Light: yes / pending device.

Page 1 (played most): … · Page 2: … · Repeated controls: …

## 2 · Listen and rank

Scored from the DSP and the simulated demo; the owner to confirm by ear.

| # | audible effect across 0 → 100 | score 1–5 |
| --- | --- | --- |
| 1 lfo 1 | nothing until pinned; pinned, from still to a full swing of whatever it's pinned to | 4 |
| 2 lfo 2 | the same, as an on/off square | 4 |
| 3 random | the same, as uneven steps | 4 |
| 4 outline | the same, once per note: a swell that follows playing | 3 |
| 5 speed 1 | from a slow drift to a buzz; only heard when LFO 1 moves something | 3 |
| 6 speed 2 | the same for LFO 2 | 3 |
| 7 rnd rate | from a step every ten seconds to a flutter | 3 |
| 8 release | how long Outline's swell hangs after a note | 2 |

## 3 · Subject

Five candidates, one per direction from `design_pass_start` (or by hand: five different pattern × drawing-language pairs that fit the category). Pass record: `passes/01-subject/pass.json`.

| candidate | pattern | drawing language | subject in one sentence | what each control moves | verdict |
| --- | --- | --- | --- | --- | --- |
Each variant is drawn twice: `rest.svg` (the defaults: nothing pinned, nothing moving) and `pinned.svg` (an
illustration, not a preset: LFO 1 at 50 on low+mid+high, LFO 2 at 45 on cut1+echo, Random at 60 on arp, Outline at 50
on vol, a note held). Generator: `passes/01-subject/gen.py`. All ten frames lint clean; the pass's uniqueness check
passed (subject overlap ≤ 0.15 between any two).

| candidate | pattern | drawing language | subject in one sentence | what each control moves | verdict |
| --- | --- | --- | --- | --- | --- |
| v1 | P3 | detailed line art | four threads through the reed's fourteen wires, close up; a thread loops round each wire it's pinned to | amounts: each thread's height; speeds: its wavelength; Release: the Outline swell's fall; pins: which wires it loops | thread shapes say which source is which; risks reading as a grid at rest |
| v2 | none | hidden-line 3D | a small frame loom in three-quarter view, four shafts across fourteen warps | amounts: how high each shaft lifts; speeds and Release: motion; pins: which warps go through which shaft | the most literal loom; speeds only show as motion |
| v3 | P1 | bold closed outlines | a dobby head: four cams on one shaft, one under each encoder, lifting pegged bars into fourteen rails | amounts: cam lobe size; speeds: cam turn; Release: the fourth cam's tail; pins: pegs | each cam's shape is its source's waveform; column affinity with the encoders |
| v4 | P1 | cutaway section | the cloth cut through: fourteen hatched warp ends and four picks crossing over the ones they're pinned to | amounts: how high a pick rises; speeds: how its rise varies along the cloth; pins: which ends it crosses | closest to "material"; quiet at rest, picks overlap |
| v5 | none | exploded view | the voice exploded along its axis with four pins above and leader lines to what each is pinned to | amounts: how far a pin comes down; speeds: its bob; pins: leader lines | shows the signal path; pins are small |

Chosen: **v2, the frame loom in hidden-line 3D**, by the owner. Pass 02 (`passes/02-frames/`) draws it from five
cameras and compositions to pick from: a steep plan, a diagonal section along the warp, a full-bleed isometric, a low
centred view down the shed, and a front elevation. All five add the cloth already woven in front of the fell, where
each source's pick wavers along the cloth by its amount and speed, so the speeds show in a still frame and not only as
motion.

## 4 · Map and budget

| # | score | channel | part (node) | travel 0 → 100 | what the player sees |
| --- | --- | --- | --- | --- | --- |
| 1 | | | | | |

```json
"display": {"stateBytes": 0, "stateAlignment": 4,
            "paths": 0, "points": 0, "nodes": 0, "texts": 0, "palette": 0}
```

| case | changed nodes / frame |
| --- | --- |
| at rest | 0 |
| playing, defaults | |
| playing, heaviest setting (name it) | avg … · peak … |
