# SPDX-License-Identifier: GPL-2.0-only
"""Check the game assets before linking. No guest code runs on the host."""
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import play_assets
import relay_art
import turbine_art


class ArtTests(unittest.TestCase):
    def test_indexed_pages(self):
        for build in (play_assets.build_assets, relay_art.build_relay_assets,
                      turbine_art.build_turbine_assets):
            with self.subTest(stage=build.__name__):
                image = build()
                self.assertEqual(image, build())
                self.assertEqual(len(image), 1024 + 10*4096)
                pages = [image[i:i+4096] for i in range(1024, len(image), 4096)]
                self.assertEqual(len(set(pages)), 10)
                for i, page in enumerate(pages):
                    self.assertGreater(len(set(page)), 2)
                    self.assertEqual(0 in page, i >= 7)

    def test_direct_floor_controls(self):
        for build, count in ((relay_art.build_pads, 4), (turbine_art.build_pads, 5)):
            with self.subTest(stage=build.__module__):
                blob = build()
                self.assertEqual(len(blob), count*8192)
                self.assertEqual(len({blob[i:i+8192] for i in range(0, len(blob), 8192)}), count)
                self.assertTrue(all(0 < word < 32768 for word, in struct.iter_unpack("<H", blob)))

    def test_classick_sources_reach_guest_pages(self):
        image = play_assets.build_assets()
        palette = [image[i:i+3] for i in range(0, 1024, 4)]
        portrait = play_assets._pixels("chip-shipley.ppm", "P3 24 24 255", 24*24*3)
        mask = play_assets._pixels("monitor.pbm", "P1 9 11", 9*11)
        for y in range(28):
            for x in range(35):
                pixel = 3*((3+y*17//28)*24 + 2+x*20//35)
                sprite = 1024 + 7*4096 + (9+y)*64 + 14+x
                self.assertEqual(palette[image[sprite]], portrait[pixel:pixel+3])
        for i, bit in enumerate(mask):
            y, x = divmod(i, 9)
            gate = 1024 + 3*4096 + (16+3*y)*64 + 19+3*x
            self.assertEqual(palette[image[gate]] == bytes.fromhex("6ef5c7"), bool(bit))


if __name__ == "__main__":
    unittest.main()
