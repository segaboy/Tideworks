# SPDX-License-Identifier: GPL-2.0-only
"""Run the guest and packaging tests from a fresh Windows package."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def qualify(package, emulator_build, sweep=False):
    package = package.resolve(strict=True)
    exe = package / "boothush.exe"
    hidden = emulator_build.resolve(strict=True) / "boothush_board_window_test.exe"
    if not exe.exists() or not hidden.exists():
        raise FileNotFoundError("Build the play package and the BootHush hidden test CLI first.")
    env = dict(os.environ, BOOTHUSH_EXE=str(exe), PYTHONPATH=str(ROOT/"src"))

    def run(*args):
        subprocess.run([sys.executable, "-B", *args], env=env, check=True, cwd=ROOT, timeout=1500,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

    run("tests/test_art.py")
    run("-m", "unittest", "discover", "-s", "tests", "-p", "test_idea0002_tideworks.py")
    for test in ("tideworks_3d", "tideworks_jump", "tideworks_video", "tideworks_relay",
                 "test_workers", "test_turbine"):
        run(f"tests/{test}.py", exe)
    run("tests/tideworks_window.py", hidden)
    run("tests/test_launchers.py", package, hidden)
    run("tests/test_vault.py", package)
    with TemporaryDirectory(dir=env.get("BOOTHUSH_TEST_TMP")) as directory:
        root = Path(directory)
        run("tests/test_music.py", package, root/"music", *(["--sweep"] if sweep else []))
        run("tests/test_campaign.py", package, root/"campaign")
        run("scripts/verify_tideworks_mix.py", package, root/"campaign/observed", "--check-only")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("emulator_build", type=Path)
    parser.add_argument("--sweep", action="store_true", help="also mute each score source individually")
    args = parser.parse_args()
    qualify(args.package, args.emulator_build, args.sweep)
