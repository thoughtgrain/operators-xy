// Loom's own sound checks, built for the host by python sdk.py test --machine <folder>.
// The state sizes match definition.json; at the defaults (every amount and pin off, Spread at 0 so the detuned
// pair doesn't beat) the voice sounds and holds still; every pin pattern on every source at full amount, at low, middle and high notes and slow and fast speeds,
// stays under the declared peak; each kind of destination audibly moves when pinned; Outline follows the note
// and its release; and the echo is silent at 0, repeats at its time, darkens and dies away within its tail.
// Copyright (c) 2026 briannhinton. MIT.
#include "../engine.cpp"
#include <cmath>
#include <cstdio>
#include <cstring>

static int fails;
#define CHECK(c, ...) do { if (!(c)) { fails++; std::printf("FAIL: "); std::printf(__VA_ARGS__); std::printf("\n"); } } while (0)

static opxy::i32 q(double f) { return static_cast<opxy::i32>(f * 2147483647.0); }
static opxy::i32 pin(int pattern) { return q((pattern + 0.5) / 128.0); }   // the middle of a choice, as stock stores it

struct Params { opxy::i32 w[16]; };
static Params defaults()
{
    Params p;
    const double d[16] = { 0, 0, 0, 0, 0.5, 0.6, 0.45, 0.5, 0, 0, 0, 0, 0.3, 0.2, 0, 0 };
    for (int i = 0; i < 16; i++) p.w[i] = q(d[i]);
    return p;
}
static int pattern(const char* label)
{
    // the order gen_pins.py writes: off, the 14 singles, then pairs and triples
    static const char* singles[14] = { "vol", "lo", "mid", "hi", "pit", "spr", "nse", "rt1", "rt2", "rtr", "cu1", "cu2", "dly", "arp" };
    if (!std::strcmp(label, "off")) return 0;
    for (int i = 0; i < 14; i++) if (!std::strcmp(label, singles[i])) return i + 1;
    return -1;
}

struct Run { double rms, swing, bright_swing; int over; bool finite; };
/* Play `blocks` blocks of one note; per-block RMS and brightness give how much it moves. */
static Run play(double hz, const Params& p, int blocks, int release_at = -1, double* tail_rms = nullptr)
{
    static loom::Voice v; static loom::Shared sh;
    opxy::u32 pitch[opxy::block_frames]; opxy::i32 out[opxy::block_frames];
    for (unsigned n = 0; n < opxy::block_frames; n++) pitch[n] = static_cast<opxy::u32>(hz / 44100.0 * 4294967296.0);
    loom::initialize(v, sh, 3); loom::start(v, sh, 3);
    Run r = { 0, 0, 0, 0, true };
    double sum = 0, lo = 1e18, hi = 0, blo = 1e18, bhi = 0, tail = 0, prev = 0, ws = 0, wd = 0; long cnt = 0, tcnt = 0;
    for (int b = 0; b < blocks; b++) {
        if (b == release_at) loom::release(v, sh, 3);
        loom::render(v, sh, 3, out, p.w, pitch);
        double bs = 0, bd = 0;
        for (unsigned n = 0; n < opxy::block_frames; n++) {
            const double x = out[n] / 2147483648.0;
            if (!std::isfinite(x)) r.finite = false;
            if (out[n] > 1073741824 || out[n] < -1073741824) r.over++;
            bs += x * x; bd += (x - prev) * (x - prev); prev = x;
        }
        if (b < 48) continue;   // let the levels settle (and start the 16-block windows on a boundary)
        if (release_at >= 0 && b >= release_at + 300) { tail += bs; tcnt += 64; }
        if (release_at < 0 || b < release_at) {
            sum += bs; cnt += 64; ws += bs; wd += bd;
            if (b % 16 == 15) {   // 23 ms windows: long enough to hold several cycles of the lowest note
                const double rms = std::sqrt(ws / 1024);
                lo = std::fmin(lo, rms); hi = std::fmax(hi, rms);
                const double br = ws > 0 ? std::sqrt(wd / ws) : 0;
                blo = std::fmin(blo, br); bhi = std::fmax(bhi, br);
                ws = wd = 0;
            }
        }
    }
    r.rms = cnt ? std::sqrt(sum / cnt) : 0;
    r.swing = lo > 0 ? hi / lo : 1e9;
    r.bright_swing = blo > 0 ? bhi / blo : 1e9;
    if (tail_rms) *tail_rms = tcnt ? std::sqrt(tail / tcnt) : 0;
    return r;
}

int main()
{
    static_assert(sizeof(loom::Voice) == 108, "definition.json voiceBytes");
    static_assert(sizeof(loom::TrackState) == 26524, "definition.json trackStage.stateBytes");

    // ---- defaults: it sounds, and nothing moves ----
    {
        Params p = defaults(); p.w[13] = 0;   // Spread 0, so the detuned pair doesn't beat
        const Run r = play(220, p, 400);
        CHECK(r.finite && r.over == 0, "defaults above the peak");
        CHECK(r.rms > 0.02, "defaults too quiet (%.4f)", r.rms);
        CHECK(r.swing < 1.15, "defaults move by themselves (level swing %.2f)", r.swing);
    }

    // ---- every pattern on every source, full amount: always under the declared peak ----
    const double notes[3] = { 41.2, 261.6, 2093.0 };
    long runs = 0;
    for (int src = 0; src < 4; src++)
        for (int pat = 0; pat < 128; pat++)
            for (int nn = 0; nn < 3; nn++) {
                Params p = defaults();
                p.w[src] = q(1.0); p.w[8 + src] = pin(pat);
                p.w[4] = p.w[5] = p.w[6] = q((pat + nn) % 2 ? 1.0 : 0.1);   // fast and slow speeds
                p.w[12] = q(nn / 2.0); p.w[14] = q(pat % 3 / 2.0);
                const Run r = play(notes[nn], p, 120);
                runs++;
                CHECK(r.finite && r.over == 0, "source %d pattern %d at %.0f Hz above the peak (%d)", src, pat, notes[nn], r.over);
            }
    // and all four sources at once on the busiest patterns, with every tone control up
    for (int pat = 100; pat < 128; pat++) {
        Params p = defaults();
        for (int k = 0; k < 4; k++) { p.w[k] = q(1.0); p.w[8 + k] = pin((pat + 7 * k) % 128); }
        for (int k = 12; k < 16; k++) p.w[k] = q(1.0);
        const Run r = play(110, p, 200);
        runs++;
        CHECK(r.finite && r.over == 0, "four sources on pattern %d above the peak", pat);
    }

    // ---- pins move what they're pinned to ----
    {
        Params p = defaults(); p.w[0] = q(1.0); p.w[8] = pin(pattern("vol")); p.w[4] = q(0.75);   // LFO 1 on the level, ~3 Hz
        const Run r = play(220, p, 600);
        CHECK(r.swing > 4, "LFO 1 on vol hardly moves the level (%.2f)", r.swing);
    }
    {
        Params p = defaults(); p.w[1] = q(1.0); p.w[9] = pin(pattern("cu1")); p.w[5] = q(0.75); p.w[12] = q(1.0);
        const Run r = play(110, p, 600);
        CHECK(r.bright_swing > 1.5, "LFO 2 on cu1 hardly moves the brightness (%.2f)", r.bright_swing);
    }
    {
        Params p = defaults(); p.w[2] = q(1.0); p.w[10] = pin(pattern("arp")); p.w[6] = q(0.8);   // Random on arp
        const Run r = play(220, p, 600);
        CHECK(r.bright_swing > 1.3, "Random on arp doesn't step between oscillators (%.2f)", r.bright_swing);
    }
    {
        Params p = defaults(); p.w[0] = q(1.0); p.w[8] = pin(pattern("pit")); p.w[4] = q(0.6);
        const Run r = play(220, p, 600);
        CHECK(r.bright_swing > 1.4, "LFO 1 on pitch doesn't move it (%.2f)", r.bright_swing);
    }
    {   // an amount of 0 leaves a pinned source silent
        Params p = defaults(); p.w[13] = 0; p.w[8] = pin(pattern("vol")); p.w[9] = pin(pattern("cu1")); p.w[10] = pin(pattern("arp"));
        const Run r = play(220, p, 400);
        CHECK(r.swing < 1.15, "a pinned source at amount 0 still moves (%.2f)", r.swing);
    }

    // ---- Outline follows the note: pinned to vol, it lifts the note and lets go with Release ----
    {
        Params p = defaults(); p.w[3] = q(1.0); p.w[11] = pin(pattern("vol")); p.w[7] = q(0.1);   // short release
        double after = 0;
        const Run held = play(220, p, 900, 400, &after);
        const Run plain = play(220, defaults(), 400);
        CHECK(held.rms > plain.rms * 1.6, "Outline on vol doesn't lift the held note (%.4f vs %.4f)", held.rms, plain.rms);
        CHECK(after < held.rms * 0.75, "Outline doesn't let go after release (%.4f vs %.4f)", after, held.rms);
    }

    // ---- the echo ----
    {
        static loom::TrackState st; static loom::Shared sh;
        Params p = defaults();
        opxy::i32 sum[2 * opxy::block_frames];
        std::memset(&st, 0, sizeof st); loom::track_reset(st, sh, 0);
        bool untouched = true;
        for (int b = 0; b < 20; b++) {
            for (unsigned n = 0; n < 2 * opxy::block_frames; n++) sum[n] = (n * 2654435761u) >> 2;
            opxy::i32 copy[2 * opxy::block_frames]; std::memcpy(copy, sum, sizeof sum);
            loom::track_process(st, sh, 0, sum, p.w, 1);
            untouched = untouched && !std::memcmp(copy, sum, sizeof sum);
        }
        CHECK(untouched, "Echo at 0 changes the track");

        p.w[15] = q(1.0);
        std::memset(&st, 0, sizeof st); loom::track_reset(st, sh, 0);
        double energy[2000]; int first = -1; bool bounded = true;
        for (int b = 0; b < 2000; b++) {
            for (unsigned n = 0; n < 2 * opxy::block_frames; n++)
                sum[n] = b < 4 ? static_cast<opxy::i32>(((n * 7919u) % 64 < 32 ? 1 : -1) * 0x20000000) : 0;   // a 6 ms burst
            loom::track_process(st, sh, 0, sum, p.w, b < 4 ? 1 : 0);
            double e = 0;
            for (unsigned n = 0; n < 2 * opxy::block_frames; n++) {
                const double x = sum[n] / 2147483648.0; e += x * x;
                if (!std::isfinite(x)) bounded = false;
            }
            energy[b] = e;
            if (b > 6 && first < 0 && e > 0.01) first = b;
        }
        const double t = first * 64 / 44100.0;
        CHECK(bounded, "echo not finite");
        CHECK(first > 0 && std::fabs(t - 0.33) < 0.03, "first repeat at %.3f s, not 0.33", t);
        double early = 0, late = 0;
        for (int b = 200; b < 600; b++) early += energy[b];
        for (int b = 1600; b < 2000; b++) late += energy[b];
        CHECK(late < early * 0.5, "the repeats don't die away (%.4f then %.4f)", early, late);

        // the declared tail: by tailFrames the echo has fallen below the idle floor (64 raw) from a full-scale burst
        std::memset(&st, 0, sizeof st); loom::track_reset(st, sh, 0);
        const int tail_blocks = 1300000 / 64;
        opxy::i32 last_peak = 0;
        for (int b = 0; b < tail_blocks; b++) {
            for (unsigned n = 0; n < 2 * opxy::block_frames; n++)
                sum[n] = b < 200 ? static_cast<opxy::i32>(((n / 8) % 2 ? 1 : -1) * 0x3fffffff) : 0;
            loom::track_process(st, sh, 0, sum, p.w, b < 200 ? 1 : 0);
            if (b > tail_blocks - 50)
                for (unsigned n = 0; n < 2 * opxy::block_frames; n++) {
                    const opxy::i32 a = sum[n] < 0 ? -sum[n] : sum[n];
                    if (a > last_peak) last_peak = a;
                }
        }
        CHECK(last_peak <= 64 << 16, "the echo still sounds at tailFrames (peak %d)", last_peak >> 16);
    }

    std::printf("loom: %ld pin runs, %d failures\n", runs, fails);
    return fails ? 1 : 0;
}
