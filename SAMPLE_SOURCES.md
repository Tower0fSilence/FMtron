# Sample sources audit — free-to-redistribute tape-family samples

Checked 2026-12-15. Categories requested: tape recordings, 4-track recordings,
reel-to-reel, 8-track, dictaphone/microcassette.

## ⚠️ Pianobook packs (DecenTron / Cassette Drums) — REMOVED from the banks

Pianobook's EULA ([terms-conditions](https://www.pianobook.co.uk/terms-conditions), §5)
licenses downloads **only for use inside your own newly-created recordings/performances**
(with the sound rendered substantially dissimilar), and **expressly forbids** resale or
distribution of the products or derivatives *"as sounds, multi-sounds, samples,
multi-samples, sound sets, programmes or patches in a sampler, microchip, computer or
any sample playback device"*. It further asks you to **seek the original owner's
permission** before repurposing a free pack into a new instrument/library.

- **DecenTron** (Stefano Garuti packaging Taijigui's Mellotron samples, leisureland.us):
  the pack page says Taijigui gave permission to make them available *for free in
  Decent Sampler format*. Embedding derived loops in firmware is a different use from
  that permission — **ask Taijigui** (via leisureland.us) and/or Garuti in writing.
  Tape-noise sample: **CC0** (stecman, Freesound 375984) ✓.
- **Cassette Drums** (Dan Keen): his own kit recording; no redistribution statement found.
  **Ask Dan Keen** for permission to embed derived loops in FMtron firmware.

**Resolution (2026-12-15, competition rule: CC0 only, no licence questions):**
the DecenTron- and Cassette-Drums-derived samples have been **deleted from both
banks** and replaced with CC0 VSCO 2 CE / VCSL sources (see `CLEARED_BANKS.md`).
No permission is needed or sought for the shipped banks; the packs remain in
this audit only as excluded sources. The tape-hiss loop is kept: it is stecman's
CC0 recording (Freesound 375984), stored as a CC0 source file.

## 📦 Freesound inventories (what the cleared packs actually contain)

### mojomills TAPE packs (jordanielmills, Tascam Porta 02 mkII 4-track cassette)

Licence split **per file** (filter by licence on each pack page): **56 CC0** sounds sit
alongside **216 Attribution** sounds across his catalogue — only CC0 files, or CC BY with
credit, may be used. The TAPE series itself (all "Recorded on cassette tape using Tascam
Porta 02 MKII", edited, no processing; SM57/SM58/DI):

| Pack | Sounds | Contents |
|---|---|---|
| TAPE El Guitar (10898) | 46 | Stratocaster DI (Radial PRO DI), single notes/chords/riffs |
| TAPE Slide Guitar (10899) | 19 | Stratocaster + ceramic slide, DI |
| TAPE Piano (10909) | 33 | Falcone upright piano, 2× SM58 stereo |
| TAPE Bass (10910) | 27 | Electra finger bass DI |
| TAPE Hand Drum (10908) | 24 | Remo hand drum, SM57 |
| TAPE Ac Guitar (10912) | 22 | Yamaha FG700s acoustic, SM57 |
| TAPE Shaker (10907) | 14 | Avocado shaker, SM58 |
| TAPE Misc (10913) | 12 | Slinky, voice, tape hiss, replica revolver… (SM58) |
| TAPE Pill Bottle (10911) | 7 | Pill bottle shaker, SM58 |
| TAPE Kalimba (10914) | 5 | Big wooden kalimba, SM57 |
| jordanielmills LIFE (10894) | 7 | Phone/plastic foley (not tape-recorded) |
| RING ALERTS (10893) | 50 | Cell-phone ringtones/alerts (not tape) |
| DRUM LOOPS (10895) | 5 | Drum loops |

**Use for FMtron:** piano/bass/kalimba/ac-guitar single notes are pitchable loops/drones;
guitar/bass are mostly one-shot riffs — good Broken-Machine texture/loop material.
Check each file's licence badge before use (CC0 subset = clear; CC BY = credit).

**Competition update:** the six picks then used (each pack's `-1` file —
Freesound 173634 piano, 173644 bass, 173652 kalimba, 173723 ac guitar, 173805
el guitar, 173821 slide guitar) are all **CC BY 4.0**, so the mojomills
instruments were removed from the shipped banks under the CC0-only rule
(replaced by VSCO/VCSL piano/guitars/kalimba).

### phylobates "Old on-tape noises." (pack 39508, open-reel field recorder, 1969)

| File | Duration | Licence |
|---|---|---|
| sign-on.wav (706463) | 5.28 s | CC0 ✓ |
| sign-off.wav (706462) | — | CC0 ✓ (per pack page) |
| sign-off_sign-on.wav (706680) | — | CC0 ✓ (per pack page) |

Recorder start/stop tape noise — ideal for transport clicks, tape-start/stop FX, and
extra hiss beds. ([pack](https://freesound.org/people/phylobates/packs/39508/))

### shimsewn "Reel-to-Reel Tape Loop Samples" (pack 4073, 1/4″ tape loops)

Physically looped 1/4″ tape: pitched-down voice, alarm blares, melodies, xylophone-like
ostinato, wheezing music — ~12 sounds (63309 rawlingBlaure, 63303 groanyDiscourse,
63294 babydollShop, 63293 alarmWave, 63289/63288 schadenfreude, 63279 Tteenn, 63278 Ten,
62157 Muckracker, 62156 MelBlorp, 62154 LiltMover, 62138 XyloWasher).
Licences are per-file (mixed) — check each sound page; CC0/CC BY ones are cleared.
([pack](https://freesound.org/people/shimsewn/packs/4073/))

### Tape hiss / machinery one-shots (CC0 verified)

- **stecman — Tape hiss (375984)**: blank Type-1 cassette playback noise, 30.7 s — the exact
  hiss source already used by FMtron (via DecenTron). CC0 ✓
- **LukaCafuka — Analog cassette tape noise 2 (815869)**: Sony TC-WR545 deck, 18.9 s. CC0 ✓
- **dbspin — cassette being loaded and rewound (396695)**: 32.0 s cassette mechanics. CC0 ✓
- **Fission9 — Drone Loop (Fixed) (567220)**: rotary-telephone drone (not tape, but CC0) — texture only.

### CC BY (credit required)

- **crz1990 — Reel-to-Reel Tape Recorder Rewind + Stop (135871)**: Sony TC-377 (1975),
  33.6 s stereo, CC BY 4.0 — credit "crz1990" wherever FMtron credits appear. ([sound](https://freesound.org/people/crz1990/sounds/135871/))

## 🎙️ Microcassette / dictaphone recordings (dedicated search, 2026-12-15)

| Source | What | Licence for firmware embedding |
|---|---|---|
| **Dictaphone Orchestra** (Pianobook) | Trumpet, violin, clarinet, kalimba, toy piano, rajao — recorded direct to microcassette, re-pitched/stretched | Pianobook EULA (no embedding) → ask the samplist |
| **AviZiv "tape cassette machines"** (Freesound pack 28242) | GE **microcassette dictaphone** handling/play/stop/FF/RWD/eject/battery (554520–554525) + Tascam 424 mkIII machine sounds — real microcassette machine recordings | Per-file badges (check each; CC0 ones cleared) |
| **Patitodilluvio_ — microcassette recorder buttons (883393)** | Sony microcassette recorder: buttons, open/close, insert, play/stop (94 s) | **CC0 ✓** |
| **symphoid — cassette.wav (159183)** | Walkman cassette load/unload | **CC0 ✓** |
| **kyles — cassette tape deck open/close/rewind (450524)** | Deck mechanics, 38 s | **CC0 ✓** |
| **AldebaranCW — Tape Player Sounds (132029)** | Play/stop + loopable playing sound | **CC0 ✓** |
| **LaSonotheque — Lecteur cassette (s0571)** | Cassette player open/close/load sounds | **CC0 ✓** (no account needed) |
| **Internet Archive microcassette-bin** | Used found microcassettes (class recordings, conversations) digitised by the uploader | CC BY-SA 4.0 — share-alike on the *collection*; speech content, not instruments. **Not recommended** for a GPL bank (SA would infect distribution) |
| **Timbre "microcassette-intro" (712069)** | A remix imitating microcassette (Sketch Cassette plugin) | CC BY-NC ✗ (and it's an emulation, not a recording) |
| **Soundiron Tape** (paid Kontakt) | Destroyed cassette/microcassette percussion + 243 tape-recorder multisamples | Commercial library — no extraction/redistribution ❌ |
| **PerforModule Microcassette Tape Instruments** (Subaqueous) | Hiss-machine + tape instruments from a microcassette transcriber (Live Pack) | Maker's terms unstated → ask |

**Best clears today (no ask needed):** Patitodilluvio_ (883393, Sony microcassette, CC0),
symphoid (159183), kyles (450524), AldebaranCW (132029), LaSonotheque s0571 — machine/
transport sounds for Broken Machine texture and UI clicks; plus the AviZiv pack's CC0 files.

## 🧲 Magnetic wire recordings (dedicated search, 2026-12-15)

Wire recording (Poulsen's telegraphone, 1898; Webster-Chicago/Sound Mirror $\approx$1949,
military wire recorders) is the pre-tape ancestor format. **No cleared wire-recorder
sample library exists** — the medium survives almost only in archives and restorations:

| Source | What | Licence / status |
|---|---|---|
| **Video Interchange wire sample** (smecc.org) | One raw 10 s MP3 of a wire recording (April 1952 Truman/Wage Stabilization Board commentary), unrestored | © the owner — **ask**; it's one clip, not a library |
| **gentweb.co.uk Wire Recorder Project** | Nick's grandfather's $\approx$1949 home-built wire recorder; $\approx$20 family spools (his great-grandparents, radio, 78s) restored to MP3 clips on the site | Family recordings — **ask Nick** (site contact page); content is private family audio, not instruments |
| **Mr. Carlson's 2025 wire recovery** (Hackaday/YouTube) | An $\approx$80-year-old wire spool played on a restored recorder — video only | © Mr. Carlson — ask if you want an excerpt; video audio quality is poor |
| **AudioThing "Wires"** (Hainbach) | A *plugin modelling* a 1970s Soviet MN61 wire recorder (paid) | Emulation, not recordings; samples not extractable ❌ |
| **University of Victoria Maker Lab — Magnetic Recording Kit** (GitHub) | Poulsen telegraphone replica experiment (photos/schematic, no audio library) | Repo assets only |
| **Smithsonian NMAH** (Webster-Chicago 180-1) | The physical recorder (object record CC0 for the *photo* metadata) | Museum object — no audio |
| **Freesound searches** (`wire recorder`, `telegraphone`, `wire recording`) | No wire-recorder *audio* found (hits are nagra/cassette machines, wire-stretching foley, snapping wires — CC BY-NC for the latter) | — |

**Verdict:** wire recordings as a usable sample source effectively don't exist under a
clear licence. If the wire *character* is wanted, the cleared substitutes are:
(1) the CC0 microcassette/cassette machine sounds above, (2) the Video Interchange clip
with permission (one 10 s texture), or (3) own recordings — a working Webster/Sound Mirror
plays real wire and any new recordings you make on it are yours.

## ✅ Cleared for redistribution (verified licences)

| Source | Licence | What | Where |
|---|---|---|---|
| **Freesound — CC0 sounds only** | CC0 1.0 (redistribute, modify, sell; no credit) | Tape machinery/noise/field tapes per-file: search `tape`, `cassette`, `reel-to-reel`, `dictaphone` + license filter CC0. | [freesound.org](https://freesound.org) |
| **Freesound — CC BY sounds** | CC BY 4.0 (redistribute with credit) | e.g. crz1990's reel-to-reel rewind (135871) — credit required. | [freesound.org](https://freesound.org) |
| **VSCO 2 CE / VCSL** (Versilian) | CC0 1.0 | Orchestral multisamples (strings/brass/woodwinds/choir-ish sections) — not tape-recorded, but fully cleared; process through tape emulation for the FMtron character. | [github.com/sgossner/VSCO-2-CE](https://github.com/sgossner/VSCO-2-CE) · [github.com/sgossner/VCSL](https://github.com/sgossner/VCSL) |
| **Meta Open Sound** (Meta) | CC0 1.0 (instruments) | Multisampled piano/guitar — cleared, not tape-family. | [github.com/facebookincubator/Meta-open-sound](https://github.com/facebookincubator/Meta-open-sound) |
| **FreePats** | CC0 1.0 | Piano etc. — cleared, not tape-family. | [freepats.zenvoid.org](https://freepats.zenvoid.org) |

Rule of thumb (Freesound FAQ): CC0 = do anything; CC BY = credit the creator;
CC BY-NC = never for commercial/distributed products. Check the licence **per file**.

## 🧾 Full licence-clean bank inventory → `CLEARED_BANKS.md`

The complete bank-by-bank inventory (instruments, licences, excluded
sources, recommended FMtron picks) lives in
[`CLEARED_BANKS.md`](CLEARED_BANKS.md). Competition rule: **CC0 only** —
VSCO 2 CE + VCSL, Karoryfer free packs, FreePats CC0 banks, Meta Open Sound,
Freesound CC0 files. CC BY banks (Salamander, NSynth, VocalSet…) and informal
grants (Iowa MIS, Ethan Winer) are excluded from the shipped banks, as are
Philharmonia, Sonatina/VPO, NC/SA banks and composition-only EULAs.
DecenTron/Cassette Drums samples have been deleted from the banks and
replaced with CC0 sources.

## 📋 Options matrix (expanded search, 2026-12-15)

| # | Source | Category | Licence for embedding in firmware | Status |
|---|---|---|---|---|
| 1 | **Sonic Bloom SB Mellotron Samples + #2** (Taijiguy recordings) | Mellotron (real) | Madeleine Bloom: "royalty free", distributed "with his permission" — for music; firmware embedding needs her/Taijiguy's written OK | **Ask (priority)** |
| 2 | **Pianobook DecenTron** (same Taijiguy recordings, Garuti packaging) | Mellotron (real) | Pianobook EULA §5: license only inside your own recordings; **forbids** distribution as sounds in a sampler/microchip/device; resampling a pack needs the owner's permission | ❌ Removed — replaced by CC0 bank |
| 3 | **Pianobook Cassette Drums** (Dan Keen) | Cassette drums | Same EULA — no embedding without Dan Keen's permission | ❌ Removed — replaced by CC0 drums |
| 4 | **Freesound CC0 tape sounds** (per-file: tape hiss/noise, cassette load/rewind, dictaphone-era recordings, mojomills TAPE packs on 4-track Porta 02, etc.) | Tape / 4-track / dictaphone textures | **CC0 1.0 — redistribute freely**, no credit | ✅ Cleared |
| 5 | **Freesound CC BY sounds** (e.g. crz1990 reel-to-reel rewind 135871) | Reel-to-reel | CC BY 4.0 — redistribute **with credit** | ✅ Cleared w/ credit |
| 6 | **VSCO 2 CE / VCSL** (Versilian) | Orchestral multisamples (not tape) | **CC0 1.0** | ✅ Cleared (process through tape emu) |
| 7 | **Meta Open Sound** (piano/guitar multisamples) | Instruments (not tape) | CC0 1.0 | ✅ Cleared |
| 11 | **ModeAudio Ambient Cassette Loops** (Yamaha MT4X 4-track) | 4-track loops + hiss loop | "Royalty-free" for music productions; firmware embedding unstated | Ask |
| 12 | **Go Outside — Cassette Tape Organ** (Bandcamp) | Cassette organ multisamples | "Free to use in any way (except sell as your own pack)" + tag them | ✅ Mostly cleared (ask to confirm embedding) |
| 13 | **BPB Cassette 808/606/909** (Bedroom Producers Blog) | Cassette-processed drums | Free for audio projects; **redistribution prohibited** | ❌ No |
| 14 | **Cassette Tape Synths** (Brian Funk, Gumroad) | Cassette-recorded synths | Free edition exists; terms unstated | Ask |
| 15 | **Cassette Collective Vol.1** (Robotic Bean, Portatron) | Community cassette packs/inc. drones | Free for Portatron use; firmware embedding unstated | Ask |
| 16 | **Premier Sound Factory — Mellotron Premier / Hellotron** | Mellotron (real) | Free download (Battle of the mellotron samples era); terms unstated | Ask |
| 17 | **Redtron / Tapeworm** (Artifake Labs/Tweakbench) | Mellotron plugins (Taijiguy samples inside) | Plugin licences — samples not extractable for redistribution without ask | ❌/Ask |
| 18 | **UVI Mello** (free) | Commercial Mellotron library | iLok/commercial terms — no extraction | ❌ |
| 19 | **Looperman mellotron loops** (community uploads) | Loops (not multisamples) | Per-uploader royalty-free for compositions; redistribution of raw files no | ❌ for firmware bank |
| 20 | **LANDR / Splice Mellotron packs** | Commercial packs | Royalty-free for compositions; sample redistribution no | ❌ for firmware bank |

Notes:
- As a rule, "royalty-free/free download" licences cover **using sounds in your music**,
  and almost universally **forbid redistributing the raw samples** — embedding derived
  loops in firmware is redistribution of processed samples, so it needs the maker's
  explicit OK (or a CC0/CC-BY licence, rows 4–7).
- 8-track (multitrack tape) multisample sources: none found under a clear licence;
  4-track cassette (MT4X, Porta 02) and reel-to-reel sources above cover that character.
- Freesound search recipe: tags `tape`, `cassette`, `reel-to-reel`, `dictaphone`,
  `portastudio`, licence filter **CC0** (or CC BY with credits kept per file).

## 🎞️ "Record anything onto tape" — software that already does this

The dedicated-Mellotron-emulator idea (every sample processed to Mellotron
character; any recording becomes a tape instrument) exists in several forms:

| Software | What it does | Relevance |
|---|---|---|
| **Arturia Mellotron V** (paid) | 65 original tape banks + **user sample import: "benefit from the Mellotron sound on any sample"** — tape transport/preamp modeling, flutter, saturation, mechanics noise, per-track ADSR | The commercial proof the concept sells; our Broken Machine + varispeed is the same idea in firmware |
| **IK Multimedia SampleTron 2** | Mellotron/Chamberlin/Optigan/Orchestron + erosion/noise/wow-flutter controls | Same family |
| **GForce M-Tron Pro IV** | Streetly master tapes, wow/flutter/Brake/Half-Speed/Reverse | Tape-trick playback model |
| **UVI Mello** (free) | 3 machines' tapes, key/mechanical noise mix | Free reference sounds (iLok) |
| **AIR Mellotron** | 6 tape sets, Dirty/Cleaned, Age/Formant | — |
| **filliformes "Mello"** (open-source, Ableton Move) | **User WAV folders become tape banks** (note-name files), dual-bank layering, per-bank saturation/FX, auto level-match; ships with Leisureland/Sonic Bloom/90s-CD libraries as *user-supplied* folders ("Sample WAVs are not bundled… not the author's to redistribute") | Closest open-source cousin — same model as FMtron's web editor (user drops samples, firmware patches them in) |
| **Tapeworm / Redtron SE / Tapeotronic** (free VSTs) | Classic freeware Mellotrons (Taijiguy samples), 8-second non-looping notes, tape-noise knobs; Redtron SE has the random "Mellotronic Click Switch" | Historical freeware lineage; same sample source |
| **Memora / NIBBI / RE-1 / Tape Fiasco / Spool (VCV)** | Record/import audio, play it back through a virtual tape transport (varispeed, wow/flutter, saturation, wear) | The "any sound onto tape" engine, as looper/effect rather than keyboard |

**FMtron's position:** it already *is* this emulator in firmware — every instrument
(Mellotron multisamples, mojomills tape recordings, user editor picks) plays through
the same tape character chain (varispeed + speed toggle, Broken Machine's Chua motor,
saturation, damaged-strip filter, crackle, gated hiss). What's missing vs. the field:
**user recording/import onto tape on-device** (the Vibe audio-in track is the seed of it)
and a **published "process any sample" editor flow** (the web editor already patches
chosen samples into the firmware — extend it to arbitrary user WAVs processed the same way).

## 🥇 Priority: real Mellotron recordings

**Update:** for the competition banks this priority is superseded by the
CC0-only rule — the shipped banks are CC0 VSCO/VCSL sources through the tape
character chain. Real Mellotron recordings remain a possible future
(non-competition) addition if written permission is granted.

The Mellotron itself is the priority source category — actual tape-replay recordings,
not emulations. Two distributions of the same Taijigui recordings exist:

1. **Sonic Bloom “SB Mellotron Samples”** (free, Gumroad): 10 instruments, each note
   individually sampled. Madeleine Bloom states (comment thread, Jul 2019) the samples are
   the Taijiguy/Leisureland set **“with his permission”**, and (Oct 2026) **“royalty free.”**
   [sonicbloom.net/free-sb-mellotron-samples](https://sonicbloom.net/free-sb-mellotron-samples/)
   A #2 pack and 18 Mellotron Live Packs exist too. This is the cleanest Mellotron source
   to ask about: she already had Taijiguy's permission to distribute them royalty-free —
   get her (and his) explicit OK for firmware embedding in writing.
2. **Pianobook DecenTron** (Stefano Garuti): same Taijigui recordings, Decent Sampler format,
   permission stated for free availability in that format only. Pianobook's own EULA forbids
   embedding (see above) — the permission needed is Taijiguy's (+Garuti's), not Pianobook's.
   [pianobook.co.uk/packs/decentron](https://www.pianobook.co.uk/packs/decentron/)

**Ask first (in this order):** Taijiguy via leisureland.us (the sampler) → Madeleine Bloom
(Sonic Bloom, already licensed them royalty-free) → Stefano Garuti (DecenTron packager).
One short email each; mention: non-commercial GPL firmware for FM-1/Vibe, credited,
loops derived/trimmed, no raw files redistributed.

Ready-to-send template:

> Subject: Permission to use your Mellotron samples in a free firmware (FMtron)
>
> Hi, I'm the maker of FMtron, a free open-source Mellotron-style firmware for the
> M-VAVE FM-1 and VIBE FM. I'd like to include trimmed, looped excerpts of your Mellotron
> recordings (as distributed via [Sonic Bloom / DecenTron]) in the firmware's sound bank.
> The raw samples are never redistributed — only short processed loops inside the
> firmware package — and you/Stefano/Madeleine will be credited in the project and on
> its hub card. May I have your permission? Happy to send the exact excerpt list.

## 🎤 Tape-family instruments that exist (licence unclear — ask first)

  microcassette dictaphone — literally a one-man Mellotron choir.
- **SB Mellotron Samples** (Sonic Bloom, free): Taijigui's Mellotron samples again
  (10 instruments) — same source as DecenTron, same permission question.
  [sonicbloom.net/free-sb-mellotron-samples](https://sonicbloom.net/free-sb-mellotron-samples)

These are "free to download/use in music" — embedding their samples into redistributed
firmware needs each maker's explicit permission (ask; it's a short email).

## Recommended path to fully-cleared FMtron samples

1. **Ask for permission** (one short email each): Taijigui (leisureland.us) and/or Stefano
2. **Or rebuild from CC0**: Freesound CC0 tape recordings (noise/machinery) + VSCO 2 CE
   multisamples processed through tape saturation/wow/flutter — no permissions needed,
   declare `"sounds": "CC0: …"` verbatim on the hub card.
3. Keep the current Pianobook-derived bank only with the written permissions in hand;
   the hub card already declares the sources transparently either way.
