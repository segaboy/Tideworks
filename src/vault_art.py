# SPDX-License-Identifier: GPL-2.0-only
"""The Vault. Brass, stained glass and the terminals of a buried archive.

The ClasSICK emblem and Chip Shipley portrait use the GPLv2 option
documented in art/README.md. All pages are built with integer geometry.
"""
from math import isqrt

from play_assets import _pixels, _ramp
from relay_art import _Sheet


_RAMPS = (
    "000000 0a0815 171328 29213d 403755 625877 91869b c5bace",  # indigo
    "1b091a 361124 591631 802039 a52d3b e44839 ff8052 ffd286",  # oxblood
    "2b1019 532121 7b3922 ac5924 dc892e ffc050 ffe686 fff7ce",  # brass
    "081525 0c2c37 0e4a50 0e7875 13b99d 2aefbf 92ffdb edfff1",  # phosphor
    "1a1122 3d2933 685059 92756b b89378 debf92 ffdfa6 fff4d1",  # ivory
)
S, R, B, T, I = (range(n, n+8) for n in range(0, 40, 8))
INK = S[1]


def _masonry():
    wall = _Sheet(4096)
    for i in range(4096):
        y, x = divmod(i, 64)
        row, v = divmod(y, 8)
        col, u = divmod(x + 8*(row & 1), 16)
        grain = (x*29 + y*31 + x*y*11) % 137
        tone = 3 + ((col + 3*row) % 3 == 0) + (grain < 5) - (grain > 131)
        wall[i] = S[1 if not u or not v else 2 if v == 7 or u == 15
                    else 5 if v == 1 or u == 1 else tone]
    return wall


def _standard():
    """Fluted half-columns and a pointed velvet banner with a gold lozenge."""
    wall = _masonry()
    for y in range(64):
        for x in range(64):
            u = min(x, 63-x)
            if u < 6:
                wall[64*y+x] = S[(4, 3, 2, 5, 3, 1)[u]]
            if u < 8 and y % 32 < 6:
                wall[64*y+x] = B[(1, 4, 3, 2, 1, 0)[y % 32]]
            dx = 31-u
            if dx <= 12 and 5 <= y <= 56-dx:
                edge = min(12-dx, 56-y-dx)
                wall[64*y+x] = (INK if edge == 0 else B[4] if edge == 2
                                else R[2+(dx//3) % 3])
                d = 2*dx + abs(y-28)
                if d in (4, 5, 12, 13, 14):
                    wall[64*y+x] = B[6 if y < 28 else 4]
    for y, color in enumerate((INK, B[5], B[3], INK)):
        wall.box(14, y+3, 36, 1, color)
    return wall


def _keyboard(art, x, y, keys):
    art.box(x-2, y-2, keys*4+3, 12, INK, 2)
    for row in range(3):
        for col in range(keys):
            art.box(x+col*4, y+row*3, 3, 2, I[5 if row else 3])
    art.box(x+8, y+6, 4*(keys-4)-1, 2, I[6])


def _terminal():
    art = _masonry()
    art.box(7, 2, 50, 60, INK, 6)
    art.box(9, 4, 46, 47, B[2], 5)
    art.box(10, 4, 44, 43, I[5], 5)
    art.box(11, 6, 42, 40, I[4], 4)
    art.box(13, 7, 38, 38, INK, 4)
    art.box(15, 8, 34, 36, T[1], 4)
    mask = _pixels("monitor.pbm", "P1 9 11", 99)
    if max(mask) > 1:
        raise ValueError("Monitor mask must contain bits")
    for i, bit in enumerate(mask):
        if bit:
            y, x = divmod(i, 9)
            art.box(18+3*x, 9+3*y, 3, 3, T[5])
            art.box(18+3*x, 9+3*y, 3, 1, T[6])
    art.box(14, 47, 8, 1, R[6])
    art.box(34, 47, 15, 1, INK)
    _keyboard(art, 12, 52, 10)
    return art


def _lancets():
    """Amber glass interrupted by diamond leading under two pointed arches."""
    art = _masonry()
    for i in range(4096):
        y, x = divmod(i, 64)
        dx = abs(x % 32-16)
        edge = min(14-dx, 58-y, y-2-dx-(dx*dx//14))
        if edge < 0:
            continue
        if edge < 6:
            art[i] = (INK, B[4], R[2], R[3], B[2], INK)[edge]
        else:
            light = max(0, 6-abs(y-35)//7-dx//6)
            art[i] = B[1+light] if dx < 5 else R[light+1]
            if min((x+y) % 12, (x-y) % 12) <= 1 or y in (28, 51):
                art[i] = B[1]
    for y, color in enumerate((B[5], B[3], B[1], INK)):
        art.box(0, y+57, 64, 1, color)
    return art


def _portal(exit_panel):
    art = _Sheet([INK]*4096)
    enamel = T if exit_panel else R
    for i in range(4096):
        y, x = divmod(i, 64)
        dx = 31-min(x, 63-x)
        edge = min(dx, 31-dx, y, 63-y)
        art[i] = (INK, B[5], B[2], B[1])[edge] if edge < 4 else enamel[2+dx % 4//2]
        if dx > 25:
            art[i] = (B[1], B[4], B[2], enamel[5], enamel[4], INK)[dx-26]
        if 7 <= y % 42 < 14 and dx < 28:
            art[i] = B[(0, 5, 3, 2, 3, 1, 0)[y % 42-7]]
            if (dx-22)**2 + (y % 42-10)**2 <= 5:
                art[i] = B[6 if y % 42 < 10 else 1]
        if not exit_panel:
            r = isqrt(dx*dx+(y-31)**2)
            if r <= 17:
                art[i] = (INK, B[3], B[6], B[4], B[2], B[1], B[5])[17-r] if r > 10 else INK
            if dx*dx+(y-28)**2 <= 19 or 28 < y < 39 and dx <= (y-26)//3:
                art[i] = B[7 if y < 29 else 5]
    if exit_panel:
        art.box(4, 16, 56, 31, T[5], 5)
        art.box(5, 17, 54, 29, INK, 4)
        for y, line in enumerate(("111 101 111 111", "100 101 010 010", "110 010 010 010",
                                  "100 101 010 010", "111 101 111 010")):
            for x, bit in enumerate(line):
                if bit == "1":
                    art.box(10+3*x, 24+y*3, 3, 3, T[6])
        for i in range(6):
            art.box(31-i, 7+i, 2+2*i, 1, T[6])
    return art


def _pavement(ceiling):
    art = _Sheet(4096)
    for i in range(4096):
        y, x = divmod(i, 64)
        u, v = (x % 32, y % 32)
        edge = min(u, 31-u, v, 31-v)
        grain = (x*19 + 43*y + 7*x*y) % 127 < 4
        art[i] = S[1 if not edge else 4 if edge == 1 else 2+int(not ceiling)+grain]
        dx, dy = min(x, 63-x), min(y, 63-y)
        if ceiling:
            rib = abs(dx-dy)
            if rib < 4:
                art[i] = (B[3], B[2], S[4], INK)[rib]
            if dx+dy > 51:
                art[i] = (INK, B[5], B[2], INK, T[3], T[4], T[6])[min(dx+dy-52, 6)]
        elif dx+dy < 10:
            art[i] = B[4 if dx+dy in (4, 8) else 1]
        elif edge == 1 and (u == 1 or v == 1):
            art[i] = S[5]
        elif min(u, 31-u) in (4, 5) and min(v, 31-v) in (4, 5):
            art[i] = B[4 if v in (4, 26) else 2]
    return art


def _warden(portrait):
    """An armored floating terminal with a pair of incandescent boosters."""
    art = _Sheet(4096)
    for i in range(4096):
        y, x = divmod(i, 64)
        u = min(x, 63-x)
        if 40 <= y <= 61 and abs(u-8) <= (62-y)//4:
            art[i] = T[6 if y < 51 else 5 if y < 57 else 3]
        if u <= 10 and 6+u <= y < 38+u:
            art[i] = R[5 if u < 2 else 3 if u < 6 else 1]
            if y-u < 12 or 16 <= y-u <= 18:
                art[i] = B[6 if y-u in (6, 16) else 3 if y-u < 10 else 1]
    for x in (2, 50):
        art.box(x, 29, 12, 17, INK, 3)
        art.box(x+1, 30, 10, 13, B[3], 2)
        art.box(x+2, 31, 8, 4, B[6], 1)
        art.box(x+3, 40, 6, 2, R[6])
    art.box(8, 3, 48, 48, INK, 6)
    art.box(9, 4, 46, 45, B[5], 5)
    art.box(10, 6, 44, 42, R[3], 4)
    art.box(11, 8, 42, 37, INK, 2)
    # Double the central 20 x 17 pixels. Leave the original colors intact.
    for y in range(17):
        for x in range(20):
            art.box(12+2*x, 10+2*y, 2, 2, portrait[(y+3)*24+x+2])
    for x in (18, 30, 42):
        art.box(x-1, 2, 6, 6, INK, 1)
        art.box(x, 2, 4, 5, B[4], 1)
        art.box(x+1, 3, 2, 2, T[6])
    _keyboard(art, 16, 49, 8)
    return art


def _key():
    art = _Sheet(4096)
    for i in range(4096):
        y, x = divmod(i, 64)
        u, v = x-y, x+y-62
        if -47 <= u <= 14 and abs(v) <= 8:
            art[i] = INK if abs(v) >= 7 else B[7 if v < -3 else 5 if v < 2 else 3]
        if (-47 <= u <= -38 or -34 <= u <= -26) and 5 <= v <= 21:
            art[i] = INK if v >= 19 else B[5 if v < 11 else 3]
        if -10 <= u <= -3 and abs(v) < 13:
            art[i] = B[6 if u < -7 else 3]
        r = isqrt((x-44)**2+(y-18)**2)
        if r <= 17:
            art[i] = INK if r in (17, 8) else (B[6 if v < 0 else 4] if r >= 9 else 0)
            if r in (11, 15):
                art[i] = B[7 if r == 15 else 2]
        if abs(x-44)+abs(y-18) < 6:
            art[i] = T[6 if x+y < 61 else 4]
        if abs(x-33)*abs(y-7) <= 2 and max(abs(x-33), abs(y-7)) <= 6:
            art[i] = B[7]
    return art


def _tonic():
    art = _Sheet(4096)
    art.box(23, 4, 18, 21, B[2], 2)
    art.box(21, 8, 22, 6, B[5], 1)
    art.box(22, 9, 20, 2, B[7])
    for i in range(4096):
        y, x = divmod(i, 64)
        dx = 31-min(x, 63-x)
        r = isqrt(dx*dx+(y-39)**2)
        if r < 22:
            art[i] = (INK, B[2], B[5], I[7])[21-r] if r >= 18 else R[5 if y < 41 else 4]
            if 14 <= r < 18:
                art[i] = R[6 if x+y < 61 else 3 if x+y < 80 else 2]
        if r < 17 and (dx < 4 or abs(y-39) < 4) and max(dx, abs(y-39)) <= 11:
            art[i] = I[7]
        if (dx-10)**2+(y-29)**2 < 9 and x < 32:
            art[i] = R[7]
    return art


def build_vault_assets() -> bytes:
    """RGBX palette, three walls, lock, exit, ceiling, floor and three sprites."""
    colors = [bytes.fromhex(rgb) for ramp in _RAMPS for rgb in ramp.split()]
    used = set(range(len(colors)))
    colors.extend([bytes(3)] * (256-len(colors)))
    rgb = _pixels("chip-shipley.ppm", "P3 24 24 255", 24*24*3)
    portrait = _ramp(colors, used, rgb.hex(" ", 3))
    palette = b"".join(color+b"\0" for color in colors)
    return palette + b"".join((_standard(), _terminal(), _lancets(), _portal(False),
                               _portal(True), _pavement(True), _pavement(False),
                               _warden(portrait), _key(), _tonic()))
