# Licence-clean instrument sample banks — full inventory

Checked 2026-12-15. Goal: as many instruments as possible with **no licence
question at all** for embedding trimmed/looped excerpts in FMtron firmware
(FM-1 editor catalog + Vibe baked bank).

**Competition rule (applies to the shipped banks): CC0 / public domain only.**
Every sample in the release banks is CC0-1.0 — embed, modify, redistribute,
no credit obligation, no licence text to interpret. Anything carrying an
attribution duty (CC BY), a share-alike/non-commercial condition, or only an
informal "free to use" statement is **excluded from the shipped banks** and
listed separately below so it is not re-researched. (The web editor still lets
users tape their own WAVs — licensing of user files is the user's responsibility.)

How to read the tiers:

- **Tier CC0** — public-domain dedication, formal licence file. The only tier
  used in shipped banks. No credit required (sources are still named in docs).
- **Excluded for this build** — CC BY (attribution obligation), informal grants
  with no licence text, and everything unsuitable (sampler-embedding bans,
  NC/SA, Sampling Plus, composition-only EULAs).

Suitability for FMtron: sustained notes (winds/brass/strings/organ/voice) pack
best as Mellotron attack+loop tapes. Decaying one-shots (piano/guitar/mallets)
also work — the editor tiles them to fill the 2.5 s tape (see the "Your own
tapes" upload in the FM-1 web editor).

---

## Shipped credits — full source list (2026-12-16)

Every shipped sample is CC0-1.0. By source (counts from the generator catalogs):

**Versilian Studios — VSCO 2 CE + VCSL (CC0-1.0)** — FM-1 editor catalog 56/78,
Vibe 23/33, plus the TAPE/ETHNIC/ORCHESTRAL/FOUND drum kits (VSCO/VCSL lanes):

- VSCO 2 CE: flute, oboe, clarinet, bassoon, piccolo, violin/viola/cello sections,
  solo violin, contrabass, horn, trumpet, tenor trombone, tuba, concert harp,
  glockenspiel, marimba, xylophone, tubular bells, pizzicato strings ×5, tremolo
  strings ×4, muted trumpet, old trombone (+ buzz/vibrato), muted horn, timpani rolls.
- VCSL: tenor sax, baroque/soprano/tenor/bass recorders, pipe + renaissance organs,
  Yamaha upright, Knight upright, Steinway B grand, French harpsichord, bowed
  psaltery, wine glasses, harmonicas ×3, saxello, ocarinas ×2, concert + folk harps,
  strumstick, dan tranh, TX81Z Clavisynth, kalimbas/mbiras/nyunga, the struck
  idiophones (agogo … vibraslap, both gongs); didgeridoo, bowed vibraphone
  and ocean drum from VCSL raw files.

**Karoryfer Samples (CC0)** — FM-1: Bear Sax (BARI SAX), War Tuba, Weresax
(ALTO SAX), Ergo (BOWED BASS), erhu. Vibe: Bear Sax, erhu. Kits on both:
Gogodze I (GHANA), Big Rusty (RUSTY), Swirly Drums brushed kit (SWIRLY),
Big Rusty brush articulations (RUSTY BRUSH).

**FreePats (CC0)** — FM-1: accordion, bagpipe, drawbar organ, distorted guitar,
ukulele, hang, tubular bells, xylophone. Vibe: distorted guitar, hang.

**Individual CC0 singles** — via Freesound: harmonium, singing bowl, bullroarer,
duduk, choir, tanpura, conch, sho, djembe, EBow guitar (harmonium/duduk/choir/
tanpura/conch also in Vibe). Via Wikimedia Commons: shakuhachi, whirly tube
(FM-1).

**Tape hiss** — stecman, CC0 (Freesound 375984), both firmwares.

The GPL-3.0 attribution for the Felucca/SLOOP code base (Leo Kuroshita) is carried
in the READMEs and firmware headers as before. The audit history (excluded
sources, licence checks) lives in `SAMPLE_SOURCES.md` and below.

## Tier CC0 — embed freely, no credit required

### 1. VSCO 2 Community Edition (Versilian Studios) — CC0 1.0

~1,950 samples, 24-bit/44.1 kHz WAV (+SFZ maps). Chamber orchestra, dry/intimate.
<https://github.com/sgossner/VSCO-2-CE> · <https://versilian-studios.com/vsco-community/>

Instruments: Piccolo, Flute, Oboe, Clarinet, Bassoon · Horn, Trumpet, Tenor
Trombone, Tuba · Church Organ, Upright Piano ×2 · Glockenspiel, Xylophone,
Marimba, Tubular Bells · Concert Harp, Solo Violin, Violin Section, Viola
Section, Cello Section, Solo Contrabass · percussion (snare, suspended/crash
cymbal, gong, bass drum, timpani, anvil, bell tree, brake drum, claves,
conga/quinto/tumba, cowbell, guiro, log drum, ratchet, sleighbells, triangles,
"cymbal on timpani", "zap", "alien").

### 2. VCSL — Versilian Community Sample Library — CC0 1.0

4,000+ samples, ~5 GB, 44.1 kHz. Broader expansion of VSCO 2 CE (includes
reworked VSCO material) + world/folk instruments. Explicitly licensed for
integration into samplers/software ("even make commercial software").
<https://github.com/sgossner/VCSL> · <https://versilian-studios.com/vcsl/>
(Subset package: **VCSL Keys** — 3 grands, 2 uprights, 5 harpsichords, 680 MB.)

- Aerophones: ball whistle, baroque SATB recorders, ocarina ×2, pipe organ,
  renaissance organ, toy train whistle, harmonicas (Special 20 C/F, Super 64),
  siren, didgeridoo, saxello, tenor saxophone
- Chordophones: concert harp, folk harp, strumstick, dan tranh, grand pianos
  (Kawai, Kawai Legacy, Steinway B), harpsichords ×5 (English/Flemish/French/
  Italian/Unknown), bowed+plucked psaltery, upright pianos (Knight, Yamaha)
- Idiophones: wine glasses, kalimba (Kenya/Tanzania), mbira ×3 types,
  nyunga-nyunga, agogo, anvil, balafon, bell tree, brake drum, cabasa, cajon,
  claps, clash/finger cymbals, claves, cowbells, flexatone, glockenspiel, gong,
  guiro, hand bells/chimes, hi-hat, marimba, mark tree, ratchet, shakers,
  slapstick, sleigh bells, tambourines, triangles, tubular bells, vibraphone,
  vibraslap, woodblock, xylophone
- Membranophones: ocean drum, bass drums, bongos, conga/quinto/tumba, darbuka,
  frame drums, snares (incl. rope-tension), toms, timpani ×2 sets
- Electrophones: TX81Z electric-piano samples (repo `Electrophones/TX81Z/`)

### 3. Karoryfer Samples — free libraries — CC0 1.0 (verify per-repo LICENSE)

The free Karoryfer catalogue is listed CC0-1.0 in the SFZ Instruments index, and
each current GitHub release repo (github.com/sfzinstruments/karoryfer.*) carries
a CC0 LICENSE. Older third-party Kontakt conversions (bigcat blog era) were
CC BY 3.0 — use the current Karoryfer releases, not old conversions.
<https://shop.karoryfer.com/pages/free-samples>

Cleared free packs (instruments): **Bear Sax** (1926 Conn baritone sax),
**War Tuba** (1,000+ folk-punk tuba samples), **Bigcat Cello** (Karoryfer × bigcat,
bowed/pizz), **Meatbass** (1958 Rubner double bass), **D. Smolken Double Bass**,
**Sneakybass** (pizz double bass), **String Cyborgs** (bowed-string/machine hybrids),
**Fashionbass / Growlybass / Pastabass (Bass VI) / Black And Blue Basses /
Swagbass / Big Little Bass / Beefowulf / Ergo electric upright bass**,
**Emilyguitar**, **Secret Agent Guitar**-family guitars, **Caveman Cosmonaut**
(Unitra B11 transistor organ — clarinet/flute/full/trombone/trumpet/violin stops),
**The Weresax** (alto sax), **Horse Pulse** (tagelharpa pizz), **ganjo** (banjo),
plus drum kits: **Big Rusty Drums**, **Unruly Drums**, **Gogodze Phu I/II**
(Ghana bobobo drums + cajón), **Frankensnare**, **Virtuosity Drums** (KVRDC), and
**Osiris Piano** (Versilian × Karoryfer, quiet piano, 2026).

### 4. FreePats sound banks — mostly CC0 1.0 (check each bank page)

<https://freepats.zenvoid.org/> — every bank page states its licence. The
project's own banks are overwhelmingly **CC0 1.0**; a few banks (steel-string
guitar FSS, General MIDI percussion kit) are **GPL-3.0-or-later with the
FreePats special exception** — those are usable in this GPL project, but read
the exception text on the bank page before packing one.

CC0/highlights: pipe organ (from Aeolus emulator), drawbar/percussive/rock
organ (from setBfree), synthesized FM electric piano, honky-tonk piano,
nylon-string + steel-string guitars, ukulele, accordion, clean/distorted
electric guitars (FSBS direct), clean electric bass, clarinet, saxophone, harp,
recorder, ocarina, pan flute, bagpipe, kalimba, jaw harp, glass, hang,
xylophone, tubular bells, synth bass/strings/brass/lead/pad/effects, acoustic +
orchestral + electric drum kits, world percussion (cajón, bongos, darbuka,
conga, castanets…). FreePats also *hosts* Salamander (CC BY — see below) and
maintains a licences page explaining which licences it rejects (Sampling Plus,
CC BY-SA, NC…) — a useful cross-check.

### 5. Meta Open Sound instruments — CC0 1.0

<https://github.com/facebookincubator/Meta-open-sound> — instruments only:

- **Meta Piano**: full 88-key upright, 4 velocity layers, 352 samples
- **Meta Nylon Guitar**: E2–B5, six string zones, picked+finger layers, 348 samples
- **Meta Steel Guitar**: E2–C6 per-string chromatic, 3 layers, 375 samples

(The Oculus Audio Pack in the same repo is CC BY 4.0 foley — not instruments;
out of scope.) Apache-style SFZ maps ship with each instrument.

### 6. Freesound — CC0 sounds only (per-file)

<https://freesound.org> with licence filter **CC0**. Instrument-grade sources
already audited in `SAMPLE_SOURCES.md` (mojomills TAPE packs' CC0 subset — real
4-track cassette recordings — plus tape-machine sounds). For instruments, search
tags `instrument`, `multisample`, `one-shot note` + CC0 and record the sound ID +
licence in the generator manifest. Rule: CC0 badge on the file page = cleared.

### 7. SFZ Instruments index single-instrument repos — CC0 entries only

<https://github.com/sfzinstruments> hosts dozens of single-instrument SFZ
libraries; the index (<https://sfzinstruments.github.io>) lists the licence per
instrument. Only take repos whose own `LICENSE` file is CC0-1.0. Verified CC0
examples beyond the banks above: **Etherealwinds Harp II
CE** (Versilian folk harp), **ganjo** (banjo), Karoryfer packs in §3,
**jlearman.jRhodes3c/3d** (1977 Rhodes Stage 73 — check repo licence before use).
The index is also the fastest way to confirm a licence: if it says
"Commercial"/"Custom"/NC/SA, skip.

---

## Excluded for this build — attribution duty or no formal licence

These are legally usable in many contexts, but they fail the competition rule
(CC0 only, no licence questions): CC BY requires attribution text travelling
with the samples, and informal grants ship no licence file to verify.

| Bank/source | Licence/status | Why excluded here |
|---|---|---|
| **Salamander Grand Piano V3 + Accurate-Salamander** (Alexander Holm / Chisato Yamauchi) | CC BY 3.0 | Attribution obligation |
| **NSynth dataset** (Google Inc.) | CC BY 4.0 | Attribution obligation |
| **VocalSet 1.2** (Northwestern University) | CC BY 4.0 | Attribution obligation |
| **MuldjordKit** (Lars Muldjord), **E-Pianos** (Greg Sullivan), **Headroom Piano** (Bengt Nilsson) | CC BY 4.0 / 3.0 | Attribution obligation |
| **Freesound CC BY sounds** (per-file, incl. mojomills CC BY subset) | CC BY 4.0 | Attribution obligation — only CC0-badge files are used |
| **University of Iowa MIS** | "may be downloaded and used for any projects, without restrictions" (website statement, no licence file) | Informal grant — no formal licence to verify |
| **Ethan Winer SoundFonts** | Distributed freely; index lists "Public Domain", no licence text ships | Informal grant — no formal licence to verify |

(If a future non-competition build ever revisits these, the CC BY banks above
are the first candidates — with the credit lines carried in the READMEs and
`fmhub.json` `sounds`. They are simply not in the competition banks.)

---

## Excluded — researched and rejected (do not use)

| Source | Why not |
|---|---|
| **Philharmonia Orchestra samples** | CC BY-SA 3.0 **and** "must not be sold or made available 'as is' (i.e. as samples or as a sampler instrument)" — embedding in a firmware sampler violates both |
| **Sonatina Symphonic Orchestra / Virtual Playing Orchestra** | CC Sampling Plus 1.0 (non-free licence); VPO mixes sources incl. Philharmonia — status uncertain |
| **G-Town Church Sampling Project** | CC Sampling Plus 1.0 |
| **Project 16 Rickenbacker 4001** | CC BY-NC-SA 3.0 (NC + SA) |
| **MF Tin Whistle (Markus Fiedler)** | CC BY-NC-SA 3.0 |
| **Pianobook packs (DecenTron, Cassette Drums…)** | EULA §5: compositions only, embedding in a sampler/microchip/device expressly forbidden. **Removed from FMtron banks** — replaced by the CC0 banks above (see `SAMPLE_SOURCES.md`) |
| **BBC Symphony Discover / Spitfire LABS / Synchron free packs / commercial Kontakt libraries** | Developer EULAs license music-making, not sample redistribution |
| **Splice / LANDR / Looperman / royalty-free loop packs** | Same: compositions OK, raw-sample redistribution no |
| **BPB cassette packs, ModeAudio, Robotic Bean (Portatron) packs** | Redistribution prohibited / terms unstated — ask-first list in `SAMPLE_SOURCES.md` |
| **Titanic / GM soundfont dumps, HammerSound-era banks** | Licence contradicts "public domain" label; samples may be copyrighted / contain third-party material |

FreePats' licences page (<https://freepats.zenvoid.org/licenses.html>) and its
"unsuitable licenses" list are the standing reference for why SA/NC/Sampling
Plus banks stay out of a GPL firmware bank.

---

## Recommended FMtron picks (next catalog expansion)

Highest Mellotron value first — sustained, characterful, licence-clean:

1. VSCO 2 CE: Flute, Oboe, Clarinet, Bassoon, Violin/ Viola/ Cello Sections,
   Horn, Trumpet, Tenor Trombone, Tuba, Church Organ, Concert Harp — the
   closest thing to a classic Mellotron bank, pure CC0.
2. VCSL: Tenor Saxophone, Baroque Recorders, Pipe Organ, Wine Glasses,
   Psaltery, Dan Tranh, TX81Z electric piano, Kalimba/Mbira (folk tapes).
3. Karoryfer: Bear Sax, War Tuba, Bigcat Cello, Meatbass, Emilyguitar,
   Caveman Cosmonaut organ stops.
4. Meta: Piano, Nylon Guitar, Steel Guitar (CC0) — modern, direct.
5. Drums (replacing Cassette Drums): VSCO/VCSL percussion — bass drum, snare,
   toms, hi-hat, crash/clash cymbals, tambourine, woodblock (all CC0 above).

Mechanics/master-chain sounds (key clicks, transport, hiss) are already covered
by the CC0 Freesound machine recordings inventoried in `SAMPLE_SOURCES.md` —
no new bank needed there.

Practical notes: VSCO 2 CE and VCSL are GB-scale downloads — fetch only the
folders/articulations being packed (GitHub sparse checkout or release zips),
keep sources out of git (see `.gitignore` samples rule), and record the source
file + licence per instrument in the generator manifest. For the Vibe baked
bank (4 MB wasm ceiling), the same picks apply with roots every 6 semitones.

**Shipped (2026-12-15):** picks 1+2+5 implemented as the 24-instrument banks of
both firmwares — VSCO winds/strings/brass/harp/mallets + VCSL tenor sax,
recorder, pipe organ, psaltery, wine glasses, kalimba and Yamaha upright, with
VSCO/VCSL CC0 drums and stecman's CC0 hiss. Sources live in local sparse
checkouts (`FMTRON_CC0`, default `C:\Users\User\cc0-sources`); each generator
records the exact picked file per instrument in its manifest/header.

**Expanded (2026-12-15):** the FM-1 editor catalog now carries **125 instruments**
— every distinct instrument in the downloaded VSCO/VCSL trees (added: pizzicato
strings ×5, tremolo violins, muted trumpet, old trombone, xylophone, tubular
bells, saxello, soprano/tenor/bass recorders, ocarinas ×2, renaissance organ,
harmonicas ×3, concert/folk harps, strumstick) plus single-recording CC0 finds
under `extra/` (didgeridoo + bowed vibraphone from VCSL raw files; harmonium,
singing bowl, bullroarer, duduk, choir from Freesound CC0 previews; shakuhachi
CC0 via Wikimedia; theremin from OpenGameArt's CC0 Moog Theremini pack; EBow
guitar drone CC0; ukulele/hang/accordion/bagpipe from FreePats CC0 banks;
baritone sax + erhu + war tuba + bowed bass (Ergo) + alto sax (Weresax) from
Karoryfer CC0; the remaining fetched VCSL tree (struck/plucked idiophones,
dan tranh, one harpsichord, one Steinway grand, Knight upright, TX81Z
Clavisynth); drawbar organ + distorted
guitar from FreePats; ocean drum from VCSL; whirly tube CC0 via Wikimedia;
tanpura, conch, sho slice and djembe from Freesound CC0). Numbered-file sources without
note names (VSCO upright pianos/organ) and note-less toys (ball whistle, train
whistle, siren) are excluded — no reliable root pitch. Rhythm sections: eight
16-lane CC0 kits (**TAPE** acoustic, **ETHNIC** world hand percussion,
**ORCHESTRAL** timpani/concert, **FOUND** brake drum/anvil/log drum/ratchet,
**GHANA** Karoryfer Gogodze bobobo drums, **RUSTY** Karoryfer Big Rusty kit,
**SWIRLY** Karoryfer Swirly Drums brushed soft-jazz kit, **RUSTY BRUSH**
Big Rusty brush articulations) —
FM-1 uploads exactly one (editor choice, uniform 2800 B lanes patched over the
PERC set); Vibe bakes all eight and switches at runtime (`drum_kit` parameter;
the device cycles the default three — TAPE/ETHNIC/ORCHESTRAL — the Editor
dropdown reaches all eight).
Vibe carries 33 multisampled instruments under the 4 MB wasm ceiling
(newest additions at reduced root counts; Piccolo + Whirly are FM-1-only).

**Trimmed (2026-12-17):** loop-quality pass over the FM-1 catalog. Sources with
no take that could be made musical within the 2.5 s slot were dropped from the
selectable catalog (9: THEREMIN, BALAFON, CABASA, CAJON, CLAPS, CLAVES, COWBELL,
SLAPSTICK, ANVIL) and every other sub-2.5 s source was re-picked to its longest
clean take (PIZZ VLN, PIZZ BASS, HANG, ACCORDION, WAR TUBA, WHIRLY, TBN BUZZ,
AGOGO, GUIRO, TUB GLOCK, BOWED BASS; HANG in Vibe too). Only ACCORDION (2.47 s),
AGOGO (2.45 s) and GUIRO (2.44 s) still need a sub-0.1 s tail extension; the
source trees are untouched.

**Pruned (2026-12-17):** 38 more decaying sources left the FM-1 catalog (78
instruments left). Rule: keep a source only if its level holds within 6 dB over
0.4-1.5 s (decay under 6 dB/s); plucked/percussive instruments (piano, harps,
marimbas, xylos, kalimbas, mbiras, pizzicatos, hang, ukulele, bells, ...) cannot
be looped musically inside a 2.5 s tape. The default 12 now uses VIOLAS and
HARMONIUM in place of HARP and PIANO.

Researched but not shipped: lur (BOOM's free pack bans
redistribution as audio assets; no CC0 source found), wave organ (CC BY /
unstated only), aeolian wind harp (CC BY-NC only), ney (CC BY-NC), glass
harmonica proper (Sampling+ / commercial only — tuned wine glasses shipped as
GLASSES), African bowed lutes goje/imzad (ethnographic archives CC BY-SA or
restricted; no CC0 multisample), talking drum (datasets withdrawn/unclear),
bowed bass guitar (Karoryfer Ergo CC0 exists — contrabass arco already covers
bowed bass), Karoryfer Unruly Drums / Gogodze II (similar kits to RUSTY/GHANA,
downloaded options for later), Cowsynth bagpipes (FreePats bagpipe shipped
instead), pre-1960s synths beyond theremin + drawbar organ (Novachord etc. are
commercial libraries only).

## Downloaded but not shipped (on disk in `cc0-sources`, CC0 unless noted)

Everything below is already local or one download away; it is simply not in the
shipped banks (yet). FM-1's editor catalog is picker-driven, so most of it can
become catalog entries by adding one line to `MELLOTRON`/`KITS`.

- **VSCO 2 CE articulations not picked:** staccato winds/brass, spiccato and
  tremolo strings (cello/viola/contrabass), flute `susNV`/`expvib`, trumpet
  `straightM-sus`/`susvib`, horn `mute`, trombone `vib`, old-trombone
  Buzz/Fall/Short/Vibrato, solo-violin spic/trem.
- **VSCO Keys numbered files:** Upright Piano, Upright Nr1, Organ (69–79 files
  each, numbered not note-named — unusable until their SFZ pitch map is read).
- **VSCO Percussion pool:** zap/alien synth hits, suspended-cymbal rolls and
  crescendos, timpani rolls, VSCO conga/quinto/tumba variants, tambourine
  shake/roll takes beyond the lanes picked.
- **VCSL checked out, not picked:** snare Modern 2/3, rope-tension snare,
  legacy snares/toms, Bass Drum 3 Legacy, timpani rolls; ball whistle / train
  whistle / siren (no pitch names); saxello staccato/vibrato variants.
- **VCSL not fetched (sparse-add any time):** most struck idiophones (agogo,
  balafon, cabasa, cajón, claps, flexatone, gongs, hand bells/chimes, mark
  tree, ratchets, shakers, slapstick, sleigh bells, triangles, tubular bells,
  vibraslap, xylophone), plucked idiophones (kalimba Tanzania, mbiras ×3,
  nyunga-nyunga), zithers (dan tranh, harpsichords ×5, grand pianos ×3,
  upright Knight), Electrophones TX81Z, Lip aerophones beyond didgeridoo.
- **Karoryfer downloaded:** Big Rusty full pools (16 lanes picked of ~4,300
  files: every mic position/article beyond the chosen takes), Gogodze I
  remainder takes, Cowsynth bagpipes (tuned/natural sets — FreePats bagpipe
  shipped instead). Repos cloned tree-only (Samples not checked out):
  Unruly Drums, Gogodze Phu Vol II.
- **Karoryfer not downloaded (CC0, release zips):** Ergo bowed electric upright
  bass (191 MB), Weresax alto saxophone (198 MB), Bigcat Cello, Meatbass,
  D. Smolken Double Bass, Emilyguitar, Shinyguitar, Caveman Cosmonaut
  (Unitra organ), War Tuba remainder articulations, Osiris Piano.
- **FreePats not downloaded (CC0):** percussive + rock organ emulations,
  Aeolus church organ, FSBS clean/jazz/direct/distorted #1 guitars, nylon +
  steel-string guitars, synthesized piano/FM piano, synth bass/strings/brass/
  lead/pad banks, glass + tubular bells + xylophone banks. (Pan flute and jaw
  harp pages offered no working download when checked.)
- **Freesound/others partial:** OpenGameArt theremin pack remainder (~79 of 80
  laser/sweep files), duduk full performance (one slice shipped), sho full
  track (one slice shipped), jlearman SteelDrum + Rhodes (CC0 repos, not
  cloned), Discord SFZ GM Bank sitar/shanai (per-instrument licences in .sfz).
