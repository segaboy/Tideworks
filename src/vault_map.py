# SPDX-License-Identifier: GPL-2.0-only
"""A ClasSICK server vault. The western archive loops back to the locked nave."""
from tideworks_faces import build_world


VAULT = (
    "1132311111111111",
    "1.....1112...131",
    "3.....111.....21",
    "1..1..111..3..11",
    "1..2..11...1...1",
    "2..1..1..1...1.2",
    "1.....3..2...3.1",
    "1.....1........3",
    "2.....4........2",
    "1.....1........3",
    "3..2..3..2....11",
    "1..1..1......1.1",
    "1.....1..11....2",
    "2.....11.......1",
    "1...111111135311",
    "1111111111111111",
)
SITES = (
    ("info_player_start", 2, 8),
    ("tide_key", 2, 2),
    ("tide_skimmer", 5, 8),
    ("tide_exit", 12, 14),
    ("tide_door", 6, 8),
    ("tide_medkit", 10, 9),
)


def elevation(x, y):
    if x < 9 or y >= 11:
        return 0
    return 32 if x == 9 or y == 10 else 64


def vault_bsp():
    return build_world(VAULT, SITES, elevation, "The Vault", pvs=b"\x07\x07\x07")


# Clear the sentry, turn north into the stacks, grab the key, backtrack,
# open the gate, clear the steps and turn south to face the last guardian.
VAULT_ROUTE = [
    (128, 12), (16, 16), (1, 32), (2, 32), (32, 16), (1, 16),
    (64, 1), (128, 17), (1, 37), (32, 16), (128, 17),
    (1, 26), (64, 1),
]
