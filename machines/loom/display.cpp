// Loom's page, for now: the two-page header with Loom's own titles and captions, and the scaffold's placeholder
// artwork below it. The screen itself is designed separately (operator-design's protocol, screens/loom/).
//
// Shift replaces the header, as the OP-XY does and operator-design's guidelines ask: while it's held, the page
// the encoders are on shows its Shift entries in one row (the four pin patterns on page 1, the tone on page 2) and
// the other row is left empty, rather than open-xy's stacked Shift rows.
// Copyright (c) 2026 briannhinton. MIT.
#include "display.h"
#include "pins.h"
#include <opxy/synth_shift.hpp>

namespace loom {
namespace {
// Release as a duration, from the same curve the voice uses: 10 ms x 400^x. Never more than four characters, so it
// fits the value cell at 20 px when page 2 is on the bar: "10ms" to "99ms", then "0.1s" to "4.0s".
inline void release_caption(char* out, opxy::u32 cap, opxy::i32 word)
{
    const opxy::u32 x = word < 0 ? 0 : static_cast<opxy::u32>(word) >> 16;   // 0..32767
    const opxy::u32 oct = (x * 35405u) >> 11;                             // log2(400) x x/32768, Q16: 0..8.644 octaves
    const opxy::u32 f = oct & 0xffff;                                     // 2^f ~ 1 + f (0.6565 + 0.3435 f)
    const opxy::u32 mant = 65536 + ((f * ((43024 + ((f * 22512) >> 16)))) >> 16);   // Q16
    const opxy::u32 ms_q4 = ((10u << 4) << (oct >> 16)) * (mant >> 4) >> 12;       // ms in Q4
    opxy::u32 n = 0;
    auto put = [&](char c) { if (n + 1 < cap) out[n++] = c; };
    if (ms_q4 < (995u << 4) / 10) {                                       // under 99.5 ms: whole milliseconds
        const opxy::u32 ms = (ms_q4 + 8) >> 4;
        put(static_cast<char>('0' + ms / 10));
        put(static_cast<char>('0' + ms % 10));
        put('m'); put('s');
    } else {                                                              // tenths of a second
        const opxy::u32 tenths = (ms_q4 + 800) / 1600;
        put(static_cast<char>('0' + tenths / 10));
        put('.');
        put(static_cast<char>('0' + tenths % 10));
        put('s');
    }
    out[n] = 0;
}

inline opxy::u32 pattern_of(opxy::i32 word)
{
    const opxy::u32 c = ((static_cast<opxy::u32>(word < 0 ? 0 : word) >> 16) * PATTERNS) >> 15;
    return c < PATTERNS ? c : PATTERNS - 1;
}

inline void copy(char* out, opxy::u32 cap, const char* in)
{
    opxy::u32 n = 0;
    for (; in[n] && n + 1 < cap; ++n) out[n] = in[n];
    out[n] = 0;
}
}

inline void display_reset(DisplayState& state) { state.phase = 0; state.header.reset(); }

inline void display(DisplayState& state, const opxy::draw::Input& input, Frame& frame)
{
    using namespace opxy::draw;
    static const char* const page_titles[8] = {"lfo 1", "lfo 2", "random", "outline", "speed 1", "speed 2", "rnd rate", "release"};
    static const char* const shift_titles[8] = {"pins 1", "pins 2", "pins rnd", "pins out", "shape", "spread", "ripple", "echo"};
    const ShiftRow& row = shift_row(input);

    const char* titles[8];
    char values[8][header_capacity];
    for (opxy::u32 i = 0; i < 8; ++i) {
        titles[i] = page_titles[i];
        if (i == 7) release_caption(values[i], header_capacity, input.slots[i]);
        else header_amount(values[i], header_capacity, input.slots[i]);
    }
    if (row.held) {   // Shift swaps the page the encoders are on for its Shift entries; the other row stays empty
        for (opxy::u32 i = 0; i < 8; ++i) {
            const bool here = i / 4 == row.line;
            titles[i] = here ? shift_titles[i] : "";
            if (!here) values[i][0] = 0;
            else if (i < 4) copy(values[i], header_capacity, PIN_LABEL[pattern_of(row.values[i])]);
            else header_amount(values[i], header_capacity, row.values[i]);
        }
    }
    const opxy::u8 slots[2][4] = {{0, 1, 2, 3}, {4, 5, 6, 7}};
    const char* const (&t)[8] = reinterpret_cast<const char* const (&)[8]>(titles);
    page_header(state.header, input, frame, t, values, 2, slots);

    // placeholder artwork until the screen is designed: two still squares
    for (opxy::u32 p = 0; p < Frame::path_count; ++p) {
        Frame::path_type& path = frame.paths[p];
        path.key = 1;
        for (opxy::u32 i = 0; i < Frame::point_count; ++i) {
            const opxy::i32 step = static_cast<opxy::i32>(i % 16) * 4;
            path.points[i].x = (i < 16 ? -32 + step : i < 32 ? 32 : i < 48 ? 32 - step : -32) * unit;
            path.points[i].y = (i < 16 ? -32 : i < 32 ? -32 + step : i < 48 ? 32 : 32 - step) * unit;
        }
    }
    place(frame, 0, 208 * unit, 120 * unit, unit, 15, stroke);
    place(frame, 1, 272 * unit, 120 * unit, unit, 10, stroke);
}
}
