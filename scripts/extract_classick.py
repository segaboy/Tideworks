# SPDX-License-Identifier: GPL-2.0-only
"""Recover the two editable Netpbm pixel sources from the historical build.

Optional provenance check only. The game builds directly from art/.
"""
import argparse
from hashlib import sha256
from pathlib import Path
import struct


SOURCE = "d0d8316cbb0de6d39bf51c2da13332a160f84b0f2928498aa095d512746a080e"


def extract(wad_path, destination):
    with wad_path.open("rb") as stream:
        data = stream.read(131073)
    if sha256(data).hexdigest() != SOURCE:
        raise ValueError("Expected the two-stage Tideworks WAD identified in art/README.md")
    count, directory = struct.unpack_from("<II", data, 4)
    lumps = {}
    for i in range(count):
        offset, size, name = struct.unpack_from("<II8x16s", data, directory+32*i)
        name = name.rstrip(b"\0").lower()
        if name in (b"palette", b"face3", b"menu_monitor"):
            lumps[name] = data[offset:offset+size]

    palette = lumps[b"palette"]
    face = lumps[b"face3"][8:]
    monitor = lumps[b"menu_monitor"][8:]
    # Do not include the full palette or any of the other WAD graphics.
    pixels = [" ".join(str(c) for c in palette[i*3:i*3+3]) for i in face]
    chip = ["P3", "24 24", "255"]
    for i in range(0, len(pixels), 4):
        chip.append("   ".join(pixels[i:i+4]))
    icon = ["P1", "9 11"]
    for y in range(2, 13):
        icon.append(" ".join("0" if i == 255 else "1" for i in monitor[y*16+3:y*16+12]))

    destination.mkdir(parents=True, exist_ok=True)
    for name, rows in (("chip-shipley.ppm", chip), ("monitor.pbm", icon)):
        with (destination / name).open("x", encoding="ascii", newline="\n") as output:
            output.write("\n".join(rows)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wad", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    extract(args.wad, args.destination)
