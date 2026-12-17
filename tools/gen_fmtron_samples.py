#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 FMtron contributors
"""Build the FMtron sample bank: the CC0 instrument catalog (78) + CC0 drum kits.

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
    (f"{VS}/Percussion/Glock", "GLOCK", "BK_PLUCK", "", ""),
    (f"{VC}/Aerophones/Reed Aerophones/Tenor Saxophone/Vibrato", "TENOR SAX", "BK_LEAD", "", ""),
    (f"{VC}/Aerophones/Edge-blown Aerophones/Baroque Alto Recorder/Sustain", "RECORDER", "BK_LEAD", "", ""),
    (f"{VC}/Aerophones/Edge-blown Aerophones/Pipe Organ/Loud", "ORGAN", "BK_ORGAN", "", ""),
    (f"{VC}/Chordophones/Zithers/Psaltery, Bowed and Plucked/LongBow", "PSALTERY", "BK_PAD", "", ""),
    # every other instrument in the downloaded CC0 trees (same pick: nearest A3, best velocity)
    (f"{VS}/Strings/Solo Contrabass/Pizz", "PIZZ BASS", "BK_PLUCK", "", "D1_v1_rr2"),
    (f"{VS}/Strings/Violin Section/Trem", "TREM VLN", "BK_PAD", "", ""),
    (f"{VS}/Brass/Trumpet/harmonM-sus", "MUTE TPT", "BK_STAB", "", ""),
    (f"{VS}/Brass/OldTrombone/Sustain", "OLD TBN", "BK_STAB", "", ""),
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
    ("extra/ebow-guitar", "EBOW GTR", "BK_LEAD", "", ""),
    # FreePats banks (CC0, downloaded as release 7z): ukulele / hang / button accordion / bagpipe
    ("extra/accordion", "ACCORDION", "BK_KEYS", "", " C6.wav"),
    ("extra/bagpipe", "BAGPIPE", "BK_LEAD", "", ""),
    # Karoryfer CC0 libraries (release zips under extra/zips, unzipped under extra/):
    ("extra/bear-sax/Bear_Sax/Samples", "BARI SAX", "BK_LEAD", "", "looped"),
    ("extra/erhu/Samples/sus", "ERHU", "BK_LEAD", "", ""),
    # second extra/ batch: Karoryfer War Tuba, FreePats drawbar organ + FSBS distorted guitar,
    # VCSL ocean drum, and single-recording CC0 finds (whirly tube, tanpura, conch, sho slice, djembe)
    ("extra/war-tuba/War_tuba/Samples", "WAR TUBA", "BK_BASS", "", "sus_cnd"),
    ("extra/dist-guitar", "DIST GTR", "BK_KEYS", "", ""),
    ("extra/drawbar", "DRAWBAR", "BK_ORGAN", "", ""),
    ("extra/ocean-drum", "OCEAN", "BK_PAD", "", "Sus"),
    ("extra/whirly", "WHIRLY", "BK_FX", "", "full"),
    ("extra/conch", "CONCH", "BK_STAB", "", ""),
    # VSCO articulations as their own tapes (all already on disk):
    (f"{VS}/Strings/Cello Section/trem", "TREM CEL", "BK_PAD", "", ""),
    (f"{VS}/Strings/Viola Section/trem", "TREM VLA", "BK_PAD", "", ""),
    (f"{VS}/Strings/Solo Contrabass/Trem", "TREM BASS", "BK_PAD", "", ""),
    (f"{VS}/Strings/Solo Violin/Trem", "SOLO TREM", "BK_PAD", "", ""),
    (f"{VS}/Brass/F Horn/mute", "HORN MUTE", "BK_STAB", "", ""),
    (f"{VS}/Brass/Tenor Trombone/vib", "TBN VIB", "BK_STAB", "", ""),
    (f"{VS}/Brass/OldTrombone/Buzz", "TBN BUZZ", "BK_STAB", "", "A2_v1_1"),
    (f"{VS}/Percussion/Timpani", "TIMP ROLL", "BK_PLUCK", "", ""),
    # the rest of the downloaded VCSL tree (struck/plucked idiophones, zithers, electrophones):
    (f"{VC}/Idiophones/Struck Idiophones/Brake Drum", "BRAKE DRUM", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Finger Cymbals", "FINGER CYM", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Flexatone", "FLEXATONE", "BK_FX", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Glockenspiel", "GLOCK 2", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Gong 1", "GONG", "BK_PLUCK", "", ""),
    ("extra/gong2", "GONG 2", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Hand Chimes", "HANDCHIME", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Mark Trees", "MARK TREE", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Ratchet", "RATCHET", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Shaker, Small", "SHAKER", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Sleigh Bells", "SLEIGH", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Tambourine 2", "TAMBOURINE", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Triangles", "TRIANGLE", "BK_PLUCK", "", ""),
    (f"{VC}/Idiophones/Struck Idiophones/Vibraslap", "VIBRASLAP", "BK_PLUCK", "", ""),
    (f"{VC}/Chordophones/Zithers/Upright Piano, Knight", "KNIGHT", "BK_KEYS", "_Rel_", ""),
    ("extra/ergo/Ergo_EUB/ergo/arco", "BOWED BASS", "BK_BASS", "", "A3_1_p"),
    ("extra/weresax/Weresax/Samples/alto", "ALTO SAX", "BK_LEAD", "", ""),
]

# Default 12-instrument selection (high-quality build). Pick by name with --select.
DEFAULT_SELECT = [
    "FLUTE", "VIOLINS", "CELLOS", "OBOE", "CLARINET", "BASSOON",
    "HORN", "TRUMPET", "ORGAN", "VIOLAS", "TENOR SAX", "HARMONIUM",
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

DRUM_RATE = 8000            # Hz; the CC0 kit is lo-fi at 8 kHz (smaller bank; hats/cymbals duller)
DRUM_MAX_S = 0.70           # cymbals; longer tails are capped here (50 ms fade-out on the cut, add_drum)

# Texture (TAPE hiss fx): looped lofi sample -- stecman's CC0 cassette hiss (Freesound 375984),
# kept under cc0-sources as stecman-375984-tape-hiss.wav (the recording DecenTron shipped as tape.wav).
TAPE_HISS_WAV = Path(os.environ.get("FMTRON_TAPE", str(CC0 / "stecman-375984-tape-hiss.wav")))
TAPE_RATE = 12000
TAPE_ATTACK_S = 0.30
TAPE_LOOP_S = 1.50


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


def _detect_period(x, sr, start=0):
    """Return (period_samples, confidence) or (0,0)."""
    a = max(0, int(start))
    W = x[a:a + int(0.12 * sr)]
    if len(W) < int(0.04 * sr):
        W = x[max(0, len(x) - int(0.12 * sr)):]
    if len(W) < 160:
        return 0, 0.0
    lo = max(16, int(sr / 800))
    hi = min(int(sr / 50), len(W) // 2)
    best_p, best_c = 0, -1.0
    # coarse
    for p in range(lo, hi + 1):
        A = W[:len(W) - p]; B = W[p:]
        n = len(A)
        ma = sum(A) / n; mb = sum(B) / n
        num = da = db = 0.0
        for i in range(n):
            va = A[i] - ma; vb = B[i] - mb
            num += va * vb; da += va * va; db += vb * vb
        c = num / math.sqrt(da * db) if da > 1e-12 and db > 1e-12 else 0.0
        if c > best_c:
            best_c, best_p = c, p
    return (best_p, best_c) if best_c > 0.6 and best_p > 0 else (0, 0.0)


def _smooth_rms(x, sr, win_s=0.04):
    win = max(32, int(win_s * sr))
    hop = max(8, win // 4)
    out = []
    for i in range(0, len(x), hop):
        seg = x[i:i + win]
        out.append(math.sqrt(sum(v * v for v in seg) / max(1, len(seg))))
    return out, hop


def _extend_tail(x, n, sr):
    """Return x extended to length n by repeating its tail (never its attack):
    a decaying source keeps decaying instead of re-attacking."""
    if n <= len(x):
        return list(x[:n])
    tail = x[max(0, len(x) - int(0.25 * sr)):]
    if not tail:
        tail = list(x)
    out = list(x)
    while len(out) < n:
        out.extend(tail)
    return out[:n]


def pack_mellotron(x, sr, name=None, turn_dip_s=0.0):
    """Attack + loop -> (int16 samples, (ls, le) or None).
    Per-instrument loop start. Single clean loop (no mixed echo layer).
    Wide crossfades, phase-aligned seam, exact boundary continuity."""
    if not x:
        raise ValueError("pack_mellotron: empty clip")
    src = list(x)
    total_target = int(MELLO_ATTACK_S * sr) + int(MELLO_LOOP_S * sr)

    def _srms(v):
        return math.sqrt(sum(t * t for t in v) / max(1, len(v)))

    # --- per-instrument attack/loop start ---
    _LS_MIN = {
        'HARP':0.80,'PIANO':0.80,'GRAND PIANO':0.90,'HONKY-TONK':0.70,
        'TENOR SAX':0.75,'ALTO SAX':0.75,'SOPRANO SAX':0.75,'BARITONE SAX':0.75,
        'CLARINET':0.70,'OBOE':0.70,'BASSOON':0.70,'FLUTE':0.60,'OBOE FLUTE':0.60,
        'VIOLINS':0.70,'VIOLAS':0.70,'CELLOS':0.70,'STRING ENSEMBLE':0.70,'PIZZ SOLO':0.60,
        'TRUMPET':0.70,'TROMBONE':0.70,'FRENCH HORN':0.70,'TUBA':0.70,'BRASS SECTION':0.70,
        'GUITAR':0.70,'STEEL GUITAR':0.70,'NYLON GUITAR':0.70,'BASS':0.60,
        'VIBES':0.50,'GLOCK':0.25,'MARIMBA':0.50,'XYLOPHONE':0.45,'CELESTA':0.45,
        'MUSIC BOX':0.50,'KALIMBA':0.60,'STEEL DRUM':0.50,'HARP LUTE':0.70,'KOTO':0.60,'SITAR':0.70,
        'ORGAN':0.40,'PIPE ORGAN':0.40,'ACCORDION':0.50,'CONCERTINA':0.50,'HARMONICA':0.50,
        'BANDONEON':0.50,'OUD':0.60,'SHAMISEN':0.50,
        'CHOIR':0.60,'GIRLS CHOIR':0.60,'WIND CHOIR':0.60,
        'SAW':0.50,'SINE':0.20,'SQUARE':0.20,'GLASS':0.50,'BELL':0.50,'GONG':0.40,'ECHO':0.50,
    }
    _min_ls_s = 0.35
    if name:
        nm = str(name).upper()
        for k,v in _LS_MIN.items():
            if k == nm or k in nm or nm in k:
                _min_ls_s = max(_min_ls_s, v)
    _min_ls = int(_min_ls_s * sr)
    if len(src) < total_target + 1:
        attack = min(int(MELLO_ATTACK_S * sr), max(int(0.05 * sr), len(src) // 3))
        attack = max(_min_ls, attack)
    else:
        env, hop = _smooth_rms(src, sr, 0.03)
        sustain = _srms(src[int(0.4*sr):int(1.2*sr)]) if len(src) > int(1.2*sr) else _srms(src[len(src)//3:])
        attack = int(MELLO_ATTACK_S * sr)
        for i, e in enumerate(env):
            t = i * hop
            if t < int(0.12 * sr): continue
            if t > int(1.0 * sr): break
            if sustain > 1e-9 and e > 0.5 * sustain:
                attack = t
                break
        attack = max(_min_ls, min(int(0.90 * sr), attack))
        p0, _pc0 = _detect_period(src, sr, start=max(0, attack - int(0.05*sr)))
        if p0 > 0:
            attack = max(_min_ls, int(round(attack / p0)) * p0)

    # --- ping-pong loop ---
    # The loop plays forward, then mirrored back. Both turnarounds are placed on a
    # sample where the waveform's slope is smallest (a peak): reflecting there is
    # smooth - reflecting at a steep crossing leaves a corner in the derivative,
    # which is heard as a low pop once per half cycle.
    ls = attack
    p0, _pc0 = _detect_period(src, sr, start=max(0, ls - int(0.05 * sr)))
    if p0 > 0:
        ls = max(_min_ls, int(round(ls / p0)) * p0)
    ext = _extend_tail(src, ls + total_target, sr)
    # the pop is a low-frequency corner: pick the turnarounds on the low-passed
    # waveform, where sample noise does not hide the real slope
    aa = math.exp(-2 * math.pi * 0.03)
    lp = []
    acc = 0.0
    for v in ext:
        acc = aa * acc + (1 - aa) * v
        lp.append(acc)
    # wrap corner at the loop start: 2*|src[ls+1]-src[ls]|
    span = min(max(p0, 320), max(0, (total_target - ls) // 2 - int(0.3 * sr)))
    if span > 0:
        ls += min(range(span + 1), key=lambda d: abs(lp[ls + d + 1] - lp[ls + d]))
    L = (total_target - ls) // 2 + 1
    if p0 > 0:
        L = max(int(0.3 * sr), (L // p0) * p0)
    # turnaround point: where the waveform is locally SYMMETRIC around j (mirroring
    # there is nearly a no-op: the same shape forward and back), flat and quiet
    reach = max(p0, int(0.05 * sr))
    lo = max(int(0.3 * sr), L - reach)
    hi = min((total_target - ls) // 2 + 1, L + reach)
    cs = [0.0]
    for v in ext:
        cs.append(cs[-1] + v * v)
    def _rmsr(a, b):
        a = max(0, a); b = min(len(ext), b)
        return math.sqrt(max(0.0, cs[b] - cs[a]) / max(1, b - a))
    grms = _rmsr(0, total_target) + 1e-12
    W2 = max(16, min(int(0.02 * sr), lo // 2))
    def _turn_score(j):
        lr = _rmsr(ls + j - W2, ls + j + W2)
        asym = math.sqrt(sum((ext[ls + j - 1 - d] - ext[ls + j - 1 + d]) ** 2 for d in range(1, W2)) / max(1, W2 - 1))
        # errors are judged against the whole loop's level (audibility), not the local
        # one - normalising by the local level rewarded loud, asymmetric spots
        return asym / grms + 0.5 * abs(lp[ls + j - 1] - lp[ls + j - 2]) / grms + 0.3 * lr / grms
    L = max(2, min(range(lo, hi + 1), key=_turn_score))
    W = max(8, min(int(0.015 * sr), (L - 2) // 8))
    fwd = _extend_tail(src, ls + L + W + 2, sr)[ls:ls + L + W]
    # raised-cosine in dB level ramp over the forward half (the end gain is held
    # past it): the mirrored envelope turns around with zero slope
    hop_l = max(1, int(0.05 * sr))
    lv = [20 * math.log10(_srms(fwd[s0:s0 + hop_l]) + 1e-9)
          for s0 in range(0, max(0, L - hop_l), hop_l)]
    end_db = 0.0
    if len(lv) >= 4:
        n = len(lv)
        mx = (n - 1) / 2.0
        my = sum(lv) / n
        slope = sum((i - mx) * (v - my) for i, v in enumerate(lv)) / sum((i - mx) ** 2 for i in range(n))
        end_db = max(-12.0, min(12.0, slope * (n - 1)))
    def _gain(i):
        if abs(end_db) <= 0.5:
            return 1.0
        u = (1.0 - math.cos(math.pi * min(i, L - 1) / max(1, L - 1))) / 2.0
        return 10 ** (-end_db * u / 20.0)
    for i in range(len(fwd)):
        fwd[i] *= _gain(i)
    # turn morph: over 2W samples the output crossfades from forward (x[j+d]) to
    # reversed (x[j-d]). No hard mirror and no silent stop - both directions sound
    # through the turn, which is what smooths a noisy waveform.
    j = L - 1
    loop_body = fwd[:L] + fwd[L-2:0:-1]
    if j - W > int(0.1 * sr):
        body = [fwd[i] for i in range(j - W)]
        for dd in range(-W, W + 1):
            u = (dd + W) / (2.0 * W)
            body.append(fwd[j + dd] * (1 - u) + fwd[j - dd] * u)
        p = j - W - 1
        while p >= 1:
            body.append(fwd[p])
            p -= 1
        loop_body = body
    # experiment: cosine read-speed dip (+1 -> 0 -> -1 over turn_dip_s, no dwell)
    if turn_dip_s > 0:
        T = max(8, min(int(turn_dip_s * sr), (L - 2) // 4))
        A = L - 1 - T // 2
        if A > int(0.1 * sr):
            traj = [float(i) for i in range(A)]
            for i in range(T + 1):
                traj.append(A + (T / math.pi) * math.sin(math.pi * i / T))
            p = A - 1
            while p >= 1:
                traj.append(float(p))
                p -= 1
            body = []
            for q in traj:
                i = int(q); fr = q - i
                body.append(fwd[i] * (1 - fr) + fwd[i + 1] * fr if i + 1 < len(fwd) else fwd[i])
            loop_body = body

    # assemble attack + loop (natural junction: attack end -> loop start are
    # adjacent samples in the source)
    atk = list(src[:ls])
    out = atk + loop_body

    peak = max((abs(v) for v in out), default=0.0)
    if peak < 1e-9:
        return [0]*len(out), None
    ref = max(_srms(out[:ls]) if ls > 0 else 0.0, _srms(out[ls:]), 1e-9)
    g = 0.12 / ref
    if peak*g > 0.98: g = 0.98/peak
    out = [max(-1.0, min(1.0, v*g)) for v in out]
    s_i16 = [max(-32768, min(32767, int(round(v*32767.0)))) for v in out]
    actual_ll = len(loop_body)
    le = min(len(s_i16) - 1, ls + actual_ll - 1)
    return s_i16, (ls, le)

def resample_hq(x, sr, to):
    """Windowed-sinc resample for the drums: Blackman kernel, cutoff 0.90 x the new Nyquist,
    24 output-rate samples half-width. Polyphase by exact rational phase (44100->8000: 80 phases);
    each phase kernel is DC-normalised. Proper anti-aliasing where sio.resample's boxcar+linear
    interpolation only manages ~10 dB of foldback suppression â€” the masking happens here, at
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
        s_i16, loop = pack_mellotron(s_f, sr, name=name)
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
        old = (MELLO_ATTACK_S, MELLO_LOOP_S)
        globals()['MELLO_ATTACK_S'], globals()['MELLO_LOOP_S'] = TAPE_ATTACK_S, TAPE_LOOP_S
        try:
            s_i16, loop = pack_mellotron(x, TAPE_RATE, name='TAPE HISS')
        finally:
            globals()['MELLO_ATTACK_S'], globals()['MELLO_LOOP_S'] = old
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
                     f'{{0, 127, 127, 80}}, 0, 0, FX(0, 0, 0, 18)}},')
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
                    help="comma-separated instrument names/indices, 'default' (12), or 'all' (78)")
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
            assets.append(dict(name=p["name"], cat=p["cat"], pred=z["pred"], idx=z["idx"], n=z["n"], ls=z["ls"], le=z["le"], looped=bool(z["looped"]),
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
