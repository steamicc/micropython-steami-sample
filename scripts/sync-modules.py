#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Keep the copies of the common modules identical to their reference.

`modules/*.py` holds the reference copy of the modules shared by several
examples. A program runs alone on the board, so every project folder that needs
a module holds its own copy: any file of the same name, anywhere in the
repository (outside `modules/`), is a copy of the reference.

Usage: sync-modules.py [--check] [ROOT]    (default ROOT: the repository root)

  --check   change nothing: list the copies that differ and exit with 1.
  (none)    overwrite the differing copies with the reference.

The standard library only.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

SKIPPED_DIRS = frozenset({"scripts", "node_modules", "__pycache__", "build", "dist", "modules"})


def is_skipped(path: Path, root: Path) -> bool:
    parts = path.relative_to(root).parts[:-1]
    return any(part in SKIPPED_DIRS or part.startswith(".") for part in parts)


def references(root: Path) -> list[Path]:
    folder = root / "modules"
    return sorted(folder.glob("*.py")) if folder.is_dir() else []


def differing_copies(root: Path) -> list[tuple[Path, Path]]:
    """(reference, copy) for every copy whose content differs from the reference."""
    differing = []
    for reference in references(root):
        content = reference.read_bytes()
        for copy in sorted(root.rglob(reference.name)):
            if copy.is_file() and not is_skipped(copy, root) and copy.read_bytes() != content:
                differing.append((reference, copy))
    return differing


def main(argv: list[str]) -> int:
    args = argv[1:]
    check = "--check" in args
    args = [a for a in args if a != "--check"]
    if len(args) > 1:
        print("Usage: sync-modules.py [--check] [ROOT]", file=sys.stderr)
        return 2
    root = (Path(args[0]) if args else Path(__file__).resolve().parent.parent).resolve()

    differing = differing_copies(root)
    for reference, copy in differing:
        name = copy.relative_to(root)
        if check:
            print(f"{name}: differs from {reference.relative_to(root)}")
        else:
            shutil.copyfile(reference, copy)
            print(f"{name}: updated from {reference.relative_to(root)}")
    if differing and check:
        print(
            f"{len(differing)} copy(ies) differ from modules/: edit the reference in "
            "modules/ and run `python scripts/sync-modules.py`.",
            file=sys.stderr,
        )
        return 1
    print("All the copies of the common modules are identical.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
