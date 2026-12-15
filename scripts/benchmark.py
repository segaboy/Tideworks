# SPDX-License-Identifier: GPL-2.0-only
"""Alternate two Windows builds on the same Turbine replay with live counters."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import struct
import subprocess
from tempfile import TemporaryDirectory
from time import perf_counter


def sample(exe, pkg, activity):
    args = [exe, "--machine", "custom", "--board", "idea0002-full-v10.lock.json",
            "--images", "tideworks.images.json", "--input", "turbine.json", "--check-stream",
            "--overlay", "3do.dram_2m:0x1013c:02000000", "--ticks", "160000000",
            "--until-us", "6200000", "--timeout-ms", "90000",
            "--activity-json", activity, "--dashboard-labels", "dashboard.json",
            "--inspect-bank", "3do.dram_2m:0x10000:188", "--inspect-bank", "3do.dram_2m:0x10140:76"]
    start = perf_counter()
    proc = subprocess.run(args, cwd=pkg, capture_output=True, check=True, timeout=100,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    elapsed = perf_counter() - start
    result = json.loads(proc.stdout)
    frames = result["video"]["published_frames"]
    state, job = [bytes.fromhex(i["bytes"]) for i in result["inspections"]]
    job = struct.unpack("<19I", job)
    if (result["status"] != "guest_time_limit" or result["trace"]["dropped"] or
            frames != 182 or job[:2] != (frames, frames) or job[11] or
            result["input_accounting"]["controls_reads"] != 90):
        raise ValueError("Incomplete or late Turbine replay")
    digest = sha256(proc.stdout + activity.read_bytes()).hexdigest()
    return elapsed, digest, state, result["ticks_completed"], job[18]


def compare(old, new, repeats):
    old, new = old.resolve(strict=True), new.resolve(strict=True)
    for file in ("turbine.json", "idea0002-full-v10.lock.json", "dashboard.json"):
        if (old / file).read_bytes() != (new / file).read_bytes():
            raise ValueError(f"Different workload: {file}")
    samples = {"original": [], "host": [], "updated": []}
    with TemporaryDirectory() as td:
        cases = (("original", old, old), ("host", new, old), ("updated", new, new))
        for i in range(repeats):
            for label, host, game in (reversed(cases) if i % 2 else cases):
                result = sample(host / "boothush.exe", game, Path(td) / f"{label}{i}.json")
                samples[label].append(result)
                print(label, f"{result[0]:.3f}s", result[3], "instructions, peak", result[4], "us", flush=True)
    if len({s[1] for name in ("original", "host") for s in samples[name]}) != 1:
        raise ValueError("Host tuning changed the original stream or activity log")
    if len({s[1] for s in samples["updated"]}) != 1:
        raise ValueError("Updated replay was nondeterministic")
    if len({s[2] for group in samples.values() for s in group}) != 1:
        raise ValueError("Different final game state")
    print("Original guest stream and activity SHA-256", samples["original"][0][1])
    for label, rows in samples.items():
        print(label, f"median {median(s[0] for s in rows):.3f}s")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("old", type=Path)
    parser.add_argument("new", type=Path)
    parser.add_argument("--repeats", type=int, choices=range(1, 11), default=3)
    args = parser.parse_args()
    compare(args.old, args.new, args.repeats)
