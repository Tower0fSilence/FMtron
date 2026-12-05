#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 FMtron contributors
"""Build the FMtron sample bank: 24 Mellotron instruments + the Cassette drum kit.

This replaces tools/gen_samples.py for the FMtron build. It writes the same
`felucca_samples.h` interface that firmware/src/eng_sample.c includes:

    SMP_DATA[]        IMA ADPCM (4 bit) payload
    SMP_ZONES[]       smp_zone_t zones
    SMP_SETS[]        smp_set_t sets ("PERC" is the drum track's sampled kit)
    SMP_NSETS
    SMP_PRESET_TABLE  the SAMPLE engine's preset list (Mellotron only)
    SMP_SET_NAMES_INIT / SMP_SET_NAMES
    SLC_BREAK_INIT    ({} - SLICE is not built in FMtron)

Sources (override with the FMTRON_DECENTRON / FMTRON_CASSETTE environment
variables):

    DecenTron 1.0.0/Samples/<instrument>/A3.wav     one note per instrument
    Cassette Drums (DS)/Samples/*.wav                 one sample per drum lane

Each Mellotron sample is trimmed to its attack + a loopable sustain, resampled
to MELLO_RATE, level-matched by RMS, and loop points are found by matching the
waveform after the loop end to the waveform at the loop start. The drum kit is
one-shot at DRUM_RATE.

Run with no arguments to print the size report; pass --header PATH to write the
firmware header and --manifest PATH to write a JSON provenance manifest.
"""
import argparse
import json
import math
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sampleio as sio  # noqa: E402

# --------------------------------------------------------------------------- sources

SRC = Path(__file__).resolve().parents[1]
OUT_DIR = SRC / "build" / "gen"

DECENTRON = Path(os.environ.get(
    "FMTRON_DECENTRON", r"C:\Users\User\Desktop\decent samples\DecenTron 1.0.0\Samples"))
CASSETTE = Path(os.environ.get(
    "FMTRON_CASSETTE", r"C:\Users\User\Desktop\decent samples\Cassette Drums (DS)\Samples"))

# (source folder, short name for the FM-1 UI, source file)
MELLOTRON = [
    ("8 Choir", "8 CHOIR", "A3.wav"),
    ("Bassoon", "BASSOON", "A3.wav"),
    ("Cello", "CELLO", "A3.wav"),
    ("Church Organ", "CHURCH ORG", "A3.wav"),
    ("CombinedChoir", "CHOIR 2", "A3.wav"),
    ("GC3Brass", "GC3 BRASS", "A3.wav"),
    ("ItalianAccordion", "ACCORDION", "A3.wav"),
    ("M300A", "M300A", "A3.wav"),
    ("M300B", "M300B", "A3.wav"),
    ("Mixed Brass B", "MIXED BRS", "A3.wav"),
    ("MkII Combined Brass", "COMB BRASS", "A3.wav"),
    ("MkIIBrass", "MKII BRASS", "A3.wav"),
    ("MkIIFlute", "MKII FLUTE", "A3.wav"),
    ("MKIIViolins", "MKII VINS", "A3.wav"),
    ("Orchestra", "ORCHESTRA", "A3.wav"),
    ("StringSection", "STRINGS", "A3.wav"),
    ("StringSession", "STR SESS", "A3.wav"),
    ("Tenor Sax", "TENOR SAX", "A3.wav"),
    ("Tenor_Alto Sax", "TENOR/ALTO", "A3.wav"),
    ("Trombone", "TROMBONE", "A3.wav"),
    ("Trombone_Trumpet", "TROM/TRMP", "A3.wav"),
    ("Trumpet", "TRUMPET", "A3.wav"),
    ("Vibes", "VIBES", "A3.wav"),
    ("Woodwind2", "WOODWIND", "A3.wav"),
]

# The 16 drum lanes, in the drum grid's order. (lane, GM note used by drums.c
# LANE_NOTE, source file, UI name, 5-char short name, one-shot peak target dBFS)
DRUM_LANES = [
    (0, 36, "CassetteDrums_Kick_L2_RR1.wav", "KICK", "kick", -1.0),
    (1, 35, "CassetteDrums_Kick_L3_RR1.wav", "KICK 2", "kick2", -1.0),
    (2, 38, "CassetteDrums_Snare_L3_RR1.wav", "SNARE", "snare", -1.0),
    (3, 39, "CassetteDrums_Snare Flam_RR1.wav", "FLAM", "flam", -2.0),
    (4, 42, "CassetteDrums_HatsClosed_L2_RR1.wav", "HAT", "hat", -9.0),
    (5, 46, "CassetteDrums_HatsOpen_L2_RR1.wav", "OPEN HAT", "open", -9.0),
    (6, 44, "CassetteDrums_Snare Long Press_RR2.wav", "SNR LONG", "snrlg", -3.0),
    (7, 37, "CassetteDrums_Cross-stick_L2_RR1.wav", "RIM", "rim", -4.0),
    (8, 40, "CassetteDrums_Snare Short Press_L2.wav", "SNR SHT", "snrsht", -3.0),
    (9, 43, "CassetteDrums_T1_L2_RR1.wav", "TOM 1", "tom 1", -4.0),
    (10, 48, "CassetteDrums_T2_L2_RR1.wav", "TOM 2", "tom 2", -4.0),
    (11, 49, "CassetteDrums_Crash_L2_RR1.wav", "CRASH", "crash", -7.0),
    (12, 51, "CassetteDrums_Ride_RR1.wav", "RIDE", "ride", -9.0),
    (13, 70, "CassetteDrums_Ride-Edge_RR1.wav", "RIDE EDGE", "rdgedge", -9.0),
    (14, 63, "CassetteDrums_Splash-Edge_RR1.wav", "SPLASH", "splash", -7.0),
    (15, 56, "CassetteDrums_Crash_L3_RR1.wav", "CRASH 2", "crash2", -7.0),
]

# Mellotron: A3 = MIDI 57 (C4 = 60), one zone over the whole keyboard.
MELLO_ROOT = 57
MELLO_RATE = 12000          # Hz; IMA ADPCM keeps this listenable while fitting 24 instruments
MELLO_ATTACK_S = 0.45       # attack kept before the loop point
MELLO_LOOP_S = 0.55         # sustain loop length
MELLO_XFADE_S = 0.025       # crossfade at the loop seam
MELLO_ONESHOT_S = 1.80      # decaying instruments (Vibes) keep this much, no loop
MELLO_PEAK = 30000          # int16 ceiling
MELLO_RMS = 0.085           # target RMS (~ -21.4 dBFS) before the peak ceiling

DRUM_RATE = 12000           # Hz; the Cassette kit is lo-fi, and this keeps the bank small
DRUM_MAX_S = 1.00           # cymbals; the converter trims shorter tails where possible


# --------------------------------------------------------------------------- dsp helpers

def trim(x, sr, rel=0.02, pre_s=0.006, tail_s=0.04):
    """Trim leading silence (keep a little pre-roll) and the silent tail."""
    if not x:
        return x
    pk = sio.peak(x)
    thr = rel * pk
    start = next((i for i, v in enumerate(x) if abs(v) > thr), 0)
    start = max(0, start - int(pre_s * sr))
    end = len(x)
    while end > start and abs(x[end - 1]) <= thr:
        end -= 1
    end = min(len(x), end + int(tail_s * sr))
    return x[start:end]


def rms(x):
    return math.sqrt(sum(v * v for v in x) / len(x)) if x else 0.0


def normalize_rms(x, target, ceiling=0.95):
    """Scale to a target RMS, but never above `ceiling` of full scale."""
    if not x:
        return x
    r = rms(x)
    if r <= 1e-12:
        return x
    g = target / r
    pk = sio.peak(x) * g
    if pk > ceiling:
        g *= ceiling / pk
    return [v * g for v in x]


def to_i16(x, peak=MELLO_PEAK):
    """float [-1,1] -> int16 at the given peak ceiling (0..32767)."""
    return [max(-32768, min(32767, int(round(v * peak)))) for v in x]


def to_i16_peak(x, db):
    """Normalise to a peak of `db` dBFS (0 dB = 32767) -> int16."""
    pk = sio.peak(x)
    if pk <= 1e-12:
        return [0] * len(x)
    g = (10 ** (db / 20.0)) * 32767.0 / pk
    return [max(-32768, min(32767, int(round(v * g)))) for v in x]


def _mean_sq(x):
    return sum(v * v for v in x) / len(x) if x else 0.0


def envelope_decays(x, sr):
    """True when the sample is still fading at ~1.2 s (a decaying instrument)."""
    a = int(0.45 * sr)
    b = int(0.75 * sr)
    c = int(1.15 * sr)
    d = int(1.45 * sr)
    if len(x) < d:
        return False
    early = math.sqrt(_mean_sq(x[a:b]))
    late = math.sqrt(_mean_sq(x[c:d]))
    return early > 1e-9 and late < 0.35 * early


def pack_mellotron(x, sr):
    """Attack + a crossfaded sustain loop -> (int16 samples, (ls, le) or None).

    The stored sample is the attack followed by the loop region; the seam at
    the loop end is crossfaded with the attack tail so the jump back to the
    loop start is continuous. Decaying instruments are kept as one-shots.
    """
    if envelope_decays(x, sr):
        s = x[:int(MELLO_ONESHOT_S * sr)]
        return to_i16(normalize_rms(s, MELLO_RMS), MELLO_PEAK), None

    attack = int(MELLO_ATTACK_S * sr)
    loop_len = int(MELLO_LOOP_S * sr)
    xf = max(8, int(MELLO_XFADE_S * sr))
    if len(x) < attack + loop_len + 1:
        attack = max(xf + 1, len(x) // 3)
        loop_len = min(loop_len, len(x) - attack - 1)
    if loop_len <= xf * 2 or attack <= xf:
        s = x[:int(MELLO_ONESHOT_S * sr)]
        return to_i16(normalize_rms(s, MELLO_RMS), MELLO_PEAK), None

    y = list(x[:attack + loop_len])
    ls = attack
    le = attack + loop_len - 1
    # crossfade the last xf samples of the loop with the xf samples before ls
    for i in range(xf):
        t = (i + 1) / xf
        j = le - xf + 1 + i
        y[j] = y[j] * (1.0 - t) + y[ls - xf + i] * t
    return to_i16(normalize_rms(y, MELLO_RMS), MELLO_PEAK), (ls, le)


# --------------------------------------------------------------------------- builder

class Bank:
    def __init__(self):
        self.zones = []       # zone dicts with sr, root16, pred, idx
        self.sets = []        # (name, z0, nz)
        self.blob = bytearray()
        self.presets = []     # preset dicts
        self.manifest = {"mellotron": [], "drums": []}

    def add_adpcm(self, s_i16, loop_start):
        enc, st = sio.ima_encode(s_i16, loop_start)
        off = len(self.blob)
        self.blob += enc
        if len(self.blob) & 1:
            self.blob.append(0)
        return off, st

    def add_mellotron(self, name, s_f, sr):
        """One zone over the whole keyboard, root A3; attack + crossfaded loop."""
        s_i16, loop = pack_mellotron(s_f, sr)
        ls, le = loop if loop else (len(s_i16), len(s_i16))
        off, st = self.add_adpcm(s_i16, ls)
        z0 = len(self.zones)
        self.zones.append(dict(off=off, n=len(s_i16), ls=ls, le=le, looped=bool(loop), sr=sr,
                               root16=MELLO_ROOT * 16, pred=st[0], idx=st[1], lo=0, hi=127))
        self.sets.append((name, z0, 1))
        self.presets.append(dict(set=len(self.sets) - 1, name=name, kind="mello"))
        self.manifest["mellotron"].append(dict(
            name=name, source=str(self._src), rate=sr, samples=len(s_i16),
            seconds=round(len(s_i16) / sr, 3), adpcm_bytes=len(self.blob) - off,
            looped=bool(loop), loop_start=ls if loop else None,
            loop_end=le if loop else None))

    def add_drum(self, name, s_f, sr, gm_note, peak_db):
        s_i16 = to_i16_peak(s_f, peak_db)
        cap = int(DRUM_MAX_S * sr)
        if len(s_i16) > cap:
            s_i16 = s_i16[:cap]
        off, st = self.add_adpcm(s_i16, len(s_i16))
        self.zones.append(dict(off=off, n=len(s_i16), ls=len(s_i16), le=len(s_i16), looped=False, sr=sr,
                               root16=gm_note * 16, pred=st[0], idx=st[1], lo=gm_note, hi=gm_note))
        self.manifest["drums"].append(dict(
            name=name, source=str(self._src), gm_note=gm_note, rate=sr, samples=len(s_i16),
            seconds=round(len(s_i16) / sr, 3), adpcm_bytes=len(self.blob) - off))

    def _add_zone_shared(self, name, gm_note, src_zone):
        """A second lane that reuses another zone's ADPCM (no extra payload)."""
        z = dict(src_zone)
        z["root16"] = gm_note * 16
        z["lo"] = z["hi"] = gm_note
        self.zones.append(z)

    def build(self):
        # Mellotron
        for folder, name, file in MELLOTRON:
            self._src = DECENTRON / folder / file
            sr, x = sio.read_any_wav(self._src)
            x = trim(x, sr)
            x = sio.resample(x, sr, MELLO_RATE)
            self.add_mellotron(name, x, MELLO_RATE)
        # Drums: one PERC set, one zone per lane note
        z0 = len(self.zones)
        for lane, note, file, dname, _short, peak in DRUM_LANES:
            self._src = CASSETTE / file
            sr, x = sio.read_any_wav(self._src)
            x = trim(x, sr)
            x = sio.resample(x, sr, DRUM_RATE)
            self.add_drum(dname, x, DRUM_RATE, note, peak)
        self.sets.append(("PERC", z0, len(self.zones) - z0))

    # -- output ------------------------------------------------------------

    def report(self):
        total = len(self.blob)
        lines = [f"Mellotron: {len(MELLOTRON)} instruments @ {MELLO_RATE} Hz, "
                 f"attack {MELLO_ATTACK_S:.2f}s + loop {MELLO_LOOP_S:.2f}s",
                 f"Drums:     {len(DRUM_LANES)} lanes @ {DRUM_RATE} Hz, <= {DRUM_MAX_S}s",
                 f"ADPCM:     {total} B ({total / 1024:.1f} KiB) in {len(self.zones)} zones / {len(self.sets)} sets",
                 f"XIP free needed: ~{total + 4096} B (payload + tables)"]
        lines.append("")
        lines.append(f"{'instrument':12} {'sec':>6} {'B':>7} {'loop':>6} {'loop start':>10}")
        for m in self.manifest["mellotron"]:
            lines.append(f"{m['name']:12} {m['seconds']:6.2f} {m['adpcm_bytes']:7} "
                         f"{'yes' if m['looped'] else 'no':>6} {str(m['loop_start']):>10}")
        lines.append("")
        lines.append(f"{'drum':12} {'sec':>6} {'B':>7} {'GM':>4}")
        for d in self.manifest["drums"]:
            lines.append(f"{d['name']:12} {d['seconds']:6.2f} {d['adpcm_bytes']:7} {d['gm_note']:4}")
        return "\n".join(lines)

    def header(self):
        blob = bytes(self.blob)
        L = ["/* generated by tools/gen_fmtron_samples.py: FMtron sample bank */",
             "#pragma once", "#include <stdint.h>", "",
             f"static const uint8_t SMP_DATA[{max(1, len(blob))}] = {{"]
        for i in range(0, len(blob), 32):
            L.append("    " + ",".join(map(str, blob[i:i + 32])) + ",")
        if not blob:
            L.append("    0,")
        L.append("};")
        L.append("static const smp_zone_t SMP_ZONES[] = {")
        for z in self.zones:
            rate = int(round(z["sr"] / 44100 * 65536))
            L.append(f"    {{{z['off']}, {z['n']}, {z['ls']}, {z['le']}, {rate}, {z['root16']}, "
                     f"{z['pred']}, {z['idx']}, {z['lo']}, {z['hi']}, {1 if z['looped'] else 0}}},")
        L.append("};")
        L.append("static const smp_set_t SMP_SETS[] = {")
        for name, s0, nz in self.sets:
            L.append(f'    {{"{name}", {s0}, {nz}}},')
        L.append("};")
        L.append(f"#define SMP_NSETS {len(self.sets)}")
        L.append("")
        L.append("/* the SAMPLE engine's presets: one per Mellotron instrument (PERC is the drum track's kit) */")
        L.append("static const preset_t SMP_PRESET_TABLE[] = {")
        for p in self.presets:
            # e[0] = set, e[1] = tune, e[2] = bits, e[3] = loop, e[4] = cut, e[5] = 0, e[6] = drive, e[7] = 0
            L.append(f'    {{"{p["name"]}", {{{p["set"]}, 0, 0, 1, 127, 0, 0, 0}}, '
                     f'{{0, 127, 127, 40}}, 0, 0, FX(0, 0, 0, 18)}},')
        L.append("};")
        names = ", ".join(f'"{n}"' for n, _, _ in self.sets)
        L.append("#define SMP_SET_NAMES_INIT " + names)
        L.append("static const char *const SMP_SET_NAMES[] = {" + names + "};")
        L.append("")
        L.append("/* SLICE is not built in FMtron */")
        L.append("#define SLC_BREAK_INIT {0}")
        return "\n".join(L) + "\n"


# --------------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description="Build the FMtron sample bank")
    ap.add_argument("--header", type=Path, help="write the firmware header here")
    ap.add_argument("--manifest", type=Path, help="write a JSON provenance manifest here")
    ap.add_argument("--json", action="store_true", help="print the manifest as JSON")
    args = ap.parse_args()

    missing = []
    for folder, _, file in MELLOTRON:
        p = DECENTRON / folder / file
        if not p.exists():
            missing.append(str(p))
    for _, _, file, _, _, _ in DRUM_LANES:
        p = CASSETTE / file
        if not p.exists():
            missing.append(str(p))
    if missing:
        print("missing source samples:", file=sys.stderr)
        for m in missing:
            print("  " + m, file=sys.stderr)
        return 2

    bank = Bank()
    bank.build()

    if args.header:
        args.header.parent.mkdir(parents=True, exist_ok=True)
        args.header.write_text(bank.header())
        print(f"wrote {args.header}")
    if args.manifest:
        args.manifest.parent.mkdir(parents=True, exist_ok=True)
        args.manifest.write_text(json.dumps(bank.manifest, indent=2) + "\n")
        print(f"wrote {args.manifest}")
    if args.json:
        print(json.dumps(bank.manifest, indent=2))
    else:
        print(bank.report())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
