# Tideworks

**Tideworks is a playable proof of concept for [BootHush](https://github.com/segaboy/boothush).** It asks what happens when parts from a whole shelf of retro consoles share one motherboard.

## The Vault

Double-click **Play-Vault.cmd** for a standalone first-person level. Find the gold key in the archive, open the locked gate and get out. Three hostile ClasSICK computers guard the rooms. Fight them or run past. Watch the steps on the far side of the gate. The guard on the landing has the high ground.

![The Vault entrance, with a Chip Shipley guard in front of the locked gate](docs/vault.png)

Move with **WASD**, hold **right mouse** and drag to look around, and **left-click** to fire. Aim up and down as well as sideways. Release and reposition the mouse at the edge of the screen. You can look around safely before your first action.

For keyboard play, turn with **Left / Right**, aim with **I / K**, level the view with **J** and fire with **F** or **left Ctrl**. Walk over the key to collect it. Press **E** near the gate and again at the exit. **R** replays the level. **F2** hides the hardware panel.

## The three-stage campaign

Take the first pump in Turbine. The 3DO checks whether you're standing on the switch. A Genesis passes the request to an NES, which remembers the order of the pumps. A Game Boy starts charging the sentry. As the plant comes to life, a Game Gear speeds up the impellers. A Super Nintendo cartridge processor projects their blades and a PlayStation GPU draws them. You can watch the chips respond as you play.

![Turbine with active steam vents, the 4:3 game and the hardware panel](docs/turbine.png)

[Watch 16 seconds of gameplay with sound](https://github.com/segaboy/Tideworks/raw/refs/heads/main/docs/gameplay.mp4) · [Hardware tests](docs/workers.md) · [Soundtrack](docs/music.md) · [Run measurements](docs/qualification.md)

### Play the campaign on Windows

In the extracted game folder, double-click **Play-Tideworks.cmd**. Keep all the `Play-*.cmd` files beside the game. For a single file you can put in Downloads or on your desktop, use **Start-Turbine.cmd** or another `Start-*.cmd` shortcut generated for this PC. Each shortcut opens its installed copy even if an old launcher is in Downloads.

| Stage | How to get out | Direct start |
| --- | --- | --- |
| [01 · The Sluice](docs/sluice.png) | Get the key, open the gate, stop the Skimmer and jump the striped ledge. | Play-Sluice.cmd |
| [02 · Relay](docs/relay.png) | Break the sentry's line of sight, bring both circuits online and cross the grid between discharges. | Play-Relay.cmd |
| [03 · Turbine](docs/turbine.md) | Start three pumps in order. Survive the vents, stop two drones and hold the pressure dial for two seconds. | Play-Turbine.cmd |

| Action | Input |
| --- | --- |
| Move or strafe | W A S D |
| Turn | Left or Right arrow, or drag horizontally with the left mouse button |
| Jump | Space, release before the next jump |
| Use a control, open a gate or take an exit | E |
| Fire | F or left Ctrl |
| Restart this stage | R |
| Toggle the monitor / switch window size | F2 / F11 |
| Page through longer lists | Page Up / Page Down |
| Close | Escape |

After clearing a level, release **E** and tap it again to continue. The last score card offers a new campaign. **R** always restarts the current level. The launchers allow 30 minutes of guest time per session. There are no save slots.

## What the lights mean

BootHush is a headless-first emulator and testing platform. Its experimental IDEA-0002 motherboard connects modeled commercial parts using custom wiring. This lets a game give a slow chip one small, important job and leave the heavy lifting to faster parts.

The guest runs every game rule, draws each frame and synthesizes the music. Windows presents the result and an optional instrument panel. Turn the panel off with **F2** and the hardware keeps running.

- **Cyan processor lights** show writes, including setup and other housekeeping. The history covers one second of guest time. The MHz column shows modeled clocks.
- **Amber processor lights** count changes in a watched result byte across frame publications. Watch the Game Boy while the sentry can see you. Duck behind a column and watch its charge reset. A polling loop alone cannot increment this count.
- **Memory bars** count distinct addresses loaded or written since boot, including zero padding. Rewriting an address never fills the bar twice. R and W lamps show reads and writes independently. An image can fill an entire chip at boot. The bars cannot tell which bytes have been freed.

![Live steam warning in the upper gallery](docs/gallery.png)

## How the board works

```mermaid
flowchart TD
    Player[Controls] --> ARM[3DO ARM60]
    ARM <-->|Game state and requests| RAM[Genesis work RAM]
    RAM <--> Conductor[Genesis 68000]
    Conductor <-->|Tagged mailboxes| Relay[Three Relay workers]
    Conductor <-->|Tagged mailboxes| Pumps[Four Turbine workers]
    Conductor --> Voices[Six sound CPUs]
    Conductor --> Sound[Sound ports]
    Voices --> Mixer[36-source mix]
    Sound --> Mixer
    ARM <-->|Render job| ST[SNES ST018]
    ARM -->|Textures and HUD| GPU[PlayStation GPU]
    ST -->|World geometry| GPU
    GPU --> VRAM[1 MiB VRAM]
    VRAM --> Display[320 by 240 display]
```

| Participants | Responsibility |
| --- | --- |
| 3DO ARM60 and SNES ST018 | Rules, movement, collision and HUD on the 3DO. Visibility, projection and geometry commands on the ST018. |
| Genesis 68000 | Directs the score and bridges the gameplay mailboxes through shared memory. |
| Genesis Z80A, Neo Geo Z80A, Neo Geo Pocket Color Z80A | FM, PSG, YM2610 and stereo PSG voices. |
| SNES SPC700, Saturn 68EC000, Dreamcast AICA ARM7 | Lead, impact sounds and SCSP and AICA parts. |
| Master System Z80A, Atari 5200 6502C, Game Boy LR35902 | Circuit latches, electric floor timing and sentry charge. |
| NES 2A03, Atari 7800 6502C, ColecoVision Z80A, Game Gear Z80A | Pump order, pressure, vent timing and rotor angle. [Remove one and see what breaks.](docs/workers.md) |

All 16 start at boot. Some wait until their stage. The GPU is a separate graphics device. The [label file](src/dashboard.json) identifies every participating CPU and all 20 banks.

## Build from source

BootHush Desktop discovers Tideworks through [game.json](game.json). This original game needs no external media. The current build produces a Windows play folder with a native runtime and guest images. Cartridge packaging and Linux gameplay remain unverified.

[project.lock.json](project.lock.json) pins the tested [BootHush revision](https://github.com/segaboy/boothush/tree/a85c1858469b8ab95043ed1b6d7faf7745da7e95) and describes the fixed IDEA-0002 v10 board. The `boothush_inventory` and `boothush_contract` paths are relative to the **BootHush source checkout** specified by `BOOTHUSH_ROOT`. Check that the inventory's `lock_sha256` and the contract's `board_lock_sha256` both match the project pin. The recorded Windows executable digest identifies one tested build and can differ on rebuild.

Use 64-bit Windows, Python 3.11 or later, CMake 3.21 or later, Ninja and LLVM-MinGW with Clang, Clang++ and ld.lld on PATH. Set `BOOTHUSH_ARM_LLVM_BIN` if the cross compiler is elsewhere. Start in the Tideworks checkout. Adjust the first path below if the checkouts are not siblings, for example after cloning into `Projects/`.

To check project metadata with a discovery-enabled BootHush SDK, run the following. The older pinned engine predates this optional SDK command.

```powershell
$env:BOOTHUSH_ROOT = (Resolve-Path ../boothush).Path
python -B "$env:BOOTHUSH_ROOT/sdk/project.py" check .
```

For a fresh native build, point `BOOTHUSH_ROOT` at your selected source checkout. The example writes to a new folder under the workspace's `Builds/` directory.

```powershell
$out = Join-Path (Split-Path $env:BOOTHUSH_ROOT) "Builds/org.segaboy.tideworks/$(Get-Date -Format yyyyMMdd-HHmmss)"
$bh = "$env:BOOTHUSH_ROOT/out/tide-v10"
cmake -S $env:BOOTHUSH_ROOT -B $bh -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ -DBOOTHUSH_GUEST_ONLY=ON -DBOOTHUSH_TEST_MUSIC_LOOP=ON
cmake --build $bh -j 4
python -B src/build_tideworks.py --campaign --package "$bh/boothush.exe" --out-dir "$out/Release"
python -B tests/test_art.py
python -B tests/test_vault.py "$out/Release"
python -B tests/test_campaign.py "$out/Release" "$out/campaign" --single
Get-FileHash "$out/Release/tideworks.images.json" -Algorithm SHA256
```

Once the headless tests pass, optionally collect the runtime files, input replays, notices and matching game source for local use.

```powershell
python -B scripts/package_windows.py "$out/Release" "$out/Tideworks-Windows"
python -B scripts/make_shortcuts.py "$out/Tideworks-Windows" "$out/Shortcuts"
```

The last command makes five shortcuts outside the portable ZIP, including **Start-Vault.cmd**. Run it again with the new installation path and a fresh output folder if you move the game. Pass `--check` to a shortcut to verify its path without opening a window.

The [artwork](art/README.md) includes two ClasSICK designs. No external WAD or private asset checkout is needed.

## Test and capture

```powershell
ctest --test-dir $bh -j 2 --output-on-failure
python -B scripts/qualify.py "$out/Release" $bh --sweep
python -B tests/test_campaign.py "$out/Release" "$out/demo" --movie
python -B scripts/film.py "$out/demo" "$out/Tideworks.mp4"
```

The first two commands run BootHush and game tests, including invisible Windows input tests. The last two record the 53-second walkthrough twice, compare the evidence, then use FFmpeg to assemble the game, dashboard and mix. Allow several gigabytes for capture. [Qualification notes](docs/qualification.md) cover timing, optional fixtures, output paths and limitations.

## Where this goes next

The board models selected instructions, buses and device functions. It has 222 registered backends across 254 instances. The campaign demonstrates a smaller subset. The 30 Hz display and 15 Hz simulation are modeled rates. A busy host can play more slowly. This is an original game with selected GPL Quake routines, a constrained BSP29 format and a small rules interpreter.

The Vault is the starting point for more first-person exploration, vertical encounters and connected rooms with ClasSICK artwork. The long-term goal is to give every usable part on the board meaningful work.

## Credits and license

Tideworks is released under [GPL version 2](COPYING). See [source credits](src/UPSTREAM.md) for the id Software routines, [art provenance](art/README.md) for the ClasSICK grants and [music notes](docs/music.md) for the historical themes and original arrangements.
