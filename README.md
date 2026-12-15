# Tideworks

Tideworks is a playable proof of concept for BootHush. The Sluice, Relay and Turbine run on one virtual motherboard with 16 processors, 20 memory banks and 36 modeled sound sources.

With a board v10 BootHush checkout next to this project, build the campaign with Python 3.11+, Clang and ld.lld.

```powershell
python -B src/build_tideworks.py --campaign --package ../boothush/out/tide-v10/boothush.exe --out-dir out/Release
```

Open `out/Release/Play-Tideworks.cmd`. Use WASD to move, the arrows to turn, Space to jump, E to interact and F to fire. F2 toggles the board monitor.

See [Turbine](docs/turbine.md), [worker tests](docs/workers.md), [art](art/README.md), [music](docs/music.md) and [source credits](src/UPSTREAM.md).
