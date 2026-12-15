# SPDX-License-Identifier: GPL-2.0-only
"""Turbine's pressure gallery, impellers and diving bell enforcer.

Generated at build time with integer geometry. Wall art repeats every tile,
including vertically. Keep the waterline and copper trunk continuous across
the edge of each gallery panel.
"""
from math import isqrt

from relay_art import _Sheet


_RAMPS = (
    "000000 070f1b 081f29 0b3440 164854 26616b 57858b 8ab1ad",  # cast iron
    "112531 143d40 1b584f 257867 439780 71ba98 a3d8ab def4c8",  # verdigris
    "200f1c 482029 793431 a45133 d77645 f5944e ffc777 fff0bf",  # copper
    "301825 602722 905023 bd742b efac35 ffd452 fff49e fffff0",  # yellow brass
    "053141 035264 007880 04a896 12d4a8 4ff6bf 8cffdf e0ffef",  # deep intake
    "2b1224 5c1830 862037 ba273a e63933 ff6c47 ffaa69 fff3c1",  # lacquer
    "112531 243e4b 425c63 607a78 91aaa1 bbceba e9ebcb fffcef",  # porcelain
)
I, V, C, G, W, R, P = (range(n, n+8) for n in range(0, 56, 8))
PALETTE = [bytes.fromhex(rgb) for ramp in _RAMPS for rgb in ramp.split()]


def _rivet(sheet, x, y, ramp=C):
    sheet.box(x-2, y-2, 5, 5, I[1], 1)
    sheet.box(x-1, y-1, 3, 3, ramp[3])
    sheet.box(x-1, y-1, 2, 1, ramp[6])


def _casing():
    """Deep milled molding, green enamel and corner fasteners."""
    art = _Sheet([I[1]] * 4096)
    for i in range(4096):
        y, x = divmod(i, 64)
        u, v = min(x, 63-x), min(y, 63-y)
        distance = min(u, v, u+v-5)
        if distance < 0:
            continue
        if distance < 5:
            art[i] = V[(1, 5, 3, 2, 1)[distance]]
        else:
            shade = 3 if x + y < 65 else 2
            # Sparse two-tone flakes rather than full-surface noise.
            flakes = (x*17 + y*27 + x*y*3) % 149
            art[i] = V[shade + (flakes < 3) - (flakes >= 147)]
    for x in (8, 55):
        for y in (8, 55):
            _rivet(art, x, y)
    return art


def _trunk():
    """Twin copper risers on a ribbed black iron backplate."""
    art = _casing()
    for y in range(13, 52, 5):
        art.box(6, y, 52, 3, I[2], 1)
        art.box(7, y+2, 50, 1, V[4])
    for x in (13, 33):
        art.box(x, 0, 18, 64, I[1])
        for offset, shade in enumerate((1, 2, 4, 5, 6, 7, 6, 5, 5, 4, 4, 3, 3, 2, 1, 3)):
            art.box(x+1+offset, 0, 1, 64, C[shade])
        for y in (5, 48):
            art.box(x-2, y, 22, 11, I[1], 2)
            art.box(x-1, y+1, 20, 8, P[2], 1)
            art.box(x, y+1, 18, 1, P[5])
            art.box(x+4, y+3, 10, 3, P[1], 1)
            art.box(x+5, y+4, 8, 1, W[5])
    return art


def _porthole():
    """Brass viewing port onto a flooded chamber."""
    art = _casing()
    for i in range(4096):
        y, x = divmod(i, 64)
        dx, dy = x-32, y-32
        r = isqrt(dx*dx+dy*dy)
        if r <= 29:
            arc = int(y < x//2+12) + int(y < 36) + int(x+y < 58)
            art[i] = (I[1] if r in (29, 28, 20) else C[3+arc] if r in (26, 27, 21)
                      else C[1+arc] if r >= 22 else W[3-y//17])
        if r < 20:
            # Submerged ducts, a luminous meniscus and reflected light.
            wave = (x+5) % 22
            surface = 26 + abs(wave-11)//4
            if y < surface:
                art[i] = I[3 if x % 13 > 5 else 2]
            elif y < surface+2:
                art[i] = W[6]
            elif x % 13 < 4:
                art[i] = W[0 if y >= 39 else 1]
            elif (x + y*y) % 25 < 8 and y % 4 == 2:
                art[i] = W[4 if y < 39 else 2]
            if r >= 16 and 26 <= x+y <= 41:
                art[i] = W[6 if r >= 18 else 4]
    for u, v in ((0, 24), (17, 17), (24, 0), (17, -17)):
        for sign in (-1, 1):
            _rivet(art, 32 + sign*u, 32 + sign*v, G)
    for x, y, r in ((39, 35, 3), (35, 42, 2), (40, 45, 1), (24, 38, 1)):
        for dy in range(-r, r+1):
            for dx in range(-r, r+1):
                if (r-1)**2 <= dx*dx + dy*dy <= r*r:
                    art[(y+dy)*64+x+dx] = W[6 if dx + dy < 0 else 3]
    return art


def _baffles():
    """Warm exhaust slots and a through-running highlight."""
    art = _casing()
    art.box(8, 13, 48, 32, I[1], 5)
    for j in range(5):
        y = 16+j*5
        art.box(11, y, 42, 4, C[2], 1)
        art.box(13, y+1, 38, 2, C[4])
        art.box(17, y+1, 30, 1, C[6])
        art.box(23, y+1, 18, 1, G[7])
    for x in (19, 42):
        art.box(x, 13, 3, 32, I[2])
        art.box(x, 14, 1, 30, C[3])
    for i, tone in enumerate((0, 2, 5, 6, 4, 3, 1)):
        art.box(0, 46+i, 64, 1, C[tone])
    art.box(24, 43, 16, 14, I[1], 2)
    art.box(25, 44, 14, 10, V[4], 2)
    _rivet(art, 32, 49)
    return art


def _portal(exit_panel):
    art = _casing()
    color = W if exit_panel else G
    for x in (3, 56):
        art.box(x, 0, 5, 64, I[1])
        art.box(x+1, 0, 3, 64, color[4])
        art.box(x+2, 0, 1, 64, color[6])
    for y in (5, 50):
        for x in (11, 33):
            art.box(x, y, 20, 9, I[2], 2)
            art.box(x+2, y+2, 16, 5, C[4], 1)
            art.box(x+2, y+2, 16, 1, C[6])
    art.box(30, 0, 4, 64, I[1])
    art.box(4, 15, 56, 34, I[1], 6)
    art.box(5, 16, 54, 32, color[4], 5)
    art.box(7, 18, 50, 28, color[1], 4)
    art.box(9, 20, 46, 24, I[2], 3)
    if exit_panel:
        letters = ("111010101110111", "100010100100010", "111001000100010",
                   "100010100100010", "111010101110010")
        for j, row in enumerate(letters):
            for i, bit in enumerate(row):
                if bit == "1":
                    art.box(10+i*3, 24+j*3, 3, 3, W[7])
        for x in range(19, 45):
            art.box(x, 2+abs(32-x)//2, 1, 4, W[5])
    else:
        for dx in range(5):
            for x in (10+dx, 53-dx):
                art.box(x, 23+dx, 1, 5, G[6])
                art.box(x, 35-dx, 1, 5, G[6])
        for j in range(4):
            art.box(20, 22+j*5, 24, 3, G[3], 1)
            for i in range(6):
                art.box(21+4*i, 22+j*5, 2, 2, G[6])
    return art


def _deck(roof):
    art = _Sheet([I[1]] * 4096)
    if roof:
        # Copper frame around a continuous frosted light along the pipe run.
        for x in (0, 32):
            art.box(x+1, 0, 30, 64, V[2])
            for i in (x+2, x+27):
                art.box(i, 0, 3, 64, C[2])
                art.box(i, 0, 1, 64, C[4])
            art.box(x+8, 0, 16, 64, I[2])
            art.box(x+12, 0, 8, 64, W[2])
            art.box(x+14, 0, 4, 64, W[5])
            for y in (0, 32):
                art.box(x, y, 32, 7, I[1])
                art.box(x, y+1, 32, 3, I[4])
    else:
        # Low contrast, so floor controls remain easy to spot.
        for i in range(4096):
            y, x = divmod(i, 64)
            edge = min(x, y, 63-x, 63-y)
            tone = (1, 5, 3, 3, 2)[edge] if edge < 5 else 3
            if edge > 6 and ((x+y) % 12 < 2 and (x-y) % 12 < 7 or
                             (x-y+6) % 12 < 2 and (x+y+6) % 12 < 7):
                tone = 4
            art[i] = I[tone]
        for x in (6, 57):
            for y in (6, 57):
                _rivet(art, x, y, I)
    return art


def _enforcer():
    """A diving bell above twin pump jets. Draw from the exhaust up."""
    art = _Sheet(4096)
    for i in range(4096):
        y, x = divmod(i, 64)
        u = min(x, 63-x)
        dx = 31-u
        if 43 <= y <= 62 and abs(dx-13) <= (63-y)//3:
            art[i] = W[7 if y <= 53 else 5 if y <= 59 else 3]
        # Outrigger fins and pointed claws.
        if 0 <= u <= 15 and 9+u <= y < 53+u//2:
            edge = min(u, y-9-u, 52+u//2-y)
            art[i] = I[1] if edge < 2 else C[6 if edge == 2 else 3 if u < 8 else 2]
            if 33+u//2 < y < 50 and u > 5:
                art[i] = 0
        # Curved lacquer shell.
        r = isqrt(dx*dx + max(0, 27-y)**2)
        if r <= 23 and y <= 42:
            tone = 2 + int(y < 33) + int(y < 22) + int(x+y < 41)
            art[i] = I[1] if r >= 21 else C[6] if r == 20 else R[tone]
            if dx <= 3 and y < 18:
                art[i] = C[6 if dx < 3 else 2]
        # Brass porthole with glaring horizontal scan slit.
        ring = isqrt(dx*dx + (y-26)**2)
        if ring <= 17:
            art[i] = (I[1] if ring >= 16 else G[6 if y < 23 else 3] if ring >= 13
                      else I[2] if ring == 12 else R[1 if y <= 26 else 0])
            if dx < 10 and abs(y-26) <= 2+dx//4:
                art[i] = R[4 if y < 26 else 3]
            if dx <= 9 and abs(y-26) <= 1:
                art[i] = G[6]
            if dx <= 3 and abs(y-26) <= 5:
                art[i] = G[7]
    for x in (10, 41):
        art.box(x, 40, 13, 12, I[1], 2)
        for y in (42, 46):
            art.box(x+1, y, 11, 3, C[4], 1)
            art.box(x+3, y, 7, 1, C[6])
        art.box(x+2, 50, 9, 2, W[5])
    for x in (1, 50):
        art.box(x, 21, 13, 18, I[1], 3)
        art.box(x+2, 23, 9, 13, R[4], 2)
        art.box(x+2, 25, 9, 3, R[6])
        _rivet(art, x+6, 31, G)
    art.box(17, 37, 30, 12, I[1], 3)
    art.box(19, 38, 26, 8, C[3], 2)
    for x in range(21, 44, 4):
        art.box(x, 39, 2, 6, I[1])
        art.box(x, 40, 2, 3, R[5])
    return art


def _rotor():
    """Four swept blades. Leave four transparent texels around the rim."""
    art = _Sheet(4096)
    for i in range(4096):
        y, x = divmod(i, 64)
        dx, dy = x*2-63, y*2-63
        r = isqrt(dx*dx+dy*dy)//2
        if r > 27:
            continue
        if r >= 25:
            art[i] = C[(1, 5, 2)[r-25]]
        # Fold into a single quadrant. Blade chord increases toward the rim.
        u, v = (dx, dy) if abs(dx) >= abs(dy) else (dy, -dx)
        if u < 0:
            u, v = -u, -v
        a = v - (u-27)**2//30 + 8
        if -u//3-4 <= a <= u//3+4 and r <= 24:
            tone = 2 if a < -u//4 else 4 if a < 0 else 6 if a < 5 else 3
            art[i] = (G if r >= 20 else P)[tone]
            if r == 19:
                art[i] = I[1]
        if r <= 8:
            art[i] = (I[1], C[3], C[6], C[4], C[3], I[1], G[5], G[3], I[1])[r]
    return art


def _health():
    art = _Sheet(4096)
    art.box(21, 9, 22, 17, I[1], 5)
    art.box(23, 11, 18, 11, C[6], 3)
    art.box(26, 14, 12, 8, 0, 1)
    art.box(5, 18, 54, 39, I[1], 6)
    art.box(7, 20, 50, 35, V[3], 5)
    art.box(8, 21, 48, 30, P[5], 4)
    art.box(10, 23, 44, 25, P[7], 3)
    for x in (12, 46):
        art.box(x, 20, 6, 35, C[2])
        art.box(x+1, 20, 2, 29, C[5])
        _rivet(art, x+2, 36, G)
    for y in range(26, 47):
        for x in range(20, 44):
            dx = 31-min(x, 63-x)
            if (dx-5)**2+(y-32)**2 < 35 or 32 <= y < 47-dx:
                art[64*y+x] = R[5 if y < 30 else 4 if y < 39 else 2]
    art.box(24, 29, 5, 2, R[7], 1)
    return art


def build_turbine_assets() -> bytes:
    """256 RGBX entries followed by seven surfaces and three sprite pages."""
    palette = b"".join(c + b"\0" for c in PALETTE).ljust(1024, b"\0")
    return palette + b"".join((_trunk(), _porthole(), _baffles(), _portal(False),
                               _portal(True), _deck(True), _deck(False),
                               _enforcer(), _rotor(), _health()))


def _flange():
    tile = _Sheet([I[1]] * 4096)
    for i in range(4096):
        y, x = divmod(i, 64)
        dx, dy = x*2-63, y*2-63
        r = isqrt(dx*dx + dy*dy)//2
        if r <= 31:
            tile[i] = (I[2] if r < 22 else G[(4, 7, 2, 3, 4, 5, 5, 6, 3, 1)[r-22]])
            if 25 <= r <= 28 and min(abs(dx), abs(dy), abs(abs(dx)-abs(dy))) <= 5:
                tile[i] = G[1]
    return tile


def _pump(glyph):
    tile = _flange()
    for y, row in enumerate(glyph):
        for x, bit in enumerate(row):
            if bit == "1":
                tile.box(17+x*6, 17+y*5, 6, 5, G[2])
                tile.box(17+x*6, 14+y*5, 6, 5, G[5])
                if y == 0 or glyph[y-1][x] == "0":
                    tile.box(17+x*6, 14+y*5, 6, 1, G[7])
    return tile


def _vent():
    tile = _Sheet([I[1]] * 4096)
    for i in range(4096):
        y, x = divmod(i, 64)
        edge = min(x, y, 63-x, 63-y)
        if 1 <= edge <= 7:
            tile[i] = P[6 if (x+y) % 16 < 8 else 1]
        elif edge > 9:
            tile[i] = P[2 if y % 5 < 3 else 0]
    # Broad plumes with dark outlines survive the GP0 danger tint.
    for x in (18, 32, 46):
        for w, color in ((6, I[1]), (3, P[7])):
            for y in range(10, 49):
                sway = abs((y+5) % 24 - 12)//2 - 3
                tile.box(x-w+sway, y, 2*w+1, 1, color)
    tile.box(12, 50, 40, 4, P[7], 2)
    return tile


def _dial():
    tile = _flange()
    for i in range(4096):
        y, x = divmod(i, 64)
        dx, dy = x-32, y-33
        r = isqrt(dx*dx + dy*dy)
        if 13 <= r < 19 and dy <= 3:
            tile[i] = G[6] if dx <= -7 else W[5] if dx < 7 else R[5]
            if dx == 0 or abs(abs(dx)+dy) <= 1:
                tile[i] = I[1]
        if abs(dx+dy) <= 2 and -11 <= dy <= 3 or r <= 4:
            tile[i] = P[7]
    for x in (20, 29, 38):
        tile.box(x, 41, 6, 4, W[5], 1)
    return tile


def build_pads() -> bytes:
    """Five opaque, direct BGR555 pages. Orient glyphs along the approach."""
    a = _pump(("01110", "11011", "10001", "11111", "10001", "10001", "10001"))
    b = _pump(("11110", "10001", "10001", "11110", "10001", "10001", "11110"))
    c = _pump(("01111", "11000", "10000", "10000", "10000", "11000", "01111"))
    colors = [((r >> 3) | ((g >> 3) << 5) | ((b >> 3) << 10)).to_bytes(2, "little")
              for r, g, b in PALETTE]
    pages = []
    for tile, heading in ((a, "E"), (b, "E"), (c, "S"), (_vent(), "S"), (_dial(), "W")):
        for y in range(64):
            for x in range(64):
                if heading == "E":
                    u, v = y, 63-x
                elif heading == "W":
                    u, v = 63-y, x
                else:
                    u, v = 63-x, 63-y
                pages.append(colors[tile[64*v+u]])
    return b"".join(pages)
