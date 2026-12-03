Audio: simulated (engine code run on a computer, not a device recording)

# Loom · video preview

`loom-preview.mp4` is 480 × 220 at 1:1, 30 fps, 26.5 s. The script also writes `loom-preview-2x.mp4`, scaled to
960 × 440 with nearest-neighbour for sharing. It isn't kept in the repository.

The sound is Loom's own `engine.cpp` run on a computer by `../audio/render.cpp`: three voices into the echo's track
stage. Where stock's amp envelope would be, it uses a plain stand-in (20 ms attack, about 0.3 s release), and it's
normalised to peak at −3 dBFS. The OP-XY's envelope, filter, effects, mixer and output stage aren't in it, so this is
how the engine code sounds on a computer, not how an OP-XY sounds.

## Rebuilding it

```sh
python3 screens/loom/preview/render.py all --out <scratch folder>
```

That writes `../audio/score.txt`, compiles and runs the engine, draws every frame from `gen_loom.py` (the same drawing
as the stills, so nothing is hand-patched), rasterises them with the renderer `opxy/tools/raster.py` names, and muxes
both videos with the label in their metadata. The frames and the sound both come from the score in `render.py`:
`MOVES`, `NOTES`, `SHIFT_HELD` and `PAGE_PRESSES`.

## What it shows

| Time | What happens | What you hear |
| --- | --- | --- |
| 0–1.5 s | rest: defaults, no notes. Nothing moves | silence |
| 1.6–4.6 s | Shift held on page 1. The header swaps to the four pin entries in one row, with the other row empty. Each encoder turns through the patterns: Pins 1 to `cut1`, Pins 2 to `vol`, Pins Rnd to `arp`, Pins Out to `high`. An eye appears on each pinned warp | silence (no notes yet) |
| 5 s on | a chord every second, held 0.85 s. The reed strikes the fell on each | the chords |
| 5.5–12.7 s | LFO 1, LFO 2, Random and Outline in turn go 0 → 100 → 50 and stay at 50. Each pick grows. While a chord sounds, each shaft rises and falls with its source and carries its pinned warp | filter 1 sweeping, the level pulsing, the oscillators taking turns, the octave-up oscillator swelling on each chord |
| 12.9 s | press: page 2 onto the bar | — |
| 13.2–21.2 s | Speed 1, Speed 2, Rnd Rate and Release in turn go default → 100 → 0 → default. The picks tighten and loosen; Outline's swell stretches with Release | each source speeding up and slowing down; the high oscillator's tail lengthening |
| 21.3 s | press: back to page 1 | — |
| 21.7–24.4 s | a short note, then one long hold and its release. The shafts sway while it's held and settle to their mean pose after. Outline's shaft falls over Release | the hold and its tail |
| 24.4–26.5 s | still | the tail dying away |

The amounts go back to 50 rather than to their default of 0 because a source at 0 does nothing: the speeds after them
would be silent and still.

## Device

Everything about the real screen is **pending device**: header widths in the real font, rasterisation, redraw cost
and how the motion feels on the OP-XY. This video is the design's motion and the engine code's sound, nothing more.
