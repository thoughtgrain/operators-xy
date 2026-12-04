# Loom · motion

Every motion answers a turn, a note or a press. Nothing moves at rest. Eases are exponential ease-outs computed from
`elapsed` that settle in 0.15–0.2 s. With `reduced_motion` set, on a track change or on `display_reset`, everything
jumps to its end state and the reed's beat is skipped.

The fell and every warp that isn't pinned never move. The camera never moves.

## What "rest" looks like

With no note sounding, each shaft stands still at its source's mean pose:

- **LFO 1, LFO 2 and Random:** lifted by half their amount's travel, 0.9 × amount world units.
- **Outline:** down, because Outline only rises with a note.

The warps pinned to a shaft go up with it. So the amounts and the pins read in a still frame, and rest changes no
nodes.

## Turns

| Control | Moves | From → to | Ease | Turning cost |
| --- | --- | --- | --- | --- |
| lfo 1 / lfo 2 / random | that source's pick; its shaft's rest pose and the warps and eyes pinned to it | pick swing 0.15 → 0.48 units; shaft 0 → 0.9 units at rest | pick: re-key per detent · shaft: 0.15 s | 1 path + 1 shaft + ≤ 3 eyes + ≤ 6 warp nodes |
| outline | its pick's swell height | 0.15 → 0.48 units | re-key per detent | 1 path |
| speed 1 / speed 2 / rnd rate | that source's pick: its wavelength | 170 → 34 (66 for LFO 2's trapezoid), of 470 across the cloth | re-key per detent | 1 path |
| release | Outline's pick: how far its swell's tail runs | 40 → 420 of 470 | re-key per detent | 1 path |
| shape, spread, ripple, echo (Shift, page 2) | nothing in the drawing | the header shows them | — | 0 |
| pins (Shift, page 1) | which warps the source's shaft carries | a newly pinned warp gets an eye on the shaft and joins its pose; an unpinned one drops back flat | 0.15 s | ≤ 2 warp nodes + 1 eye per pattern step |

A pick re-keys once per detent: its points change only when the control's value does. It never takes time into its key.

## Notes

| Trigger | Moves | Behaviour | Ends |
| --- | --- | --- | --- |
| note on | the reed | strikes: it jumps 2.4 units forward to beat against the fell, then eases back to its rest place over 0.15 s. The fell is nearer the camera, so its scale goes from 1× to about 1.5× and back, which also takes its outline from the light weight to the heavy one for the beat | restarts on each note serial |
| note on, faster than 3 a second | the reed | still strikes, but keeps its heavier outline through the beats instead of going light and heavy again, so nothing flashes more than 3 times a second | — |
| note on | Outline's shaft | rises by the voice's Outline envelope (5 ms attack, held while the note is) × amount | — |
| held | shafts 0–2 | follow their sources, low-passed at 3 Hz and snapped to whole pixels. A fast source holds its shaft near the mean, and the pick shows the speed instead. Shafts 0 and 2 update on even frames, 1 and 3 on odd ones | as long as any note is held |
| held | warps and eyes | a pinned warp follows the highest of its shafts; each eye rides its own shaft | with the shafts |
| hold ended | Outline's shaft | falls back over Release (the voice's curve, 10 ms × 400^x), then settles down | when the release is done |
| hold ended | shafts 0–2 | ease back to their rest pose | 0.2 s |

Where the shafts get their values: the display runs its own copy of the three sources at the same speeds. The voice's
sources start at a different phase per voice, and a screen can't follow every voice, so the drawing follows one set of
sources started at the first note. It reads like the sound without claiming to be its exact phase.

## Press

The header is one row at the stock header's size and place, never stacked. An encoder press swaps its four titles
and values to the other page in one frame. Holding Shift swaps them for that page's Shift entries: the four pin
patterns on page 1, the tone on page 2. Letting go puts the page back. Only the header's texts change (8 texts and the
4 header strings), and the drawing doesn't move on a press or on Shift.

## Gate

- **Nothing moves at rest:** 0 changed nodes, from `gen_loom.py budget`.
- **Eases settle in 0.15–0.2 s:** the reed takes 0.15 s, shafts returning to rest 0.2 s, pins 0.15 s.
- **Held-note motion stops when the notes do:** the shafts and warps move only while notes are held. Outline's shaft
  fades out over the note's own release, then everything is still.
- **Reduced motion and track change:** everything jumps to its end state.
