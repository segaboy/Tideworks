# SPDX-License-Identifier: GPL-2.0-only
"""Collect a locally built campaign, credited components and matching game source."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED

try:
    import zlib
except ImportError:  # The Python bundled with some LLVM-MinGW builds is minimal.
    zlib = None

ROOT = Path(__file__).resolve().parents[1]
BOOT = Path(os.environ.get("BOOTHUSH_ROOT", ROOT.parent / "boothush")).resolve()


def collect(build, destination):
    build, destination = build.resolve(strict=True), destination.resolve()
    archive = destination.with_name(destination.name + ".zip")
    if archive.exists() or destination.exists():
        raise FileExistsError("Choose fresh folder and archive names")
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT, text=True, encoding="utf-8").strip()
    if git("status", "--porcelain", "--", "src", "art", "scripts", "tests"):
        raise ValueError("Commit game changes before packaging corresponding source")
    images = json.loads((build/"tideworks.images.json").read_bytes())
    board = "idea0002-full-v10.lock.json"
    if images["board_lock_sha256"] != json.loads((build/board).read_bytes())["lock_sha256"]:
        raise ValueError("Package board mismatch")
    destination.mkdir(parents=True)
    files = ["boothush.exe", board, "tideworks.images.json", "dashboard.json",
             "Play-Tideworks.cmd", "Play-Sluice.cmd", "Play-Relay.cmd", "Play-Turbine.cmd",
             "campaign.json", "walkthrough.json", "relay.json", "route.json", "turbine.json",
             "Play-Vault.cmd", "vault.json"]
    for entry in images["images"]:
        name = entry["path"]
        if Path(name).name != name or sha256((build/name).read_bytes()).hexdigest() != entry["sha256"]:
            raise ValueError("Invalid image " + name)
        files.append(name)
    for name in files:
        shutil.copyfile(build/name, destination/name)
    for name in ("moira", "mame-i286"):
        shutil.copyfile(BOOT/"third_party"/name/"LICENSE", destination/(name+"-LICENSE.txt"))
    shutil.copyfile(ROOT/"COPYING", destination/"COPYING.txt")
    shutil.copyfile(ROOT/"docs"/"Play.txt", destination/"Play.txt")
    revision = git("rev-parse", "HEAD")
    # Include the preferred editable game sources, without the emulator tree.
    git("archive", "--format=zip", "--prefix=Tideworks/", "-o", str(destination/"Game-Source.zip"),
        revision, "COPYING", "README.md", "src", "art", "scripts", "tests", "docs",
        ":(exclude)docs/*.png", ":(exclude)docs/*.mp4")
    sums = [sha256(p.read_bytes()).hexdigest() + "  " + p.name for p in sorted(destination.iterdir())]
    (destination/"SHA256SUMS.txt").write_text("\n".join(sums)+"\n", encoding="ascii")
    with ZipFile(archive, "x", compression=ZIP_DEFLATED if zlib else ZIP_STORED) as zipped:
        for p in sorted(destination.iterdir()):
            zipped.write(p, destination.name + "/" + p.name)
    with ZipFile(archive) as zipped:
        if zipped.testzip() is not None:
            raise ValueError("ZIP integrity check failed")
    print("Game source", revision)
    print("Launch", destination/"Play-Tideworks.cmd")
    print("Local Windows archive", archive)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    collect(args.build, args.destination)
