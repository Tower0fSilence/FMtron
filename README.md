<p align="center"><b style="font-size:34px;letter-spacing:.14em">FMTRON</b></p>

<p align="center"><b>A Mellotron-style tape groovebox for the M-VAVE FM-1.</b><br>
Load real tape-flute/strings/brass/choir-style sounds, sequence them, and shape them with tape character.<br>
Free and open source (GPL-3.0), based on <a href="https://github.com/hugelton/Felucca">Felucca</a> / SLOOP by Leo Kuroshita (Hügelton Instruments).
</p>

<p align="center">
<a href="https://tower0fsilence.github.io/FMtron/webapp/emulator/"><b>Try FMtron online</b></a> ·
<a href="https://tower0fsilence.github.io/FMtron/webapp/editor/fmtron-editor.html">Sample editor &amp; installer</a> ·
<a href="https://tower0fsilence.github.io/FMtron/webapp/backup/">Backup, arrangement &amp; record</a> ·
<a href="https://tower0fsilence.github.io/FMtron/webapp/cheatsheet.html">Cheat sheet</a> ·
<a href="https://tower0fsilence.github.io/FMtron/firmware/fmtron.fwsc">Download firmware</a> ·
<a href="https://github.com/Tower0fSilence/FMtron/releases">Releases</a>
</p>

---

FMTRON turns the FM-1 into a **4-track tape groovebox**: 3 Mellotron-style tape tracks + 1 drum track, with the full SLOOP sequencer workflow (patterns, song mode, live play).

**Why it’s fun/strong:**
- **Real instrument bank, your choice.** 78 CC0 instruments in the web editor (VSCO 2 CE/VCSL + curated CC0 extras), 12 loaded on the device at a time. Pick your set, reorder/rename slots, or import your own WAVs.
- **Tape sound, not just samples.** Per-track **SAT / WOW / FLUT / WEAR** plus varispeed gives worn-tape movement and grit. Real tape-hiss texture can sit under the tape tracks.
- **Playable groovebox workflow.** SLOOP sequencer, drums, FX (reverb/delay/drive/chorus/filters), and live performance controls.
- **MIDI performance controls (new).** CC3 tape stop/start, CC9 half-speed, CC14 8s/loop end, CC15 darkness (pitch down), CC20 loom (swell), CC21 linger restart (auto-restart while held).
- **Easy to try/install.** Browser emulator, web editor/installer over USB, backup/arrangement/record tool, and support for both FM-1 flash chips (P25Q80 / UC25HQ80).

**Details**
- **Drum kits (pick 1 at install):** TAPE, ETHNIC, ORCHESTRAL, FOUND, GHANA, RUSTY, SWIRLY, RUSTY BRUSH.
- **Tape character (FX > TAPE):** SAT, WOW, FLUT, WEAR per synth track (all off = clean).
- **Varispeed:** MkII-style tape speed, ±10% per instrument slot.
- **Works with:** P25Q80 and UC25HQ80 FM-1 units; installs over stock/SLOOP/Felucca/forks or USB RESCUE.

Boot and HOME both show the Mellotron tape animation; on the TRACKS screen the selected
track's line is reversed ice blue. Everything is played live — no factory patterns.

## Try it in your browser

- **Emulator (FMtron preinstalled):** https://tower0fsilence.github.io/FMtron/webapp/emulator/
- **Sample editor &amp; installer:** https://tower0fsilence.github.io/FMtron/webapp/editor/fmtron-editor.html
- **Backup, arrangement &amp; live capture:** https://tower0fsilence.github.io/FMtron/webapp/backup/
  (save/restore everything, edit the song order live on the device, record the USB audio output to WAV)
- **Cheat sheet:** https://tower0fsilence.github.io/FMtron/webapp/cheatsheet.html
- **Firmware package:** https://tower0fsilence.github.io/FMtron/firmware/fmtron.fwsc
- **Repository:** https://github.com/Tower0fSilence/FMtron
- **Release v1.9.54:** https://github.com/Tower0fSilence/FMtron/releases/tag/v1.9.54

## Install

Use the **web sample editor** — live at
https://tower0fsilence.github.io/FMtron/webapp/editor/fmtron-editor.html
(or the locally built `fmtron-editor.html`, see [Building](#building)) in Chrome or Edge:

1. **Sample edit** — tick exactly 12 instruments, reorder with ↑ ↓, rename if you like
   (or tape your own WAVs in "Your own tapes" first).
2. **Install** — choose the rhythm section (TAPE / ETHNIC / ORCHESTRAL / FOUND / GHANA / RUSTY — one kit
   is uploaded), connect the FM-1 by USB, **Connect FM-1**, then **Install selected**.
   This works from any FM-1 firmware (stock, Sloop/Felucca, Clipper, Echofield, forks):
   the device stages the update loader, is written, and reboots. If it is already in
   update mode, Install resumes the write. Download .fwsc is there as a fallback
   (install it with M-UPGRADE).

If the current firmware has no USB update: power off, hold **OCT−** while turning on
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

- FM-1 units with **P25Q80** (`0x856014`) and **UC25HQ80** (`0xB36014`) flash — both are
  1 MiB parts using the same plain SPI NOR commands; the firmware, recovery mode and
  loader accept either and refuse unknown parts.
- Installs over stock firmware, SLOOP/Felucca and its forks, other FM-1 firmwares,
  USB RESCUE, and the update loader itself (resume).

## Documentation

- [Cheat sheet](https://tower0fsilence.github.io/FMtron/webapp/cheatsheet.html) — controls at a glance ([source](docs/webapp/cheatsheet.html))
- `GUIDE.md` / `SLOOP.md` — the upstream SLOOP manuals; the sequencer workflow,
  layers, saving and effects are shared with FMtron (differences are in the cheat sheet)

## Credits and licence

FMtron is free software under the **GNU GPL-3.0**, based on Felucca / SLOOP by
Leo Kuroshita (@kurogedelic) and the JieLi AC79 SDK.

Sample sources (converted and processed at build time, `tools/gen_fmtron_samples.py`).
Every sample in the bank is **CC0 1.0** � free for any use, no attribution required
(sources named below):

- **Versilian Studios � VSCO 2 CE + VCSL (CC0 1.0)** (56 of the 78 editor instruments, plus the TAPE/ETHNIC/ORCHESTRAL/FOUND drum kits):
  - VSCO 2 CE: flute, oboe, clarinet, bassoon, piccolo, violin/viola/cello sections, solo violin, contrabass, horn, trumpet, tenor trombone, tuba, concert harp, glockenspiel, marimba, xylophone, tubular bells, pizzicato strings, tremolo strings, muted trumpet, old trombone (+ buzz/vibrato), muted horn, timpani rolls.
  - VCSL: tenor sax, baroque/soprano/tenor/bass recorders, pipe + renaissance organs, Yamaha upright, Knight upright, Steinway B grand, French harpsichord, bowed psaltery, wine glasses, harmonicas, saxello, ocarinas, concert + folk harps, strumstick, dan tranh, TX81Z Clavisynth, kalimbas/mbiras/nyunga, struck idiophones (agogo-vibraslap, both gongs); didgeridoo, bowed vibraphone and ocean drum from VCSL raw files.
- **Karoryfer Samples (CC0)**: Bear Sax (bari sax), War Tuba, Weresax (alto sax), Ergo (bowed bass), erhu. Drum kits: Gogodze I (GHANA), Big Rusty (RUSTY), Swirly Drums brushed kit (SWIRLY), Big Rusty brush articulations (RUSTY BRUSH).
- **FreePats (CC0)**: accordion, bagpipe, drawbar organ, distorted guitar, ukulele, hang, tubular bells, xylophone.
- **Individual CC0 singles**: Freesound (harmonium, singing bowl, bullroarer, duduk, choir, tanpura, conch, sho, djembe, EBow guitar); Wikimedia Commons (shakuhachi, whirly tube).
- **Tape hiss**: stecman, CC0 (Freesound 375984).

See [`SAMPLE_SOURCES.md`](SAMPLE_SOURCES.md) for the full audit and
[`CLEARED_BANKS.md`](CLEARED_BANKS.md) for the full inventory.

Unofficial firmware, without warranty: you install it at your own risk.
