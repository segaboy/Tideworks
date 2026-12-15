# SPDX-License-Identifier: GPL-2.0-only
"""The turbine house. A cold intake, twin risers and a pressure gallery."""
from tideworks_faces import build_world

TURBINE = (
    "1111111112222222",
    "1....1...2....22",
    "1..1...1...2...2",
    "1..............2",
    "1..1...1..2..2.2",
    "1....1.2..2..2.2",
    "11111112..2....2",
    "22222222..22...2",
    "22222222..2....2",
    "33333333..2..2.3",
    "33...33...3....3",
    "35....4........3",
    "33.3.33..3..3..3",
    "33...33........3",
    "333333333...3333",
    "3333333333333333",
)
SITES = (
    ("info_player_start", 2, 3),
    ("tide_key", 5, 3),  # The intake key socket is now a pump control.
    ("tide_skimmer", 10, 3),
    ("tide_exit", 1, 11),
    ("tide_door", 6, 11),
    ("tide_medkit", 9, 11),
)


def elevation(x, y):
    if y < 6:
        return 0
    return (32, 64, 160, 128)[min(3, y - 6)]


def turbine_bsp():
    if len(TURBINE) != 16 or any(len(row) != 16 for row in TURBINE):
        raise ValueError("expected a 16 by 16 turbine house")
    # The return tunnel connects the south deck to the western leaf.
    return build_world(TURBINE, SITES, elevation, "Turbine", pvs=b"\x07\x07\x07")


# Release E between valves. Face south at B and west at C. Stay on the
# regulator for two seconds, then walk through the released pressure lock.
TURBINE_ROUTE = [
    (1, 16), (64, 1), (128, 16), (1, 37), (64, 1), (32, 16),
    (1, 19), (513, 1), (1, 23), (64, 1), (32, 16), (128, 11),
    (1, 21), (0, 30), (1, 32), (64, 1),
]

TURBINE_WALK = [
    (0, 10), (1, 16), (0, 5), (64, 1), (0, 9), (128, 16),
    (1, 37), (0, 6), (64, 1), (32, 16), (0, 8),
    (1, 19), (0, 6), (513, 1), (1, 23), (0, 7), (64, 1),
    (32, 16), (0, 7), (128, 11), (1, 21), (0, 39), (1, 32),
    (0, 8), (64, 1),
]
