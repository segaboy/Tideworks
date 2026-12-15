"""Original synthetic WAD swatches for historical renderer checks."""
import struct

from build_tideworks import llvm_tools
from play_assets import TYP_PALETTE, TYP_QPIC, TYP_MIPTEX


def make_qpic_lump(w, h, pixels):
    return struct.pack("<II", w, h) + pixels


def write_wad2(lumps, path):
    body, directory = bytearray(), bytearray()
    for name, kind, data in lumps:
        directory.extend(struct.pack("<iiiB3x16s", 12 + len(body), len(data), len(data),
                                     kind, name.encode("ascii")))
        body.extend(data)
    path.write_bytes(struct.pack("<4sii", b"WAD2", len(lumps), 12 + len(body)) + body + directory)


def fixture_wad(path):
    # Directly indexed color swatches exercise the Sluice renderer without external art.
    lumps = [("palette", TYP_PALETTE, bytes(c for i in range(256) for c in (i, 255 - i, i // 2)))]
    for i in range(1, 6):
        lumps.append((f"face{i}", TYP_QPIC, make_qpic_lump(24, 24, bytes([i * 30]) * 576)))
    for i, name in enumerate(("w_sluice_wall", "w_sluice_gate", "w_curt", "w_dot", "w_logo"), start=1):
        width, height = (128, 32) if name == "w_logo" else (64, 64)
        header = struct.pack("<16s6I", name.encode(), width, height, 40, 4136, 5160, 5416)
        lumps.append((name, TYP_MIPTEX, header + bytes([i * 48]) * 5440))
    # Sluice's 68000 reads the directory in the WAD's second 64 KiB bank.
    lumps.append(("padding", 0, bytes(0x9000)))
    write_wad2(lumps, path)
