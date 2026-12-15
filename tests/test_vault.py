# SPDX-License-Identifier: GPL-2.0-only
"""Run the first-person map and exercise its camera, sight lines and locks."""
import json
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from build_tideworks import schedule, START_3D, TICK_US
from vault_map import VAULT_ROUTE


def check(pkg, root):
    def run(name, steps):
        route = root / (name + ".json")
        route.write_text(json.dumps(schedule(steps, START_3D)), encoding="ascii")
        polls = sum(n for _, n in steps)
        stop = START_3D + (polls + 1) * TICK_US - 1000
        args = [pkg / "boothush.exe", "--machine", "custom", "--look-controls",
                "--board", "idea0002-full-v10.lock.json", "--images", "tideworks.images.json",
                "--input", route, "--overlay", "3do.dram_2m:0x1013c:03000000",
                "--check-stream", "--ticks", "500000000", "--until-us", str(stop),
                "--timeout-ms", "150000", "--inspect-bank", "3do.dram_2m:0x10000:208",
                "--inspect-bank", "3do.dram_2m:0x10100:4", "--inspect-bank", "3do.dram_2m:0x10140:80"]
        proc = subprocess.run(args, cwd=pkg, capture_output=True, timeout=160,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        result = json.loads(proc.stdout)
        assert proc.returncode == 0 and result["status"] == "guest_time_limit", (name, result.get("fault"))
        assert result["input_accounting"]["controls_reads"] == polls
        assert result["input_accounting"]["look_controls"] and not result["trace"]["dropped"]
        data, error, render = [bytes.fromhex(i["bytes"]) for i in result["inspections"]]
        state, job = struct.unpack("<52i", data), struct.unpack("<20i", render)
        assert state[27] == 3 and error == bytes(4)
        assert job[0] == job[1] == 2*(polls+1) and job[11] == 0 and job[19] == state[47], (name, job)
        print(name, job[0], "frames, peak", job[18], "us", flush=True)
        return state

    # Looking is safe at spawn. Upper bytes are signed mouse deltas.
    idle = run("relative", [(0xfb030000, 2), (0, 12)])
    assert (idle[2], idle[47], idle[51], idle[8]) == (6, -10, 0, 1408)
    miss = run("ceiling", [(1024, 18), (128, 1)])
    assert (miss[47], miss[34], miss[10]) == (28, 0, 3)
    hit = run("center", [(2048, 18), (4096 | 128, 1)])
    assert (hit[47], hit[34], hit[10], hit[48]) == (0, 1, 2, 3)
    reset = run("reset", [(1024 | 32, 8), (256, 1)])
    assert (reset[2], reset[47], reset[48], reset[51]) == (0, 0, 0, 0)
    # Do not leak pulse hits to the second drone through the closed door.
    locked = run("locked", [(128, 17), (1, 16), (64, 1), (128, 6)])
    assert (locked[4:8], locked[34], locked[45]) == ((0, 0, 1, 0), 3, 4) and locked[17]
    victory = run("escape", VAULT_ROUTE)
    assert victory[4:8] == (1, 1, 3, 1) and victory[3] > 0
    assert (victory[10], victory[34], victory[45], victory[49]) == (0, 11, 0, 0)


if __name__ == "__main__":
    with TemporaryDirectory() as td:
        check(Path(sys.argv[1]).resolve(strict=True), Path(td))
