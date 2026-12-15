# Windows qualification · December 15, 2026

The game was built with LLVM-MinGW and Python 3.14 on Windows. All gameplay
runs used BootHush. The comparison below separates working game programs
from the much larger emulator catalog.

| Measurement | Two-stage campaign | Turbine campaign |
| --- | ---: | ---: |
| Stages | 2 | 3 |
| Executing processors with a demonstrated role across the campaign | 12 | 16 |
| Active banks, including ROM and video memory | 15 | 20 |
| Audible sound sources | 36 | 36 |
| Native frame | 320 × 240 | 320 × 240 |
| Modeled display / simulation | 30 / 15 Hz | 30 / 15 Hz |
| Registered board backends | 222 / 254 | 222 / 254 |
| Passing Windows guest-only CTest targets | 30 | 31 |

The baseline was BootHush `25c16a4`. The independent extraction cleared both
levels in 562 publications in the compatibility replay. The new build uses
BootHush `b010d28d6e3d61be586a25ec43efc7354a0d8f96`. The board generator
validated the original contract and all 254 ledger entries. Both use lock
`19e550bd61975f976b59750e822ac9e2ff08c5bf6cbe1c2a3c5fb5935698c129`.

## The Vault and performance update

The standalone map uses the same board. The local BootHush build
`92a0d143b9c5880c7f0ea1546b0a7002e52166f5` passed 33 of 33 guest-only
CTest targets. The six Vault replays check signed mouse input at spawn,
misses above a target, hits after leveling the view, restart, a locked
gate blocking shots, and a complete run. The last one cleared all three
guards in 480 frames with no late render jobs. A separate run cleared
the original three stages and verified 1,627,290 samples across 36 stems.

Keep the earlier Windows build (Tideworks `206eb96`, BootHush `b010d28`)
in `out/Tideworks-Windows`. Build the new game in `out/Release`, then run
these commands from the repository root.

```powershell
python -B tests/test_vault.py out/Release
python -B scripts/benchmark.py out/Tideworks-Windows out/Release --repeats 4
```

The benchmark alternates the order of three configurations. Each runs
the same 6.2 guest seconds of Turbine with activity accounting enabled,
182 frame publications, 90 control reads and no late jobs.

| Configuration | Median elapsed time | Guest instructions | Peak modeled frame time |
| --- | ---: | ---: | ---: |
| Previous emulator and game | 6.977 s | 72,437,058 | 19.678 ms |
| Updated emulator, previous game | 5.890 s | 72,437,058 | 19.678 ms |
| Updated emulator and game | 5.640 s | 70,846,197 | 18.732 ms |

The updated scheduler and GPU preserved the previous game's stream and
activity reports byte for byte. The revised guest renderer also reduced
the instruction count. All 12 runs ended with the same 188 bytes of
gameplay state. The combined update cut median elapsed time by 19.2%
on this Windows host. This headless measurement excludes live window
painting and sound-device output. It does not predict interactive FPS.

## Reproduce the earlier campaign comparison

Follow the commands in the [README](../README.md) from a fresh checkout.
The full BootHush suite can also use `BOOTHUSH_CLASSICK_LIVE_ROM` and
`BOOTHUSH_TEST_FFMPEG` for optional local fixtures. The suite ran 386 Python
cases inside its main target, with 28 optional skips. Other targets covered
Mac, NES, PC/AT, 286, x64 probes, the historical guests and a long music loop.
The guest-only build excludes native game reference helpers.

The game tests exercise the older v8 and v9 paths, synthetic WAD swatches,
invalid BSPs, the original two routes, a full campaign and direct starts.
[Worker controls](workers.md) remove each new CPU, force invalid replies
and change one program at a time. Each of the four new mailbox bridges
made 318 round trips in the walkthrough. Across seven monitored workers,
published result changes were 2 for the Master System, 236 for the Atari
5200, 59 for the Game Boy, 3 for the NES, 30 for the Atari 7800, 317 for
ColecoVision and 317 for Game Gear.

The hidden Windows executable posts messages to its own invisible window.
It exercises movement aliases, Space across landing, E, Ctrl and F, focus
loss, restart, monitor toggles and synthetic DPI changes including 144 DPI.
All four unmodified launchers ran from a different working directory with
spaces in the package path and this hidden binary substituted for the
regular one. Each closed on Escape after 229 publications. These checks
do not establish human playability, physical display scaling or speaker
output. The guest replay separately verifies the route and sound.

## Walkthrough evidence

`tests/test_campaign.py out/Release out/demo --movie` compares two cold boots
of the packaged game. The observed run records activity counters, a final
dashboard image and one panel image per scheduled sample. The baseline
omits monitoring entirely. The guest receives the same 68 input updates
during both runs. The manifest includes the CPU results, input accounting,
memory inspections, frame hashes, trace and WAV hashes.

| 53 seconds of modeled time | Measured result |
| --- | --- |
| Instructions / input polls | 575,031,686 / 786 |
| Frames published / captured / distinct captures | 1,574 / 1,589 / 1,027 |
| Worst frame / late frames | 20,785 microseconds / 0 |
| Trace rows / dropped | 18,238 / 0 |
| Audio samples / mix peak | 2,337,300 at 44,100 Hz / 22,119 out of 32,767 |
| Dropped, padded or overrange samples | 0 |
| Final stage | 317 ticks, 100 HP, two drones down, three pumps, pressure 30 |
| Wall clock, observed / baseline | 104.703 / 92.066 seconds while other tests ran |

Both run manifests had SHA-256
`be371149d0925908f5b6d6ceafb6ea292be2f6e9ef53b6edf9bca11e5344c881`.
BootHush's mix verifier reconstructed the PCM from the stems. The historical
theme entrances and changes were within 3.1 ms of their expected offsets.
The individual mute tests isolate the 36 sources in the Turbine score.
No additional sound port was added to the locked board.

PS1 VRAM illustrates the memory accounting. Its final exclusive write
endpoint was 1,039,884. The game wrote only 250,560 different bytes.
The 3DO loaded 1,326,896 bytes and wrote 13,734 unique addresses.
The union was 1,327,109 bytes because much of the written area overlapped
the image. Loaded padding counts. These figures describe population since
boot, not an allocation table. Watched CPU changes occurring entirely
between publications can be missed.

A separate headless Turbine stream run covered 6.2 guest seconds in 6.00
wall seconds without monitoring and 6.67 with activity accounting and
the result probes. Both stream JSON outputs were identical. This was one
pair of runs. It excludes live painting, sound-device submission and large
file captures. Pacing can fall below real time.

## Inspect the files

From the game repository after the movie run, with the BootHush path set,
use the following checks.

```powershell
python -B scripts/verify_tideworks_mix.py out/Release out/demo/observed --check-only
python -B "$env:BOOTHUSH_ROOT/scripts/check_idea0002_mix.py" --images out/Release/tideworks.images.json --evidence out/demo/observed
python -B "$env:BOOTHUSH_ROOT/tests/verify_dashboard.py" out/demo/observed out/demo/final.bmp out/demo/panels
Get-FileHash out/demo/observed/run_manifest.json,out/demo/baseline/run_manifest.json
```

The dashboard check compared all 1,228,800 game pixels in the final BMP
to the nearest-neighbor 4× guest frame and checked 1,589 panel samples.
See `activity.json` for individual counters and `observed/trace.jsonl`
for bus traffic. The full film uses the unmodified guest mix and begins
with a black frame to align the first video sample at 1/30 second.
The smaller public clip joins three excerpts with their matching sound.
The four documentation images use samples 30, 470, 1130 and 1218.
Only the 320 × 240 game area is generated by the guest.
