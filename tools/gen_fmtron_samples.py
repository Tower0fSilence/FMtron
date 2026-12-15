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
import base64
import json
import math
import os
import random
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
# mojomills TAPE packs (Freesound, CC BY/CC0 per file): pack folder name -> display name (no TAPE prefix)
MOJOMILLS = Path(os.environ.get(
    "FMTRON_MOJOMILLS", r"C:\Users\User\Desktop\decent samples\mojomills"))
MOJOMILLS_CATALOG = [
    ("el_guitar", "EL GUITAR", "BK_KEYS"),
    ("piano", "PIANO", "BK_KEYS"),
    ("bass", "BASS GTR", "BK_BASS"),
    ("ac_guitar", "AC GUITAR", "BK_KEYS"),
    ("slide_guitar", "SLIDE GTR", "BK_LEAD"),
    ("kalimba", "KALIMBA", "BK_PLUCK"),
]

# (source folder, short name for the FM-1 UI, source file, bank category)
MELLOTRON = [
    ("8 Choir", "CHOIR", "A3.wav", "BK_PAD"),
    ("Bassoon", "BASSOON", "A3.wav", "BK_BASS"),
    ("Cello", "CELLO", "A3.wav", "BK_BASS"),
    ("Church Organ", "CHURCH ORG", "A3.wav", "BK_ORGAN"),
    ("CombinedChoir", "CHOIR 2", "A3.wav", "BK_PAD"),
    ("GC3Brass", "BRASS B", "A3.wav", "BK_STAB"),
    ("ItalianAccordion", "ACCORDION", "A3.wav", "BK_KEYS"),
    ("M300A", "KEYS A", "A3.wav", "BK_KEYS"),
    ("M300B", "KEYS B", "A3.wav", "BK_KEYS"),
    ("Mixed Brass B", "MIXED BRS", "A3.wav", "BK_STAB"),
    ("MkII Combined Brass", "COMB BRASS", "A3.wav", "BK_STAB"),
    ("MkIIBrass", "BRASS A", "A3.wav", "BK_STAB"),
    ("MkIIFlute", "FLUTE", "A3.wav", "BK_LEAD"),
    ("MKIIViolins", "Violins", "A3.wav", "BK_PAD"),
    ("Orchestra", "ORCHESTRA", "A3.wav", "BK_PAD"),
    ("StringSection", "STRINGS A", "A3.wav", "BK_PAD"),
    ("StringSession", "STRINGS B", "A3.wav", "BK_PAD"),
    ("Tenor Sax", "TENOR SAX", "A3.wav", "BK_LEAD"),
    ("Tenor_Alto Sax", "TENOR/ALTO", "A3.wav", "BK_LEAD"),
    ("Trombone", "TROMBONE", "A3.wav", "BK_STAB"),
    ("Trombone_Trumpet", "TROM/TRMP", "A3.wav", "BK_STAB"),
    ("Trumpet", "TRUMPET", "A3.wav", "BK_LEAD"),
    ("Vibes", "VIBES", "A3.wav", "BK_PLUCK"),
    ("Woodwind2", "WOODWIND", "A3.wav", "BK_LEAD"),
]

# Default 12-instrument selection (high-quality build). Pick by name with --select.
DEFAULT_SELECT = [
    "CHOIR", "ORCHESTRA", "VIBES", "BASSOON", "CELLO", "CHURCH ORG",
    "KEYS A", "COMB BRASS", "FLUTE", "WOODWIND", "TROMBONE", "TENOR SAX",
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
MELLO_RATE = 16000          # Hz; higher quality (12 slots gives room for longer/higher-rate samples)
SMP_NAME_W = 12             # bytes per patchable instrument name, NUL padded (the web editor patches these)
MELLO_ATTACK_S = 0.50       # attack kept before the loop point
MELLO_LOOP_S = 2.00         # sustain loop length (longer loop = less obvious loop point)
MELLO_XFADE_S = 0.250       # crossfade at the loop seam (longer = smoother)
MELLO_ONESHOT_S = 2.80      # decaying instruments keep this much, no loop
MELLO_PEAK = 30000          # int16 ceiling
MELLO_RMS = 0.085           # target RMS (~ -21.4 dBFS) before the peak ceiling

DRUM_RATE = 8000            # Hz; the Cassette kit is lo-fi at 8 kHz (smaller bank; hats/cymbals duller)
DRUM_MAX_S = 0.70           # cymbals; longer tails are capped here (50 ms fade-out on the cut, add_drum)

# Texture (TAPE hiss fx): looped lofi sample.
TAPE_HISS_WAV = Path(os.environ.get("FMTRON_TAPE", r"C:\Users\User\Desktop\decent samples\DecenTron 1.0.0\Samples\tape.wav"))
TAPE_RATE = 12000
TAPE_ATTACK_S = 0.30          # must exceed TAPE_XFADE_S, or the loop packing below falls back to a full-length one-shot
TAPE_LOOP_S = 1.50
TAPE_XFADE_S = 0.200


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


def pack_mellotron(x, sr, force_loop=False):
    """Attack + a crossfaded sustain loop -> (int16 samples, (ls, le) or None).

    The stored sample is the attack followed by the loop region; the seam at
    the loop end is crossfaded with the attack tail so the jump back to the
    loop start is continuous. Decaying instruments are kept as one-shots,
    unless force_loop (the tape hiss: a looping segment, whatever its envelope).
    """
    if envelope_decays(x, sr) and not force_loop:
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
    # (equal-power to avoid the "gating" dip of a linear crossfade)
    for i in range(xf):
        t = (i + 1) / xf
        a = math.cos(t * math.pi * 0.5)
        b = math.sin(t * math.pi * 0.5)
        j = le - xf + 1 + i
        y[j] = y[j] * a + y[ls - xf + i] * b
    return to_i16(normalize_rms(y, MELLO_RMS), MELLO_PEAK), (ls, le)


def resample_hq(x, sr, to):
    """Windowed-sinc resample for the drums: Blackman kernel, cutoff 0.90 x the new Nyquist,
    24 output-rate samples half-width. Polyphase by exact rational phase (44100->8000: 80 phases);
    each phase kernel is DC-normalised. Proper anti-aliasing where sio.resample's boxcar+linear
    interpolation only manages ~10 dB of foldback suppression — the masking happens here, at
    generation time, instead of relying on a steep playback filter."""
    if sr == to or not x:
        return list(x)
    from fractions import Fraction
    from operator import mul
    ratio = sr / to
    W = 24
    K = int(math.ceil(W * ratio))
    fc = 0.45                                   # cycles per output sample (0.90 x Nyquist)
    den = Fraction(sr, to).denominator          # distinct fractional phases
    kernels = []
    for q in range(den):
        frac = q / den
        kern = []
        for m in range(-K, K + 1):
            u = (frac - m) / ratio              # distance in output-rate samples
            if abs(u) >= W:
                kern.append(0.0)
                continue
            sinc = 1.0 if u == 0.0 else math.sin(math.pi * 2 * fc * u) / (math.pi * 2 * fc * u)
            win = 0.42 + 0.5 * math.cos(math.pi * u / W) + 0.08 * math.cos(2 * math.pi * u / W)
            kern.append(sinc * win)
        s = sum(kern) or 1.0
        kernels.append([v / s for v in kern])
    xp = [0.0] * K + list(x) + [0.0] * K
    n_out = int((len(x) - 1) / ratio) + 1
    out = []
    for n in range(n_out):
        p = n * ratio
        c = int(p)
        q = int(round((p - c) * den)) % den
        out.append(sum(map(mul, xp[c:c + 2 * K + 1], kernels[q])))
    return out


# --------------------------------------------------------------------------- builder

class Bank:
    def __init__(self):
        self.zones = []       # zone dicts with sr, root16, pred, idx
        self.sets = []        # (name, z0, nz)
        self.blob = bytearray()
        self.presets = []     # preset dicts
        self.manifest = {"mellotron": [], "drums": []}
        self._rng = random.Random(20261206)   # TPDF dither (seeded: reproducible builds)

    def add_adpcm(self, s_i16, loop_start):
        # TPDF dither (+-1 LSB triangular) before the lossy encode: decorrelates quantization
        # error on decaying tails instead of letting it congeal into limit-cycle grit.
        tri = self._rng.triangular
        dithered = [max(-32768, min(32767, v + round(tri(-1.0, 1.0)))) for v in s_i16]
        enc, st = sio.ima_encode(dithered, loop_start)
        off = len(self.blob)
        self.blob += enc
        if len(self.blob) & 1:
            self.blob.append(0)
        return off, st

    def add_mellotron(self, name, s_f, sr, cat="BK_PAD"):
        """One zone over the whole keyboard, root A3; attack + crossfaded loop."""
        s_i16, loop = pack_mellotron(s_f, sr)
        ls, le = loop if loop else (len(s_i16), len(s_i16))
        off, st = self.add_adpcm(s_i16, ls)
        z0 = len(self.zones)
        self.zones.append(dict(off=off, n=len(s_i16), ls=ls, le=le, looped=bool(loop), sr=sr,
                               root16=MELLO_ROOT * 16, pred=st[0], idx=st[1], lo=0, hi=127))
        self.sets.append((name, z0, 1))
        self.presets.append(dict(set=len(self.sets) - 1, name=name, kind="mello", cat=cat))
        self.manifest["mellotron"].append(dict(
            name=name, cat=cat, source=str(self._src), rate=sr, samples=len(s_i16),
            seconds=round(len(s_i16) / sr, 3), adpcm_bytes=len(self.blob) - off,
            looped=bool(loop), loop_start=ls if loop else None,
            loop_end=le if loop else None))

    def add_drum(self, name, s_f, sr, gm_note, peak_db):
        s_i16 = to_i16_peak(s_f, peak_db)
        cap = int(DRUM_MAX_S * sr)
        if len(s_i16) > cap:
            s_i16 = s_i16[:cap]
            fade = min(int(0.05 * sr), len(s_i16) // 2)   # raised-cosine fade on the cut: no click
            for i in range(fade):
                t = (i + 1) / fade
                s_i16[-fade + i] = int(s_i16[-fade + i] * 0.5 * (1.0 + math.cos(math.pi * t)))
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

    def add_mojomills(self, folder, name, cat):
        """One single-note zone (root A3) from the pack's file #1 (lowest note, cleanest take;
        files are named *-N.wav); optional when the folder is absent."""
        import re as _re
        d = MOJOMILLS / folder
        wavs = sorted(d.glob("*.wav")) if d.is_dir() else []
        if not wavs:
            print(f"  ! mojomills {folder}: no wavs in {d} (skipped)")
            return
        def _num(p):
            m = _re.search(r"-(\d+)\.wav$", p.name)
            return int(m.group(1)) if m else 1 << 30
        p = min(wavs, key=_num)
        self._src = p
        sr, x = sio.read_any_wav(p)
        x = trim(x, sr)
        x = sio.resample(x, sr, MELLO_RATE)
        self.add_mellotron(name, x, MELLO_RATE, cat)

    def build(self, selection=None, rhythm=True, mojomills=False):
        # Mellotron (selected instruments)
        items = selection if selection is not None else MELLOTRON
        for folder, name, file, cat in items:
            self._src = DECENTRON / folder / file
            sr, x = sio.read_any_wav(self._src)
            x = trim(x, sr)
            x = sio.resample(x, sr, MELLO_RATE)
            self.add_mellotron(name, x, MELLO_RATE, cat)
        # mojomills TAPE instruments (25-31 in the editor catalog only: the firmware's default
        # 12-slot bank must not grow; the web-assets build passes mojomills=True)
        if mojomills:
            for folder, name, cat in MOJOMILLS_CATALOG:
                self.add_mojomills(folder, name, cat)
        if not rhythm:
            return
        # Drums: one PERC set, one zone per lane note (untouched)
        z0 = len(self.zones)
        for lane, note, file, dname, _short, peak in DRUM_LANES:
            self._src = CASSETTE / file
            sr, x = sio.read_any_wav(self._src)
            x = trim(x, sr)
            x = resample_hq(x, sr, DRUM_RATE)
            self.add_drum(dname, x, DRUM_RATE, note, peak)
        self.sets.append(("PERC", z0, len(self.zones) - z0))

        # Tape hiss texture sample (lofi loop) for the TEXTURE TAPE fx.
        self._src = TAPE_HISS_WAV
        sr, x = sio.read_any_wav(self._src)
        x = trim(x, sr, rel=0.01)
        x = sio.resample(x, sr, TAPE_RATE)
        # reuse mellotron packer for a looped segment
        old = (MELLO_ATTACK_S, MELLO_LOOP_S, MELLO_XFADE_S, MELLO_ONESHOT_S)
        globals()['MELLO_ATTACK_S'], globals()['MELLO_LOOP_S'], globals()['MELLO_XFADE_S'], globals()['MELLO_ONESHOT_S'] = TAPE_ATTACK_S, TAPE_LOOP_S, TAPE_XFADE_S, 99.0
        s_i16, loop = pack_mellotron(x, TAPE_RATE, force_loop=True)
        globals()['MELLO_ATTACK_S'], globals()['MELLO_LOOP_S'], globals()['MELLO_XFADE_S'], globals()['MELLO_ONESHOT_S'] = old
        ls, le = loop if loop else (len(s_i16), len(s_i16))
        off, st = self.add_adpcm(s_i16, ls)
        self.tape_zone = dict(off=off, n=len(s_i16), ls=ls, le=le, looped=bool(loop), sr=TAPE_RATE,
                              root16=60*16, pred=st[0], idx=st[1], lo=0, hi=127)
        self.zones.append(self.tape_zone)
        self.manifest["tape"] = dict(name="TAPE HISS", source=str(self._src), rate=TAPE_RATE, samples=len(s_i16),
            seconds=round(len(s_i16)/TAPE_RATE,3), adpcm_bytes=len(self.blob)-off, looped=bool(loop), loop_start=ls, loop_end=le)

    # -- output ------------------------------------------------------------

    def report(self):
        total = len(self.blob)
        n = len(self.manifest["mellotron"])
        lines = [f"Mellotron: {n} instruments @ {MELLO_RATE} Hz, "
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
        L.append(f"/* patchable instrument names: {SMP_NAME_W} bytes each, NUL padded (web editor) */")
        L.append(f"static const char SMP_SLOT_NAMES[][{SMP_NAME_W}] = {{")
        for p in self.presets:
            nm = p["name"].encode("ascii")
            if len(nm) >= SMP_NAME_W:
                raise SystemExit(f"name {p['name']!r} does not fit in {SMP_NAME_W} bytes")
            L.append(f'    "{p["name"]}",')
        L.append("};")
        L.append("static const smp_set_t SMP_SETS[] = {")
        for i, (name, s0, nz) in enumerate(self.sets):
            ne = f"SMP_SLOT_NAMES[{i}]" if i < len(self.presets) else f'"{name}"'
            L.append(f"    {{{ne}, {s0}, {nz}}},")
        L.append("};")
        L.append(f"#define SMP_NSETS {len(self.sets)}")
        L.append("")
        L.append("/* the SAMPLE engine's presets: one per Mellotron instrument (PERC is the drum track's kit) */")
        L.append("static const preset_t SMP_PRESET_TABLE[] = {")
        for i, p in enumerate(self.presets):
            # e[0] = set, e[1] = tune, e[2] = bits, e[3] = loop, e[4] = cut, e[5] = 0, e[6] = drive, e[7] = 0
            L.append(f'    {{SMP_SLOT_NAMES[{i}], {{{p["set"]}, 0, 0, 1, 127, 0, 0, 0}}, '
                     f'{{0, 127, 127, 40}}, 0, 0, FX(0, 0, 0, 18)}},')
        L.append("};")
        names = ", ".join((f"SMP_SLOT_NAMES[{i}]" if i < len(self.presets) else f'"{n}"')
                          for i, (n, _, _) in enumerate(self.sets))
        L.append("#define SMP_SET_NAMES_INIT " + names)
        L.append("static const char *const SMP_SET_NAMES[] = {" + names + "};")
        L.append("")
        L.append("/* FMtron factory bank (selected instruments). */")
        L.append("#define SMP_BANK_INIT \\")
        for i, p in enumerate(self.presets):
            comma = "," if i < len(self.presets) - 1 else ""
            L.append(f'    {{{p["cat"]}, 0, SMP_SLOT_NAMES[{i}]}}{comma} \\')
        L.append("")
        if hasattr(self, 'tape_zone'):
            # tape zone is the last zone
            L.append(f"#define SMP_TAPE_ZONE {len(self.zones)-1}u")
            tz = self.tape_zone
            L.append(f"#define SMP_TAPE_RATE {tz['sr']}u")
            L.append("")
        L.append("/* SLICE is not built in FMtron */")
        L.append("#define SLC_BREAK_INIT {0}")
        return "\n".join(L) + "\n"


# --------------------------------------------------------------------------- main

def _resolve_selection(select_arg):
    by_name = {name: ("mojomills/" + folder, name, "", cat) for folder, name, cat in MOJOMILLS_CATALOG}
    by_name.update({name: (folder, name, file, cat) for folder, name, file, cat in MELLOTRON})
    by_folder = {folder.lower(): (folder, name, file, cat) for folder, name, file, cat in MELLOTRON}
    by_folder.update({folder.lower(): ("mojomills/" + folder, name, "", cat)
                      for folder, name, cat in MOJOMILLS_CATALOG})
    if not select_arg or select_arg == "default":
        names = DEFAULT_SELECT + [n for _, n, _ in MOJOMILLS_CATALOG][:0]  # mojomills are catalog-only (added in build)
    elif select_arg == "all":
        return list(MELLOTRON)
    else:
        names = [s.strip() for s in select_arg.split(",") if s.strip()]
    out = []
    for n in names:
        if n in by_name:
            out.append(by_name[n])
        elif n.lower() in by_folder:
            out.append(by_folder[n.lower()])
        elif n.isdigit():
            i = int(n)
            if 0 <= i < len(MELLOTRON):
                out.append(MELLOTRON[i])
            elif 1 <= i <= len(MELLOTRON):
                out.append(MELLOTRON[i - 1])
            else:
                raise SystemExit(f"unknown instrument index: {n}")
        else:
            # try case-insensitive name match
            m = {k.upper(): v for k, v in by_name.items()}
            if n.upper() in m:
                out.append(m[n.upper()])
            else:
                raise SystemExit(f"unknown instrument: {n}")
    return out


def main():
    ap = argparse.ArgumentParser(description="Build the FMtron sample bank")
    ap.add_argument("--header", type=Path, help="write the firmware header here")
    ap.add_argument("--manifest", type=Path, help="write a JSON provenance manifest here")
    ap.add_argument("--web-assets", type=Path,
                    help="write every instrument's patchable ADPCM asset (the web editor's catalog) here")
    ap.add_argument("--json", action="store_true", help="print the manifest as JSON")
    ap.add_argument("--select", default="default",
                    help="comma-separated instrument names/indices, 'default' (12), or 'all' (24)")
    ap.add_argument("--list", action="store_true", help="list available instruments and exit")
    args = ap.parse_args()

    if args.list:
        for i, (folder, name, _file, _cat) in enumerate(MELLOTRON):
            mark = "*" if name in DEFAULT_SELECT else " "
            print(f" {mark} {i:2d}  {name:12}  ({folder})")
        for j, (folder, name, _cat) in enumerate(MOJOMILLS_CATALOG):
            print(f"    {24 + j:2d}  {name:12}  (mojomills/{folder})")
        return 0

    selection = _resolve_selection(args.select)

    missing = []
    for folder, _, file, _cat in selection:
        if not file:
            continue          # mojomills options are handled inside build() (optional)
        p = DECENTRON / folder / file
        if not p.exists():
            missing.append(str(p))
    for _, _, file, _, _, _ in DRUM_LANES:
        p = CASSETTE / file
        if not p.exists():
            missing.append(str(p))
    if not TAPE_HISS_WAV.exists():
        missing.append(str(TAPE_HISS_WAV))
    if missing:
        print("missing source samples:", file=sys.stderr)
        for m in missing:
            print("  " + m, file=sys.stderr)
        return 2

    bank = Bank()
    bank.build(selection)
    bank.manifest["selection"] = [name for _, name, _, _ in selection]
    bank.manifest["rate_hz"] = MELLO_RATE

    if args.header:
        args.header.parent.mkdir(parents=True, exist_ok=True)
        args.header.write_text(bank.header())
        print(f"wrote {args.header}")
    if args.manifest:
        args.manifest.parent.mkdir(parents=True, exist_ok=True)
        args.manifest.write_text(json.dumps(bank.manifest, indent=2) + "\n")
        print(f"wrote {args.manifest}")
    if args.web_assets:
        # Every instrument, packed exactly as the firmware's slots are: the editor patches
        # a 12-slot base image (name + zone state + these bytes) before flashing it.
        allb = Bank()
        allb.build(list(MELLOTRON), rhythm=False, mojomills=True)   # full 30-instrument editor catalog
        assets = []
        for i, p in enumerate(allb.presets):
            z = allb.zones[i]
            nb = (z["n"] + 1) // 2
            blob = bytes(allb.blob[z["off"]:z["off"] + nb])
            assets.append(dict(name=p["name"], cat=p["cat"], pred=z["pred"], idx=z["idx"],
                               bytes=len(blob), adpcm=base64.b64encode(blob).decode("ascii")))
        meta = dict(name_w=SMP_NAME_W, rate_hz=MELLO_RATE,
                    default=[p["name"] for p in bank.presets], instruments=assets)
        args.web_assets.parent.mkdir(parents=True, exist_ok=True)
        args.web_assets.write_text(json.dumps(meta, separators=(",", ":")) + "\n")
        print(f"wrote {args.web_assets} ({len(assets)} instruments)")
    if args.json:
        print(json.dumps(bank.manifest, indent=2))
    else:
        print(bank.report())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
