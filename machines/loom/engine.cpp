/* Loom for the OP-XY: four oscillators and two filters, moved by four sources through a matrix of pins.
 *
 * The idea comes from Cyma Forma's ALT, whose movement section is a pin matrix: four sources down the columns,
 * destinations across the rows, and a pin in a hole connects one to the other. Loom keeps that and maps it onto
 * the OP-XY's encoders:
 *
 *   page 1      LFO 1     LFO 2     Random    Outline     how much each source moves what it's pinned to
 *   page 2      Speed 1   Speed 2   Rnd Rate  Release     how fast each one moves (Outline: how long it lets go)
 *   Shift p1    Pins 1    Pins 2    Pins Rnd  Pins Out    where each source is pinned: one of 128 patterns
 *   Shift p2    Shape     Spread    Ripple    Echo        the voice's own colour
 *
 * So encoder N and Shift + encoder N are always the same source: how much, and where. pins.h (written by
 * gen_pins.py) holds the 128 patterns, each a set of the 14 destinations.
 *
 * Signal path per voice:
 *   four oscillators, triangle..saw: an octave down, two at the note (one detuned by Spread), an octave up
 *   -> mix, plus noise -> filter 1, low-pass, rippled by the noise -> filter 2, high-pass -> voice level
 * then stock's envelope, filter and pan, and per track the echo (the track stage). The sources run once a block
 * (1.45 ms); everything they move is ramped across the block, so nothing steps.
 *
 * Sources: LFO 1 is a triangle, LFO 2 a square, Random a sample-and-hold whose steps glide for the first sixth
 * or so of each. ALT's Outline follows a microphone; a voice here can't hear, so its Outline follows the note: it
 * rises in 5 ms when the note starts and falls by Release after it's let go. The track stage's own copy follows
 * what the track plays, which is closer to ALT's, and moves the echo time.
 *
 * Integers only. Divisions happen once a block (the BLEP reciprocals, Arp's position), never per sample, except a
 * soft limit that only runs on samples over three quarters of the output range.
 * Copyright (c) 2026 briannhinton. MIT. */
#include "core.h"
#include "pins.h"
#include <opxy/q31.hpp>

namespace loom {
namespace {
using opxy::i32;
using opxy::u32;
using opxy::i64;
using opxy::i16;
typedef unsigned long long u64;

const i32 F_MIN = 300, F_MAX = 29491;                         // filter coefficient range, Q15 (as toro, iris)
const i32 DAMP1 = 16384, DAMP2 = 23170;                       // Q14: filter 1 a little resonant, filter 2 flat
const i32 F_CAP1 = F_MAX - (((DAMP1 - 2768) * 5764) >> 15);   // Chamberlin stability at each damping
const i32 F_CAP2 = F_MAX - (((DAMP2 - 2768) * 5764) >> 15);
const i32 STATE = 60000;                                      // filter state clamp: products stay below 2^31

const u32 LFO_BASE = 124660;     // 0.02 Hz as a per-block phase step (0.02 * 64 / 44100 * 2^32)
const u32 RND_BASE = 623302;     // 0.1 Hz, the same way
const i32 LVL_LO = 5900, LVL_MID = 5243, LVL_HI = 3932;      // oscillator levels at rest, Q15 (0.18, 0.16, 0.12)

inline i32 q15(i32 word) { return word < 0 ? 0 : word >> 16; }
inline i32 clampv(i32 v, i32 lo, i32 hi) { return v < lo ? lo : (v > hi ? hi : v); }
inline u32 choice(i32 word, u32 n) { const u32 c = ((static_cast<u32>(word < 0 ? 0 : word) >> 16) * n) >> 15; return c < n ? c : n - 1; }

// base x 2^(oct / 4096), oct in Q12 octaves within +-15: whole octaves by shift, the fraction by a quadratic
inline u32 exp2mul(u32 base, i32 oct)
{
    if (oct > 15 * 4096) oct = 15 * 4096; else if (oct < -15 * 4096) oct = -15 * 4096;
    const i32 n = oct >> 12, f = oct & 4095;
    const u32 m = static_cast<u32>(4096 + ((f * (2689 + ((f * 1407) >> 12))) >> 12));
    u64 v = (static_cast<u64>(base) * m) >> 12;
    v = n >= 0 ? v << n : v >> -n;
    return v > 0xffffffffull ? 0xffffffffu : static_cast<u32>(v);
}

// a note's phase step as a filter coefficient (2 pi f / fs, Q15), moved by oct Q12 octaves
inline i32 coef(u32 inc, i32 oct, i32 cap)
{
    const u32 f_note = static_cast<u32>((static_cast<u64>(inc) * 205887u) >> 32);   // 2 pi * 32768
    const u32 c = exp2mul(f_note, oct);
    return c > static_cast<u32>(cap) ? cap : (c < static_cast<u32>(F_MIN) ? F_MIN : static_cast<i32>(c));
}

inline u32 next(u32& seed) { seed = seed * 1664525u + 1013904223u; return seed; }

/* One block of the three running sources. s[0..2] get LFO 1, LFO 2 and Random as Q15, -32768..32767. */
void run_sources(Sources& src, const i32* p, i32* s)
{
    const u32 inc1 = exp2mul(LFO_BASE, ((q15(p[4]) * 5) >> 2) + (src.rate_mod[0] >> 2));   // 10 octaves, +-2 by pins
    const u32 inc2 = exp2mul(LFO_BASE, ((q15(p[5]) * 5) >> 2) + (src.rate_mod[1] >> 2));
    const u32 incr = exp2mul(RND_BASE, ((q15(p[6]) * 1054) >> 10) + (src.rate_mod[2] >> 2));   // 8.2 octaves
    src.ph1 += inc1;
    src.ph2 += inc2;
    const u32 before = src.phr;
    src.phr += incr;
    if (src.phr < before) src.rtgt = static_cast<i32>(next(src.seed));

    const u32 t = src.ph1 < 0x80000000u ? src.ph1 : ~src.ph1;
    s[0] = static_cast<i32>(t >> 15) - 32768;
    const i32 sq = (src.ph2 & 0x80000000u) ? -32767 : 32767;
    src.sq2 += (sq - src.sq2) >> 1;
    s[1] = src.sq2;
    // glide to the new step over about a sixth of a step: per block, (incr / 2^32) / 0.15 of the way, Q24
    i64 k = (static_cast<i64>(incr) * 27) >> 10;
    if (k > (1 << 24)) k = 1 << 24;
    src.rcur = static_cast<i32>(src.rcur + (((static_cast<i64>(src.rtgt) - src.rcur) * k) >> 24));
    s[2] = src.rcur >> 16;
}

// Outline's release as a per-block fraction, Q15: 64 / (44100 x Release), Release 10 ms .. 4 s
inline i32 release_k(i32 word)
{
    const u32 k = exp2mul(4755, -((q15(word) * 1106) >> 10));
    return k < 1 ? 1 : (k > 16384 ? 16384 : static_cast<i32>(k));
}

/* Where the pins send the sources: mod[d] is the sum over sources pinned to d of amount x value, Q15, and arp
 * how much of the four amounts reaches Arp. */
void route(const i32* p, const i32* s, i32* mod, i32& arp)
{
    for (unsigned d = 0; d < DESTINATIONS; ++d) mod[d] = 0;
    arp = 0;
    for (unsigned k = 0; k < 4; ++k) {
        const i32 amt = q15(p[k]);
        const u32 mask = PIN_MASK[choice(p[8 + k], PATTERNS)];
        if (!amt || !mask) continue;
        const i32 v = (amt * s[k]) >> 15;
        for (unsigned d = 0; d < DESTINATIONS; ++d)
            if (mask & (1u << d)) mod[d] += v;
        if (mask & (1u << D_ARP)) arp += amt;
    }
    for (unsigned d = 0; d < DESTINATIONS; ++d) mod[d] = clampv(mod[d], -32767, 32767);
    if (arp > 32767) arp = 32767;
}

// a level moved by a pin: x (1 + mod), 0 .. 2x
inline i32 moved(i32 base, i32 mod) { return (base * clampv(32768 + mod, 0, 65535)) >> 15; }

inline i32 saturate16(i32 v) { return v > 32767 ? 32767 : (v < -32768 ? -32768 : v); }
}

inline void initialize(Voice& voice, Shared&, u32 owner)
{
    voice = Voice();
    const u32 h = owner * 0x9e3779b9u;
    voice.src.seed = h ^ 0x5bd1e995u;
    voice.nseed = h ^ 0x27d4eb2fu;
    voice.src.ph1 = h;                       // each voice's LFOs start somewhere else, so a chord doesn't move as one
    voice.src.ph2 = h * 3u;
    for (unsigned k = 0; k < 4; ++k) voice.ph[k] = next(voice.nseed);
    voice.gain = 16384;
}

inline void start(Voice& voice, Shared&, u32) { voice.gate = 1; }
inline void release(Voice& voice, Shared&, u32) { voice.gate = 0; }
inline void destroy(Voice&, Shared&, u32) {}

inline void render(Voice& voice, Shared&, u32, opxy::Output output, opxy::Parameters p, opxy::Pitch pitch)
{
    // ---- once a block: the sources, the pins, and the targets everything ramps to ----
    i32 s[4];
    run_sources(voice.src, p, s);
    if (voice.gate) voice.env += static_cast<i32>(((static_cast<i64>(1 << 30) - voice.env) * 9510) >> 15);   // 5 ms
    else voice.env -= static_cast<i32>((static_cast<i64>(voice.env) * release_k(p[7])) >> 15);
    s[3] = voice.env >> 15;

    i32 mod[DESTINATIONS], arp;
    route(p, s, mod, arp);
    voice.src.rate_mod[0] = mod[D_RT1];
    voice.src.rate_mod[1] = mod[D_RT2];
    voice.src.rate_mod[2] = mod[D_RTR];

    i32 target[4] = { moved(LVL_LO, mod[D_LO]), moved(LVL_MID, mod[D_MID]), moved(LVL_MID, mod[D_MID]),
                      moved(LVL_HI, mod[D_HI]) };
    if (arp) {   // Arp: the pinned sources choose one oscillator, low to high; the others duck by the amount, and
                 // the chosen one comes up to twice its level, so a full Arp is about as loud as the four together
        const i32 pos = clampv(static_cast<i32>((static_cast<i64>(mod[D_ARP]) << 15) / arp), -32767, 32767);
        const i32 idx = ((pos + 32768) * 4) >> 16;
        for (i32 k = 0; k < 4; ++k) target[k] = (target[k] * ((32767 - arp) + (k == idx ? 2 * arp : 0))) >> 15;
    }
    const i32 gain_t = clampv(16384 + (mod[D_VOL] >> 1), 0, 32767);
    const i32 noise_t = mod[D_NSE] > 0 ? (mod[D_NSE] * 11469) >> 15 : 0;

    const i32 shape = q15(p[12]);
    const i32 ripple = q15(p[14]);
    const i32 cents = clampv((q15(p[13]) * 50 + mod[D_SPR] * 50) >> 15, 0, 100);
    const u32 detune = static_cast<u32>(cents * 38);                       // 2^(c / 1200) - 1, Q16
    const u32 pm = exp2mul(65536, mod[D_PIT] >> 3);                        // pitch: an octave either way, Q16
    const u32 note = static_cast<u32>((static_cast<u64>(pitch[0]) * pm) >> 16);
    const i32 f1 = coef(note, 22528 + (mod[D_CU1] >> 1), F_CAP1);           // 5.5 octaves over the note, +-4
    const i32 f2 = coef(note, -6144 + (mod[D_CU2] >> 1), F_CAP2);           // 1.5 under, +-4

    // the four steps, and the BLEP reciprocals for the saw (2^30 / (step >> 16)), once a block
    u32 rd[4];
    const u32 steps[4] = { note >> 1, note, note + static_cast<u32>((static_cast<u64>(note) * detune) >> 16),
                           note > 0x7fffffffu ? note : note << 1 };
    u32 dq[4];
    for (unsigned k = 0; k < 4; ++k) { dq[k] = steps[k] >> 16; rd[k] = dq[k] ? (1u << 30) / dq[k] : 0; }

    i32 dl[4];
    for (unsigned k = 0; k < 4; ++k) dl[k] = (target[k] - voice.lvl[k]) >> 6;
    const i32 dg = (gain_t - voice.gain) >> 6, dn = (noise_t - voice.noise) >> 6;

    // ---- per sample ----
    // The steps are set once a block from its first sample's pitch (a glide moves them every 1.45 ms), so the loop
    // has no 64-bit multiplies; the noise only runs when Ripple or a noise pin needs it.
    const bool noisy = ripple || noise_t || voice.noise;
    i32 lvl0 = voice.lvl[0], lvl1 = voice.lvl[1], lvl2 = voice.lvl[2], lvl3 = voice.lvl[3];
    i32 gain = voice.gain, nlev = voice.noise;
    i32 lp1 = voice.lp1, bp1 = voice.bp1, lp2 = voice.lp2, bp2 = voice.bp2;
    u32 ph[4] = { voice.ph[0], voice.ph[1], voice.ph[2], voice.ph[3] };
    for (unsigned i = 0; i < opxy::block_frames; ++i) {
        i32 o[4];
        for (unsigned k = 0; k < 4; ++k) {
            const u32 x = ph[k];
            ph[k] = x + steps[k];
            const u32 t = x < 0x80000000u ? x : ~x;
            const i32 tri = static_cast<i32>(t >> 15) - 32768;
            if (!shape) { o[k] = tri; continue; }        // all triangle: no saw, no BLEP
            i32 saw = static_cast<i32>(x >> 16) - 32768;
            const u32 tq = x >> 16;
            if (tq < dq[k]) {                              // just after the wrap
                const i32 u = static_cast<i32>((tq * rd[k]) >> 15);
                saw -= u + u - ((u * u) >> 15) - 32768;
            } else if (tq > 65535 - dq[k]) {               // just before it
                const i32 u = static_cast<i32>(((static_cast<i32>(tq) - 65536) * static_cast<i32>(rd[k])) >> 15);
                saw -= ((u * u) >> 15) + u + u + 32768;
            }
            o[k] = tri + (((saw - tri) * shape) >> 15);
        }
        lvl0 += dl[0]; lvl1 += dl[1]; lvl2 += dl[2]; lvl3 += dl[3];
        i32 mix = (o[0] * lvl0 + o[1] * lvl1 + o[2] * lvl2 + o[3] * lvl3) >> 15;
        i32 fa = f1;
        if (noisy) {
            const i32 n = static_cast<i32>(next(voice.nseed)) >> 16;
            nlev += dn;
            mix += (n * nlev) >> 15;
            fa = clampv(f1 + ((f1 * ((n * ripple) >> 15)) >> 15), F_MIN, F_CAP1);   // the noise ripples filter 1
        }
        mix = clampv(mix, -32767, 32767);

        // filter 1, low-pass, then filter 2, high-pass. Only the band states are held in range: the low-pass
        // states follow them within the products' headroom (|f x bp| < 2^31 at STATE), and hp is bounded by them.
        lp1 += (fa * bp1) >> 15;
        lp1 = clampv(lp1, -STATE, STATE);
        const i32 hp1 = clampv(mix - lp1 - ((DAMP1 * bp1) >> 14), -STATE, STATE);
        bp1 = clampv(bp1 + ((fa * hp1) >> 15), -STATE, STATE);
        lp2 += (f2 * bp2) >> 15;
        lp2 = clampv(lp2, -STATE, STATE);
        const i32 hp2 = clampv(lp1 - lp2 - ((DAMP2 * bp2) >> 14), -STATE, STATE);
        bp2 = clampv(bp2 + ((f2 * hp2) >> 15), -STATE, STATE);

        gain += dg;
        i32 y = (hp2 * gain) >> 14;
        // soft limit above three quarters of the half-scale output, so the declared peak always holds
        const i32 a = y < 0 ? -y : y;
        if (a > 12288) {
            const i32 e = a - 12288;
            const i32 lim = 12288 + (e * 4096) / (e + 4096);
            y = y < 0 ? -lim : lim;
        }
        output[i] = y << 16;
    }
    for (unsigned k = 0; k < 4; ++k) voice.ph[k] = ph[k];
    voice.lp1 = lp1; voice.bp1 = bp1; voice.lp2 = lp2; voice.bp2 = bp2;
    for (unsigned k = 0; k < 4; ++k) voice.lvl[k] = target[k];
    voice.gain = gain_t;
    voice.noise = noise_t;
}

/* ---- the track stage: the echo, and the sources that move its time ---- */

inline void track_reset(TrackState& st, Shared&, u32 track)
{
    st.src.seed = 0x6a09e667u + track * 0x9e3779b9u;
    st.time = 7277 << 8;
}

inline void track_process(TrackState& st, Shared&, u32, opxy::Output sum, opxy::Parameters p, u32)
{
    const i32 echo = q15(p[15]);
    if (!echo) { st.on = 0; st.last = 0; return; }
    if (!st.on) {   // up from 0: start from a clear line, so an old tail doesn't come back
        for (unsigned i = 0; i < ECHO_SAMPLES; ++i) st.line[i] = 0;
        st.on = 1;
    }

    // the track's sources: the same speeds and pins as the voices; Outline follows what the track plays
    i32 s[4];
    run_sources(st.src, p, s);
    i32 peak = 0;
    for (unsigned i = 0; i < 2 * opxy::block_frames; ++i) {
        const i32 a = sum[i] < 0 ? -(sum[i] >> 16) : sum[i] >> 16;
        if (a > peak) peak = a;
    }
    const i64 want = static_cast<i64>(peak > 16383 ? 16383 : peak) << 16;   // half scale reads as full
    if (want > st.env) st.env += static_cast<i32>(((want - st.env) * 16384) >> 15);
    else st.env -= static_cast<i32>((static_cast<i64>(st.env) * release_k(p[7])) >> 15);
    s[3] = st.env >> 15;
    i32 mod[DESTINATIONS], arp;
    route(p, s, mod, arp);
    st.src.rate_mod[0] = mod[D_RT1];
    st.src.rate_mod[1] = mod[D_RT2];
    st.src.rate_mod[2] = mod[D_RTR];

    // the time: 0.33 s, an octave either way by the pins, gliding there (so a moving time bends the pitch, as tape)
    i32 want_t = static_cast<i32>(exp2mul(7277u << 8, mod[D_DLY] >> 3));
    want_t = clampv(want_t, 660 << 8, static_cast<i32>(ECHO_SAMPLES - 4) << 8);
    const i32 t0 = st.time;
    st.time += (want_t - st.time) >> 3;
    const i32 dt = (st.time - t0) >> 5;

    const i32 fb = (echo * 27853) >> 15;    // feedback up to 0.85
    const i32 lvl = (echo * 22938) >> 15;   // level up to 0.7
    i32 time = t0;
    for (unsigned j = 0; j < opxy::block_frames / 2; ++j) {
        i32* f = sum + 4 * j;
        const i32 in = (f[0] >> 18) + (f[1] >> 18) + (f[2] >> 18) + (f[3] >> 18);   // two frames, both sides, Q15
        time += dt;
        i32 r = static_cast<i32>(st.write << 8) - time;
        if (r < 0) r += static_cast<i32>(ECHO_SAMPLES) << 8;
        u32 a = static_cast<u32>(r) >> 8, b = a + 1;
        if (b >= ECHO_SAMPLES) b = 0;
        const i32 fr = r & 255;
        const i32 e = st.line[a] + (((st.line[b] - st.line[a]) * fr) >> 8);
        st.damp += ((e - st.damp) * 20000) >> 15;                      // each repeat a little darker
        st.line[st.write] = static_cast<i16>(saturate16(in + ((st.damp * fb) >> 15)));
        if (++st.write >= ECHO_SAMPLES) st.write = 0;

        const i32 out = (e * lvl) >> 15;
        const i32 mid = (st.last + out) >> 1;
        st.last = out;
        f[0] = opxy::q31::add(f[0], mid << 16);
        f[1] = opxy::q31::add(f[1], mid << 16);
        f[2] = opxy::q31::add(f[2], out << 16);
        f[3] = opxy::q31::add(f[3], out << 16);
    }
}

}
