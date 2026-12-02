// Loom's state. Sizes are fixed by definition.json (voiceBytes, trackStage.stateBytes); tests/sound.cpp checks them.
// Copyright (c) 2026 briannhinton. MIT.
#pragma once
#include <opxy/audio.hpp>

namespace loom {

// The four movement sources: LFO 1 (triangle), LFO 2 (square), Random (stepped, slewed). Outline lives beside them,
// because a voice and the track stage follow different things with it.
struct Sources {
    opxy::u32 ph1, ph2, phr;      // phases, a full turn is 2^32
    opxy::i32 sq2;                // LFO 2's square, smoothed over a block so its edges don't click
    opxy::i32 rcur, rtgt;         // Random's slewed value and the step it's heading to, Q31
    opxy::u32 seed;               // Random's generator
    opxy::i32 rate_mod[3];        // last block's pins on the three speeds, Q15: a source can't move its own speed mid-block
};

struct Voice {
    opxy::u32 ph[4];              // oscillators: low, middle, middle detuned, high
    Sources src;
    opxy::i32 env;                // Outline: follows the note, Q30
    opxy::u32 gate;               // 1 from the note's start to its release
    opxy::i32 lp1, bp1, lp2, bp2; // the two state-variable filters
    opxy::i32 lvl[4];             // each oscillator's level, ramped across the block, Q15
    opxy::i32 gain;               // the voice level, Q15 with 16384 as unity
    opxy::i32 noise;              // noise level, Q15
    opxy::u32 nseed;              // noise generator
};

struct Shared {};

const unsigned ECHO_SAMPLES = 13230;   // 0.6 s at half rate, mono 16-bit: 26.5 KB a track

struct TrackState {
    Sources src;
    opxy::i32 env;                // Outline on the track: a follower on what the voices play, Q30
    opxy::i32 time;               // the echo's delay, Q8 half-rate samples, gliding to its target
    opxy::u32 write;              // the echo's write position
    opxy::i32 damp;               // the low-pass in the echo's feedback
    opxy::i32 last;               // the previous echo sample, for the upsampling
    opxy::u32 on;                 // 1 while Echo is up; turning it up from 0 clears the line first
    opxy::i16 line[ECHO_SAMPLES];
};

}
