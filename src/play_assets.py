# SPDX-License-Identifier: GPL-2.0-only
"""Pack The Sluice's original pixel art for the ARM guest.

Two small editable ClasSICK pixel sources ship in art/. The optional WAD
reader supports the synthetic material fixture used by earlier regressions.
"""
from pathlib import Path
import struct

TYP_PALETTE, TYP_QPIC, TYP_MIPTEX = 64, 66, 68
ART = Path(__file__).resolve().parents[1] / "art"


def _pixels(name, header, length):
    """Read the fixed-size plain Netpbm sources. Ignore line breaks and comments."""
    lines = (ART / name).read_text(encoding="ascii").splitlines()
    words = " ".join(line.partition("#")[0] for line in lines).split()
    fields = header.split()
    if words[:len(fields)] != fields or len(words) != len(fields) + length:
        raise ValueError(f"Expected {header} in {name}")
    return bytes(map(int, words[len(fields):]))


def _sluice(palette, used, slate, rust, jade, gold):
    """Flood arches and a bronze bulkhead bearing the ClasSICK emblem."""
    wall, gate = bytearray(4096), bytearray(4096)
    monitor = _pixels("monitor.pbm", "P1 9 11", 9*11)
    if max(monitor) > 1:
        raise ValueError("Monitor mask must contain bits")
    for i in range(4096):
        y, x = divmod(i, 64)
        u = (x + (y // 8 % 2) * 8) % 16
        v = y % 8
        grain = ((x*41 + y*37 + x*y*11) % 23 < 2)
        wall[i] = slate[0 if not u or not v else 4 if u == 1 or v == 1
                        else 1 if u == 15 or v == 7 else 2 + int(x // 16 % 2) - grain]
        dx = 31 - min(x, 63-x)
        # A three-course arch with a submerged grille. Reflections interrupt
        # the bars in the bottom quarter of the window.
        radius = dx*dx + max(0, 30-y)**2
        if radius < 28**2 and y < 58:
            wall[i] = slate[0 if radius >= 27**2 else 5 if radius >= 25**2
                            else 3 if radius >= 23**2 else 1 if radius >= 21**2 else 0]
            if radius < 19**2 and y < 54:
                wall[i] = jade[0 if y < 24 else 1 if y < 33 else 2]
                if dx % 8 < 4:
                    wall[i] = slate[(0, 3, 2, 0)[dx % 8]]
                if y >= 42:
                    glint = (x + (y*y*13)) % 19
                    wall[i] = jade[5 if y == 42 else 3 + int(glint < 4) if glint < 11 else 1]
            if y in (29, 30, 31, 32) and dx > 18:
                wall[i] = rust[(5, 3, 2, 0)[y-29]]
            if 2 <= y < 14 and dx <= 5-y//5:
                wall[i] = rust[5 if y <= 5 else 3 if dx < 3 else 1]
        if 57 <= y <= 60:
            wall[i] = slate[(5, 3, 1, 0)[y-57]]

        edge = min(31-dx, y, 63-y, dx)
        gate[i] = rust[0 if edge == 0 else 5 if edge == 1 else 2 if edge < 4
                       else 1 if y % 9 == 0 else 3 + int(y % 9 == 1) - grain]
        if (dx-26)**2 + ((y % 16)-8)**2 < 6:
            gate[i] = gold[5 if y % 16 <= 7 else 1]
        if y in range(6, 11) or y in range(53, 58):
            gate[i] = gold[4] if (dx+y) % 12 < 6 else slate[0]
        rim = min(19-dx, y-12, 51-y, 33-dx-abs(y-32))
        if rim >= 0:
            gate[i] = slate[0 if rim == 0 else 4 if rim == 1 else 1]
        if 18 <= x < 45 and 15 <= y < 48 and monitor[(y-15)//3*9+(x-18)//3]:
            gate[i] = jade[5 if y % 3 == 0 else 4]

    rgb = _pixels("chip-shipley.ppm", "P3 24 24 255", 24*24*3)
    face = bytes(_ramp(palette, used, rgb.hex(" ", 3)))
    return wall, gate, face


def _read_materials(path):
    """Read just the base levels and one portrait from a bounded Sluice WAD."""
    with path.open("rb") as stream:
        wad = stream.read(0x20001)
    if not 12 <= len(wad) <= 0x20000 or wad[:4] != b"WAD2":
        raise ValueError("expected a WAD2 of at most 128 KiB")
    count, directory = struct.unpack_from("<II", wad, 4)
    if directory < 12 or directory + count * 32 > len(wad):
        raise ValueError("invalid WAD2 directory")
    required = {b"palette": TYP_PALETTE, b"face3": TYP_QPIC,
                b"w_sluice_wall": TYP_MIPTEX, b"w_sluice_gate": TYP_MIPTEX}
    lumps = {}
    for i in range(count):
        start, length, size, kind, compressed, name = struct.unpack_from(
            "<IIIBB2x16s", wad, directory + i * 32)
        name = name.split(b"\0", 1)[0].lower()
        if name not in required:
            continue
        if (kind != required[name] or name in lumps or compressed or length != size
                or start < 12 or start + size > directory):
            raise ValueError(f"invalid WAD2 material {name!r}")
        data = wad[start:start + size]
        if kind == TYP_PALETTE:
            if size != 768:
                raise ValueError("invalid palette")
        elif kind == TYP_QPIC:
            if size != 584 or struct.unpack_from("<II", data) != (24, 24):
                raise ValueError("expected a 24x24 portrait")
            data = data[8:]
        else:
            if size < 40:
                raise ValueError("incomplete miptex")
            w, h, offset = struct.unpack_from("<III", data, 16)
            if (w, h) != (64, 64) or offset < 40 or offset + 4096 > size:
                raise ValueError("expected a 64x64 miptex base")
            data = data[offset:offset + 4096]
        lumps[name] = data
    if lumps.keys() != required.keys():
        raise ValueError("missing Sluice palette, portrait, wall or gate")
    return lumps[b"palette"], lumps[b"w_sluice_wall"], lumps[b"w_sluice_gate"], lumps[b"face3"]


def _ramp(palette, used, colors):
    """Prefer unused slots so the original wall, gate and portrait remain intact."""
    indices = []
    for rgb in colors.split():
        color = bytes.fromhex(rgb)
        if color in palette[1:]:
            slot = palette.index(color, 1)
        else:
            slot = next((i for i in range(255, 0, -1) if i not in used), None)
            if slot is None:
                slot = min(range(1, 256), key=lambda i: sum(
                    (a - b) ** 2 for a, b in zip(palette[i], color)))
            else:
                palette[slot] = color
        used.add(slot)
        indices.append(slot)
    return indices


def _architecture(wall, gate, ink, slate, rust, jade):
    # Lay small masonry courses independently of the repeating flood arch.
    stone, brick, ceiling, floor = (bytearray(4096) for _ in range(4))
    exit_panel = bytearray(gate)
    letters = (("111", "100", "110", "100", "111"),  # E
               ("101", "101", "010", "101", "101"),  # X
               ("111", "010", "010", "010", "111"),  # I
               ("111", "010", "010", "010", "010"))  # T
    for i in range(4096):
        y, x = divmod(i, 64)
        grain = (x * 13 + y * 17 + x * y) % 19 == 0
        for sheet, colors, height in ((stone, slate, 16), (brick, rust, 8)):
            u, v = (x + 16 * ((y // height) & 1)) % 32, y % height
            shade = 2 + ((x + 16 * ((y // height) & 1)) // 32 + y // height) % 2 - grain
            if not v or not u:
                shade = 0
            elif v == height - 1 or u == 31:
                shade = 1
            elif v == 1 or u == 1:
                shade = 5
            sheet[i] = colors[shade]
        # Inset light strips and enamel floor plates repeat across cell edges.
        u, v = x % 32, y % 32
        ceiling[i] = slate[2 if min(u,v,31-u,31-v) in (2, 3) else 1] if u and v else ink
        if 6 <= u < 26 and 13 <= v < 19:
            ceiling[i] = jade[4] if 7 <= u < 25 and 14 <= v < 18 else slate[0]
        floor[i] = slate[0 if not u or not v else 1 if u == 31 or v == 31
                         else 4 if u == 1 or v == 1 else 2 - grain]
        if (u in (4, 27)) and (v in (4, 27)):
            floor[i] = slate[5]

        edge = min(x, 63 - x, y, 63 - y)
        if edge < 4:
            exit_panel[i] = jade[(1, 4, 3, 0)[edge]]
        if 6 <= x < 58 and 18 <= y < 46:
            exit_panel[i] = jade[0 if 20 <= y < 44 else 3]
            col, row = (x - 10) // 3, (y - 22) // 4
            if 0 <= col < 15 and col % 4 < 3 and 0 <= row < 5:
                if letters[col // 4][row][col % 4] == "1":
                    exit_panel[i] = jade[5]
        if 7 <= y <= 15 and abs(x - 31) <= y - 7:
            exit_panel[i] = jade[5]

    return wall, stone, brick, gate, exit_panel, ceiling, floor


def _sprites(face, ink, slate, red, gold, jade):
    drone, key, health = (bytearray(4096) for _ in range(3))
    for i in range(4096):
        y, x = divmod(i, 64)
        dx = abs(x - 31)
        # Paired stabilizers and hot exhaust under the monitor.
        if 41 <= y < 61 and abs(dx - 14) <= (62 - y) // 3:
            drone[i] = gold[5 if y < 50 else 3] if y < 56 else red[3]
        if 6 <= dx <= 22 and 41 <= y < 49:
            drone[i] = slate[0 if y % 3 else 3]
        if 21 <= dx <= 30 and 19 <= y < 44 - (dx - 21):
            drone[i] = red[4 if y == 20 else 2 if 22 <= y <= 30 else 0]
            if 25 <= dx <= 29 and 24 <= y < 28:
                drone[i] = gold[5]
        edge = min(23 - dx, y - 3, 44 - y, 38 - dx - abs(y - 23))
        if edge >= 0:
            drone[i] = ink if edge < 2 else red[4 if edge == 2 else 2 if y < 38 else 1]
        if dx <= 19 and 7 <= y < 39:
            drone[i] = slate[0]
        if dx <= 17 and 9 <= y < 37:
            # Sample the central monitor from the 24x24 FACE3 qpic.
            drone[i] = face[(3 + (y - 9) * 17 // 28) * 24 + 2 + (x - 14) * 20 // 35] or ink
        if 40 <= y < 43 and dx < 13 and dx % 5 < 3:
            drone[i] = red[5]

        # Broad, diagonal brass key with a hollow bow and two stepped teeth.
        along, across = x - y, x + y - 62
        dist = (x - 46) ** 2 + (y - 16) ** 2
        if -46 <= along <= 17 and abs(across) <= 7:
            key[i] = ink if abs(across) >= 6 else gold[5 if across <= -3 else 3 if across < 3 else 1]
        if -46 <= along <= -23 and (-35 >= along or along >= -30) and 5 <= across <= 18:
            key[i] = ink if across >= 16 else gold[2 if across >= 12 else 4]
        if 36 <= dist <= 225:
            key[i] = ink if dist < 54 or dist > 192 else gold[5 if across < -8 else 4 if across < 3 else 2]
        if abs(x - 37) + abs(y - 7) <= 3 or (x == 37 and y < 15) or (y == 7 and 30 < x < 44):
            key[i] = gold[5]

        # A portable recovery case with a raised heart emblem.
        if 20 <= x < 44 and 11 <= y < 21 and (x < 25 or x >= 39 or y < 16):
            health[i] = slate[5 if y < 14 else 1]
        edge = min(x - 6, 57 - x, y - 18, 56 - y, 39 - dx - abs(y - 37))
        if edge >= 0:
            health[i] = ink if edge < 2 else jade[5 if edge < 5 else 3 if y < 48 else 1]
            if dx > 19 and 23 <= y < 50:
                health[i] = slate[0 if 33 <= y <= 38 else 3]
            if ((dx - 7) ** 2 + (y - 31) ** 2 <= 56 or 31 <= y <= 50 - dx and dx <= 14):
                health[i] = red[5 if y < 29 and x < 28 else 3 if y < 40 else 2]
    return drone, key, health


def build_assets(wad_path: Path | None = None) -> bytes:
    """Return 256 little-endian RGBX words and ten row-major 64x64 index sheets.

    Sheets 0..6 are opaque wall variants, gate, exit, ceiling and floor.
    Sheets 7..9 are the drone, key and healing case. Only sprites use 0 as clear.
    """
    if wad_path is None:
        palette = [bytes(3)] * 256
        used = {0}
    else:
        rgb, wall, gate, face = _read_materials(wad_path)
        palette = [rgb[i:i + 3] for i in range(0, 768, 3)]
        used = set(wall + gate + face)
    slate = _ramp(palette, used, "10121f 212536 303d50 415568 61778a 8aa8bc")
    rust = _ramp(palette, used, "251720 42272b 673d38 884d3b a86444 d68c5b")
    jade = _ramp(palette, used, "032c32 075453 00877c 05c59d 6ef5c7 e4fff2")
    red = _ramp(palette, used, "310e26 651b2e ad2434 f04438 ff8058 fff1c8")
    gold = _ramp(palette, used, "4a2616 954012 cc6c11 ffad11 ffdb38 fffbd8")
    if wad_path is None:
        wall, gate, face = _sluice(palette, used, slate, rust, jade, gold)
    surfaces = _architecture(wall, gate, slate[0], slate, rust, jade)
    sprites = _sprites(face, slate[0], slate, red, gold, jade)
    return b"".join(color + b"\0" for color in palette) + b"".join(surfaces + sprites)
