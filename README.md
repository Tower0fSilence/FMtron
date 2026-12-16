<p align="center"><b style="font-size:34px;letter-spacing:.14em">FMTRON</b></p>

<p align="center"><b>A Mellotron-style tape rompler for the M-VAVE FM-1.</b><br>
Free and open source (GPL-3.0), based on <a href="https://github.com/hugelton/Felucca">Felucca</a> / SLOOP by Leo Kuroshita (HÃ¼gelton Instruments).
</p>

<p align="center">
<a href="https://tower0fsilence.github.io/FMtron/webapp/emulator/"><b>Try FMtron online</b></a> Â·
<a href="https://tower0fsilence.github.io/FMtron/webapp/editor/fmtron-editor.html">Sample editor &amp; installer</a> Â·
<a href="https://tower0fsilence.github.io/FMtron/webapp/backup/">Backup, arrangement &amp; record</a> Â·
<a href="https://tower0fsilence.github.io/FMtron/webapp/cheatsheet.html">Cheat sheet</a> Â·
<a href="https://tower0fsilence.github.io/FMtron/firmware/fmtron.fwsc">Download firmware</a> Â·
<a href="https://github.com/Tower0fSilence/FMtron/releases">Releases</a>
</p>

---

FMTRON turns the FM-1 into a four-track tape groovebox: **three tracks of Mellotron tape
instruments and a fixed CC0 drum kit**, keeping the full SLOOP sequencer workflow.

- **12 tape instruments on the device, chosen by you.** The web sample editor holds
  125 CC0 instruments (every instrument in the VSCO 2 CE + VCSL trees we carry, plus
  single-recording CC0 finds under `extra/`, one A3
  tape sample each, pitched across the keyboard): pick any 12, put them in slot order,
  optionally rename the slots â€” the editor builds a custom 12-slot firmware and installs
  it over USB. You can also drop in your **own WAVs** ("Your own tapes"): trimmed,
  looped and packed like the library.
- **Rhythm section, your choice of one:** at Install, pick ONE kit to upload with the
  firmware â€” **TAPE** (CC0 acoustic kit), **ETHNIC** (world hand percussion), **ORCHESTRAL**
  (timpani/concert percussion), **FOUND** (brake drum, anvil, log drum, ratchetâ€¦),
  **GHANA** (bobobo drums), **RUSTY** (Karoryfer Big Rusty kit), **SWIRLY**
  (Karoryfer brushed soft-jazz kit: brush stirs, flutters, brushed cymbals) or
  **RUSTY BRUSH** (the Big Rusty kit played with brushes).
  16 lanes at 8 kHz, hidden low-pass and gentle bus saturation; the DEEP/TIGHT/BRIGHT/DUST
  treatments still apply on top.
- **Per-instrument varispeed:** MkII-style tape speed, Â±10 % continuous, saved per slot.
- **Per-track tape character (FX > TAPE page):** SAT (saturation), WOW (slow pitch wander),
  FLUT (fast flutter) and WEAR (worn-tape dropouts, pitch jitter and crackle) per synth
  track â€” every sound gets Mellotron character from the same chain, all off at zero.
- **Tape hiss:** a real tape-noise loop as the TEXTURE bed (SRC OFF/TAPE, LEVEL default 32),
  under the tape tracks only â€” never on the drums.
- **FX:** reverb, delay, drive, chorus, HP and LP filters.
- **Both flash chips:** P25Q80 (older units) and UC25HQ80 (newer units) are both supported,
  in the app, the recovery mode and the update loader.

Boot and HOME both show the Mellotron tape animation; on the TRACKS screen the selected
track's line is reversed ice blue. Everything is played live â€” no factory patterns.

## Try it in your browser

- **Emulator (FMtron preinstalled):** https://tower0fsilence.github.io/FMtron/webapp/emulator/
- **Sample editor &amp; installer:** https://tower0fsilence.github.io/FMtron/webapp/editor/fmtron-editor.html
- **Backup, arrangement &amp; live capture:** https://tower0fsilence.github.io/FMtron/webapp/backup/
  (save/restore everything, edit the song order live on the device, record the USB audio output to WAV)
- **Cheat sheet:** https://tower0fsilence.github.io/FMtron/webapp/cheatsheet.html
- **Firmware package:** https://tower0fsilence.github.io/FMtron/firmware/fmtron.fwsc
- **Repository:** https://github.com/Tower0fSilence/FMtron
- **Release v1.9.25:** https://github.com/Tower0fSilence/FMtron/releases/tag/v1.9.25

## Install

Use the **web sample editor** â€” live at
https://tower0fsilence.github.io/FMtron/webapp/editor/fmtron-editor.html
(or the locally built `fmtron-editor.html`, see [Building](#building)) in Chrome or Edge:

1. **Sample edit** â€” tick exactly 12 instruments, reorder with â†‘ â†“, rename if you like
   (or tape your own WAVs in "Your own tapes" first).
2. **Install** â€” choose the rhythm section (TAPE / ETHNIC / ORCHESTRAL / FOUND / GHANA / RUSTY â€” one kit
   is uploaded), connect the FM-1 by USB, **Connect FM-1**, then **Install selected**.
   This works from any FM-1 firmware (stock, Sloop/Felucca, Clipper, Echofield, forks):
   the device stages the update loader, is written, and reboots. If it is already in
   update mode, Install resumes the write. Download .fwsc is there as a fallback
   (install it with M-UPGRADE).

If the current firmware has no USB update: power off, hold **OCTâˆ’** while turning on
(USB RESCUE), then press Install again.

## Building

Requires the JieLi AC79 SDK and the JieLi Linux toolchain (see `tools/get_toolchain.sh`
in the upstream SLOOP repo), plus Docker on Windows:

```powershell
$env:JIELI_TOOLCHAIN='C:\path\to\jieli-linux-toolchains'
$env:AC79_SDK='C:\path\to\fw-AC79_AIoT_SDK'
$env:JIELI_DOCKER_IMAGE='debian:bookworm-slim'
python tools/build.py
```

Outputs in `build/`: `fmtron.fwsc` (package, identity `FM-1_9210`), `fmtron.bin`,
`fmtron-editor.html` (self-contained sample editor + installer) and
`fmtron-editor-data.json`.

Instrument sources are CC0 sparse checkouts of Versilian's VSCO 2 CE and VCSL on disk
(`FMTRON_CC0` root override, `FMTRON_TAPE` for the hiss file; see
`tools/gen_fmtron_samples.py` and `CLEARED_BANKS.md`).

## Compatibility

- FM-1 units with **P25Q80** (`0x856014`) and **UC25HQ80** (`0xB36014`) flash â€” both are
  1 MiB parts using the same plain SPI NOR commands; the firmware, recovery mode and
  loader accept either and refuse unknown parts.
- Installs over stock firmware, SLOOP/Felucca and its forks, other FM-1 firmwares,
  USB RESCUE, and the update loader itself (resume).

## Documentation

- [Cheat sheet](https://tower0fsilence.github.io/FMtron/webapp/cheatsheet.html) â€” controls at a glance ([source](docs/webapp/cheatsheet.html))
- `GUIDE.md` / `SLOOP.md` â€” the upstream SLOOP manuals; the sequencer workflow,
  layers, saving and effects are shared with FMtron (differences are in the cheat sheet)

## Credits and licence

FMtron is free software under the **GNU GPL-3.0**, based on Felucca / SLOOP by
Leo Kuroshita (@kurogedelic) and the JieLi AC79 SDK.

Sample sources (converted and processed at build time, `tools/gen_fmtron_samples.py`).
Every sample in the bank is **CC0 1.0** — free for any use, no attribution required
(sources named below):

- **Versilian Studios — VSCO 2 CE + VCSL (CC0 1.0)** (99 of the 125 editor instruments, plus the TAPE/ETHNIC/ORCHESTRAL/FOUND drum kits):
  - VSCO 2 CE: flute, oboe, clarinet, bassoon, piccolo, violin/viola/cello sections, solo violin, contrabass, horn, trumpet, tenor trombone, tuba, concert harp, glockenspiel, marimba, xylophone, tubular bells, pizzicato strings, tremolo strings, muted trumpet, old trombone (+ buzz/vibrato), muted horn, timpani rolls.
  - VCSL: tenor sax, baroque/soprano/tenor/bass recorders, pipe + renaissance organs, Yamaha upright, Knight upright, Steinway B grand, French harpsichord, bowed psaltery, wine glasses, harmonicas, saxello, ocarinas, concert + folk harps, strumstick, dan tranh, TX81Z Clavisynth, kalimbas/mbiras/nyunga, struck idiophones (agogo-vibraslap, both gongs), anvil; didgeridoo, bowed vibraphone and ocean drum from VCSL raw files.
- **Karoryfer Samples (CC0)**: Bear Sax (bari sax), War Tuba, Weresax (alto sax), Ergo (bowed bass), erhu. Drum kits: Gogodze I (GHANA), Big Rusty (RUSTY), Swirly Drums brushed kit (SWIRLY), Big Rusty brush articulations (RUSTY BRUSH).
- **FreePats (CC0)**: accordion, bagpipe, drawbar organ, distorted guitar, ukulele, hang, tubular bells, xylophone.
- **Individual CC0 singles**: Freesound (harmonium, singing bowl, bullroarer, duduk, choir, tanpura, conch, sho, djembe, EBow guitar); Wikimedia Commons (shakuhachi, whirly tube); OpenGameArt CC0 Moog Theremini pack (theremin).
- **Tape hiss**: stecman, CC0 (Freesound 375984).

See [`SAMPLE_SOURCES.md`](SAMPLE_SOURCES.md) for the full audit and
[`CLEARED_BANKS.md`](CLEARED_BANKS.md) for the full inventory.

Unofficial firmware, without warranty: you install it at your own risk.
