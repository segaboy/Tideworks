# SPDX-License-Identifier: GPL-2.0-only
"""Make movable Windows shortcuts for one installed copy of Tideworks."""
import argparse
from pathlib import Path


def make_shortcuts(install, destination):
    install = install.resolve(strict=True)
    for name in ("boothush.exe", "Play-Tideworks.cmd", "idea0002-full-v10.lock.json",
                 "dashboard.json", "tideworks.images.json", "tideworks.arm"):
        if not (install / name).is_file():
            raise FileNotFoundError(install / name)
    # Keep the absolute path out of the portable ZIP and the source archive.
    game = str(install).replace("%", "%%")
    destination.mkdir(parents=True)
    stages = [("Tideworks", ""), ("Sluice", "sluice"),
              ("Relay", "relay"), ("Turbine", "turbine")]
    if (install / "Play-Vault.cmd").is_file():
        stages.append(("Vault", "vault"))
    for title, stage in stages:
        path = destination / f"Start-{title}.cmd"
        with path.open("x", encoding="oem", newline="\r\n") as stream:
            stream.write(fr"""@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "game={game}"
pushd "%game%" || goto missing
if not exist ".\Play-Tideworks.cmd" goto incomplete
if not exist ".\boothush.exe" goto incomplete
if not exist ".\idea0002-full-v10.lock.json" goto incomplete
if not exist ".\tideworks.images.json" goto incomplete
if not exist ".\tideworks.arm" goto incomplete
if not exist ".\dashboard.json" goto incomplete
if /i "%~1"=="--check" goto check
call ".\Play-Tideworks.cmd"{' ' + stage if stage else ''}
set "result=%errorlevel%"
popd
exit /b %result%
:check
echo {title} ready in "%game%"
popd
exit /b 0
:incomplete
popd
:missing
echo Cannot find the complete Tideworks installation in "%game%".
echo If you moved the game, open Play-Tideworks.cmd in its new folder.
pause
exit /b 2
""")
        print(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("install", type=Path, help="installed game folder")
    parser.add_argument("destination", type=Path, help="new folder for Start-*.cmd files")
    args = parser.parse_args()
    make_shortcuts(args.install, args.destination)
