#!/usr/bin/env python3
"""Audit every shipped instrument: pitch correctness, loop seam, attack/sustain balance.

FM-1: the 125 catalog picks (tools/gen_fmtron_samples.py): for the picked file, compare the
filename note with the measured fundamental of the trimmed 16 kHz audio, then pack it exactly
as the generator does and measure the decoded loop seam (click + level jump) and the
attack/loop level balance. Vibe: every multisample root the generator packs
(tools/gen_samples.py in the sibling repo), measured pitch vs claimed root.

Output: a markdown report (stdout) + worst-first summary. Unpitched sources (autocorrelation
confidence low) are marked UNPITCHED and pitch-checked only by filename.

Usage: python tools/audit_instruments.py [--vibe]   (default: FM-1 catalog)
"""
import argparse
import importlib.util
import math
import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sampleio as sio  # noqa: E402
import gen_fmtron_samples as fm  # noqa: E402


def load_vibe():
    path = Path(os.environ.get("FMTRON_VIBE_GEN", r"C:\Users\User\Vibe-FMtron\tools\gen_samples.py"))
    spec = importlib.util.spec_from_file_location("vibe_gen", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def measure_pitch(x, sr=16000):
    """(midi_float, confidence) via harmonic-sum FFT on a steady window + autocorrelation check."""
    a, b = int(0.35 * sr), int(0.85 * sr)
    if len(x) < b:
        a = max(0, len(x) // 3)
        b = max(a + 2048, min(len(x), a + int(0.5 * sr)))
    seg = np.asarray(x[a:b], dtype=float)
    if len(seg) < 2048 or np.max(np.abs(seg)) < 1e-6:
        return None, 0.0
    seg = seg * np.hanning(len(seg))
    # confidence: normalized autocorrelation at the chosen period (low = unpitched/noisy)
    sub = np.asarray(x[a:b], dtype=float)
    sub = sub - np.mean(sub)
    ac = np.correlate(sub, sub, mode="full")[len(sub) - 1:]
    if ac[0] <= 0:
        return None, 0.0
    ac = ac / ac[0]
    # FFT peak candidates scored by harmonic sum; take the LOWEST candidate within 70% of the
    # best score (fundamental over its own octave, which wins naive peak-picking on winds).
    N = 1 << 15
    spec = np.abs(np.fft.rfft(seg, n=N))
    freqs = np.fft.rfftfreq(N, 1 / sr)
    band = np.where((freqs >= 30) & (freqs <= 1200))[0]
    order = band[np.argsort(spec[band])[::-1]]
    cands = []
    for idx in order:
        f = float(freqs[idx])
        if any(abs(f - c) < 0.04 * c for c in cands):
            continue
        cands.append(f)
        if len(cands) >= 40:
            break
    def harm(f):
        s = 0.0
        for k in (1, 2, 3, 4, 5):
            j = int(round(f * k * N / sr))
            if j < len(spec):
                s += spec[j] / k
        return s
    scored = [(harm(f), f) for f in cands]
    if not scored:
        return None, 0.0
    best = max(sc for sc, _ in scored)
    f0 = min(f for sc, f in scored if sc >= 0.7 * best)
    # parabolic peak refinement on the fundamental bin
    j = int(round(f0 * N / sr))
    if 0 < j < len(spec) - 1:
        y0, y1, y2 = spec[j - 1], spec[j], spec[j + 1]
        d = max(-1.0, min(1.0, 0.5 * (y0 - y2) / max(1e-12, (y0 - 2 * y1 + y2))))
        f0 = (j + d) * sr / N
    lag = sr / f0
    li = int(round(lag))
    conf = float(ac[min(li, len(ac) - 1)]) if 0 <= li < len(ac) else 0.0
    midi = 69.0 + 12.0 * math.log2(f0 / 440.0)
    return midi, conf


def ima_decode(data, n):
    steps = sio.IMA_STEP
    adj = sio.IMA_IDX
    pred = idx = 0
    out = []
    for byte in data:
        for code in (byte & 15, byte >> 4):
            step = steps[idx]
            vd = step >> 3
            if code & 4:
                vd += step
            if code & 2:
                vd += step >> 1
            if code & 1:
                vd += step >> 2
            pred = pred - vd if code & 8 else pred + vd
            pred = max(-32768, min(32767, pred))
            idx = max(0, min(88, idx + adj[code & 7]))
            out.append(pred)
            if len(out) >= n:
                return out
    return out


def rms(v):
    return math.sqrt(sum(x * x for x in v) / max(1, len(v)))


def audit_fm1():
    rows = []
    for rel, name, cat, excl, incl in fm.MELLOTRON:
        off = fm._lib_off(rel, name)
        src = fm.pick_note_file(fm.CC0 / rel, fm.MELLO_ROOT, (excl,) if excl else (), incl, off)
        sr, x = sio.read_any_wav(src)
        x = fm.trim(x, sr)
        x16 = sio.resample(x, sr, fm.MELLO_RATE)
        _fn = fm._note_any(src.stem)
        fnote = (_fn + off + fm.FINE_CENTS.get(name, 0) / 100.0) if _fn >= 0 else -1
        meas, conf = measure_pitch(x16)
        s_i16, loop = fm.pack_mellotron(x16, fm.MELLO_RATE)
        enc, _st = sio.ima_encode(s_i16, loop[0] if loop else len(s_i16))
        dec = ima_decode(bytes(enc), len(s_i16))
        ls, le = loop if loop else (len(dec), len(dec) - 1)
        steps = ([abs(dec[i + 1] - dec[i]) for i in range(max(0, ls - 400), min(len(dec) - 1, ls + 400))]
                 + [abs(dec[i + 1] - dec[i]) for i in range(max(0, le - 400), min(len(dec) - 1, le))])
        med = sorted(steps)[len(steps) // 2] if steps else 1
        seam = abs(dec[ls] - dec[le]) if loop and ls < len(dec) and le < len(dec) else 0
        click = seam / max(1.0, med)
        atk = rms(dec[: int(0.1 * 16000)])
        pre = rms(dec[ls - int(0.1 * 16000):ls]) if loop else 0.0
        lstart = rms(dec[ls:ls + int(0.25 * 16000)]) if loop else 0.0
        lend = rms(dec[le - int(0.25 * 16000) + 1:le + 1]) if loop else 0.0
        peak = max((abs(v) for v in dec), default=0)
        rows.append(dict(name=name, src=str(src), fnote=fnote, meas=meas, conf=conf,
                         err_cents=(meas - fnote) * 100 if (meas is not None and fnote >= 0) else None,
                         click=click, atk=atk, pre=pre, lstart=lstart, lend=lend, peak=peak, looped=bool(loop)))
    return rows


def audit_vibe():
    vg = load_vibe()
    rows = []
    for entry in vg.CATALOG:
        rel, name, excl = entry[:3]
        include, maxr = (list(entry[3:5]) + ["", 7])[:2]
        by_note = {}
        for p in (vg.CC0 / rel).rglob("*.wav"):
            if include and include not in p.name:
                continue
            if excl and excl in p.name:
                continue
            note = vg._note_any(p.stem)
            if note < 0:
                continue
            note += {"VIBES": 12, "CONCH": 4, "HARP": 0, "SOLO VLN": 0, "DUDUK": 1}.get(name, 12 if (rel.startswith("VSCO-2-CE/") or rel.startswith("VCSL/") or name in ("BARI SAX",)) else (-12 if name == "ERHU" else 0))
            key = (vg._vel_rank(p.name), str(p))
            if note not in by_note or key < by_note[note][0]:
                by_note[note] = (key, p)
        notes = sorted(by_note)
        if not notes:
            raise SystemExit(f"no note wavs in {vg.CC0 / rel}")
        if len(notes) > 1 and maxr > 1:   # mirrors gen_samples.add_instrument root selection
            idxs = sorted(set(round(i * (len(notes) - 1) / (maxr - 1)) for i in range(maxr)))
        elif len(notes) > 1:
            idxs = [(len(notes) - 1) // 2]
        else:
            idxs = [0]
        for i in idxs:
            note = notes[i]
            src = by_note[note][1]
            sr, x = vg.sio.read_any_wav(src)
            x = vg.trim(x, sr)
            x16 = vg.sio.resample(x, sr, vg.MELLO_RATE)
            meas, conf = measure_pitch(x16)   # pitch only: packing here would be discarded work
            err = (meas - note) * 100 if meas is not None else None
            rows.append(dict(name=name, src=str(src), fnote=note, meas=meas, conf=conf, err_cents=err))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vibe", action="store_true")
    args = ap.parse_args()
    rows = audit_vibe() if args.vibe else audit_fm1()
    print(f"# {'Vibe roots' if args.vibe else 'FM-1 catalog'}: {len(rows)} entries\n")
    bad_pitch = [r for r in rows if r["err_cents"] is not None and abs(r["err_cents"]) > 50]
    unpitched = [r for r in rows if r["conf"] < 0.35]
    print(f"pitch errors >50c: {len(bad_pitch)}; low-confidence (unpitched?): {len(unpitched)}")
    for r in sorted(bad_pitch, key=lambda r: -abs(r["err_cents"])):
        print(f"  PITCH {r['name']:12} file-note={r['fnote']} measured={r['meas']:.2f} err={r['err_cents']:+.0f}c conf={r['conf']:.2f} {Path(r['src']).name}")
    if not args.vibe:
        clicks = sorted(rows, key=lambda r: -r["click"])
        print("\nworst loop seams (click ratio vs median step, >6 = audible):")
        for r in clicks[:20]:
            print(f"  SEAM {r['name']:12} click={r['click']:.1f} atk={r['atk']:.0f} preloop={r['pre']:.0f} loopstart={r['lstart']:.0f} loopend={r['lend']:.0f} peak={r['peak']}")
        bal = [r for r in rows if r["lend"] > 0 and r["lstart"] > 0 and (r["lstart"] / r["lend"] < 0.6 or r["lstart"] / r["lend"] > 1.7)]
        print(f"\nwrap-balance outliers (loopstart/loopend RMS outside 0.6..1.7 = swell/duck per repeat): {len(bal)}")
        for r in sorted(bal, key=lambda r: abs(math.log(max(1e-9, r["lstart"] / max(1e-9, r["lend"])))), reverse=True)[:15]:
            print(f"  BAL {r['name']:12} ratio={r['lstart']/r['lend']:.2f} atk={r['atk']:.0f} pre={r['pre']:.0f} start={r['lstart']:.0f} end={r['lend']:.0f}")
    print("\nlow-confidence list:", ", ".join(r["name"] for r in unpitched[:40]))


if __name__ == "__main__":
    main()
