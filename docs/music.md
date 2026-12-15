# The Tideworks orchestra

Listen for the three short Gs and the long E-flat as you enter Turbine.
Start pump A and the Super Nintendo jumps up an octave. The NES cartridge
holds the original register underneath it. Stay put for a few seconds to
hear the two parts run up and back down to the opening call.

## Themes and credits

| Stage | Public-domain theme | New arrangement | Loop |
| --- | --- | --- | --- |
| The Sluice | Edvard Grieg, *In the Hall of the Mountain King*, Peer Gynt Suite No. 1, Op. 46, IV | [B minor, 507 notes](../src/mountain_king.py) | 15 s at 128 BPM |
| Relay | Ludwig van Beethoven, *Ode to Joy*, Symphony No. 9, Op. 125, IV | [D major, 437 notes](../src/relay_music.py) | 15 s at 128 BPM |
| Turbine | Ludwig van Beethoven, Symphony No. 5, Op. 67, I | [C minor, 504 notes](../src/turbine_music.py) | 12.8 s at 150 BPM |

The [Sibley Music Library](https://urresearch.rochester.edu/institutionalPublicationPublicView.action?institutionalItemVersionId=17123)
lists a public-domain Schirmer edition of Grieg's suite published in 1899.
IMSLP identifies the [1826 Schott first edition of the Ninth](https://imslp.org/wiki/Symphony_No.9%2C_Op.125_%28Beethoven%2C_Ludwig_van%29)
and the [1807 autograph of the Fifth](https://imslp.org/wiki/Symphony_No.5%2C_Op.67_%28Beethoven%2C_Ludwig_van%29)
as public domain. The latter is held at Staatsbibliothek zu Berlin under
Mus.ms.autogr. Beethoven, L. v., Mendelssohn-Stiftung 8.

Only the historical themes are borrowed. The notes were entered by hand.
The accompaniments, instrument assignments, articulation, original BRR
waveform and effects were written for this board. The game contains no
third-party recording, MIDI performance, sample library or modern arrangement.

## What the processors play

The [68000 conductor](../src/play_music.py) reads a byte at Genesis RAM
offset `0x600` from the ARM60. The stage selects the tune and the low bit
selects an entrance. Opening a gate or activating pump A changes this
byte just once. The conductor releases held notes, jumps to the appropriate
packet in its ROM and rebases its deadlines on the board timer. Every
16 pulses represent one quarter note. Each score loops on its own.

| Cue | Entrance | What changes |
| --- | --- | --- |
| 0 / 1 | The Sluice, start / gate | Higher melody and percussion |
| 2 / 3 | Relay, start / gate | The opening question resolves to D |
| 4 / 5 | Turbine, start / pump A | A louder reply and a rising line over the pumps |

The conductor drives 30 sources over the sound bus and sends note numbers
to six other processors. The SNES SPC700 plays the tune on S-DSP voice 1.
The Genesis and Neo Geo Pocket Color Z80s pass a figure between their PSGs.
The Neo Geo Z80 doubles the bass, the Saturn 68EC000 sustains the upper
chord tone and the Dreamcast AICA ARM7 answers a little later.

In Turbine the two Atari TIAs and the Pitfall II DPC come in a pulse apart.
This gives the backbeat its rattle. A descending PlayStation SPU drum shares
the attack with the 32X. The [register compiler](../src/score_instruments.py)
lists all 36 sources. This exhausts the v10 contract's 36 sound ports.
The board mixer is a destination. Further expansion needs a supported
commercial source and a new board contract with an accessible port.

The ARM60 posts effects in the next byte, `0x601`. The conductor counts
accepted requests at `0x604` and plays them on CLIO voice 1 while voice 0
continues the bass. New effects can interrupt older ones. Packet writes
take guest cycles and the six note mailboxes have no queue. BootHush models
some chips with simplified oscillators. These checks establish which
signals reached the mix and when. Hardware fidelity and speaker latency
remain open.

## Reproduce the checks

From the repository root, set `$pkg` to a built Windows campaign folder.
Use fresh evidence directories. These commands leave the desktop and
audio device alone.

```powershell
$pkg = 'out/Tideworks'
python tests/test_music.py $pkg out/orchestra --sweep --jobs 2
```

This isolates the seven shipped music images and holds the cue at 4 using
a RAM overlay. BootHush plays the guest programs for 29.9 seconds. The test
checks two loop boundaries, the opening notes, all lead commands within
2 ms of the score, sample counts, clipping, trace loss and all 37 WAV
hashes. Hear the result in `out/orchestra/loop/mix.wav`.

The optional sweep runs a separate five-second reference, then 36 more
BootHush runs with one source muted at a time. Each mute must silence
only that stem and change the mixed audio. The other stems, processor
results and trace must remain identical. The summary retains every muted
mix digest. In the initial v10 run, all 36 passed. The uninterrupted loop
had 1,318,590 samples, a peak of 20,928 out of 32,768 and no clipping,
padding or dropped samples. The worst offset among 88 lead commands was
1.326 ms.

To include gameplay and effects, play the direct Turbine replay.

```powershell
& "$pkg/boothush.exe" --machine custom --board "$pkg/idea0002-full-v10.lock.json" `
  --images "$pkg/tideworks.images.json" --input "$pkg/turbine.json" `
  --overlay 3do.dram_2m:0x1013c:02000000 --ticks 800000000 --until-us 29900000 `
  --timeout-ms 240000 --long-audio --evidence out/turbine-audio
python scripts/verify_tideworks_mix.py $pkg out/turbine-audio --check-only
```

The same checker accepts a full capture of `campaign.json` or
`walkthrough.json` made with `--extended-audio`. It matches observed
use presses with SPC700 entrances and looks for the pump and victory
triggers on CLIO's effect voice. In a 29.9-second direct Turbine replay,
the first lead note arrived 0.765 ms after its expected time. The
octave-up response arrived 3.094 ms after its expected time relative to
the first pump press. The game posted 14 accepted effects and the peak
was 21,486 with all 36 sources active. An audio review of the captured
opening confirmed the motif and the contrasting pickup and pulse sounds.
These measurements refer to emulated time and the captured WAV.

To run the longer streaming comparison
and mute sweep for a gameplay capture, replace `--check-only` with
`--jobs 2`. This compares PCM digests, replay input, CPU results and
requested inspections. It can take several minutes.
