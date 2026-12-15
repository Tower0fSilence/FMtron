# Mellotron character — deep analysis & replication spec

What a Mellotron does to *any* sound, so FMtron can impose it on any sample
(Mellotron recordings, mojomills tape instruments, user editor picks, audio-in).

## 1. The instrument is the processing

A Mellotron is not a sampler with an effect at the end — it is 35 independent
tape machines (one per key), each with its own head, felt pad and pinch roller,
sharing one capstan/motor. Every artifact below is *mechanical*, which is why
per-note and per-voice randomness matters more than any static EQ.

## 2. Filtering / EQ character

| Effect | Physics | Audible result |
|---|---|---|
| **Bandwidth ceiling ≈ 50 Hz – 12 kHz** (M400 manual: ±3 dB reproduce response) | Playback head **gap loss** (effective gap length) + spacing/azimuth losses; 7.5 ips tape wavelength losses | Dark, mellow top end; no air above ~12 kHz. This is the single biggest "Mellotron" cue after wow |
| **Head bump** (low-end lift, ~45–100 Hz, machine-dependent) | Long wavelengths leak into the head core front/back/sides → constructive addition at low frequencies | Weight/warmth in the low mids-bass; interacts with saturation (more LF → more compression) |
| **HF rolloff varies per key** | Individual pad heights, tape tensions, head azimuths | Ensemble "movement": chords never phase-lock; per-note HF varies |
| **Contour/azimuth dullness** | Misaligned head azimuth = HF comb loss; worn heads, dirty heads | Some notes simply sound duller — tape-to-tape and key-to-key variance |

Static EQ alone gets you maybe 40% of the character. The rest is time-varying.

## 3. Time / pitch character (the heart of it)

- **Wow (≲6 Hz speed variation)** — capstan eccentricity, belt, spring tension.
  Slow pitch undulation; "seasick" on sustained notes.
- **Flutter (6–15 Hz)** — motor/pinch-roller irregularity; badly-behaved vibrato.
- **Scrape flutter** — high-frequency stiction vibration of tape against heads;
  SOS's Hugh Robjohns argues this, not wow/flutter, is the most significant
  subliminal tape element (adds roughness/harmonics around sustained tones).
- **Attack pitch droop** — tape starts at rest; capstan acceleration takes a few ms,
  so every note attacks slightly flat and settles to pitch. Faster/harder attacks
  droop more. In chords each voice settles at a different moment — ensemble smear.
- **Release artifact** — pinch roller lifts, tension snaps back: faint click /
  pitch blip on release (players learned to lift gently).
- **Torque sag** — pressing many keys instantaneously loads the capstan:
  global pitch dips under dense chords, recovers after.
- **Per-key rate offsets** — each of the 35 transports has its own tolerances:
  sustained chords spread in tuning like a real string section (and each
  recorded note on the source tapes already had its own pitch/timbre/volume
  undulations from separate takes).

## 4. Saturation & wear

- **Tape saturation** — magnetic particles saturate asymmetrically → soft,
  even-order-leaning harmonic distortion + HF compression (loud sounds lose top).
  Pre-emphasis × de-emphasis interaction: saturation flattens the HF boost,
  so driven material sounds darker (Strymon's "dynamic fatness").
- **Wear** — oxide literally rubs off with every pass over the head: HF loss
  grows, random pitch dropouts and crackle increase, eventually the tape
  squeaks and tears. Arturia's Wear knob models pitch randomness + distortion.
- **Print-through** — signal magnetizes adjacent tape layers (≈ −50 dB pre/post-echo
  ghosts, worse on old, loud tapes). Subtle on Mellotron strips, present on worn tapes.
- **Dropouts** — oxide damage & stretching: momentary level/pitch holes, wow spikes.

## 5. Machine sounds (must be on the master, gated by transport)

| Sound | Source | When |
|---|---|---|
| **Flywheel/motor run** | Heavy flywheel + motor, constant while powered | Always (very low) — Arturia's *Mechanics*, Tape MELLO-FI's *Mechanics* |
| **Key-on click/thock** | Pinch roller + felt hitting the capstan at note start | Per note attack (Redtron's randomized "Mellotronic Click Switch") |
| **Tape hiss** | Tape + electronics noise floor, constant | Always while powered; Arturia's *Noise Floor* is a recording of a real Mellotron's noise, with a **noise gate** option |
| **Rewind spring return** | Sprung pulley pulling the played tape back on release | Note-off / end-of-tape (the classic Mellotron "sproing") |
| **End-of-tape stall** | Tape exhausted after ≈8 s; sound dies, spring snaps back | Hard stop per note |

## 6. The replication chain (any sample → Mellotron character)

Order matters (record → tape → head → preamp), mirroring Arturia's
Tape MELLO-FI segmentation (Preamp → Tape → Output):

1. **Input gain + pre-emphasis** — HF shelf boost before saturation so driven
   material darkens like real tape (pre↑ × saturation flattening × de↓).
2. **Tape saturation** — soft-clip (tanh works), modest drive, auto gain-comp.
3. **Wear/dropout layer** — slow random gain dips + tiny random pitch jumps,
   amount scales with "tape age"; crackle via sparse transients.
4. **Transport pitch modulation** — per-voice, never global-only:
   wow (0.2–0.8 Hz slow sine/random walk, ±0.1–0.3%) + flutter (5–12 Hz, smaller)
   + scrape flutter (bandpassed noise AM/FM, subtle) + **attack droop**
   (first 30–80 ms: −20…−60 cents easing to nominal, velocity-scaled) +
   **release blip** (last ~20 ms on note-off) + per-voice rate offset (±0.15%).
5. **Playback EQ** — head bump (broad +2…+4 dB peak ≈60–90 Hz) + HF rolloff
   to the 12 kHz ceiling (gentle 2nd-order LP ≈ 10–14 kHz, slightly wobbly
   per voice) + subtle LF cut below ~40 Hz. This is the Mellotron's "tone" circuit.
6. **Mechanics/noise bed (master, gated)** — flywheel hum loop + hiss loop,
   both **gated by transport/voices** (no constant noise when stopped — the
   lesson FMtron already learned), key clicks randomized per attack,
   spring-return on release/end-of-tape.
7. **Preamp/EQ brightness** — the Mellotron's own electronics add a slight
   presence peak (Arturia's Tone circuit); keep small.
8. **Varispeed/speed** — ½×/1×/2× + ±10 % varispeed resampling (pitch and
   duration together, like real tape), motor Chua wander for the broken case.

Arturia Mellotron V's published parameter set maps 1:1 onto this:
Flutter · Tape Saturation · Mechanics · Noise Floor · Vel>Volume · AT>Flutter,
plus Tape MELLO-FI's Drive/Tone/Wear/Wow/Flutter/Tape-Stop. GForce M-Tron Pro IV:
Wow & Flutter (instability), Half Speed, Brake, Reverse, amp warmth/noise/saturation.

## 7. FMtron today vs. the spec

**Implemented (2026-12-15, both firmwares): per-track SAT / WOW / FLUT / WEAR**
— the four tape-character parameters exist per tape track (FM-1: FX > TAPE page,
project format 7; Vibe: LFO page ENC3/ENC4 + touch bars + Editor sliders), all
default off (bit-identical audio at zero):

- **SAT** — per-track soft-clip drive on the track bus (FM-1 after DIST; Vibe
  pre-envelope after HP/LP), makeup-compensated.
- **WOW** — per-voice 0.45 Hz pitch wander (random phase per voice: each key is
  its own transport), up to ≈ ±52 cents.
- **FLUT** — per-voice 6 Hz flutter, up to ≈ ±26 cents.
- **WEAR** — per-voice smoothed random pitch jitter (≈ ±13 cents) plus per-track
  random level dropouts (~16 ms dips) and crackle pops.

The existing LFO→pitch layer and the master Broken Machine (Vibe Chua motor;
FM-1 DIST/INSERT/DUST) remain as additional layers on top.

| Element | FMtron (FM-1 + Vibe) | Remaining gap |
|---|---|---|
| Bandwidth | 16 kHz ADPCM + per-track LP (to 14 kHz); master 45 Hz HP + head-contour shelf added 2026-12-16 (§9) | Fixed 12 kHz LP not needed (16 kHz zones already ceiling at 8 kHz) |
| Wow/flutter | LFO layer + per-track WOW/FLUT ✓ + Chua motor (Vibe) | Attack droop per voice, scrape flutter |
| Saturation | Per-track SAT ✓ + Broken SAT (master, Vibe) + DIST/DRV (FM-1) | Pre-emphasis interaction |
| Wear/dropouts | Per-track WEAR ✓ + Broken dips/crackle (master) | — |
| Hiss | Real loop, **gated** to transport/voices ✓ | Flywheel/mechanics bed, key clicks |
| Attack character | Tape ADSR samples keep natural attacks; tape ramp-up droop added 2026-12-16 (§9) | Release blip not modelled |
| Print-through | — | Optional −50 dB ghost — probably skip |

## 8. Implementation plan (both firmwares, shared chain) — steps 3/5 done (SAT/WOW/FLUT/WEAR + editor import); 1/2/4 remain as enhancements

Master chain inserted before the existing FX/dry mix, driven by ONE
"Mellotron character" amount plus the existing Broken Machine extras:

1. Pre-emphasis HF shelf → saturation (existing drive) → de-emphasis
2. Head bump peak (60–90 Hz) + fixed 12 kHz ceiling LP (per voice, slight wobble)
3. Per-voice transport: wow + flutter + scrape + attack droop + release blip;
   existing Chua motor stays as the extreme/Broken mode on top
4. Master mechanics bed: flywheel hum + hiss (already gated) + randomized key
   clicks (reuse the CC0 AviZiv/Patitodilluvio_ machine sounds, sliced in the
   generator) + spring-return tick on note-off of looped voices
5. Web editor "tape your own" import runs the same trim/loop/ADPCM packing,
   so user WAVs inherit the identical character chain — the Arturia model.

Sources: Artyuria Mellotron V manual & Tape MELLO-FI manual; SOS (Robjohns on scrape
flutter; M4000 review); Tonalux physics breakdown; MTG/ARP journal Mellotron detection
study; Echoes Mellotron Laboratories (how it works); Strymon tape dynamics white paper;
MRL equalization fundamentals; Streetly/Mellotron service literature via mellotron.com.

## 9. Update 2026-12-16 — second research round, implemented in both firmwares

Fresh evidence gathered against the M400 owner's manual and current emulation
practice (GForce M-Tron Pro IV, Arturia Tape MELLO-FI, the open-source Spool
VCV module), then applied where it is audible character rather than nostalgia:

**Manual-confirmed hardware facts.** Tape velocity 7.5 ips; reproduce
50 Hz–12 kHz ±3 dB on a modified NARTB characteristic; tone control ≈12 dB cut
at 10 kHz; signal chain headblock (35 heads in series) → preamp (modified-NARTB
EQ + tone) → line amp. At 7.5 ips the gap-loss null sits at 12–15 kHz
(12 kHz = 0.625 mil wavelength) and the head contour effect is modest
(Ampex: at 7½ ips the problem is reduced, at 3¾ practically gone) — so the
shelf below is deliberately gentle, not the +2…+4 dB peak §6.5 estimated.

**Shipped this round** (always-on tape character, no new parameters, defaults
unchanged elsewhere):

1. **Tape ramp-up (attack droop, §3/§6.4)** — each voice starts ≈20 cents flat
   and settles with a ≈24 ms half-life, before its loop start only (no re-droop
   per repeat; unison-delayed voices ramp from their own start).
2. **Motor sag (§3)** — the shared capstan slows under load: from the 6th
   sounding tape voice, pitch dips ≈3 cents per extra voice, capped ≈20 cents
   (the CMC-10 behaviour players worked around with crawling-spider chords).
3. **Per-tape variation (§3, §6.4)** — deterministic per note+zone micro-detune
   (±6.25 cents FM-1, ±5.25 cents Vibe) and level variation (±3%): the same
   tape gives the same offset on every press, neighbours differ. This is the
   measurable form of "each note was its own recording and its own transport".
4. **Two-component wow (§6.4, after Spool)** — a 0.31 Hz wander under the
   0.45 Hz wow at half amplitude, so WOW reads as transport wander, not vibrato.
5. **Master tape output chain (§6.5, simplified)** — 45 Hz high-pass (below the
   50 Hz reproduce spec) + low shelf (+1.5 dB under ≈100 Hz, the contour
   effect), after saturation/hiss, before the master limiter. No fixed HF
   ceiling LP: the 16 kHz zones already end at 8 kHz.

6. **Per-sample loop-point + crossover optimisation** — every instrument's/root's
   loop start and crossover length are recalculated individually: coarse search
   (post-transient range, constant-normaliser scoring, transient-leak and
   30 ms junction-jump penalties), then fine search (±5 ms at 1 ms steps) scored
   on simulated splices themselves (steps, morph dips, level jumps), choosing
   the crossover per sample (10–100 ms). Measured on decoded audio over all
   125 FM-1 instruments: median composite defect score 3.06 → 0.93, worst
   14.2 → 7.7, no seam/junction step above ~5× the local median step anywhere;
   the previously worst offenders (tenor sax, harp, piano) now score
   0.25 / 0.65 / 0.83 with junction level ratios ≤1.5×. (Earlier defect found
   by this diagnostic: scoring normalised by each candidate's own start RMS
   rewarded loud transient starts, and coarse 5 ms grids could not
   phase-align periods of ~70 samples.)

Correction same day: stage B v1 over-weighted transient avoidance — it picked
quiet-tail loop heads (the sustain ducked away after the attack) and 100 ms
crossovers (heard as a delay-echo smear at every wrap). Rebalanced with strong
attack-tail level penalties in both stages and crossover capped at 30 ms:
final measured median 0.94, worst 6.4, no steps >6; piano junction level
1.47× (not 3.66×), tenor sax/harp/piano scores 0.25/0.93/0.84. Crossovers are
also coherence-aware since then: when the two segments being morphed are
phase-incoherent (correlation ≈0, the usual case), the morph drops to 3–6 ms
instead of smearing two copies of the tone together (perceived as echo);
69 of 125 instruments now splice in 3 ms.

**Still deliberate gaps:** pre-emphasis → saturation → de-emphasis pairing
(§8.1; SAT exists without the pre/de pair), scrape flutter, a mechanics bed
(key clicks/spring return — WEAR crackle covers the audible grit), per-voice
HF wobble/azimuth darkening (§2), and the 8-second hard tape limit (loops
retained by design). The §8 plan therefore stands at: steps 3/5 done in the
previous round, the droop/sag/variation/head-bump parts of 3/5 done now;
1 (pre-emphasis) and 4 (mechanics bed) remain open enhancements.

Additional sources 2026-12-16: M400 Owner's Manual technical specification
(smemmusic.ch PDF); Tonalux, "Each Key Is Its Own Tape Machine" (gap null,
attack droop, per-voice spread); Echoes Mellotron Laboratories (torque
interaction, per-key pad/roller adjustments); Ampex *Basic Concepts of Tape
Recording* and the NAB reproducing standard (contour effect vs speed);
GForce M-Tron Pro IV documentation (wow/flutter + instability, Brake);
Spool manual (RAMP 0–60 ms, two-component wow, shared-capstan argument).
