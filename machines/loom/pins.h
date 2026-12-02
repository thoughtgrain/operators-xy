// Written by gen_pins.py: the 128 pin patterns a source can hold, as destination bit masks. Do not edit.
#pragma once

namespace loom {

const unsigned D_VOL = 0;   // the voice level
const unsigned D_LO = 1;   // the low oscillator, an octave down
const unsigned D_MID = 2;   // the two oscillators at the note
const unsigned D_HI = 3;   // the high oscillator, an octave up
const unsigned D_PIT = 4;   // pitch, up to an octave either way
const unsigned D_SPR = 5;   // the detune spread between the middle pair
const unsigned D_NSE = 6;   // noise
const unsigned D_RT1 = 7;   // LFO 1's speed
const unsigned D_RT2 = 8;   // LFO 2's speed
const unsigned D_RTR = 9;   // Random's speed
const unsigned D_CU1 = 10;   // filter 1 cutoff (low-pass)
const unsigned D_CU2 = 11;   // filter 2 cutoff (high-pass)
const unsigned D_DLY = 12;   // the echo time
const unsigned D_ARP = 13;   // which oscillator sounds: steps through them

const unsigned DESTINATIONS = 14;
const unsigned PATTERNS = 128;

const unsigned short PIN_MASK[PATTERNS] = {
    0x0000, 0x0001, 0x0002, 0x0004, 0x0008, 0x0010, 0x0020, 0x0040,
    0x0080, 0x0100, 0x0200, 0x0400, 0x0800, 0x1000, 0x2000, 0x0003,
    0x0005, 0x0009, 0x0011, 0x0021, 0x0041, 0x0081, 0x0101, 0x0201,
    0x0401, 0x0801, 0x1001, 0x2001, 0x0006, 0x000a, 0x0012, 0x0022,
    0x0042, 0x0082, 0x0102, 0x0202, 0x0402, 0x0802, 0x1002, 0x2002,
    0x000c, 0x0014, 0x0024, 0x0044, 0x0084, 0x0104, 0x0204, 0x0404,
    0x0804, 0x1004, 0x2004, 0x0018, 0x0028, 0x0048, 0x0088, 0x0108,
    0x0208, 0x0408, 0x0808, 0x1008, 0x2008, 0x0030, 0x0050, 0x0090,
    0x0110, 0x0210, 0x0410, 0x0810, 0x1010, 0x2010, 0x0060, 0x00a0,
    0x0120, 0x0220, 0x0420, 0x0820, 0x1020, 0x2020, 0x00c0, 0x0140,
    0x0240, 0x0440, 0x0840, 0x1040, 0x2040, 0x0180, 0x0280, 0x0480,
    0x0880, 0x1080, 0x2080, 0x0300, 0x0500, 0x0900, 0x1100, 0x2100,
    0x0600, 0x0a00, 0x1200, 0x2200, 0x0c00, 0x1400, 0x2400, 0x1800,
    0x2800, 0x3000, 0x000e, 0x1c00, 0x1410, 0x0c01, 0x3400, 0x2410,
    0x0430, 0x0c40, 0x040a, 0x1011, 0x1820, 0x0380, 0x2820, 0x0441,
    0x1810, 0x0406, 0x080c, 0x1060, 0x3001, 0x1030, 0x1840, 0x000b,
};

// what the header shows for each pattern (the same words as the enum labels in definition.json)
const char PIN_LABEL[PATTERNS][8] = {
    "off", "vol", "low", "mid", "high", "pitch", "spread", "noise",
    "speed1", "speed2", "rndspd", "cut1", "cut2", "echo", "arp", "vo+lo",
    "vo+md", "vo+hi", "vo+pt", "vo+sp", "vo+ns", "vo+s1", "vo+s2", "vo+sr",
    "vo+c1", "vo+c2", "vo+dl", "vo+ar", "lo+md", "lo+hi", "lo+pt", "lo+sp",
    "lo+ns", "lo+s1", "lo+s2", "lo+sr", "lo+c1", "lo+c2", "lo+dl", "lo+ar",
    "md+hi", "md+pt", "md+sp", "md+ns", "md+s1", "md+s2", "md+sr", "md+c1",
    "md+c2", "md+dl", "md+ar", "hi+pt", "hi+sp", "hi+ns", "hi+s1", "hi+s2",
    "hi+sr", "hi+c1", "hi+c2", "hi+dl", "hi+ar", "pt+sp", "pt+ns", "pt+s1",
    "pt+s2", "pt+sr", "pt+c1", "pt+c2", "pt+dl", "pt+ar", "sp+ns", "sp+s1",
    "sp+s2", "sp+sr", "sp+c1", "sp+c2", "sp+dl", "sp+ar", "ns+s1", "ns+s2",
    "ns+sr", "ns+c1", "ns+c2", "ns+dl", "ns+ar", "s1+s2", "s1+sr", "s1+c1",
    "s1+c2", "s1+dl", "s1+ar", "s2+sr", "s2+c1", "s2+c2", "s2+dl", "s2+ar",
    "sr+c1", "sr+c2", "sr+dl", "sr+ar", "c1+c2", "c1+dl", "c1+ar", "c2+dl",
    "c2+ar", "dl+ar", "lomdhi", "c1c2dl", "ptc1dl", "voc1c2", "c1dlar", "ptc1ar",
    "ptspc1", "nsc1c2", "lohic1", "voptdl", "spc2dl", "s1s2sr", "spc2ar", "vonsc1",
    "ptc2dl", "lomdc1", "mdhic2", "spnsdl", "vodlar", "ptspdl", "nsc2dl", "volohi",
};

}
