"""Assemble the v7 SPC700 gate and melody player in one 64 KiB ARAM image."""
from pathlib import Path

import math
from guest_asm import encode_brr_waveform
from guest_asm import AsmSpc700
from score_instruments import SHARED_SPC_BRR, SHARED_SPC_BRR_OFFSET, SHARED_SPC_DIR, SHARED_SPC_DIR_OFFSET, voice


PORTS = {"snes.dsp_sdsp": 0x300003}
GATE_LAST = 0x20
MELODY_LAST = 0x21
GAIN = 0x0500
PITCH_LOW = 0x0600
PITCH_HIGH = 0x0700
TABLE_REGS = ((GAIN, 0x10), (PITCH_LOW, 0x12), (PITCH_HIGH, 0x13))


def build_spc700_sluice(abi):
    """SNES SPC700 + S-DSP driver: polls CPUIO0 for gate trigger 0x5A, keys on BRR gate-impact with ARAM echo, acks 0xA5."""
    s = AsmSpc700(abi["spc700_driver_entry"])
    s.label("entry")
    s.clrp()
    s.mov_x_imm(0xEF)
    s.mov_sp_x()
    # Configure S-DSP main vol, source directory (page 0x04), echo ring (ESA=0x40, EDL=2), Voice 0
    s.write_dsp(0x0C, 0x7F)  # MVOLL
    s.write_dsp(0x1C, 0x7F)  # MVOLR
    s.write_dsp(0x5D, 0x04)  # DIR = 0x0400
    s.write_dsp(0x6D, 0x40)  # ESA = 0x4000 (echo buffer in ARAM)
    s.write_dsp(0x7D, 0x02)  # EDL = 2 (4 KiB echo delay)
    s.write_dsp(0x0D, 0x38)  # EFB = feedback
    s.write_dsp(0x2C, 0x30)  # EVOLL
    s.write_dsp(0x3C, 0x30)  # EVOLR
    s.write_dsp(0x4D, 0x01)  # EON = Voice 0 echo enabled
    s.write_dsp(0x00, 0x7F)  # V0 VOLL
    s.write_dsp(0x01, 0x7F)  # V0 VOLR
    s.write_dsp(0x02, 0x00)  # V0 PITCHL
    s.write_dsp(0x03, 0x0C)  # V0 PITCHH (deep metallic gate impact pitch)
    s.write_dsp(0x04, 0x00)  # V0 SRCN = 0
    s.label("poll_host")
    s.mov_a_dp(0xF4)         # read host_to_spc[0]
    s.cmp_a_imm(0x5A)
    s.bne("poll_host")
    s.write_dsp(0x4C, 0x01)  # KON Voice 0!
    s.mov_a_imm(0xA5)
    s.mov_dp_a(0xF4)         # write spc_to_host[0] = 0xA5 acknowledgement!
    s.label("idle")
    s.bra("idle")

    # Original gate-impact BRR waveform (low resonant fundamental + metallic harmonic)
    wave = [
        int(18000 * math.sin(2.0 * math.pi * i / 32.0) + 6000 * math.sin(2.0 * math.pi * i * 3.0 / 32.0))
        for i in range(128)
    ]
    brr = encode_brr_waveform(wave, loop=True)
    return s, brr


def _player(abi, score=None):
    """CPUIO0 accepts a gate edge, CPUIO1 accepts a held musical command.

    Idle rearms the mailbox. 0x80 releases voice 1. Other bytes hold a
    seven-bit pitch and an accent bit. Only handled commands are echoed.
    """
    from undertow import compose

    gate, impact = build_spc700_sluice(abi)
    s = AsmSpc700(abi["spc700_driver_entry"])
    s.label("entry")
    # Preserve the existing driver setup, global gain, directory and voice 0.
    # Its straight-line prefix has no branches to relocate.
    init = gate.labels["poll_host"] - gate.base
    if any(offset < init for offset, *_ in gate.fixups):
        raise ValueError("SPC700 gate initialization requires relocation")
    s.emit(gate.buf[:init], "Sluice gate initialization")
    s.write_dsp(0x14, 1)  # Voice 1 uses the second directory entry.
    s.label("poll")
    s.mov_a_dp(0xF4)
    s.cmp_a_dp(GATE_LAST)
    s.beq("music")
    s.mov_dp_a(GATE_LAST)
    s.cmp_a_imm(0x5A)
    s.bne("music")
    s.write_dsp(0x4C, 1)
    s.mov_dp_imm(0xF4, 0xA5)

    s.label("music")
    s.mov_a_dp(0xF5)
    s.cmp_a_dp(MELODY_LAST)
    s.beq("poll")
    s.mov_dp_a(MELODY_LAST)
    s.cmp_a_imm(0)
    s.beq("poll")
    s.cmp_a_imm(0x80)
    s.bne("note")
    s.write_dsp(0x5C, 2)
    s.bra("ack")

    s.label("note")
    s.emit([0x5D], "MOV X,A")
    for table, reg in TABLE_REGS:
        s.emit([0xF5, 0, table >> 8], f"MOV A,!{table:04X}+X")
        if table == GAIN:
            s.beq("poll")  # Unused command, no register changes or ACK.
        s.mov_dp_imm(0xF2, reg)
        s.mov_dp_a(0xF3)
        if table == GAIN:
            s.mov_dp_imm(0xF2, 0x11)
            s.mov_dp_a(0xF3)
    s.write_dsp(0x5C, 0)
    s.write_dsp(0x4C, 2)
    s.label("ack")
    s.mov_a_dp(MELODY_LAST)
    s.mov_dp_a(0xF5)
    s.bra("poll")

    if s.pc > 0x0400:
        raise ValueError("SPC700 player overlaps BRR source directory")
    aram = bytearray(s.link_aram("entry", brr_blocks=impact))
    aram[SHARED_SPC_DIR_OFFSET:SHARED_SPC_DIR_OFFSET + len(SHARED_SPC_DIR)] = SHARED_SPC_DIR
    aram[SHARED_SPC_BRR_OFFSET:SHARED_SPC_BRR_OFFSET + len(SHARED_SPC_BRR)] = SHARED_SPC_BRR
    for _, part, note, _, gain in compose() if score is None else score:
        if part not in PORTS:
            continue
        if not 1 <= note <= 127 or gain not in (9, 11):
            raise ValueError(f"cannot encode SPC700 command for note {note} gain {gain}")
        command = note | (0x80 if gain == 11 else 0)
        regs = {reg: value for reg, _, value in voice(part, note, gain, shared=True)}
        for table, reg in TABLE_REGS:
            aram[table + command] = regs[reg]
    return bytes(aram)


def configure_spc(manifest, directory, abi, score=None):
    """Replace the existing SPC700 program or install it in an audio-only guest."""
    if abi["m68k_spc_port_addrs"][:2] != [0x300001, PORTS["snes.dsp_sdsp"]]:
        raise ValueError("unexpected SPC700 mailbox mapping")
    path = Path(directory) / "spc_score.aram"
    program = _player(abi, score)
    with path.open("xb") as out:
        out.write(program)
    image = dict(target_id="snes.aram_64k", path=path.name, offset=0, entry_pc=abi["spc700_driver_entry"])
    images = manifest["images"]
    images[:] = [entry for entry in images if entry["target_id"] != image["target_id"]]
    images.append(image)
