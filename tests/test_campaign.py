"""Compare complete v10 replays with and without instrumentation, or record a demo."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
from time import perf_counter

PROBES = ["3do.dram_2m:0x10000:188", "3do.dram_2m:0x10100:4",
          "3do.dram_2m:0x10140:76", "genesis.work_ram_64k:0x600:44",
          "nes.ram_2k:0x80:2", "atari7800.sram_4k:0x80:2",
          "colecovision.ram_1k:0x80:2", "gamegear.ram_8k:0x80:2"]


def capture(pkg, output, movie=False, repeat=True):
    pkg = pkg.resolve(strict=True)
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    name, us, fps = ("walkthrough", 53000000, 30) if movie else ("campaign", 36900000, 5)
    args = [pkg / "boothush.exe", "--machine", "custom", "--board", "idea0002-full-v10.lock.json",
            "--images", "tideworks.images.json", "--input", name + ".json", "--extended-audio",
            "--video-fps", str(fps), "--until-us", str(us), "--timeout-ms", "560000", "--ticks", "1000000000"]
    for probe in PROBES:
        args.extend(["--inspect-bank", probe])
    digests = []
    for case in (["observed", "baseline"] if repeat else ["observed"]):
        directory = output / case
        cmd = args + ["--evidence", directory]
        if case == "observed":
            cmd.extend(["--activity-json", output/"activity.json", "--dashboard-bmp", output/"final.bmp",
                        "--dashboard-labels", "dashboard.json"])
            if movie:
                cmd.extend(["--dashboard-frames", output/"panels"])
        start = perf_counter()
        run = subprocess.run(cmd, cwd=pkg, capture_output=True, timeout=600,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        elapsed = perf_counter() - start
        if run.returncode:
            raise RuntimeError((run.stdout + run.stderr)[:1300])
        evidence = (directory / "run_manifest.json").read_bytes()
        digests.append(sha256(evidence).hexdigest())
        result = json.loads(evidence)
        assert result["status"] == "guest_time_limit" and not result["trace"]["dropped"]
        assert not result["input_accounting"]["pending"] and not result["video"]["dropped_frames"]
        assert result["video"]["captured_frames"] == (us*fps-1)//1000000
        assert len(result["masters"]) == 16 and len(result["memory_banks"]) == 20
        state, error, job, bridge, *workers = [bytes.fromhex(row["bytes"]) for row in result["inspections"]]
        s = struct.unpack("<47i", state)
        j = struct.unpack("<19I", job)
        print(case, f"{elapsed:.3f}s wall", result["ticks_completed"], "instructions", digests[-1],
              "state", s, "job", j, flush=True)
        assert error == bytes(4) and s[27] == 2 and s[37] > 0
        assert s[5:8] == (1, 2, 1) and s[39:41] == (3, 30) and s[3] > 0
        assert j[0] == j[1] and j[11] == 0 and 0 < j[18] <= 33334
        for n, (tag, value) in enumerate(workers):
            assert tag == bridge[32+n] == bridge[40+n]
            assert value == s[39+n] and bridge[36+n] == ((tag & 192) | value)
        if case == "observed":
            activity = json.loads((output/"activity.json").read_bytes())
            assert activity["publications"] == result["video"]["published_frames"]
            assert set(activity["cpus"]) == set(result["masters"])
            assert set(activity["banks"]) == set(result["memory_banks"])
            assert set(json.loads((pkg/"dashboard.json").read_bytes())) == set(activity["cpus"]) | set(activity["banks"])
            for bank in activity["banks"].values():
                a, b, c = (bank[k] for k in ("loaded_bytes", "unique_written_bytes", "populated_bytes"))
                assert max(a, b) <= c <= min(a+b, bank["usable_bytes"])
            assert activity["cpus"]["nes.cpu_2a03"]["changed_publications"] == 3
            for cpu in activity["cpus"].values():
                assert cpu["cycles"] and cpu.get("changed_publications", cpu["writes"])
    assert len(set(digests)) == 1, "dashboard changed the run manifest"
    print("Campaign, worker state and board accounting verified.", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--movie", action="store_true")
    parser.add_argument("--single", action="store_true")
    args = parser.parse_args()
    capture(args.package, args.output, args.movie, not args.single)
