# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for scripts/sync-modules.py, on small projects built in a temporary folder."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from conftest import SCRIPTS


def write(root: Path, name: str, text: str) -> Path:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def run(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPTS / "sync-modules.py"), *args, str(root)],
        capture_output=True,
        text=True,
    )


def test_empty_or_missing_modules_folder_passes(tmp_path: Path) -> None:
    assert run(tmp_path, "--check").returncode == 0
    (tmp_path / "modules").mkdir()
    write(tmp_path, "modules/README.md", "Reference modules.\n")
    write(tmp_path, "led/blink/main.py", "pass\n")
    assert run(tmp_path, "--check").returncode == 0


def test_identical_copies_pass(tmp_path: Path) -> None:
    write(tmp_path, "modules/helper.py", "X = 1\n")
    write(tmp_path, "a/helper.py", "X = 1\n")
    write(tmp_path, "b/c/helper.py", "X = 1\n")
    assert run(tmp_path, "--check").returncode == 0


def test_check_lists_differing_copies_and_changes_nothing(tmp_path: Path) -> None:
    write(tmp_path, "modules/helper.py", "X = 1\n")
    stale = write(tmp_path, "a/helper.py", "X = 0\n")
    write(tmp_path, "b/helper.py", "X = 1\n")
    result = run(tmp_path, "--check")
    assert result.returncode == 1
    assert "a/helper.py" in result.stdout
    assert "b/helper.py" not in result.stdout
    assert stale.read_text() == "X = 0\n"


def test_sync_overwrites_differing_copies(tmp_path: Path) -> None:
    write(tmp_path, "modules/helper.py", "X = 1\n")
    stale = write(tmp_path, "a/helper.py", "X = 0\n")
    result = run(tmp_path)
    assert result.returncode == 0
    assert stale.read_text() == "X = 1\n"
    assert run(tmp_path, "--check").returncode == 0


def test_other_files_are_never_created_or_touched(tmp_path: Path) -> None:
    write(tmp_path, "modules/helper.py", "X = 1\n")
    other = write(tmp_path, "a/other.py", "Y = 2\n")
    write(tmp_path, "b/main.py", "pass\n")
    assert run(tmp_path).returncode == 0
    assert other.read_text() == "Y = 2\n"
    assert not (tmp_path / "b" / "helper.py").exists()
    assert not (tmp_path / "a" / "helper.py").exists()


def test_scripts_and_hidden_folders_are_not_projects(tmp_path: Path) -> None:
    write(tmp_path, "modules/helper.py", "X = 1\n")
    write(tmp_path, "scripts/helper.py", "X = 0\n")
    write(tmp_path, ".venv/lib/helper.py", "X = 0\n")
    assert run(tmp_path, "--check").returncode == 0


def test_bad_call(tmp_path: Path) -> None:
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "sync-modules.py"), "a", "b"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2
