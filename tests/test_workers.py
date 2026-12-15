# SPDX-License-Identifier: GPL-2.0-only
"""Exercise four Turbine workers on the v10 board, including failure paths."""
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

from build_tideworks import BOARD10, START_3D, TICK_US, build, write_json
from turbine_workers import WORKERS
from tideworks_video import equal


def verify_trace(folder, exchanges):
    """Every tagged request gets exactly one later reply from its own CPU."""
    rows = [json.loads(line) for line in (folder / "trace.jsonl").read_bytes().splitlines()]
    for name, cpu, _, suffix, _ in WORKERS:
        link = "board.bridge_m68k_to_" + suffix
        traffic = [row for row in rows if row["device"] == link]
        equal(name + " transfer count", len(traffic), 2 * exchanges)
        for i in range(exchanges):
            sent, received = traffic[2*i:2*i+2]
            tag = 0x40 if i & 1 else 0xc0
            equal(name + " request", (sent["master"], sent["value"] & 192),
                  ("genesis.cpu_m68000", tag))
            equal(name + " response", (received["master"], received["value"] & 192),
                  (cpu, tag))
            if not sent["time_ns"] < received["time_ns"] < sent["time_ns"] + 20_000_000:
                raise AssertionError((name, "late or stale reply", sent, received))


def verify_results(result, state, bridge, local):
    """Cross-check local RAM, the shared bus latches and the ARM's PlayState."""
    exchanges = state[36]
    equal("Turbine exchanges", (state[27], exchanges), (2, state[11] + 1))
    for i, (name, cpu, _, suffix, _) in enumerate(WORKERS):
        if not result["masters"][cpu]["instructions"]:
            raise AssertionError((name, "CPU did not execute"))
        counts = result["devices"]["board.bridge_m68k_to_" + suffix]
        equal(name + " traffic", (counts["host_writes"], counts["dev_writes"]),
              (exchanges, exchanges))
        command, value = local[i]
        tag = 0xc0 if exchanges & 1 else 0x40
        equal(name + " request", (bridge[i], bridge[i+8], command & 192),
              (command, command, tag))
        equal(name + " result", (bridge[i+4], state[39+i]), (tag | value, value))


def exercise(exe, root):
    images = build(root / "game", campaign=True)
    manifest = json.loads(images.read_bytes())
    route = images.with_name("turbine.json")

    def run(name, polls, *, omit=None, corrupt=None, patch=None, capture=False):
        source = images
        expected_error = 0
        if omit is not None:
            # Removing the NES boot ROM also removes the 2A03. Its audio
            # ports can still be driven by the Genesis conductor.
            bank = WORKERS[omit][2]
            filtered = [i for i in manifest["images"] if i["target_id"] != bank]
            equal("one missing image", len(filtered), len(manifest["images"]) - 1)
            source = images.with_name(name + ".json")
            write_json(source, dict(manifest, images=filtered))
            expected_error = 41 + omit
        if corrupt is not None:
            # Replace only the reset immediate, producing a tagged value of 63.
            patch = (corrupt, (0x24, 0x230, 0x18, 0x20)[corrupt], 0, 63)
            expected_error = 45 + corrupt
        until = START_3D + (polls + 1) * TICK_US - 1000
        cmd = [exe, "--machine", "custom", "--board", BOARD10, "--images", source,
               "--input", route, "--ticks", "350000000", "--until-us", str(until),
               "--timeout-ms", "120000", "--overlay", "3do.dram_2m:0x1013c:02000000"]
        if patch:
            index, address, old, new = patch
            bank = WORKERS[index][2]
            segment = next(i for i in manifest["images"] if i["target_id"] == bank)
            code = images.with_name(segment["path"]).read_bytes()
            equal(name + " original operand", code[address - segment.get("offset", 0)], old)
            cmd.extend(["--overlay", f"{bank}:{address:#x}:{new:02x}"])
        cmd.extend(["--evidence", root / name] if capture else ["--check-stream"])
        for region in ("3do.dram_2m:0x10000:172", "3do.dram_2m:0x10100:4",
                       "genesis.work_ram_64k:0x620:12", "nes.ram_2k:0x80:2",
                       "atari7800.sram_4k:0x80:2", "colecovision.ram_1k:0x80:2",
                       "gamegear.ram_8k:0x80:2"):
            cmd.extend(["--inspect-bank", region])
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=130,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if proc.returncode:
            raise RuntimeError((name, (proc.stderr + proc.stdout)[:900]))
        result = json.loads(proc.stdout)
        equal(name, (result["status"], result.get("fault"), result["trace"]["dropped"]),
              ("guest_time_limit", None, 0))
        raw, error, bridge, *local = [bytes.fromhex(r["bytes"]) for r in result["inspections"]]
        state = struct.unpack("<43i", raw)
        equal(name + " error", int.from_bytes(error, "little"), expected_error)
        if expected_error:
            equal(name + " no partial update", (state[36], state[39:]), (0, (0, 0, 0, 0)))
            if omit is not None:
                equal(name + " missing reply", bridge[4+omit], 0)
            else:
                equal(name + " invalid reply", bridge[4+corrupt], 0xff)
            return
        verify_results(result, state, bridge, local)
        if capture:
            verify_trace(root / name, state[36])
        return state, result["video"].get("frame_ppm_sha256")

    for i, (name, *_) in enumerate(WORKERS):
        run("missing-" + name, 0, omit=i)
        run("invalid-" + name, 0, corrupt=i)

    # Same input, same clock, one operand changed per run. Never patch ARM state.
    normal, frame = run("online", 39, capture=True)
    equal("pump A wakes the sentry", (normal[39], normal[6], normal[34]), (1, 1, 4))
    masked, _ = run("ignore-consoles", 39, patch=(0, 0x14, 3, 0))
    equal("pump disconnected", (masked[39], masked[6], masked[34]), (0, 0, 0))

    still, frozen = run("jam-impeller", 39, patch=(3, 0x1c, 31, 0), capture=True)
    equal("jam affects only the rotor", still[:42], normal[:42])
    equal("rotor phases", (normal[42], still[42]), (7, 0))
    if not frame or not frozen or frame == frozen:
        raise AssertionError("rotor phase did not change the published GPU frame")

    # Stop before the medkit. Suppressing the hot phase avoids the vent injury.
    online, _ = run("hot", 132)
    safe, _ = run("cool", 132, patch=(2, 0x14, 60, 45))
    equal("same vent crossing", safe[:3], online[:3])
    equal("vent damage", (online[32], online[3], safe[32], safe[3]), (1, 80, 0, 100))

    won, _ = run("full-charge", 244)
    dry, _ = run("dry", 244, patch=(1, 0x21e, 3, 8))
    equal("two enemies and three pumps", (won[6], won[39], dry[6], dry[39]), (2, 3, 2, 3))
    equal("pressure lock", (won[40], won[5], won[7], dry[40], dry[5], dry[7]),
          (30, 1, 1, 0, 0, 0))
    print("Turbine: four verified links, four missing and four invalid replies, "
          "pump, vent, pressure and frame controls passed.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=os.environ.get("BOOTHUSH_TEST_TMP")) as temp:
        exercise(Path(sys.argv[1]).resolve(strict=True), Path(temp))
