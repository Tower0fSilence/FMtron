#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 FMtron contributors
"""Build the FMtron sample bank: the CC0 instrument catalog (125) + CC0 drum kits.

This replaces tools/gen_samples.py for the FMtron build. It writes the same
`felucca_samples.h` interface that firmware/src/eng_sample.c includes:

    SMP_DATA[]        IMA ADPCM (4 bit) payload
    SMP_ZONES[]       smp_zone_t zones
    SMP_SETS[]        smp_set_t sets ("PERC" is the drum track's sampled kit)
    SMP_NSETS
    SMP_PRESET_TABLE  the SAMPLE engine's preset list (Mellotron only)
    SMP_SET_NAMES_INIT  (macro into the firmware's name table)
    SLC_BREAK_INIT    ({} - SLICE is not built in FMtron)

Sources (override the root with FMTRON_CC0; see CLEARED_BANKS.md -- every source
is CC0-1.0: Versilian's VSCO 2 CE and VCSL, sparse checkouts under the root):

    VSCO-2-CE/<...>/<articulation>/   sustain samples, note in the file name
    VCSL/<...>/<articulation>/        sustain samples, note in the file name

One note per instrument is picked (nearest A3, best velocity) by pick_note_file();
the drum lanes name their files explicitly.

Each Mellotron sample is trimmed to its attack + a loopable sustain, resampled
to MELLO_RATE, level-matched by RMS. Pitch: file-name notes are corrected per
library/instrument (PITCH_OFF/FINE_CENTS, measured -- see tools/audit_instruments.py);
the zone root is the picked file's true pitch. Loops: the loop source offset is
searched (wrap/junction waveform coherence + envelope flatness, conservative gate
vs the plain continuous assembly); attack->loop and loop-end->loop-start splices
are 30 ms equal-power morphs into the loop head's natural predecessor segment,
ending on its exact final sample, so the wrap step is the natural waveform step
(no click, no sustained mid-fade duck). The drum kit is one-shot at DRUM_RATE.

Run with no arguments to print the size report; pass --header PATH to write the
firmware header and --manifest PATH to write a JSON provenance manifest.
"""
import argparse
import base64
import json
import math
import os
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sampleio as sio  # noqa: E402

# --------------------------------------------------------------------------- sources

CC0 = Path(os.environ.get("FMTRON_CC0", r"C:\Users\User\cc0-sources"))
VS = "VSCO-2-CE"
VC = "VCSL"

_VEL_PREF = ("_vl2_", "_v2_", "_mf", "_vl3_", "_v3_", "_vl1_", "_v1_", "_f1", "_v4_", "_vl4_")


def _vel_rank(name):
    n = name.lower()
    for i, tok in enumerate(_VEL_PREF):
        if tok in n:
            return i
    return 99


def _note_any(stem):
    """Note number from a file name, uppercase (sampleio) or lowercase (Karoryfer-style names)."""
    n = sio.note_from_name(stem, -1)
    if n >= 0:
        return n
    m = re.search(r"(?<![A-Za-z])([a-g])([#b]?)(-?\d)(?!\d)", stem)
    if not m:
        return -1
    pc = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}[m.group(1)]
    pc += 1 if m.group(2) == "#" else -1 if m.group(2) == "b" else 0
    return max(0, min(127, (int(m.group(3)) + 1) * 12 + pc))


PITCH_OFF = {  # measured per instrument (tools/audit_instruments.py): total semitone correction
    "XYLOPHONE": 12, "TX81Z": 24, "VIBES": 12, "PIZZ SOLO": 0, "HARP": 0, "CONC HARP": 0,
    "STEINWAY": 0, "SOLO VLN": 0, "DRAWBAR": -12, "ACCORDION": -12, "DJEMBE": -6,
    "CONCH": 4, "SHO": -1, "DUDUK": 1,
}
# measured fine tuning of the picked file (cents added to the claimed root; root16 is in
# 1/16 semitones, so this is exact to ~6c). Only confident (|err| > 50c, conf >= 0.6) picks
# whose error is not an octave-convention issue. Applied to the root only, never to picking.
FINE_CENTS = {"TREM BASS": -89, "KALIMBA TZ": 66}


def _lib_off(rel, name):
    """Filename-octave convention correction (semitones to add to the parsed note).
    VSCO 2 CE + VCSL (Versilian) name files in Yamaha numbering (their A3 sounds A4): +12.
    Karoryfer winds (Bear Sax, War Tuba, Weresax) share it; the AliExpress erhu names an
    octave above sounding: -12. Everything else (FreePats, our extra/ singles): as named (+0).
    Per-instrument measured exceptions (PITCH_OFF) win. Verified by measurement
    (tools/audit_instruments.py, 2026-12-15)."""
    if name in PITCH_OFF:
        return PITCH_OFF[name]
    if rel.startswith("VSCO-2-CE/") or rel.startswith("VCSL/"):
        return 12
    if name in ("BARI SAX", "WAR TUBA", "ALTO SAX"):
        return 12
    if name == "ERHU":
        return -12
    return 0


def pick_note_file(dirpath, target=57, exclude=(), include="", off=0):
    """The sustain sample nearest `target` (MIDI, after the _lib_off correction) under dirpath
    (recursive), best velocity preferred."""
    best = None
    for p in dirpath.rglob("*.wav"):
        if include and include not in p.name:
            continue
        if any(x in p.name for x in exclude):
            continue
        note = _note_any(p.stem)
        if note >= 0:
            note += off
        if note < 0:
            continue
        key = (abs(note - target), _vel_rank(p.name), str(p))
        if best is None or key < best[0]:
            best = (key, p)
    if best is None:
        # No note-named samples (a single drone/texture recording): take the longest match.
        cands = [p for p in dirpath.rglob("*.wav")
                 if (not include or include in p.name) and not any(x in p.name for x in exclude)]
        if not cands:
            raise FileNotFoundError(f"no wav under {dirpath} (exclude={exclude}, include={include!r})")
        return max(cands, key=lambda p: (p.stat().st_size, str(p)))   # size, then path: deterministic on ties
    return best[1]

# (source folder under CC0, short name for the FM-1 UI, bank category, file-name exclude)
# All CC0-1.0 (Versilian VSCO 2 CE / VCSL). The picked note is the one nearest A3 (57).
MELLOTRON = [
    (f"{VS}/Woodwinds/Flute/susvib", "FLUTE", "BK_LEAD", "", ""),
    (f"{VS}/Woodwinds/Oboe/Sus", "OBOE", "BK_LEAD", "", ""),
    (f"{VS}/Woodwinds/Clarinet/susLong", "CLARINET", "BK_LEAD", "", ""),
    (f"{VS}/Woodwinds/Bassoon/sus", "BASSOON", "BK_BASS", "", ""),
    (f"{VS}/Woodwinds/Piccolo/Sus", "PICCOLO", "BK_LEAD", "", ""),
    (f"{VS}/Strings/Violin Section/susVib", "VIOLINS", "BK_PAD", "", ""),
    (f"{VS}/Strings/Viola Section/susvib", "VIOLAS", "BK_PAD", "", ""),
    (f"{VS}/Strings/Cello Section/susvib", "CELLOS", "BK_BASS", "", ""),
    (f"{VS}/Strings/Solo Violin/Arco Vib", "SOLO VLN", "BK_PAD", "", ""),
    (f"{VS}/Strings/Solo Contrabass/SusVib", "BASS", "BK_BASS", "", ""),
    (f"{VS}/Brass/F Horn/sus", "HORN", "BK_STAB", "", ""),
    (f"{VS}/Brass/Trumpet/sus", "TRUMPET", "BK_LEAD", "", ""),
    (f"{VS}/Brass/Tenor Trombone/sus", "TROMBONE", "BK_STAB", "", ""),
    (f"{VS}/Brass/Tuba/sus", "TUBA", "BK_BASS", "", ""),
    (f"{VS}/Strings/Harp", "HARP", "BK_PLUCK", "", ""),
    (f"{VS}/Percussion/Glock", "GLOCK", "BK_PLUCK", "", ""),
    (f"{VS}/Percussion/Marimba", "MARIMBA", "BK_PLUCK", "", ""),
    (f"{VC}/Aerophones/Reed Aerophones/Tenor Saxophone/Vibrato", "TENOR SAX", "BK_LEAD", "", ""),
    (f"{VC}/Aerophones/Edge-blown Aerophones/Baroque Alto Recorder/Sustain", "RECORDER", "BK_LEAD", "", ""),
    (f"{VC}/Aerophones/Edge-blown Aerophones/Pipe Organ/Loud", "ORGAN", "BK_ORGAN", "", ""),
    (f"{VC}/Chordophones/Zithers/Upright Piano, Yamaha", "PIANO", "BK_KEYS", "_Rel_", ""),
    (f"{VC}/Chordophones/Zithers/Psaltery, Bowed and Plucked/LongBow", "PSALTERY", "BK_PAD", "", ""),
    (f"{VC}/Idiophones/Friction Idiophones/Wine Glasses/Sustains/Slow", "GLASSES", "BK_PAD", "", ""),
    (f"{VC}/Idiophones/Plucked Idiophones/Kalimba, Kenya", "KALIMBA", "BK_PLUCK", "", ""),
    # every other instrument in the downloaded CC0 trees (same pick: nearest A3, best velocity)
    (f"{VS}/Strings/Violin Section/Pizz", "PIZZ VLN", "BK_PLUCK", "", ""),
    (f"{VS}/Strings/Viola Section/pizz", "PIZZ VLA", "BK_PLUCK", "", ""),
    (f"{VS}/Strings/Cello Section/pizzT", "PIZZ CEL", "BK_PLUCK", "", ""),
    (f"{VS}/Strings/Solo Violin/Pizz", "PIZZ SOLO", "BK_PLUCK", "", ""),
    (f"{VS}/Strings/Solo Contrabass/Pizz", "PIZZ BASS", "BK_PLUCK", "", ""),
    (f"{VS}/Strings/Violin Section/Trem", "TREM VLN", "BK_PAD", "", ""),
    (f"{VS}/Brass/Trumpet/harmonM-sus", "MUTE TPT", "BK_STAB", "", ""),
    (f"{VS}/Brass/OldTrombone/Sustain", "OLD TBN", "BK_STAB", "", ""),
    (f"{VS}/Percussion/Xylo", "XYLO", "BK_PLUCK", "", ""),
    (f"{VS}/Percussion", "TUB BELLS", "BK_PLUCK", "", "TB_hit"),
    (f"{VC}/Aerophones/Reed Aerophones/Saxello/Non-Vibrato", "SAXELLO", "BK_LEAD", "", ""),
    (f"{VC}/Aerophones/Edge-blown Aerophones/Baroque Soprano Recorder/Sustain", "SOP REC", "BK_LEAD", "", ""),
    (f"{VC}/Aerophones/Edge-blown Aerophones/Baroque Tenor Recorder/Sustain", "TEN REC", "BK_LEAD", "", ""),
    (f"{VC}/Aerophones/Edge-blown Aerophones/Baroque Bass Recorder/Sustain", "BASS REC", "BK_LEAD", "", ""),
    (f"{VC}/Aerophones/Edge-blown Aerophones/Ocarina, Typical/Sustains", "OCARINA", "BK_LEAD", "", ""),
    (f"{VC}/Aerophones/Edge-blown Aerophones/Ocarina, Small/Sustain", "OCARINA S", "BK_LEAD", "", ""),
    (f"{VC}/Aerophones/Edge-blown Aerophones/Renaissance Organ/Full", "REN ORGAN", "BK_ORGAN", "", ""),
    (f"{VC}/Aerophones/Free Aerophones/Harmonica-Hohner-Special20-C", "HARMONICA", "BK_LEAD", "_rel_", ""),
    (f"{VC}/Aerophones/Free Aerophones/Harmonica-Hohner-Special20-F", "HARMONICA F", "BK_LEAD", "_rel_", ""),
    (f"{VC}/Aerophones/Free Aerophones/Harmonica-Hohner-Super64", "SUPER 64", "BK_LEAD", "_rel_", ""),
    (f"{VC}/Chordophones/Composite Chordophones/Concert Harp", "CONC HARP", "BK_PLUCK", "", ""),
    (f"{VC}/Chordophones/Composite Chordophones/Folk Harp", "FOLK HARP", "BK_PLUCK", "", ""),
    (f"{VC}/Chordophones/Composite Chordophones/Strumstick/Finger", "STRUMSTICK", "BK_PLUCK", "", ""),
    # extra/ holds single-recording CC0 sources fetched individually (see CLEARED_BANKS.md):
    # Freesound CC0 previews, VCSL raw files, OpenGameArt (theremin) -- decoded to wav there.
    ("extra/didgeridoo", "DIDGERIDOO", "BK_PAD", "", "Sus"),
    ("extra/vibraphone-bowed", "VIBES", "BK_PLUCK", "", ""),
    ("extra/harmonium", "HARMONIUM", "BK_ORGAN", "", ""),
    ("extra/singing-bowl", "BOWL", "BK_PLUCK", "", ""),
    ("extra/bullroarer", "BULLROARER", "BK_FX", "", ""),
    ("extra/duduk", "DUDUK", "BK_LEAD", "", ""),
    ("extra/choir", "CHOIR", "BK_PAD", "", ""),
    ("extra/shakuhachi", "SHAKUHACHI", "BK_LEAD", "", ""),
    ("extra/theremin-pick", "THEREMIN", "BK_LEAD", "", ""),
    ("extra/ebow-guitar", "EBOW GTR", "BK_LEAD", "", ""),
    # FreePats banks (CC0, downloaded as release 7z): ukulele / hang / button accordion / bagpipe
    ("extra/ukulele", "UKULELE", "BK_PLUCK", "", ""),
    ("extra/hang-full", "HANG", "BK_PLUCK", "", ""),
    ("extra/accordion", "ACCORDION", "BK_KEYS", "", ""),
    ("extra/bagpipe", "BAGPIPE", "BK_LEAD", "", ""),
    # Karoryfer CC0 libraries (release zips under extra/zips, unzipped under extra/):
    ("extra/bear-sax/Bear_Sax/Samples", "BARI SAX", "BK_LEAD", "", "looped"),
    ("extra/erhu/Samples/sus", "ERHU", "BK_LEAD", "", ""),
    # second extra/ batch: Karoryfer War Tuba, FreePats drawbar organ + FSBS distorted guitar,
    # VCSL ocean drum, and single-recording CC0 finds (whirly tube, tanpura, conch, sho slice, djembe)
    ("extra/war-tuba/War_tuba/Samples", "WAR TUBA", "BK_BASS", "", "_ss_"),
    ("extra/dist-guitar", "DIST GTR", "BK_KEYS", "", ""),
    ("extra/drawbar", "DRAWBAR", "BK_ORGAN", "", ""),
    ("extra/ocean-drum", "OCEAN", "BK_PAD", "", "Sus"),
    ("extra/whirly", "WHIRLY", "BK_FX", "", ""),
    ("extra/tanpura", "TANPURA", "BK_PLUCK", "", ""),
    ("extra/conch", "CONCH", "BK_STAB", "", ""),
    ("extra/sho", "SHO", "BK_PAD", "", ""),
    ("extra/djembe", "DJEMBE", "BK_PLUCK", "", ""),
    # VSCO articulations as their own tapes (all already on disk):
    (f"{VS}/Strings/Cello Section/trem", "TREM CEL", "BK_PAD", "", ""),
    (f"{VS}/Strings/Viola Section/trem", "TREM VLA", "BK_PAD", "", ""),
    (f"{VS}/Strings/Solo Contrabass/Trem", "TREM BASS", "BK_PAD", "", ""),
    (f"{VS}/Strings/Solo Violin/Trem", "SOLO TREM", "BK_PAD", "", ""),
    (f"{VS}/Brass/F Horn/mute", "HORN MUTE", "BK_STAB", "", ""),
    (f"{VS}/Brass/Tenor Trombone/vib", "TBN VIB", "BK_STAB", "", ""),
    (f"{VS}/Brass/OldTrombone/Buzz", "TBN BUZZ", "BK_STAB", "", ""),
    (f"{VS}/Percussion/Timpani", "TIMP ROLL", "BK_PLUCK", "", ""),
    # the rest of the downloaded VCSL tree (struck/plucked idiophones, zithers, electrophones):
    (f"{VC}/Idiophones/Struck Idiophones/Agogo Bells", "AGOGO", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Balafon", "BALAFON", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Bell Tree", "BELL TREE", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Brake Drum", "BRAKE DRUM", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Cabasa", "CABASA", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Cajon", "CAJON", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Claps", "CLAPS", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Clash Cymbals 2", "CLASH", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Claves", "CLAVES", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Cowbells", "COWBELL", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Finger Cymbals", "FINGER CYM", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Flexatone", "FLEXATONE", "BK_FX", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Glockenspiel", "GLOCK 2", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Gong 1", "GONG", "BK_PLUCK", "", ""),
    ("extra/gong2", "GONG 2", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Guiro", "GUIRO", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Hand Bells, Nepalese", "HANDBELLS", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Hand Chimes", "HANDCHIME", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Marimba", "MARIMBA 2", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Mark Trees", "MARK TREE", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Ratchet", "RATCHET", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Shaker, Small", "SHAKER", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Slapstick", "SLAPSTICK", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Sleigh Bells", "SLEIGH", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Suspended Cymbal 1", "SUS CYM", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Tambourine 2", "TAMBOURINE", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Triangles", "TRIANGLE", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Tubular Bells 1", "TUB BELLS 2", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Tubular Glockenspiel", "TUB GLOCK", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Vibraslap", "VIBRASLAP", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Xylophone", "XYLO 2", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Anvil", "ANVIL", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Plucked Idiophones/Kalimba, Tanzania", "KALIMBA TZ", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Plucked Idiophones/Mbira Mavembe (Gandanga), Zimbabwe, Low G", "MBIRA G", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Plucked Idiophones/Mbira dzaVadzimu Nyamaropa, Zimbabwe, Low B", "MBIRA B", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Plucked Idiophones/Nyunga Nyunga, Mozambique, Low F", "NYUNGA", "BK_PLUCK", "", ""),
    (f"{VC}/Chordophones/Zithers/Dan Tranh", "DAN TRANH", "BK_PLUCK", "", ""),
    (f"{VC}/Chordophones/Zithers/Harpsichord, French", "HARPSICHORD", "BK_KEYS", "_Rel_", ""),
    (f"{VC}/Chordophones/Zithers/Grand Piano, Steinway B", "STEINWAY", "BK_KEYS", "_Rel_", ""),
    (f"{VC}/Chordophones/Zithers/Upright Piano, Knight", "KNIGHT", "BK_KEYS", "_Rel_", ""),
    (f"{VC}/Electrophones/TX81Z/Clavisynth", "TX81Z", "BK_KEYS", "", ""),
    ("extra/ergo/Ergo_EUB/ergo/arco", "BOWED BASS", "BK_BASS", "", "_mf"),
    ("extra/weresax/Weresax/Samples/alto", "ALTO SAX", "BK_LEAD", "", ""),
    ("extra/tubular-bells-fp", "TUBULAR", "BK_PLUCK", "", ""),
    ("extra/xylophone-fp", "XYLOPHONE", "BK_PLUCK", "", ""),
]

# Default 12-instrument selection (high-quality build). Pick by name with --select.
DEFAULT_SELECT = [
    "FLUTE", "VIOLINS", "CELLOS", "OBOE", "CLARINET", "BASSOON",
    "HORN", "TRUMPET", "ORGAN", "HARP", "TENOR SAX", "PIANO",
]

# The 16 drum lanes, in the drum grid's order. (lane, GM note used by drums.c
# LANE_NOTE, source file under CC0, UI name, 5-char short name, one-shot peak target dBFS)
# All CC0-1.0 (VSCO 2 CE percussion / VCSL struck membranophones + hi-hat).
DRUM_LANES = [
    (0, 36, f"{VC}/Membranophones/Struck Membranophones/Bass Drum 1/BDrumNew_hit_v3_rr1_Sum.wav", "KICK", "kick", -1.0),
    (1, 35, f"{VC}/Membranophones/Struck Membranophones/Bass Drum 2/bassdrum_hit_mf1.wav", "KICK 2", "kick2", -1.0),
    (2, 38, f"{VS}/Percussion/Snare2-HitSN_v3_rr1_Sum.wav", "SNARE", "snare", -1.0),
    (3, 39, f"{VS}/Percussion/Snare2-taps_v2_rr1_Sum.wav", "FLAM", "flam", -2.0),
    (4, 42, f"{VC}/Idiophones/Struck Idiophones/Hi-Hat Cymbal/HiHat_Close_rr1_Mid.wav", "HAT", "hat", -9.0),
    (5, 46, f"{VC}/Idiophones/Struck Idiophones/Hi-Hat Cymbal/HiHat_HitO_rr1_Mid.wav", "OPEN HAT", "open", -9.0),
    (6, 44, f"{VS}/Percussion/Snare2-rollSN_v3_rr1_Sum.wav", "SNR LONG", "snrlg", -3.0),
    (7, 37, f"{VS}/Percussion/Claves1_Hit_v2_rr1_Sum.wav", "RIM", "rim", -4.0),
    (8, 40, f"{VS}/Percussion/Snare2-taps_v1_rr1_Sum.wav", "SNR SHT", "snrsht", -3.0),
    (9, 43, f"{VC}/Membranophones/Struck Membranophones/Tom 1/Stick/TomH_HitS_v3_rr1_Mid.wav", "TOM 1", "tom 1", -4.0),
    (10, 48, f"{VC}/Membranophones/Struck Membranophones/Tom 2/Stick/TomL_HitS_v3_rr1_Mid.wav", "TOM 2", "tom 2", -4.0),
    (11, 49, f"{VS}/Percussion/cymbal-crash1_mf_rr1.wav", "CRASH", "crash", -7.0),
    (12, 51, f"{VS}/Percussion/susCymb1-hit_f_rr1.wav", "RIDE", "ride", -9.0),
    (13, 70, f"{VS}/Percussion/susCymb1-hit-bell_mf.wav", "RIDE EDGE", "rdgedge", -9.0),
    (14, 63, f"{VS}/Percussion/cymbal-crashshort_v1.wav", "SPLASH", "splash", -7.0),
    (15, 56, f"{VS}/Percussion/cymbal-crash1_ff_rr1.wav", "CRASH 2", "crash2", -7.0),
]

# The other rhythm sections (same lane/GM order). The firmware bank carries ONE kit (the editor
# patches the chosen kit over the base PERC set; every lane is a uniform 2800 B, see drum_pcm).
KIT_ETHNIC = [  # world hand percussion: frame drum / darbuka / conga / bongos / guiro / woodblock
    (0, 36, f"{VC}/Membranophones/Struck Membranophones/Frame Drum/HDrumL_Hit_v3_rr1_Sum.wav", "KICK", "kick", -1.0),
    (1, 35, f"{VC}/Membranophones/Struck Membranophones/Darbuka/Darbuka_5_hit_vl2_rr1.wav", "KICK 2", "kick2", -2.0),
    (2, 38, f"{VC}/Membranophones/Struck Membranophones/Darbuka/Darbuka_1_hit_vl2_rr1.wav", "SNARE", "snare", -1.0),
    (3, 39, f"{VC}/Membranophones/Struck Membranophones/Conga/Conga_HitN_v2_rr1_Sum.wav", "FLAM", "flam", -2.0),
    (4, 42, f"{VS}/Percussion/Guiro-Hit_v1_rr1_Sum.wav", "HAT", "hat", -9.0),
    (5, 46, f"{VS}/Percussion/Guiro-Slow_v1_Sum.wav", "OPEN HAT", "open", -9.0),
    (6, 44, f"{VC}/Membranophones/Struck Membranophones/Frame Drum/HDrumL_Hand_rr1_Sum.wav", "SNR LONG", "snrlg", -3.0),
    (7, 37, f"{VS}/Percussion/Claves1_Hit_v2_rr1_Sum.wav", "RIM", "rim", -4.0),
    (8, 40, f"{VC}/Idiophones/Struck Idiophones/Woodblock/wood_click3_vl2.wav", "SNR SHT", "snrsht", -4.0),
    (9, 43, f"{VC}/Membranophones/Struck Membranophones/Bongos/BongoH_Hit1_v2_rr1_Mid.wav", "TOM 1", "tom 1", -4.0),
    (10, 48, f"{VC}/Membranophones/Struck Membranophones/Bongos/BongoL_Hit1_v2_rr1_Mid.wav", "TOM 2", "tom 2", -4.0),
    (11, 49, f"{VC}/Idiophones/Struck Idiophones/Clash Cymbals 1/cymbal_crash1_mf1.wav", "CRASH", "crash", -7.0),
    (12, 51, f"{VS}/Percussion/susCymb1-bow-1.wav", "RIDE", "ride", -9.0),
    (13, 70, f"{VS}/Percussion/susCymb1-hit-bell_mf.wav", "RIDE EDGE", "rdgedge", -9.0),
    (14, 63, f"{VC}/Idiophones/Struck Idiophones/Tambourine 1/Tamb1_Hit_v2_rr1_Mid.wav", "SPLASH", "splash", -7.0),
    (15, 56, f"{VS}/Percussion/gongHit_mf.wav", "CRASH 2", "crash2", -7.0),
]
KIT_ORCHESTRAL = [  # concert percussion: timpani / bass drum / snare / triangles / suspended cymbal / gong
    (0, 36, f"{VS}/Percussion/BDrumNewhit_v3_rr1_Sum.wav", "KICK", "kick", -1.0),
    (1, 35, f"{VS}/Percussion/bassdrum_rub2_v1.wav", "KICK 2", "kick2", -3.0),
    (2, 38, f"{VC}/Membranophones/Struck Membranophones/Snare Drum, Modern 1/Snare2_HitNS_v2_rr1_Mid.wav", "SNARE", "snare", -1.0),
    (3, 39, f"{VS}/Percussion/Snare2-taps_v2_rr1_Sum.wav", "FLAM", "flam", -2.0),
    (4, 42, f"{VS}/Percussion/Triangle3-HitM_v2_rr1_Sum.wav", "HAT", "hat", -9.0),
    (5, 46, f"{VS}/Percussion/susCymb1-cresc-Median_v1.wav", "OPEN HAT", "open", -9.0),
    (6, 44, f"{VS}/Percussion/Snare2-rollSN_v3_rr1_Sum.wav", "SNR LONG", "snrlg", -3.0),
    (7, 37, f"{VS}/Percussion/Claves1_Hit_v3_rr1_Sum.wav", "RIM", "rim", -4.0),
    (8, 40, f"{VS}/Percussion/Snare2-taps_v1_rr1_Sum.wav", "SNR SHT", "snrsht", -3.0),
    (9, 43, f"{VC}/Membranophones/Struck Membranophones/Timpani 1/Hit/Timpani1_Hit_v2_rr1_Sum.wav", "TOM 1", "tom 1", -4.0),
    (10, 48, f"{VC}/Membranophones/Struck Membranophones/Timpani 2/Hit/Timpani1A_hit_v2_rr1_main.wav", "TOM 2", "tom 2", -4.0),
    (11, 49, f"{VS}/Percussion/cymbal-crash1_mf_rr1.wav", "CRASH", "crash", -7.0),
    (12, 51, f"{VS}/Percussion/susCymb1-bow-2.wav", "RIDE", "ride", -9.0),
    (13, 70, f"{VS}/Percussion/susCymb1-hitstick_f_rr1.wav", "RIDE EDGE", "rdgedge", -9.0),
    (14, 63, f"{VS}/Percussion/Triangle6-Hit_v2_rr1_Sum.wav", "SPLASH", "splash", -7.0),
    (15, 56, f"{VS}/Percussion/gongHit_fff.wav", "CRASH 2", "crash2", -7.0),
]
KIT_FOUND = [  # found / metal: brake drum / anvil / log drum / ratchet / sleighbells / bell tree / gong scrape
    (0, 36, f"{VS}/Percussion/BrakeDrum1_Hammer_v2_Sum.wav", "KICK", "kick", -1.0),
    (1, 35, f"{VS}/Percussion/LogDrumLo_MedM_v2_rr1_Sum.wav", "KICK 2", "kick2", -2.0),
    (2, 38, f"{VS}/Percussion/Anvil_Hit1_v2_Sum.wav", "SNARE", "snare", -1.0),
    (3, 39, f"{VS}/Percussion/BrakeDrum1_Hammer_v3_Sum.wav", "FLAM", "flam", -2.0),
    (4, 42, f"{VS}/Percussion/Ratchet1-Fast_v1_rr1_Sum.wav", "HAT", "hat", -9.0),
    (5, 46, f"{VS}/Percussion/Ratchet1-Crank_v1_rr1_Sum.wav", "OPEN HAT", "open", -9.0),
    (6, 44, f"{VS}/Percussion/Sleighbells_Hit_v1_rr1_Mid.wav", "SNR LONG", "snrlg", -3.0),
    (7, 37, f"{VS}/Percussion/Claves1_Hit_v3_rr1_Sum.wav", "RIM", "rim", -4.0),
    (8, 40, f"{VS}/Percussion/Cowbell1_Hit_v2_rr1_Sum.wav", "SNR SHT", "snrsht", -4.0),
    (9, 43, f"{VS}/Percussion/LogDrumHi_MedM_v2_rr1_Sum.wav", "TOM 1", "tom 1", -4.0),
    (10, 48, f"{VS}/Percussion/LogDrumLo_MedM_v3_rr1_Sum.wav", "TOM 2", "tom 2", -4.0),
    (11, 49, f"{VC}/Idiophones/Struck Idiophones/Clash Cymbals 1/cymbal_crash1_ff2.wav", "CRASH", "crash", -7.0),
    (12, 51, f"{VS}/Percussion/BellTree_Stroke1_v1_Sum.wav", "RIDE", "ride", -9.0),
    (13, 70, f"{VS}/Percussion/Triangle6-HitFM_v2_rr1_Sum.wav", "RIDE EDGE", "rdgedge", -9.0),
    (14, 63, f"{VS}/Percussion/Sleighbells_Hit_v1_rr2_Mid.wav", "SPLASH", "splash", -7.0),
    (15, 56, f"{VS}/Percussion/gongscrape_mf.wav", "CRASH 2", "crash2", -7.0),
]
KIT_GHANA = [  # Karoryfer Gogodze Phu Vol I: Ghanaian bobobo drums (bass / tenor / treble skins)
    (0, 36, "extra/gogodze1/Gogodze_Phu_vol_I/Samples/bobobo/bobobo_bass_vl3_rr1.wav", "KICK", "kick", -1.0),
    (1, 35, "extra/gogodze1/Gogodze_Phu_vol_I/Samples/bobobo/bobobo_bass_vl2_rr1.wav", "KICK 2", "kick2", -2.0),
    (2, 38, "extra/gogodze1/Gogodze_Phu_vol_I/Samples/bobobo/bobobo_tenor_s_vl3_rr1.wav", "SNARE", "snare", -1.0),
    (3, 39, "extra/gogodze1/Gogodze_Phu_vol_I/Samples/bobobo/bobobo_tenor_s_vl2_rr1.wav", "FLAM", "flam", -2.0),
    (4, 42, "extra/gogodze1/Gogodze_Phu_vol_I/Samples/bobobo/bobobo_treble_s_vl2_rr1.wav", "HAT", "hat", -9.0),
    (5, 46, "extra/gogodze1/Gogodze_Phu_vol_I/Samples/bobobo/bobobo_tenor_l_vl2_rr1.wav", "OPEN HAT", "open", -9.0),
    (6, 44, "extra/gogodze1/Gogodze_Phu_vol_I/Samples/bobobo/bobobo_tenor_l_vl3_rr1.wav", "SNR LONG", "snrlg", -3.0),
    (7, 37, "extra/gogodze1/Gogodze_Phu_vol_I/Samples/bobobo/bobobo_treble_s_vl1_rr1.wav", "RIM", "rim", -4.0),
    (8, 40, "extra/gogodze1/Gogodze_Phu_vol_I/Samples/bobobo/bobobo_treble_s_vl3_rr1.wav", "SNR SHT", "snrsht", -3.0),
    (9, 43, "extra/gogodze1/Gogodze_Phu_vol_I/Samples/bobobo/bobobo_tenor_l_vl3_rr2.wav", "TOM 1", "tom 1", -4.0),
    (10, 48, "extra/gogodze1/Gogodze_Phu_vol_I/Samples/bobobo/bobobo_bass_vl3_rr2.wav", "TOM 2", "tom 2", -4.0),
    (11, 49, "extra/gogodze1/Gogodze_Phu_vol_I/Samples/bobobo/bobobo_treble_l_vl3_rr1.wav", "CRASH", "crash", -7.0),
    (12, 51, "extra/gogodze1/Gogodze_Phu_vol_I/Samples/bobobo/bobobo_treble_l_vl2_rr1.wav", "RIDE", "ride", -9.0),
    (13, 70, "extra/gogodze1/Gogodze_Phu_vol_I/Samples/bobobo/bobobo_treble_s_vl3_rr2.wav", "RIDE EDGE", "rdgedge", -9.0),
    (14, 63, "extra/gogodze1/Gogodze_Phu_vol_I/Samples/bobobo/bobobo_treble_s_vl1_rr2.wav", "SPLASH", "splash", -7.0),
    (15, 56, "extra/gogodze1/Gogodze_Phu_vol_I/Samples/bobobo/bobobo_bass_vl2_rr2.wav", "CRASH 2", "crash2", -7.0),
]
KIT_RUSTY = [  # Karoryfer Big Rusty Drums (1980s Polish kit): the 16 lane picks, decoded to extra/rusty-lanes/
    (0, 36, "extra/rusty-lanes/lane00.wav", "KICK", "kick", -1.0),
    (1, 35, "extra/rusty-lanes/lane01.wav", "KICK 2", "kick2", -1.0),
    (2, 38, "extra/rusty-lanes/lane02.wav", "SNARE", "snare", -1.0),
    (3, 39, "extra/rusty-lanes/lane03.wav", "FLAM", "flam", -2.0),
    (4, 42, "extra/rusty-lanes/lane04.wav", "HAT", "hat", -9.0),
    (5, 46, "extra/rusty-lanes/lane05.wav", "OPEN HAT", "open", -9.0),
    (6, 44, "extra/rusty-lanes/lane06.wav", "SNR LONG", "snrlg", -3.0),
    (7, 37, "extra/rusty-lanes/lane07.wav", "RIM", "rim", -4.0),
    (8, 40, "extra/rusty-lanes/lane08.wav", "SNR SHT", "snrsht", -3.0),
    (9, 43, "extra/rusty-lanes/lane09.wav", "TOM 1", "tom 1", -4.0),
    (10, 48, "extra/rusty-lanes/lane10.wav", "TOM 2", "tom 2", -4.0),
    (11, 49, "extra/rusty-lanes/lane11.wav", "CRASH", "crash", -7.0),
    (12, 51, "extra/rusty-lanes/lane12.wav", "RIDE", "ride", -9.0),
    (13, 70, "extra/rusty-lanes/lane13.wav", "RIDE EDGE", "rdgedge", -9.0),
    (14, 63, "extra/rusty-lanes/lane14.wav", "SPLASH", "splash", -7.0),
    (15, 56, "extra/rusty-lanes/lane15.wav", "CRASH 2", "crash2", -7.0),
]
KIT_SWIRLY = [  # Karoryfer Swirly Drums (CC0): the brushed soft-jazz kit -- the 16 lane picks in extra/swirly-lanes/
    (0, 36, "extra/swirly-lanes/lane00_kick.wav", "KICK", "kick", -1.0),
    (1, 35, "extra/swirly-lanes/lane01_kick2.wav", "KICK 2", "kick2", -1.0),
    (2, 38, "extra/swirly-lanes/lane02_snare.wav", "SNARE", "snare", -1.0),
    (3, 39, "extra/swirly-lanes/lane03_flam.wav", "FLAM", "flam", -2.0),
    (4, 42, "extra/swirly-lanes/lane04_hat.wav", "HAT", "hat", -9.0),
    (5, 46, "extra/swirly-lanes/lane05_openhat.wav", "OPEN HAT", "open", -9.0),
    (6, 44, "extra/swirly-lanes/lane06_snrlg.wav", "SNR LONG", "snrlg", -3.0),
    (7, 37, "extra/swirly-lanes/lane07_rim.wav", "RIM", "rim", -4.0),
    (8, 40, "extra/swirly-lanes/lane08_snrsh.wav", "SNR SHT", "snrsht", -3.0),
    (9, 43, "extra/swirly-lanes/lane09_tom1.wav", "TOM 1", "tom 1", -4.0),
    (10, 48, "extra/swirly-lanes/lane10_tom2.wav", "TOM 2", "tom 2", -4.0),
    (11, 49, "extra/swirly-lanes/lane11_crash.wav", "CRASH", "crash", -7.0),
    (12, 51, "extra/swirly-lanes/lane12_ride.wav", "RIDE", "ride", -9.0),
    (13, 70, "extra/swirly-lanes/lane13_rdedge.wav", "RIDE EDGE", "rdgedge", -9.0),
    (14, 63, "extra/swirly-lanes/lane14_splash.wav", "SPLASH", "splash", -7.0),
    (15, 56, "extra/swirly-lanes/lane15_crash2.wav", "CRASH 2", "crash2", -7.0),
]
KIT_RUSTYBRUSH = [  # Karoryfer Big Rusty brush articulations -- the 16 lane picks, decoded to extra/rustybrush-lanes/
    (0, 36, "extra/rustybrush-lanes/lane00_kick.wav", "KICK", "kick", -1.0),
    (1, 35, "extra/rustybrush-lanes/lane01_kick2.wav", "KICK 2", "kick2", -1.0),
    (2, 38, "extra/rustybrush-lanes/lane02_snare.wav", "SNARE", "snare", -1.0),
    (3, 39, "extra/rustybrush-lanes/lane03_flam.wav", "FLAM", "flam", -2.0),
    (4, 42, "extra/rustybrush-lanes/lane04_hat.wav", "HAT", "hat", -9.0),
    (5, 46, "extra/rustybrush-lanes/lane05_openhat.wav", "OPEN HAT", "open", -9.0),
    (6, 44, "extra/rustybrush-lanes/lane06_snrlg.wav", "SNR LONG", "snrlg", -3.0),
    (7, 37, "extra/rustybrush-lanes/lane07_rim.wav", "RIM", "rim", -4.0),
    (8, 40, "extra/rustybrush-lanes/lane08_snrsh.wav", "SNR SHT", "snrsht", -3.0),
    (9, 43, "extra/rustybrush-lanes/lane09_tom1.wav", "TOM 1", "tom 1", -4.0),
    (10, 48, "extra/rustybrush-lanes/lane10_tom2.wav", "TOM 2", "tom 2", -4.0),
    (11, 49, "extra/rustybrush-lanes/lane11_crash.wav", "CRASH", "crash", -7.0),
    (12, 51, "extra/rustybrush-lanes/lane12_ride.wav", "RIDE", "ride", -9.0),
    (13, 70, "extra/rustybrush-lanes/lane13_rdedge.wav", "RIDE EDGE", "rdgedge", -9.0),
    (14, 63, "extra/rustybrush-lanes/lane14_splash.wav", "SPLASH", "splash", -7.0),
    (15, 56, "extra/rustybrush-lanes/lane15_crash2.wav", "CRASH 2", "crash2", -7.0),
]
KITS = {"TAPE": DRUM_LANES, "ETHNIC": KIT_ETHNIC, "ORCHESTRAL": KIT_ORCHESTRAL, "FOUND": KIT_FOUND,
        "GHANA": KIT_GHANA, "RUSTY": KIT_RUSTY, "SWIRLY": KIT_SWIRLY, "RUSTY BRUSH": KIT_RUSTYBRUSH}
KIT_DESCS = {
    "TAPE": "the CC0 acoustic kit (default)",
    "ETHNIC": "world hand percussion: frame drum, darbuka, conga, bongos, guiro",
    "ORCHESTRAL": "concert percussion: timpani, bass drum, triangles, suspended cymbal, gong",
    "FOUND": "found/metal: brake drum, anvil, log drum, ratchet, bell tree",
    "GHANA": "Ghanaian bobobo drums (Karoryfer Gogodze Phu): bass/tenor/treble skins",
    "RUSTY": "Karoryfer Big Rusty Drums: oversized 1980s Polish kit, china + stack",
    "SWIRLY": "Karoryfer Swirly Drums: brushed soft-jazz kit (stirs, flutters, brushed cymbals)",
    "RUSTY BRUSH": "Karoryfer Big Rusty brushes: the oversized Polish kit played with brushes (stir/flutter/dig)",
}

# Mellotron: A3 = MIDI 57 (C4 = 60), one zone over the whole keyboard.
MELLO_ROOT = 57
MELLO_RATE = 16000          # Hz; higher quality (12 slots gives room for longer/higher-rate samples)
SMP_NAME_W = 12             # bytes per patchable instrument name, NUL padded (the web editor patches these)
MELLO_ATTACK_S = 0.50       # attack kept before the loop point
MELLO_LOOP_S = 2.00         # sustain loop length (longer loop = less obvious loop point)
MELLO_XFADE_S = 0.03        # seam/junction crossfade: short equal-power morph (see pack_mellotron)
MELLO_ONESHOT_S = 2.80      # decaying instruments keep this much, no loop
MELLO_PEAK = 30000          # int16 ceiling
MELLO_RMS = 0.085           # target RMS (~ -21.4 dBFS) before the peak ceiling

DRUM_RATE = 8000            # Hz; the CC0 kit is lo-fi at 8 kHz (smaller bank; hats/cymbals duller)
DRUM_MAX_S = 0.70           # cymbals; longer tails are capped here (50 ms fade-out on the cut, add_drum)

# Texture (TAPE hiss fx): looped lofi sample -- stecman's CC0 cassette hiss (Freesound 375984),
# kept under cc0-sources as stecman-375984-tape-hiss.wav (the recording DecenTron shipped as tape.wav).
TAPE_HISS_WAV = Path(os.environ.get("FMTRON_TAPE", str(CC0 / "stecman-375984-tape-hiss.wav")))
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


def drum_pcm(path, peak_db):
    """One drum hit as int16 at DRUM_RATE: peak-normalised, capped (fade on the cut), then
    zero-padded to the uniform lane size (DRUM_MAX_S * DRUM_RATE samples = 2800 B ADPCM):
    every lane of every kit has the same size, so the editor can patch any kit over the base PERC set."""
    sr, x = sio.read_any_wav(path)
    x = trim(x, sr)
    x = resample_hq(x, sr, DRUM_RATE)
    s_i16 = to_i16_peak(x, peak_db)
    cap = int(DRUM_MAX_S * DRUM_RATE)
    if len(s_i16) > cap:
        s_i16 = s_i16[:cap]
        fade = min(int(0.05 * DRUM_RATE), len(s_i16) // 2)   # raised-cosine fade on the cut: no click
        for i in range(fade):
            t = (i + 1) / fade
            s_i16[-fade + i] = int(s_i16[-fade + i] * 0.5 * (1.0 + math.cos(math.pi * t)))
    s_i16 += [0] * (cap - len(s_i16))
    return s_i16


def pack_mellotron(x, sr):
    """Attack + a crossfaded sustain loop -> (int16 samples, (ls, le) or None).

    The stored sample is the attack followed by the loop region; both splices
    (attack->loop junction and loop-end->loop-start wrap) morph into the loop
    head's natural predecessor segment and end on its exact final sample, so
    the jumps are continuous (details at the splice code below). Every
    instrument uses this fixed geometry
    (short clips are tiled to fill it, below): editor slots are exactly
    attack+loop. Every source loops (short clips tiled below); loop envelopes
    are flattened to the attack-tail level below, so nothing sustains-then-stops.
    """

    attack = int(MELLO_ATTACK_S * sr)
    loop_len = int(MELLO_LOOP_S * sr)
    xf = max(8, int(MELLO_XFADE_S * sr))
    if len(x) < attack + loop_len + 1:
        # A short clip (a mallet hit, a kalimba note) is tiled with 10 ms crossfaded joins to fill
        # the fixed tape geometry: editor slots are exactly attack+loop (20000 B, loop start =
        # attack), the same tiling the web editor applies to user WAVs.
        if not x:
            raise ValueError("pack_mellotron: empty clip")
        join = min(max(8, int(0.010 * sr)), len(x))
        if join >= len(x):
            # clip no longer than the join window: plain tiling (a crossfaded join would
            # append nothing and spin forever)
            reps = (attack + loop_len) // len(x) + 1
            x = (list(x) * reps)[:attack + loop_len]
        else:
            y = list(x)
            while len(y) < attack + loop_len:
                at = len(y) - join
                for i in range(join):
                    t = (i + 1) / join
                    y[at + i] = y[at + i] * (1 - t) + x[i] * t
                y += x[join:]
            x = y
    if loop_len <= xf * 2 or attack <= xf:
        s = x[:int(MELLO_ONESHOT_S * sr)]
        return to_i16(normalize_rms(s, MELLO_RMS), MELLO_PEAK), None

    # Loop-source search: pick the loop region's start offset o in [attack/2, attack+1s]
    # minimising the wrap-seam discontinuity + level pumping + attack/loop junction jump +
    # attack-transient leak at the loop head. The attack always comes from the file start;
    # o == attack is the plain continuous assembly.
    def _srms(v):
        return math.sqrt(sum(t * t for t in v) / max(1, len(v)))
    o = attack
    jf_chosen = None
    flat = None; ext0 = 0
    if len(x) >= attack + loop_len:
        # Score (lower better): wrap coherence (loop-end segment vs the segment that precedes the
        # loop head: phase match at the splice) + envelope flatness over the loop (no sawtooth
        # swell/duck per repeat) + junction terms (attack tail vs loop head level + waveform).
        # Candidates start at jf0 so the aligned junction crossfade below has its predecessor
        # segment x[o-jf0:o] available. o == attack is the plain continuous assembly.
        best_sc, best_o = None, attack
        wlen = int(0.25 * sr)
        jf0 = min(int(0.03 * sr), attack)
        r_atk = _srms(x[attack - wlen:attack])
        def _coh(a0, b0, n):
            return math.sqrt(sum((x[a0 + i] - x[b0 + i]) ** 2 for i in range(n)) / n)
        def _leak(cand):
            # attack-transient penalty: how much louder the first 30 ms at the loop head is
            # than the sustain 200 ms later (a decaying pick/bow transient at the loop start
            # would repeat at every wrap -- the "attack leaking into the sustain")
            h30 = _srms(x[cand:cand + jf0])
            l30 = _srms(x[cand + int(0.2 * sr):cand + int(0.2 * sr) + jf0])
            return max(0.0, math.log(h30 / l30)) if h30 > 1e-12 and l30 > 1e-12 else 0.0
        atk30 = _srms(x[attack - jf0:attack])
        def _jhead(cand):
            # short-term junction level jump: loop-head 30 ms vs (a) its own source predecessor
            # segment and (b) the stored attack tail it actually morphs from (the 250 ms jlev
            # window dilutes exactly the jump heard at the splice; (b) catches loop starts in
            # later swells that the stored attack has not reached yet)
            h30 = _srms(x[cand:cand + jf0])
            p30 = _srms(x[cand - jf0:cand])
            if h30 <= 1e-12:
                return 0.0
            j = abs(math.log(h30 / p30)) if p30 > 1e-12 else 0.0
            if atk30 > 1e-12:
                j += 1.5 * abs(math.log(h30 / atk30))
            return j
        # candidates from mid-attack to 1 s past it (a decaying source's flat sustain may
        # only start after the attack point; the aligned junction morph handles o > attack),
        # excluding the first half of the attack where transients live. Coherence terms are
        # normalised by the CONSTANT attack-tail RMS r_atk, not by the candidate's own start
        # RMS (which rewarded loud transient starts).
        lo_cand = max(jf0, attack // 2)
        hi_cand = min(attack + int(1.0 * sr), len(x) - loop_len)
        for cand in range(lo_cand, hi_cand + 1, 80):
            rs, re_ = _srms(x[cand:cand + wlen]), _srms(x[cand + loop_len - wlen:cand + loop_len])
            if rs < 1e-9 or re_ < 1e-9:
                continue
            den = r_atk if r_atk > 1e-9 else rs
            seam = abs(x[cand + loop_len - 1] - x[cand]) / den
            lev = abs(math.log(re_ / rs))
            coh = _coh(cand + loop_len - jf0, cand - jf0, jf0) / den
            jlev = abs(math.log(rs / r_atk)) if r_atk > 1e-9 else 0.0
            jcoh = (_coh(attack - jf0, cand - jf0, jf0) / den) if cand < attack else 0.0
            sc = 0.3 * seam + coh + 0.7 * lev + 2.0 * jlev + 0.7 * jcoh + _leak(cand) + _jhead(cand)
            if best_sc is None or sc < best_sc:
                best_sc, best_o = sc, cand
        # conservative: only move the loop point if the search beats the plain continuous
        # assembly (o == attack, same formula) by a clear margin (raw-score wins can lose after ADPCM)
        if best_o != attack and best_sc is not None:
            rs, re_ = _srms(x[attack:attack + wlen]), _srms(x[attack + loop_len - wlen:attack + loop_len])
            base_sc = None
            if rs > 1e-9 and re_ > 1e-9:
                den = r_atk if r_atk > 1e-9 else rs
                base_sc = (0.3 * abs(x[attack + loop_len - 1] - x[attack]) / den
                           + _coh(attack + loop_len - jf0, attack - jf0, jf0) / den
                           + 0.7 * abs(math.log(re_ / rs)) + _leak(attack) + _jhead(attack)
                           + 2.0 * (abs(math.log(rs / r_atk)) if r_atk > 1e-9 else 0.0))
            if base_sc is None or best_sc > 0.7 * base_sc:
                best_o = attack
        if 0 < abs(best_o - attack) <= int(0.1 * sr):
            best_o = attack   # dead zone: morphing into a near-copy of the attack tail only combs
        # Stage B (decomposed): junction and seam are different events with different optima.
        # The junction happens once per note (a longer morph smooths its level/timbre step);
        # the seam repeats every 2 s (short morph + continuation match). Score them
        # separately: junction continuation mismatch (loop head vs the attack's natural
        # continuation) prices the pitch/level jump heard just after the attack; seam
        # continuation mismatch prices the spectrum jump at every wrap.
        def _med(arr, c):
            st = sorted(abs(arr[i + 1] - arr[i]) for i in range(max(0, c - 800), min(len(arr) - 1, c + 800)))
            return st[len(st) // 2] if st else 1.0
        def _dip(arr, a0, a1, r0, r1):
            ref = min(r0, r1)
            if ref <= 1e-12:
                return 1.0
            w = min(160, max(8, (a1 - a0) // 2))
            vals = [_srms(arr[s:s + w]) for s in range(a0, a1 - w + 1, max(8, w // 2))]
            return min(1.0, (min(vals) if vals else ref) / ref)
        def _pcorr(a0, b0, n):
            ma = sum(x[a0:a0 + n]) / n; mb = sum(x[b0:b0 + n]) / n
            num = sum((x[a0 + i] - ma) * (x[b0 + i] - mb) for i in range(n))
            da = math.sqrt(sum((x[a0 + i] - ma) ** 2 for i in range(n)))
            db = math.sqrt(sum((x[b0 + i] - mb) ** 2 for i in range(n)))
            return num / (da * db) if da > 1e-12 and db > 1e-12 else 0.0
        def _junc(o_c, jf_c):
            win = min(2000, attack - jf_c)
            if win < 160 or jf_c < 8 or o_c + jf_c > len(x):
                return None
            W = list(x[attack - jf_c - win:attack])
            for i in range(jf_c):
                t = (i + 1) / jf_c
                a = math.cos(t * math.pi * 0.5); b = math.sin(t * math.pi * 0.5)
                W[win + i] = W[win + i] * a + x[o_c - jf_c + i] * b
            W += x[o_c:o_c + win]
            ls_i = win + jf_c
            junc_step = abs(W[ls_i] - W[ls_i - 1]) / max(1e-9, _med(W, ls_i))
            d_junc = _dip(W, win, ls_i, _srms(W[:win]), _srms(W[ls_i:ls_i + win]))
            head30 = _srms(W[ls_i:ls_i + jf0])
            jl = abs(math.log(head30 / atk30)) if head30 > 1e-12 and atk30 > 1e-12 else 0.0
            cj = _pcorr(attack - jf_c, o_c - jf_c, jf_c)
            Wj = min(800, len(x) - o_c, len(x) - attack)
            if Wj >= 200:
                jr = _srms(x[o_c:o_c + Wj])
                jd = math.sqrt(sum((x[o_c + i] - x[attack + i]) ** 2 for i in range(Wj)) / Wj)
                jcont = jd / jr if jr > 1e-12 else 0.0
            else:
                jcont = 0.5
            return junc_step + 1.0 * (1.0 - d_junc) + 3.5 * jl + 1.5 * (1.0 - cj) * (jf_c / (0.03 * sr)) + 2.0 * jcont
        def _seam(o_c, xf_c):
            win = 2000
            if o_c + loop_len - xf_c - win < 0 or o_c + loop_len > len(x) or o_c - xf_c < 0:
                return None
            pred = x[o_c - xf_c:o_c]
            S = list(x[o_c + loop_len - xf_c - win:o_c + loop_len])
            for i in range(xf_c):
                t = (i + 1) / xf_c
                a = math.cos(t * math.pi * 0.5); b = math.sin(t * math.pi * 0.5)
                S[win + i] = S[win + i] * a + pred[i] * b
            S += x[o_c:o_c + win]
            le_i = win + xf_c - 1
            seam_step = abs(S[le_i + 1] - S[le_i]) / max(1e-9, _med(S, le_i))
            d_seam = _dip(S, win, win + xf_c, _srms(S[:win]), _srms(S[le_i + 1:le_i + 1 + win]))
            head30 = _srms(S[le_i + 1:le_i + 1 + jf0]); end30 = _srms(S[le_i - jf0 + 1:le_i + 1])
            wl = abs(math.log(head30 / end30)) if head30 > 1e-12 and end30 > 1e-12 else 0.0
            cs = _pcorr(o_c + loop_len - xf_c, o_c - xf_c, xf_c)
            Wc = min(800, len(x) - (o_c + loop_len))   # 50 ms: the window the ear judges the splice by
            if Wc >= 200:
                cont_r = _srms(x[o_c:o_c + Wc])
                cont_d = math.sqrt(sum((x[o_c + i] - x[o_c + loop_len + i]) ** 2 for i in range(Wc)) / Wc)
                cont = cont_d / cont_r if cont_r > 1e-12 else 0.0
            else:
                cont = 0.5
            # spectral-flux proxy: the timbre jump at the splice spread over the morph
            # duration (measured: wider morphs at aligned points cut peak flux ~50-70%)
            flux = 2.0 * cont * (480.0 / xf_c)
            # pre-rise penalty: the morph forcing level UP into the seam (the echo swell
            # heard just before every wrap on decaying loops)
            rise_ref = _srms(S[win - 1600:win - 480]) if win >= 1600 else _srms(S[:win])
            rise_last = _srms(S[le_i - 159:le_i + 1])
            rise = max(0.0, math.log(rise_last / rise_ref)) if rise_ref > 1e-12 and rise_last > 1e-12 else 0.0
            return seam_step + 3.0 * (1.0 - d_seam) + 1.5 * wl + 2.0 * (1.0 - cs) * (xf_c / (0.03 * sr)) + 6.0 * cont + flux + 2.0 * rise
        def _total(o_c, xf_c, jf_c):
            j = _junc(o_c, jf_c); s = _seam(o_c, xf_c)
            if j is None or s is None:
                return None
            return j + s + 0.5 * _leak(o_c)
        xf_def = xf
        jf_def = min(xf_def, attack)
        base_sim = _total(attack, xf_def, jf_def)
        # Stage C candidates: wide continuation-mismatch scan (as before).
        def _mismatch(o_c, W, stride):
            if o_c + loop_len + W > len(x):
                return None
            d = 0.0; r = 0.0; b0 = o_c + loop_len
            for i in range(0, W, stride):
                dv = x[o_c + i] - x[b0 + i]; d += dv * dv; r += x[o_c + i] * x[o_c + i]
            return math.sqrt(d / r) if r > 1e-18 else 0.0
        cand_extra = []
        refined = []
        wide_hi = len(x) - loop_len - 3200
        if wide_hi > lo_cand:
            scored = []
            oc = lo_cand
            while oc <= wide_hi:
                mm = _mismatch(oc, 800, 4)
                if mm is not None:
                    scored.append((mm, oc))
                oc += 32
            scored.sort()
            for _, o0 in scored:
                if any(abs(o0 - r0) < 512 for r0 in refined):
                    continue
                refined.append(o0)
                if len(refined) >= 3:
                    break
            for o0 in refined:
                bo_, bm_ = o0, _mismatch(o0, 800, 2)
                for oc2 in range(max(lo_cand, o0 - 32), min(wide_hi, o0 + 32) + 1, 2):
                    mm = _mismatch(oc2, 800, 2)
                    if mm is not None and (bm_ is None or mm < bm_):
                        bo_, bm_ = oc2, mm
                cand_extra += list(range(max(lo_cand, bo_ - 8), min(wide_hi, bo_ + 8) + 1, 2))
        dz = int(0.1 * sr)
        cand_o = sorted({o for o in (set(range(max(lo_cand, best_o - 80), min(hi_cand, best_o + 80) + 1, 4)) | set(cand_extra) | {best_o, attack})
                         if o == attack or abs(o - attack) > dz})
        xf_set = sorted(set([max(8, int(s * sr)) for s in (0.003, 0.006, 0.010, 0.030, 0.100, 0.200)] + [xf_def]))
        jf_set = sorted(set([max(8, int(s * sr)) for s in (0.030, 0.060, 0.100, 0.200)]))
        sim_best, sim_pair = None, (best_o, xf_def, jf_def)
        for o_c in cand_o:
            bj = min((_junc(o_c, jf_c), jf_c) for jf_c in jf_set if _junc(o_c, jf_c) is not None) if any(_junc(o_c, jf_c) is not None for jf_c in jf_set) else (None, jf_def)
            bs = min((_seam(o_c, xf_c), xf_c) for xf_c in xf_set if _seam(o_c, xf_c) is not None) if any(_seam(o_c, xf_c) is not None for xf_c in xf_set) else (None, xf_def)
            if bj[0] is None or bs[0] is None:
                continue
            sc = bj[0] + bs[0] + 0.5 * _leak(o_c)
            if sim_best is None or sc < sim_best:
                sim_best, sim_pair = sc, (o_c, bs[1], bj[1])
        if os.environ.get("FMTRON_PACK_DEBUG"):
            print(f"pack-sim: stageA o={best_o} base_sim={base_sim} sim_best={sim_best} pair={sim_pair} refined={refined}")
        jf_chosen = jf_def
        if sim_best is not None and base_sim is not None and sim_best < 0.8 * base_sim:
            best_o, xf, jf_chosen = sim_pair
        o = best_o
        # Envelope flattening: sustain the loop at attack-tail level (uniform policy --
        # decaying loops otherwise repeat their decay as a level sawtooth at every wrap,
        # and gating only some decaying instruments stops them inconsistently). Partial
        # (sqrt) flattening toward the 30 ms attack-tail level, gains heavily smoothed
        # so no gain slope lands on a splice; the junction morph targets the same
        # flattened field, so both splices stay exact.
        flat_tgt = atk30 if atk30 > 1e-12 else r_atk
        if flat_tgt > 1e-12:
            ext0 = max(0, o - 3200)
            ext = x[ext0:o + loop_len]
            hop = max(8, int(0.01 * sr)); winf = max(32, int(0.05 * sr))
            gains = []
            for s0 in range(0, len(ext), hop):
                r = _srms(ext[s0:s0 + winf])
                gains.append(math.sqrt(max(0.45, min(2.2, flat_tgt / r))) if r > 1e-12 else 1.0)
            for _ in range(6):
                gains = [sum(gains[max(0, i - 2):i + 3]) / len(gains[max(0, i - 2):i + 3]) for i in range(len(gains))]
            flat = []
            for i, v in enumerate(ext):
                gi = i / hop; i0 = int(gi); fr = gi - i0
                g = gains[i0] * (1 - fr) + gains[min(i0 + 1, len(gains) - 1)] * fr
                flat.append(v * g)
    if os.environ.get("FMTRON_PACK_DEBUG"):
        print(f"pack: sr={sr} len={len(x)} attack={attack} o={o} loop_len={loop_len} xf={xf}")
    y = list(x[:attack]) + list(flat[o - ext0:o - ext0 + loop_len] if flat is not None else x[o:o + loop_len])
    ls = attack
    le = attack + loop_len - 1
    if o != attack:
        # Junction crossfade (per-sample length xf, stage B), ALIGNED: morph the attack tail into the source segment
        # x[o-jf:o] that immediately precedes the loop head, so the stored sample before ls is
        # the loop head's exact natural predecessor (no step, no level jump at the splice).
        # Applies for o > attack too (loop head taken from later in the file).
        jf = jf_chosen if jf_chosen else min(xf, attack, o)   # stage B chooses junction length independently of seam xf
        pred_src = flat[o - jf - ext0:o - ext0] if flat is not None else x[o - jf:o]
        for i in range(jf):
            t = (i + 1) / jf
            a = math.cos(t * math.pi * 0.5)
            b = math.sin(t * math.pi * 0.5)
            y[attack - jf + i] = y[attack - jf + i] * a + pred_src[i] * b
    # Seam crossfade over the last xf samples (per-sample xf, stage B; equal-power): morph the loop end into the
    # segment preceding the loop head, UNSCALED, so the last stored sample is that segment's
    # final sample: the wrap step le->ls is then the natural waveform step (no click), and the
    # morph is too brief for phase-incoherent tones to duck audibly (a long fade measured as a
    # deep mid-fade duck on ensemble strings; level-matching the incoming segment instead
    # shifts the endpoint and jumps at the wrap). Envelope flatness is the search's job (above).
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

    def add_mellotron(self, name, s_f, sr, cat="BK_PAD", root_note=None):
        """One zone over the whole keyboard, root = root_note; attack + crossfaded loop."""
        s_i16, loop = pack_mellotron(s_f, sr)
        ls, le = loop if loop else (len(s_i16), len(s_i16))
        off, st = self.add_adpcm(s_i16, ls)
        z0 = len(self.zones)
        self.zones.append(dict(off=off, n=len(s_i16), ls=ls, le=le, looped=bool(loop), sr=sr,
                               root16=int(round(max(0.0, min(127.0, MELLO_ROOT if root_note is None else root_note)) * 16)), pred=st[0], idx=st[1], lo=0, hi=127))
        self.sets.append((name, z0, 1))
        self.presets.append(dict(set=len(self.sets) - 1, name=name, kind="mello", cat=cat))
        self.manifest["mellotron"].append(dict(
            name=name, cat=cat, source=str(self._src), rate=sr, samples=len(s_i16),
            seconds=round(len(s_i16) / sr, 3), adpcm_bytes=len(self.blob) - off,
            looped=bool(loop), loop_start=ls if loop else None,
            loop_end=le if loop else None))

    def add_drum(self, name, gm_note, peak_db):
        s_i16 = drum_pcm(self._src, peak_db)
        off, st = self.add_adpcm(s_i16, len(s_i16))
        self.zones.append(dict(off=off, n=len(s_i16), ls=len(s_i16), le=len(s_i16), looped=False, sr=DRUM_RATE,
                               root16=gm_note * 16, pred=st[0], idx=st[1], lo=gm_note, hi=gm_note))
        self.manifest["drums"].append(dict(
            name=name, source=str(self._src), gm_note=gm_note, rate=DRUM_RATE, samples=len(s_i16),
            seconds=round(len(s_i16) / DRUM_RATE, 3), adpcm_bytes=len(self.blob) - off))

    def build(self, selection=None, rhythm=True):
        # Instruments (selected): one picked note per instrument (zone root = its true pitch),
        # one zone over the keyboard
        items = selection if selection is not None else MELLOTRON
        for rel, name, cat, excl, incl in items:
            off = _lib_off(rel, name)
            self._src = pick_note_file(CC0 / rel, MELLO_ROOT, (excl,) if excl else (), incl, off)
            sr, x = sio.read_any_wav(self._src)
            x = trim(x, sr)
            x = sio.resample(x, sr, MELLO_RATE)
            fn = _note_any(self._src.stem)
            root_note = (fn + off + FINE_CENTS.get(name, 0) / 100.0) if fn >= 0 else MELLO_ROOT
            self.add_mellotron(name, x, MELLO_RATE, cat, root_note=root_note)
        if not rhythm:
            return
        # Drums: one PERC set, one zone per lane note (untouched)
        z0 = len(self.zones)
        for lane, note, file, dname, _short, peak in DRUM_LANES:
            self._src = CC0 / file
            self.add_drum(dname, note, peak)
        self.sets.append(("PERC", z0, len(self.zones) - z0))

        # Tape hiss texture sample (lofi loop) for the TEXTURE TAPE fx.
        self._src = TAPE_HISS_WAV
        sr, x = sio.read_any_wav(self._src)
        x = trim(x, sr, rel=0.01)
        x = sio.resample(x, sr, TAPE_RATE)
        # reuse mellotron packer for a looped segment
        old = (MELLO_ATTACK_S, MELLO_LOOP_S, MELLO_XFADE_S, MELLO_ONESHOT_S)
        globals()['MELLO_ATTACK_S'], globals()['MELLO_LOOP_S'], globals()['MELLO_XFADE_S'], globals()['MELLO_ONESHOT_S'] = TAPE_ATTACK_S, TAPE_LOOP_S, TAPE_XFADE_S, 99.0
        try:
            s_i16, loop = pack_mellotron(x, TAPE_RATE)
        finally:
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
            L.append("")
        L.append("/* SLICE is not built in FMtron */")
        L.append("#define SLC_BREAK_INIT {0}")
        return "\n".join(L) + "\n"


# --------------------------------------------------------------------------- main

def _resolve_selection(select_arg):
    by_name = {name: (rel, name, cat, excl, incl) for rel, name, cat, excl, incl in MELLOTRON}
    by_folder = {rel.lower(): (rel, name, cat, excl, incl) for rel, name, cat, excl, incl in MELLOTRON}
    if not select_arg or select_arg == "default":
        names = list(DEFAULT_SELECT)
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
            if 0 <= i < len(MELLOTRON):   # indexes are 0-based, as --list prints them
                out.append(MELLOTRON[i])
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
                    help="comma-separated instrument names/indices, 'default' (12), or 'all' (125)")
    ap.add_argument("--list", action="store_true", help="list available instruments and exit")
    args = ap.parse_args()

    if args.list:
        for i, (rel, name, _cat, _x, _inc) in enumerate(MELLOTRON):
            mark = "*" if name in DEFAULT_SELECT else " "
            print(f" {mark} {i:2d}  {name:12}  ({rel})")
        return 0

    selection = _resolve_selection(args.select)

    missing = []
    for rel, nm, _, excl, incl in selection:
        try:
            pick_note_file(CC0 / rel, MELLO_ROOT, (excl,) if excl else (), incl, _lib_off(rel, nm))
        except FileNotFoundError:
            missing.append(str(CC0 / rel))
    for kit_lanes in KITS.values():
        for _, _, file, _, _, _ in kit_lanes:
            p = CC0 / file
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
    bank.manifest["selection"] = [name for _, name, _, _, _ in selection]
    bank.manifest["kits"] = {k: [str(CC0 / f) for _, _, f, _, _, _ in lanes] for k, lanes in KITS.items()}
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
        allb.build(list(MELLOTRON), rhythm=False)   # full editor catalog (every instrument in the CC0 trees)
        assets = []
        for i, p in enumerate(allb.presets):
            z = allb.zones[i]
            nb = (z["n"] + 1) // 2
            blob = bytes(allb.blob[z["off"]:z["off"] + nb])
            assets.append(dict(name=p["name"], cat=p["cat"], pred=z["pred"], idx=z["idx"], looped=bool(z["looped"]),
                               bytes=len(blob), adpcm=base64.b64encode(blob).decode("ascii")))
        # The rhythm sections: every lane of every kit, packed to the uniform 2800 B lane size
        # (see drum_pcm), so the editor can patch any one kit over the base image's PERC set.
        kits = {}
        for kname, lanes in KITS.items():
            kb = Bank()
            arr = []
            for _lane, gm, file, dname, _s, peak in lanes:
                kb._src = CC0 / file
                s_i16 = drum_pcm(kb._src, peak)
                off, st = kb.add_adpcm(s_i16, len(s_i16))
                blob = bytes(kb.blob[off:off + (len(s_i16) + 1) // 2])
                arr.append(dict(name=dname, gm=gm, pred=st[0], idx=st[1], bytes=len(blob),
                                adpcm=base64.b64encode(blob).decode("ascii")))
            kits[kname] = arr
        meta = dict(name_w=SMP_NAME_W, rate_hz=MELLO_RATE,
                    default=[p["name"] for p in bank.presets], instruments=assets,
                    kits=kits, kit_descs=KIT_DESCS)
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
