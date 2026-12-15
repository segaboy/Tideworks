"""Replay a packaged campaign or direct stage, muting each source independently in BootHush."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import wave


def check_cues(capture, manifest, direct):
    """Match the shipped Turbine and three-stage replays to observed SPC commands."""
    raw = (capture / "trace.jsonl").read_bytes()
    if manifest["trace"]["dropped"] or sha256(raw).hexdigest() != manifest["artifacts"]["trace_sha256"]:
        raise ValueError("missing or changed trace")
    trace = list(map(json.loads, raw.splitlines()))
    use = [r["time_ns"] for r in trace if r["op"] == "controls_read" and r["value"] == 64]
    lead = [(r["time_ns"], r["value"] & 127) for r in trace
            if r["op"] == "spc_port_write" and r["address"] == 0x300003 and r["value"] != 128]
    if len(use) != (4 if direct else 10):
        raise ValueError("expected the complete packaged Turbine or campaign route")

    def phrase(name, start, first_ms, pitches):
        notes = [(t, p) for t, p in lead if t >= start]
        if [p for t, p in notes[:len(pitches)]] != pitches:
            raise ValueError(f"wrong {name} entrance")
        # The conductor rebases on the ARM cue. Turbine has one eighth
        # of rest before the first lead attack, unlike the two prior cues.
        delay = (notes[0][0] - start) / 1_000_000 - first_ms
        if not 0 <= delay < 25:
            raise ValueError(f"{name} entrance offset {delay:.3f} ms")
        print(f"{name} entrance offset {delay:.3f} ms")

    if not direct:
        phrase("The Sluice", 0, 0, [59, 61, 62, 64])
        phrase("Relay", use[2], 0, [66, 66, 67])
        phrase("Relay gate", use[3], 0, [78, 78, 79, 81])
    phrase("Turbine", 0 if direct else use[5], 200, [67, 67, 67, 63])
    phrase("first pump", use[-4], 200, [79, 79, 79, 75, 77, 77, 77, 74])
    # CLIO voice zero is the bass. Voice one has its own trigger at +11.
    fx = [r["time_ns"] for r in trace if r["op"] == "dsp_audio_write" and
          r["device"] == "3do.clio_dspp" and r["address"] == 0x48000b and r["value"] & 128]
    with wave.open(str(capture / "stem_3do_clio_dspp.wav")) as wav:
        for start in (use[-4], use[-1]):
            hit = next((ns for ns in fx if start <= ns <= start + 25_000_000), None)
            if hit is None:
                raise ValueError("missing pump or victory effect")
            wav.setpos(hit * 44100 // 1_000_000_000)
            if not any(wav.readframes(441)):
                raise ValueError("silent CLIO stem during effect")
    print("Pump and victory effect triggers verified")


def verify(folder, capture, jobs, check_only=False):
    manifest = json.loads((capture / "run_manifest.json").read_bytes())
    audio = manifest["audio"]
    if (manifest["status"] != "guest_time_limit" or manifest.get("muted_audio_sources")
            or len(audio["stems"]) != 36 or audio["truncated"] or audio["mix"]["clipped"]
            or audio["mix"]["overrange_samples"] or audio["sample_rate_hz"] != 44100
            or any(not stem["nonzero_samples"] or stem["clipped"] or stem["truncated"]
                   or stem["dropped_samples"] or stem["padded_samples"]
                   for stem in audio["stems"].values())):
        raise ValueError("need a complete, nonclipping, 36-source walkthrough")
    if sha256((capture / "mix.wav").read_bytes()).hexdigest() != audio["mix"]["wav_sha256"]:
        raise ValueError("reference mix has changed")
    with wave.open(str(capture / "mix.wav")) as wav:
        count = wav.getnframes()
        original = sha256(wav.readframes(count)).hexdigest()
    for part, stem in audio["stems"].items():
        wav = capture / ("stem_" + part.replace(".", "_") + ".wav")
        if wav.parent != capture or sha256(wav.read_bytes()).hexdigest() != stem["wav_sha256"]:
            raise ValueError(f"changed stem {part}")
    exe = folder / "boothush.exe"
    if not exe.exists():
        exe = folder / "boothush"
    images = json.loads((folder / "tideworks.images.json").read_bytes())
    board = images["board_id"]
    if board not in ("idea0002-full-v8", "idea0002-full-v9", "idea0002-full-v10"):
        raise ValueError("expected a v8 to v10 play package")
    if manifest["lock_sha256"] != images["board_lock_sha256"]:
        raise ValueError("capture and package use different boards")
    expected = [(i["target_id"], i.get("offset", 0), i["sha256"]) for i in images["images"]]
    observed = [(i["target_id"], i["offset"], i["sha256"]) for i in manifest["guest_image_segments"]]
    if expected != observed:
        raise ValueError("capture and package use different guest images")
    stop = manifest.get("requested_stop_us", 12_000_000)
    ticks = manifest.get("ticks_limit", 240_000_000)
    if (type(stop) is not int or not 0 < stop <= 60_000_000 or
            type(ticks) is not int or not 0 < ticks <= 1_500_000_000):
        raise ValueError("expected a bounded walkthrough of up to 60 seconds")
    if (count != audio["mix"]["samples"] or abs(count - stop * 44100 // 1_000_000) > 1
            or any(s["samples"] != count or s["source_samples"] != s["expected_samples"]
                   for s in audio["stems"].values())):
        raise ValueError("audio duration differs from guest time")
    command = [exe.resolve(), "--machine", "custom", "--board", board + ".lock.json",
               "--images", "tideworks.images.json",
               "--ticks", str(ticks), "--until-us", str(stop), "--timeout-ms", "360000",
               "--check-stream"]
    route = None
    if "input_sha256" in manifest:
        route = next((p for p in folder.glob("*.json")
                      if sha256(p.read_bytes()).hexdigest() == manifest["input_sha256"]), None)
        if route is None:
            raise ValueError("matching input replay is missing from the package")
        command.extend(["--input", route.name])
    # The manifest retains a digest of each overlay. Reconstruct only
    # known direct-stage selectors and reject arbitrary memory patches.
    for overlay in manifest.get("applied_overlays", []):
        stage = next((value for value in (bytes([1, 0, 0, 0]), bytes([2, 0, 0, 0]))
                      if sha256(value).hexdigest() == overlay["sha256"]), None)
        if (stage is None or overlay["target_id"] != "3do.dram_2m"
                or overlay["offset"] != 0x1013c or overlay["length"] != 4):
            raise ValueError("expected only a Relay or Turbine selector")
        command.extend(["--overlay", "3do.dram_2m:0x1013c:" + stage.hex()])
    if check_only:
        if route is None or route.name not in ("campaign.json", "walkthrough.json", "turbine.json"):
            raise ValueError("expected campaign, walkthrough or turbine replay")
        check_cues(capture, manifest, route.name == "turbine.json")
        print(f"Verified {count} samples across 36 stems, peak {audio['mix']['peak_before_clamp']}")
        return
    for item in manifest["inspections"]:
        command.extend(["--inspect-bank", f'{item["bank_id"]}:{item["offset"]}:{item["length"]}'])

    def check(device):
        args = command + (["--mute-audio", device] if device else [])
        result = subprocess.run(args, cwd=folder, capture_output=True, timeout=370, check=True,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        run = json.loads(result.stdout)
        for key in ("lock_sha256", "guest_image_hashes", "input_sha256", "masters", "inspections",
                    "ticks_completed", "input_accounting", "status", "applied_overlays"):
            if run.get(key) != manifest.get(key):
                raise ValueError(f"{device}: changed {key}")
        play = run["play"]
        digest = play["pcm_sha256"]
        if run.get("muted_audio_sources", []) != ([device] if device else []):
            raise ValueError(f"{device}: unexpected mute set")
        if play["mixed_samples"] != count or (digest == original) != (device is None):
            raise ValueError(f"{device}: stream length or digest check failed")
        return digest

    print("reference", check(None), flush=True)
    devices = sorted(audio["stems"])
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        for device, digest in zip(devices, pool.map(check, devices)):
            print(device, digest, flush=True)
    print(f"Verified all {len(devices)} separate mute runs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--jobs", type=int, choices=(1, 2, 3, 4), default=1)
    parser.add_argument("--check-only", action="store_true",
                        help="check captured campaign or Turbine cue timing and effects, skip mute runs")
    args = parser.parse_args()
    verify(args.folder, args.capture, args.jobs, args.check_only)
