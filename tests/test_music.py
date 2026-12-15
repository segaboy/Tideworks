# SPDX-License-Identifier: GPL-2.0-only
"""Boot the packaged seven-CPU ensemble alone and check the Turbine score."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from score_instruments import DEVICE_IDS
from turbine_music import arrange


AUDIO_BANKS = {"genesis.boot_rom_128k", "neogeo.z80_ram_2k", "ngpc.z80_ram_4k",
               "genesis.z80_sram_8k", "dreamcast.audio_ram_2m", "saturn.sound_ram_512k",
               "snes.aram_64k"}


def require(test, message):
    if not test:
        raise AssertionError(message)


def check_lead(trace, stop_us):
    """Measure command times against the composed notes over two loop boundaries."""
    lead = [(r["time_ns"], r["value"]) for r in map(json.loads, trace.splitlines())
            if r["op"] == "spc_port_write" and r["address"] == 0x300003 and r["value"] != 128]
    require([x & 127 for t, x in lead[:8]] == [67, 67, 67, 63, 65, 65, 65, 62], "Op. 67 opening")
    theme = arrange()
    expected = []
    for loop in range(0, stop_us, theme["duration_us"]):
        for pulse, part, note, _, gain in theme["notes"]:
            us = loop + pulse * theme["duration_us"] // theme["pulses"]
            if part == "snes.dsp_sdsp" and us < stop_us:
                expected.append((us * 1000, note | (128 if gain == 11 else 0)))
    require([x for _, x in lead] == [x for _, x in expected], "missing or wrong lead notes")
    delay = max(abs(a[0] - b[0]) for a, b in zip(lead, expected))
    require(delay < 2_000_000, f"late SPC700 commands, worst offset {delay} ns")
    print(f"{len(lead)} lead notes, worst offset {delay/1e6:.3f} ms", flush=True)


def check_music(package, evidence, sweep, jobs):
    # Use shipped programs verbatim. Without the game CPUs, RAM +$600
    # remains on a fixed cue for uninterrupted timing measurements.
    package = package.resolve()
    evidence = evidence.resolve()
    manifest = json.loads((package / "tideworks.images.json").read_bytes())
    manifest["images"] = [e for e in manifest["images"] if e["target_id"] in AUDIO_BANKS]
    require({e["target_id"] for e in manifest["images"]} == AUDIO_BANKS, "missing audio CPU image")
    evidence.mkdir(parents=True)
    for image in manifest["images"]:
        name = image["path"]
        require(Path(name).name == name, "expected package-local image")
        require(sha256((package / name).read_bytes()).hexdigest() == image["sha256"], name)
        shutil.copyfile(package / name, evidence / name)
    (evidence / "ensemble.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    exe = package / "boothush.exe"
    if not exe.exists():
        exe = package / "boothush"

    def run(destination, us, mute=None):
        command = [exe, "--machine", "custom", "--board", package / "idea0002-full-v10.lock.json",
                   "--images", evidence / "ensemble.json", "--overlay", "genesis.work_ram_64k:0x600:04",
                   "--ticks", "400000000", "--until-us", str(us), "--timeout-ms", "180000",
                   "--long-audio", "--evidence", destination]
        if mute:
            command += ["--mute-audio", mute]
        proc = subprocess.run(command, capture_output=True, timeout=190,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        require(proc.returncode == 0, (proc.stdout[:512], proc.stderr[:512]))
        r = json.loads((destination / "run_manifest.json").read_bytes())
        require(r["status"] == "guest_time_limit" and not r["trace"]["dropped"], r["status"])
        require(r.get("muted_audio_sources", []) == ([mute] if mute else []), "wrong mute")
        a = r["audio"]
        mix = a["mix"]
        require(a["sample_rate_hz"] == 44100 and not a["truncated"] and not mix["clipped"]
                and not mix["overrange_samples"] and mix["samples"] == 44100 * us // 1_000_000, mix)
        require(sha256((destination / "mix.wav").read_bytes()).hexdigest() == mix["wav_sha256"],
                "mix file hash")
        require(set(a["stems"]) == set(DEVICE_IDS), "source list")
        for part, stem in a["stems"].items():
            require(bool(stem["nonzero_samples"]) == (part != mute)
                    and stem["samples"] == stem["expected_samples"] == stem["source_samples"] == mix["samples"]
                    and not any(stem[k] for k in ("clipped", "dropped_samples", "padded_samples", "truncated")),
                    (part, stem))
            wav = destination / ("stem_" + part.replace(".", "_") + ".wav")
            require(sha256(wav.read_bytes()).hexdigest() == stem["wav_sha256"], part)
        return r

    stop = 29_900_000
    long_run = run(evidence / "loop", stop)
    trace = (evidence / "loop" / "trace.jsonl").read_bytes()
    require(sha256(trace).hexdigest() == long_run["artifacts"]["trace_sha256"], "trace hash")
    check_lead(trace, stop)
    print("29.9 s, 36 stems", long_run["audio"]["mix"], flush=True)
    if not sweep:
        return
    # The complete orchestra enters in the third pair of bars. Keep the
    # first 5 s and compare identical cold boots with one mute at a time.
    reference = run(evidence / "reference", 5_000_000)

    def compare(device):
        with TemporaryDirectory(dir=evidence) as td:
            r = run(Path(td) / "mute", 5_000_000, device)
            for key in ("lock_sha256", "guest_image_hashes", "masters", "ticks_completed", "artifacts"):
                require(r[key] == reference[key], (device, key))
            for part, stem in r["audio"]["stems"].items():
                if device != part:
                    require(stem == reference["audio"]["stems"][part], (device, part))
            digest = r["audio"]["mix"]["wav_sha256"]
            require(digest != reference["audio"]["mix"]["wav_sha256"], device)
            return digest

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        results = {}
        for part, digest in zip(DEVICE_IDS, pool.map(compare, DEVICE_IDS)):
            results[part] = digest
            print(part, digest, flush=True)
        (evidence / "muted_mix_hashes.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"Verified {len(results)} independent mutes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--sweep", action="store_true")
    parser.add_argument("--jobs", type=int, choices=range(1, 5), default=1)
    args = parser.parse_args()
    check_music(args.package, args.evidence, args.sweep, args.jobs)
