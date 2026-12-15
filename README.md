<p align="center"><b style="font-size:34px;letter-spacing:.14em">FMTRON</b></p>

<p align="center"><b>A Mellotron-style tape rompler for the M-VAVE FM-1.</b><br>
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

FMTRON turns the FM-1 into a four-track tape groovebox: **three tracks of Mellotron tape
instruments and a fixed Cassette drum kit**, keeping the full SLOOP sequencer workflow.

- **12 tape instruments on the device, chosen by you.** The web sample editor holds a
  24-instrument DecenTron library (one A3 tape sample per instrument, pitched across the
  keyboard): pick any 12, put them in slot order, optionally rename the slots — the editor
  builds a custom 12-slot firmware and installs it over USB.
- **Cassette drums, fixed:** 16 lanes at 8 kHz with 0.7 s tails, hidden low-pass and gentle
  bus saturation, cubic-interpolated playback.
- **Per-instrument varispeed:** MkII-style tape speed, ±10 % continuous, saved per slot.
- **Tape hiss:** a real tape-noise loop as the TEXTURE bed (SRC OFF/TAPE, LEVEL default 32),
  under the tape tracks only — never on the drums.
- **FX:** reverb, delay, drive, chorus, HP and LP filters.
- **Both flash chips:** P25Q80 (older units) and UC25HQ80 (newer units) are both supported,
  in the app, the recovery mode and the update loader.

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
- **Release v1.0.0:** https://github.com/Tower0fSilence/FMtron/releases/tag/v1.0.0

## Install

Use the **web sample editor** — live at
https://tower0fsilence.github.io/FMtron/webapp/editor/fmtron-editor.html
(or the locally built `fmtron-editor.html`, see [Building](#building)) in Chrome or Edge:

1. **Sample edit** — tick exactly 12 instruments, reorder with ↑ ↓, rename if you like.
   Cassette drums are always included.
2. **Install** — connect the FM-1 by USB, **Connect FM-1**, then **Install selected**.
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

Instrument sources are read from a DecenTron library on disk
(`FMTRON_DECENTRON` / `FMTRON_CASSETTE` / `FMTRON_TAPE` environment overrides;
see `tools/gen_fmtron_samples.py`).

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

Sample sources (converted and processed at build time, `tools/gen_fmtron_samples.py`):

- **Mellotron instruments** — Pianobook [DecenTron](https://www.pianobook.co.uk/packs/decentron/):
  Mellotron recordings by **Taijiguy** (leisureland.us), packaged by **Stefano Garuti**
- **Cassette drums** — Pianobook [Cassette Drums](https://www.pianobook.co.uk/packs/cassette-drums/)
  by **Dan Keen**
- **Tape instruments (EL GUITAR, PIANO, BASS GTR, AC GUITAR, SLIDE GTR, KALIMBA)** —
  the **mojomills TAPE** packs by **Jordan Daniel Mills** (Freesound, recorded on a
  Tascam Porta 02 mkII 4-track cassette; CC BY/CC0 per file — see `SAMPLE_SOURCES.md`)
- **Tape hiss** — CC0 by **stecman** (Freesound 375984), via the DecenTron pack

See [`SAMPLE_SOURCES.md`](SAMPLE_SOURCES.md) for the full audit (licences, permissions,
and cleared CC0/CC BY alternatives) and [`PERMISSION_EMAILS.md`](PERMISSION_EMAILS.md).

Unofficial firmware, without warranty: you install it at your own risk.
