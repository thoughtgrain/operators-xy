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
| 8 | release | 10 ms–4 s | time | 0.2s | 10ms / 0.2s / 4.0s | 51 | yes: never more than four characters (under 100 ms as `NNms`, from 100 ms as `N.Ns`). It was `200ms` (64 px) until the video showed it clipping on page 2 |
| S1–4 | pins 1 … pins out | 128 patterns | name | off | off / cut1 / lomdhi | up to 90 | no at 20 px for 6–7 characters: **pending device** in the real font |
| S5–8 | shape, spread, ripple, echo | 0–100 | amount | 30 / 20 / 0 / 0 | 0 / 50 / 100 | 38 | yes |

Width estimate: characters × 0.64 × 20. Measured in Univers Next Pro Light: pending device.

Page 1 (played most): the four amounts · Page 2: the four speeds · Shift: pins (page 1), tone (page 2) · Repeated
controls: none.

**Header: one row, never stacked.** operator-design's rule for this screen is no stacked headers. The header is the
stock one-row header, showing the page the encoders are on; a press swaps its texts to the other page and Shift swaps
them for that page's Shift entries, each in one frame. This departs from open-xy's two-page header (`page_header.hpp`,
`docs/ux.md` "Show both pages in place"), which keeps the other page small and grey under the bar. Doing without it
costs a glance at the other page's values; it gives the loom the band from y 20 to 38 and keeps the OP-XY's one header.
Frames are linted without `--two-page`, and perceptibility measures from y 20.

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

The owner took v1 (plan) and v4 (low, down the shed) forward. Drawn with every keyframe, both were too busy: frame,
beams, rails, posts and doubled shaft bars filled the screen with lines that don't play. I stripped the loom to the
warps, one bar per shaft, a thin reed and the four picks, with unused shafts and picks dimmed. After that the plan view
still couldn't show Speed 1, Speed 2, Rnd Rate or Release at 1:1 (the cloth is too small seen from above), and the shed
view cleared every floor. **The owner picked the shed view** (pass 02 v4, recorded in `passes/02-frames/pass.json`).
Generator: `gen_loom.py`.

## 4 · Map and budget

Camera: one perspective camera, low and centred behind the cloth, looking down the shed (`gen_loom.py`, `VIEWS`).
Everything below is modelled in world units and projected through it.

| # | score | channel | part (node) | travel 0 → 100 | what the player sees |
| --- | --- | --- | --- | --- | --- |
| 1 lfo 1 | 4 | shape (height) + motion | pick 0 (path 0), shaft 0 (node 40) and the warps pinned to it | pick swing 0.15 → 0.48 world units (≈ 9 → 30 px at the front); shaft lift 0 → 1.8 units | the front pick's triangle grows; the shaft rises and falls, lifting its warps into a bright shed |
| 2 lfo 2 | 4 | shape (height) + motion | pick 1 (path 1), shaft 1 (node 41) | as LFO 1 | the second pick's trapezoid grows; its shaft rises |
| 3 random | 4 | shape (height) + motion | pick 2 (path 2), shaft 2 (node 42) | as LFO 1 | the third pick's steps grow; its shaft jumps |
| 4 outline | 3 | shape (height) + motion | pick 3 (path 3), shaft 3 (node 43) | swell height 0.15 → 0.48 units; shaft follows the note | the back pick swells; its shaft rises with each note |
| 5 speed 1 | 3 | shape (wavelength) | pick 0 | wavelength 170 → 34 (in 470 across the cloth): 2.8 → 13.8 cycles | the triangle tightens |
| 6 speed 2 | 3 | shape (wavelength) | pick 1 | wavelength 330 → 66: 1.4 → 7.1 cycles | the trapezoid tightens |
| 7 rnd rate | 3 | shape (step length) | pick 2 | step 170 → 34: 2.8 → 13.8 steps | the steps get shorter |
| 8 release | 2 | shape (fall length) | pick 3 | fall 40 → 420 of 470 | the swell's tail stretches across the cloth |
| note | | position | reed (node 44) | swings 2.4 units in to the fell over 0.15 s, back after | the reed beats each note in |
| pins (Shift) | | position + shade | warps (nodes 12–39), eyes (nodes 46–57) | a pinned warp gets an eye on its source's shaft and rises with it | which warps each shaft carries |

Notes on the map:

- **The amounts share their channel with motion on purpose.** Each source owns one pick and one shaft, and its amount
  scales both. They're different parts, so no two controls share a channel of the same part.
- **LFO 2 is drawn as a trapezoid, not the engine's square.** The engine's square is only softened over 1.5 ms, but a
  drawn square is mostly two flat runs at the same height whatever the speed, so Speed 2 moved too little of the line
  (0.95 % against a 1.2 % floor). Edges over a fifth of each half cycle still read as a square wave and pass at 1.46 %.
- **The picks are exact on the device.** Every source shape is piecewise linear, so a pick is its corners: two a cycle
  for the triangle and Random, four for the trapezoid, four for Outline. The wavelength floors keep the corners within
  31, so each pick is one ribbon of 62 points with nothing resampled. Leftover points split the longest straight runs.
- **The picks don't move with time.** They redraw only when a control that shapes them turns. The motion while playing
  is the shafts, the warps they carry and the reed.

```json
"display": {"stateBytes": 0, "stateAlignment": 4,
            "paths": 4, "points": 64, "nodes": 58, "texts": 16, "palette": 16}
```

Node map (handoff has the detail): 0–3 picks · 4–11 the header bar's eight steps (placed once, never moved) · 12–39 warps (warp *i* is
node 12+2*i* from the fell to its shaft and 13+2*i* from the shaft to the back beam) · 40–43 shafts · 44 reed · 45 fell
· 46–57 eyes (four sources × at most three pins each). `stateBytes` is filled in when `display.cpp` is written and its
`DisplayState` is measured.

Redraw, from the device's node model simulated at 60 fps with sixteenths at 120 BPM (`python3 gen_loom.py budget`).
The estimate depends on three rules that `display.cpp` has to keep:

- a shaft shows its source low-passed at 3 Hz and snapped to whole pixels, so a fast source holds the shed open at its
  mean instead of flickering (its pick already shows the speed);
- shafts 0 and 2 update on even frames, 1 and 3 on odd ones, so at most two shafts' warps move in one frame;
- picks redraw only when a control that shapes them turns.

With no note sounding, a shaft stands still at its source's mean: half its amount's lift for LFO 1, LFO 2 and Random,
down for Outline. So the amounts read at rest too, and rest costs nothing.

| case | changed nodes / frame |
| --- | --- |
| at rest | 0 |
| playing, defaults | avg 1.0 · peak 1 (the reed) |
| playing, the pinned illustration (amounts 45–60, six pins) | avg 9.6 · peak 15 |
| playing, all four at 100 on three pins each, speeds 0 (heaviest: Outline lifts its shaft on every sixteenth) | avg 18.3 · peak 21 |
| playing, the same, speeds 50 | avg 17.4 · peak 21 |
| playing, the same, speeds 100 | avg 16.2 · peak 21 |
| turning a pick's control | + 1 path for that frame |

Confirm on the host with `display()` once it's written, and on the device (pending device).
