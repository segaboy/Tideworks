"""Run unmodified CMD launchers against the separate hidden Windows test executable."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


def run_cmd(launcher, cwd, *args):
    return subprocess.run([os.environ["COMSPEC"], "/d", "/c", "call", str(launcher), *args],
                          capture_output=True, stdin=subprocess.DEVNULL, cwd=cwd, text=True,
                          timeout=180, creationflags=subprocess.CREATE_NO_WINDOW)


def check(pkg, hidden):
    if hidden.name != "boothush_board_window_test.exe" or not hidden.is_file():
        raise ValueError("Use the hidden BOOTHUSH_BOARD_WINDOW_TEST binary")
    with TemporaryDirectory(prefix="Tideworks launch test ") as td:
        target = Path(td) / "installed game & music"
        shutil.copytree(pkg, target, ignore=shutil.ignore_patterns("boothush.exe"))
        shutil.copyfile(hidden, target / "boothush.exe")
        shortcuts = Path(td) / "shortcuts"
        script = Path(__file__).resolve().parents[1] / "scripts" / "make_shortcuts.py"
        subprocess.run([sys.executable, "-B", script, target, shortcuts], check=True)
        downloads = Path(td) / "Downloads"
        downloads.mkdir()
        # A previous download must never intercept a copied shortcut.
        (downloads / "Play-Tideworks.cmd").write_text("@exit /b 77\n", encoding="ascii")
        for stage, index in (("Tideworks", 0), ("Sluice", 0), ("Relay", 1), ("Turbine", 2), ("Vault", 3)):
            shortcut = downloads / f"Start-{stage} (1).cmd"
            shutil.copyfile(shortcuts / f"Start-{stage}.cmd", shortcut)
            assert run_cmd(shortcut, downloads, "--check").returncode == 0
            for launcher in (target / f"Play-{stage}.cmd", shortcut):
                run = run_cmd(launcher, td)
                if run.returncode:
                    raise RuntimeError((launcher, run.stderr[:600], run.stdout[:700]))
                result, _ = json.JSONDecoder().raw_decode(run.stdout[run.stdout.index("{"):])
                assert result["status"] == "window_closed"
                assert result["play"]["input"] == "hidden_test_messages"
                assert result["play"]["submitted_samples"] == 0
                assert result["input_accounting"].get("look_controls", False) == (index == 3)
                patches = result.get("applied_overlays", [])
                if index:
                    from hashlib import sha256
                    assert len(patches) == 1 and patches[0]["offset"] == 0x1013c
                    assert patches[0]["sha256"] == sha256(index.to_bytes(4, "little")).hexdigest()
                else:
                    assert not patches
                print(launcher.name, result["video"]["published_frames"], "frames, hidden Escape", flush=True)
        (target / "dashboard.json").unlink()
        assert run_cmd(shortcut, downloads).returncode == 2
        target.rename(Path(td) / "moved")
        assert run_cmd(shortcut, downloads).returncode == 2


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve(strict=True), Path(sys.argv[2]).resolve(strict=True))
