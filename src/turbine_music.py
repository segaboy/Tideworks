# SPDX-License-Identifier: GPL-2.0-only
"""Turbine • a C minor variation on the opening of Beethoven's Fifth.

The two short-short-short-long calls are from Op. 67. The second pair,
countermelody, orchestration and drum parts were written for this level.
The build emits register commands and mailbox notes. See docs/music.md.
"""
from score_instruments import DEVICE_IDS

BPM = 150
PULSES = 512  # 16 bars of 2/4, 16 pulses per quarter
DURATION_US = PULSES * 60_000_000 // (16 * BPM)

# One pickup bar and one sustained answer. Repeated pitch, resolution,
# low pedal, rising chord tones. C minor -> G7 -> Ab -> G7.
CELLS = (
    (67, 63, 36, (48, 51, 55)),
    (65, 62, 31, (47, 50, 55)),
    (63, 60, 32, (48, 51, 56)),
    (62, 59, 31, (47, 50, 53)),
)
# As pressure builds, answer the second F-F-F-D with a climbing line,
# then descend through the dominant back to the opening G.
TURN = (
    ((0, 60, 6), (8, 63, 6), (16, 65, 6), (24, 67, 6),
     (32, 68, 14), (48, 67, 6), (56, 65, 6)),
    ((0, 62, 6), (8, 65, 6), (16, 62, 6), (24, 59, 6),
     (32, 55, 14), (48, 59, 6), (56, 62, 6)),
)


def arrange():
    notes = []
    for bar_pair in range(8):
        full = bar_pair >= 4
        phrase = bar_pair % 4
        repeat, resolution, bass, (lo, mid, hi) = CELLS[phrase]

        def put(part, offset, note, length, level):
            if offset < 0 or length < 1 or offset + length > 64:
                raise ValueError((part, offset, length))
            notes.append((64 * bar_pair + offset, part, note, length, level))

        # Leave the opening eighth empty above a soft low pedal. Separate
        # each hammer stroke so even held-byte players see a release.
        put("3do.clio_dspp", 0, bass, 26, 6 if not full else 10)
        if bar_pair >= 6:
            line = TURN[bar_pair - 6]
        else:
            line = ((8, repeat, 5), (16, repeat, 5), (24, repeat, 6), (32, resolution, 26))
        for i, (t, pitch, length) in enumerate(line):
            accent = i == 0 or t == 32
            put("snes.dsp_sdsp", t, pitch + (12 if full else 0), length,
                11 if accent else 9)
            put("nes.addon_vrc7", t, pitch, length - 1, 15 if t == 32 else 12 + i % 3)
            put("n64.ai", t, pitch - 12, length, 9)
            if full or phrase > 1:
                put("nes.apu_2a03", t + 1, pitch + 12, length - 2, 2)
                put("nes.addon_vrc6", t, pitch, 3, 4)
                put("genesis.fm_ym2612", t, bass + 12, 5, 13 if accent else 11)

        # The brass answer comes from the other FM cartridge. Let the
        # held chord breathe before the next group of three attacks.
        put("3do.clio_dspp", 32, bass, 26, 13)
        put("saturn.scsp_fh1", 32, hi, 23, 6)
        put("neogeo.fm_ym2610", 33, bass + 12, 20, 8)
        put("dreamcast.aica_dsp", 36, mid, 16, 4)
        put("sms.addon_ym2413", 38, hi + 12, 8, 8)
        put("sms.addon_ym2413", 48, mid + 12, 6, 7)
        put("segacd.pcm_rf5c164", 48, lo, 5, 5)
        put("jaguar.jerry_asic", 52, mid, 4, 3)
        put("nes.addon_mmc5", 56, hi, 3, 3)

        if phrase >= 2 or full:
            # A pair of interlocking runs. Rotate the answers between
            # handhelds and keep the PSG pitch tables valid across cues.
            for i, part in enumerate(("pce.psg_huc6280", "nes.addon_n163", "wsc.sphinx_audio")):
                put(part, 10 + 8*i, (lo, mid, hi)[i] + 12, 4, 5)
            put("gameboy.apu_dmg", 28, hi + 12, 2, 1)
            put("gbc.apu_cgb", 60, lo + 12, 2, 1)
            for i, part in enumerate(("intellivision.psg_8914", "nes.addon_sunsoft5b",
                                      "intellivision.addon_ecs_psg", "atari5200.pokey")):
                put(part, i * 8, (lo, mid, hi, mid)[i], 3, 3)
            for i, part in enumerate(("genesis.psg_sn76489", "sms.psg_sn76489",
                                      "gamegear.psg_stereo", "colecovision.psg_sn76489",
                                      "ngpc.t6w28_psg")):
                put(part, 36 + i * 5, (hi, mid, lo, mid, hi)[i] + 12, 3, 5)

            # Falling SPU drum against a short 32X attack. Stagger the
            # two TIAs and DPC so the backbeat rattles like a loose bolt.
            for hit in ((0, 24, 32) if full else (0, 32)):
                for j, pitch in enumerate((48, 37, 30)):
                    put("ps1.spu", hit + j, pitch, 1, 12 - 2*j)
                put("sega32x.pwm_audio", hit, 36, 2, 6)
            for hit in (16, 48):
                put("atari2600.tia_audio", hit, 81, 1, 2)
                put("atari7800.tia_audio", hit + 1, 76, 1, 2)
                put("atari2600.addon_dpc", hit + 2, 60, 1, 2)
                put("odyssey2.vdc_sound", hit, 48, 2, 4)
                put("atari7800.addon_pokey", hit - 8, 83, 1, 2)
                put("lynx.mikey_audio", hit + 8, 78, 1, 2)

    # Both the opening phrase and pump restart can stand alone.
    for half in (0, 1):
        if {n[1] for n in notes if n[0] // (PULSES // 2) == half} != set(DEVICE_IDS):
            raise ValueError("missing Turbine part")
    return dict(title="Turbine", composer="Ludwig van Beethoven",
                work="Symphony No. 5, Op. 67, I (opening motif)", arrangement="Tideworks",
                meter="2/4", bpm=BPM, pulses=PULSES, duration_us=DURATION_US,
                gate_entry_pulse=PULSES // 2,
                columns=["pulse", "source", "midi", "hold_pulses", "level"],
                notes=sorted(notes))
