# SPDX-License-Identifier: GPL-2.0-only
"""Death, recovery and input edges on the third stage. All logic runs on v10."""
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

from build_tideworks import BOARD10, START_3D, TICK_US, build, schedule, write_json
from tideworks_video import equal


def exercise(exe, root):
    images = build(root / "game", campaign=True)

    def run(name, steps):
        route = root / (name + ".json")
        write_json(route, schedule(steps, START_3D))
        polls = sum(ticks for _, ticks in steps)
        until = START_3D + (polls + 1) * TICK_US - 1000
        cmd = [exe, "--machine", "custom", "--board", BOARD10, "--images", images,
               "--input", route, "--overlay", "3do.dram_2m:0x1013c:02000000",
               "--ticks", "550000000", "--until-us", str(until), "--check-stream",
               "--timeout-ms", "200000", "--inspect-bank", "3do.dram_2m:0x10000:188",
               "--inspect-bank", "3do.dram_2m:0x10100:4",
               "--inspect-bank", "3do.dram_2m:0x10140:76"]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=210,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if proc.returncode:
            raise RuntimeError((name, (proc.stderr + proc.stdout)[:900]))
        result = json.loads(proc.stdout)
        equal(name, (result["status"], result.get("fault"), result["input_accounting"]["controls_reads"]),
              ("guest_time_limit", None, polls))
        state, error, job = [bytes.fromhex(i["bytes"]) for i in result["inspections"]]
        job = struct.unpack("<19I", job)
        equal(name + " render", (error, job[0], job[1], job[11]),
              (bytes(4), 2*(polls+1), 2*(polls+1), 0))
        return struct.unpack("<47i", state)

    # Attempt B out of order. Holding E on the way back over A must not
    # start it until the next press, nor should the button trigger a jump.
    held = [(1, 53), (64, 1), (66, 37)]
    waiting = run("held", held)
    equal("wrong order, held use", (waiting[:4], waiting[23], waiting[39]),
          ((1408, 896, 0, 100), 0, 0))

    # Wake the gun. Five volleys, then do nothing for several polls to
    # distinguish a real game over from a single frame at zero health.
    exposed = [(1, 16), (64, 1), (0, 230)]
    dead = run("exposed", exposed)
    equal("five shots", (dead[3], dead[7], dead[11], dead[27], dead[33], dead[39]),
          (0, 0, 241, 2, 5, 1))

    # R resets all remote state. Keeping it down while walking and jumping
    # must leave the new round running. Holding Space across landing gives
    # exactly one jump, even with E held simultaneously.
    fresh = run("recover", exposed + [(256, 1), (833, 16)])
    equal("recovery", (fresh[:8], fresh[10:12]),
          ((1408, 896, 0, 100, 0, 0, 0, 0), (4, 16)))
    equal("movement after restart", fresh[20:25], (0, 0, 1, 1, 1))
    equal("worker reset", (fresh[27], fresh[33], fresh[36], fresh[39:43]),
          (2, 0, 17, (0, 0, 16, 16)))
    print("Turbine held use, death by sentry, restart and moving jump passed.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=os.environ.get("BOOTHUSH_TEST_TMP")) as temp:
        exercise(Path(sys.argv[1]).resolve(strict=True), Path(temp))
