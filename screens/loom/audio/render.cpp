// Loom's sound for the video preview, from the same score as its frames (../preview/render.py writes score.txt).
//
// A SIMULATION: this runs machines/loom/engine.cpp on a computer, block by block, three voices into the track
// stage. It is not a recording from an OP-XY. Stock's amp envelope, filter, effects, mixer and output stage aren't
// here; a plain stand-in envelope (20 ms attack, about 0.3 s release) shapes each voice where stock's would.
//
//   g++ -O2 -std=c++17 -I../../../machines/loom -I../../../../open-xy/sdk/include render.cpp -o render
//   ./render score.txt out.wav
//
// score.txt: the block count, then one line per 64-sample block: the page's eight words and the Shift row's eight
// (0..1), gate (a chord held), strike (a chord starts this block) and the chord's three MIDI notes.
#include "engine.cpp"
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>

static opxy::i32 q(double f) { return static_cast<opxy::i32>(f * 2147483647.0); }

int main(int argc, char** argv)
{
    if (argc < 3) { std::fprintf(stderr, "usage: render score.txt out.wav\n"); return 1; }
    std::ifstream in(argv[1]);
    int blocks = 0;
    in >> blocks;
    const double SR = 44100;
    const int total = blocks * 64;
    std::vector<float> L(total), R(total);
    static loom::Voice voices[3];
    static loom::Shared shared;
    static loom::TrackState track;
    loom::track_reset(track, shared, 0);
    for (int v = 0; v < 3; v++) loom::initialize(voices[v], shared, v + 1);
    double env[3] = {0, 0, 0};
    bool was_held = false;
    double hz[3] = {0, 0, 0};
    for (int b = 0; b < blocks; b++) {
        double words[16];
        int gate, strike, notes[3];
        for (double& w : words) in >> w;
        in >> gate >> strike >> notes[0] >> notes[1] >> notes[2];
        opxy::i32 p[16];
        for (int k = 0; k < 16; k++) p[k] = q(words[k]);
        if (strike) {
            for (int v = 0; v < 3; v++) {
                hz[v] = 440 * std::pow(2.0, (notes[v] - 69) / 12.0);
                loom::start(voices[v], shared, v + 1);
            }
        }
        if (was_held && !gate)
            for (int v = 0; v < 3; v++) loom::release(voices[v], shared, v + 1);
        was_held = gate;
        opxy::i32 sum[128] = {0};
        for (int v = 0; v < 3; v++) {
            if (hz[v] == 0) continue;
            opxy::u32 pitch[64];
            for (int i = 0; i < 64; i++) pitch[i] = static_cast<opxy::u32>(hz[v] / SR * 4294967296.0);
            opxy::i32 out[64];
            loom::render(voices[v], shared, v + 1, out, p, pitch);
            const double pan = (v - 1) * 0.4;
            for (int i = 0; i < 64; i++) {   // the stand-in envelope
                env[v] = gate ? env[v] + (1 - env[v]) * 0.0011 : env[v] * 0.99977;
                const double x = out[i] / 2147483648.0 * env[v] * 0.5;
                sum[2 * i] += static_cast<opxy::i32>(x * (1 - pan) * 2147483647.0 * 0.9);
                sum[2 * i + 1] += static_cast<opxy::i32>(x * (1 + pan) * 2147483647.0 * 0.9);
            }
        }
        loom::track_process(track, shared, 0, sum, p, 3);
        for (int i = 0; i < 64; i++) {
            L[b * 64 + i] = sum[2 * i] / 2147483648.0f;
            R[b * 64 + i] = sum[2 * i + 1] / 2147483648.0f;
        }
    }
    double peak = 1e-9;
    for (int i = 0; i < total; i++) peak = std::fmax(peak, std::fmax(std::fabs(L[i]), std::fabs(R[i])));
    const double gain = 0.708 / peak;   // peaks at -3 dBFS: it isn't the device's output stage
    FILE* f = std::fopen(argv[2], "wb");
    auto w32 = [&](uint32_t x) { std::fwrite(&x, 4, 1, f); };
    auto w16 = [&](uint16_t x) { std::fwrite(&x, 2, 1, f); };
    std::fwrite("RIFF", 1, 4, f); w32(36 + total * 4); std::fwrite("WAVEfmt ", 1, 8, f);
    w32(16); w16(1); w16(2); w32(44100); w32(44100 * 4); w16(4); w16(16);
    std::fwrite("data", 1, 4, f); w32(total * 4);
    for (int i = 0; i < total; i++) {
        const int16_t a = static_cast<int16_t>(L[i] * gain * 32767), c = static_cast<int16_t>(R[i] * gain * 32767);
        std::fwrite(&a, 2, 1, f); std::fwrite(&c, 2, 1, f);
    }
    std::fclose(f);
    std::printf("peak %.3f, normalised by %.2f to -3 dBFS\n", peak, gain);
}
