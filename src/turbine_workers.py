# SPDX-License-Identifier: GPL-2.0-only
"""Four independent 8-bit Turbine programs and their Genesis mailbox bridge.

All ports have separate read and write latches. Bits 7:6 carry the alternating
tag, bits 5:0 the command or result. Zero command resets a worker.
Every worker leaves its last command and result at local RAM $80 and $81.
"""
from hashlib import sha256
from guest_asm import Asm6502, AsmZ80

LAST, VALUE = 0x80, 0x81


def _start_6502(origin, size, port):
    a = Asm6502(origin, rom_size=size)
    a.label("start")
    a.lda_imm(0)
    a.sta_zp(LAST)
    a.sta_zp(VALUE)
    a.label("poll")
    a.lda_abs(port)
    a.cmp_zp(LAST)
    a.beq("poll")
    a.sta_zp(LAST)
    a.and_imm(63)
    a.beq("reset")
    return a


def _end_6502(a, port):
    a.label("reset")
    a.lda_imm(0)
    a.sta_zp(VALUE)
    a.label("reply")
    a.lda_zp(LAST)
    a.and_imm(192)
    a.eor_zp(VALUE)
    a.sta_abs(port)
    a.jmp("poll")
    return a.link("start")


def _pumps(port):
    """NES 2A03. Advance only when the selected console is next in order."""
    a = _start_6502(0x8000, 0x8000, port)
    a.and_imm(3)
    a.beq("reply")
    a.op0(0x38, "SEC")
    a.op1(0xe9, 1, "SBC #1")
    a.cmp_zp(VALUE)
    a.bne("reply")
    a.inc_zp(VALUE)
    a.jmp("reply")
    return _end_6502(a, port)


def _regulator(port):
    """Atari 7800 6502C. Bleed partial charge, latch full pressure."""
    a = _start_6502(0x200, 0x100, port)
    a.lda_zp(VALUE)
    a.cmp_imm(30)
    a.beq("reply")
    a.lda_zp(LAST)
    a.and_imm(3)
    a.cmp_imm(3)  # both plumbing connected and regulator depressed
    a.bne("bleed")
    a.inc_zp(VALUE)
    a.jmp("reply")
    a.label("bleed")
    a.lda_zp(VALUE)
    a.beq("reply")
    a.dec_zp(VALUE)
    a.jmp("reply")
    return _end_6502(a, port)[:len(a.buf)]


def _start_z80(port):
    a = AsmZ80()
    a.ld_bc_imm(0)  # B holds the last command and C the worker's value.
    a.label("poll")
    a.ld_a_mem(port)
    a.emit([0xb8], "CP B")
    a.jr_z("poll")
    a.emit([0x47], "LD B,A")
    a.ld_mem_a(LAST)
    a.and_imm(63)
    a.jr_z("reset")
    return a


def _end_z80(a, port):
    a.label("reset")
    a.ld_a_imm(0)
    a.label("store")
    a.emit([0x4f], "LD C,A")
    a.ld_mem_a(VALUE)
    a.emit([0x78], "LD A,B")
    a.and_imm(192)
    a.emit([0xb1], "OR C")
    a.ld_mem_a(port)
    a.jr("poll")
    return a.link()


def _steam(port):
    """ColecoVision Z80A. Two seconds idle, one warning, one venting."""
    a = _start_z80(port)
    a.emit([0x79], "LD A,C")
    a.inc_a()
    a.cp_imm(60)
    a.jr_nz("store")
    return _end_z80(a, port)


def _rotor(port):
    """Game Gear Z80A. Increase rotor speed as the plant comes online."""
    a = _start_z80(port)
    a.and_imm(3)
    a.cp_imm(3)
    a.jr_nz("spin")
    a.ld_a_imm(2)  # both connected and pressurized
    a.label("spin")
    a.inc_a()
    a.emit([0x81], "ADD A,C")
    a.and_imm(31)
    a.jr("store")
    return _end_z80(a, port)


# Program name, CPU, code bank, port in the Genesis ABI, assembler.
WORKERS = (
    ("pumps", "nes.cpu_2a03", "nes.boot_rom_32k", "nes", _pumps),
    ("regulator", "atari7800.cpu_6502c", "atari7800.sram_4k", "7800", _regulator),
    ("steam", "colecovision.cpu_z80a", "colecovision.ram_1k", "coleco", _steam),
    ("rotor", "gamegear.cpu_z80a", "gamegear.ram_8k", "gg", _rotor),
)


def _ports(abi):
    v4 = abi["m68k_v4_mbox_addrs"]
    return (abi["m68k_nes_mbox_addr"], v4[0], v4[4], v4[13])


def emit_turbine_bridge(a, abi):
    """Inline into conductor. Forward each changed request/response once."""
    base = abi["m68k_work_ram_base"] + 0x620
    for i, port in enumerate(_ports(abi)):
        for src, dst, prev, action in (
            (base + i, port, base + i + 8, "post"),
            (port, base + i + 4, base + i + 4, "reply"),
        ):
            skip = f"turbine_{i}_{action}"
            a.move_b_abs_dn(src, 0)
            a.move_b_abs_dn(prev, 1)
            a.w(0xb001, text="CMP.B D1,D0")
            a.bcc("beq", skip)
            a.move_b_dn_abs(0, dst)
            if dst != prev:
                a.move_b_dn_abs(0, prev)
            a.label(skip)


def add_turbine_workers(directory, manifest, contract):
    routes = {(w["master_id"], w["target_id"]): w["base"]
              for w in contract["address_maps"] if w["read"] and w["write"]}
    for port, (name, cpu, bank, suffix, assemble) in zip(_ports(contract["guest_abi"]), WORKERS):
        link = "board.bridge_m68k_to_" + suffix
        if routes["genesis.cpu_m68000", link] + 1 != port:
            raise ValueError(f"unexpected {name} mailbox address")
        data = assemble(routes[cpu, link])
        path = directory / f"turbine_{name}.bin"
        with path.open("xb") as output:
            output.write(data)
        entry = dict(target_id=bank, path=path.name, sha256=sha256(data).hexdigest())
        # The 2A03 boots from its ROM vector. The others boot directly in RAM.
        if suffix != "nes":
            offset = 0x200 if suffix == "7800" else 0
            entry.update(cpu_id=cpu, entry_pc=offset, offset=offset)
        manifest["images"].append(entry)
