#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Bundle the examples into a zip, and check such a zip against a tree.

The archive holds every file of every example folder, at the path it has in the
repository (`examples/<page>/<example>/...`, `main-vittascience.py` variants
included), at its root `interfaces.json` (the commit of steamicc/interfaces whose
blocks the examples are checked against; the wiki reads it from the archive) and
`classement.json` (where each example goes in the editor and in the wiki), and
`SHA256SUMS`, the SHA-256 of each of them in the format of `sha256sum`. The zip is
reproducible: sorted entries, fixed timestamps and permissions, so the same tree
gives the same bytes.

Two commands:

    build-examples-archive.py build  --tag v1.0.0 --out steami-micropython-exemples-v1.0.0.zip
    build-examples-archive.py verify --zip steami-micropython-exemples-v1.0.0.zip

`verify` unzips the archive in memory, and compares it with the tree of the
repository (the tag, once checked out): the same set of files, the same bytes,
and `SHA256SUMS` matching them. It lists every difference and exits with 1 if
there is one. The release workflow runs it before the archive is attached and
again on the asset downloaded from the draft release, because a published
release is immutable. The standard library only.

`--repo` (default: this repository) names the root that holds `examples/`.
"""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
import zipfile
from pathlib import Path

TAG = re.compile(r'^v\d+\.\d+\.\d+$')
SUMS = 'SHA256SUMS'
# Files of the root of the repository that go into the archive, when present.
ROOT_FILES = ('classement.json', 'interfaces.json')
IGNORED_DIRS = {'__pycache__'}
IGNORED_SUFFIXES = {'.pyc', '.mpy'}


def collect(repo: Path) -> dict[str, bytes]:
    """The files of every `examples/<page>/<example>/` folder and the `ROOT_FILES`, by
    repository path."""
    files: dict[str, bytes] = {}
    for name in ROOT_FILES:
        if (repo / name).is_file():
            files[name] = (repo / name).read_bytes()
    for example in sorted((repo / 'examples').glob('*/*')):
        if not example.is_dir():
            continue
        for path in sorted(example.rglob('*')):
            relative = path.relative_to(repo)
            if not path.is_file() or IGNORED_DIRS & set(relative.parts):
                continue
            if path.suffix in IGNORED_SUFFIXES:
                continue
            files[relative.as_posix()] = path.read_bytes()
    return files


def sums_text(files: dict[str, bytes]) -> str:
    """`sha256sum` lines of the files, sorted by path."""
    return ''.join(
        f'{hashlib.sha256(files[name]).hexdigest()}  {name}\n' for name in sorted(files)
    )


def write_archive(files: dict[str, bytes], out: Path) -> None:
    """Write the zip: `SHA256SUMS` first, then the files sorted by path."""
    out.parent.mkdir(parents=True, exist_ok=True)

    # Fixed timestamps and permissions, sorted entries: the same inputs give the same bytes.
    def add(zf: zipfile.ZipFile, name: str, data: bytes) -> None:
        info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        info.external_attr = 0o644 << 16
        zf.writestr(info, data)

    with zipfile.ZipFile(out, 'w') as zf:
        add(zf, SUMS, sums_text(files).encode('utf-8'))
        for name in sorted(files):
            add(zf, name, files[name])


def build(repo: Path, tag: str, out: Path) -> int:
    """Number of files written to `out`, for the tag `tag`."""
    if not TAG.match(tag):
        raise SystemExit(f'error: tag {tag!r} must look like vX.Y.Z')
    files = collect(repo)
    if not any(name.startswith('examples/') for name in files):
        raise SystemExit(f'error: no example found in {repo / "examples"}')
    write_archive(files, out)
    return len(files)


def verify(repo: Path, archive: Path) -> list[str]:
    """What differs between the zip and the tree of `repo`, one text each."""
    try:
        zf = zipfile.ZipFile(archive)
    except (OSError, zipfile.BadZipFile) as error:
        return [f'{archive}: cannot open the archive: {error}']
    with zf:
        bad = zf.testzip()
        if bad is not None:
            return [f'{archive}: corrupted entry {bad}']
        names = zf.namelist()
        problems = [
            f'{n}: appears twice in the archive'
            for n in sorted({x for x in names if names.count(x) > 1})
        ]
        stored = {name: zf.read(name) for name in set(names)}

    expected = collect(repo)
    sums = stored.pop(SUMS, None)
    for name in sorted(set(expected) - set(stored)):
        problems.append(f'{name}: missing from the archive')
    for name in sorted(set(stored) - set(expected)):
        problems.append(f'{name}: not in the tree')
    for name in sorted(set(stored) & set(expected)):
        if stored[name] != expected[name]:
            problems.append(f'{name}: differs from the tree')
    if sums is None:
        problems.append(f'{SUMS}: missing from the archive')
    elif sums.decode('utf-8', errors='replace') != sums_text(stored):
        problems.append(f'{SUMS}: does not match the files of the archive')
    return problems


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument(
        '--repo',
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help='repository root holding examples/ (default: this repository)',
    )
    sub = parser.add_subparsers(dest='command', required=True)
    build_parser = sub.add_parser('build', help='write the archive')
    build_parser.add_argument('--tag', required=True, help='release tag, vX.Y.Z')
    build_parser.add_argument('--out', required=True, type=Path, help='output zip file')
    verify_parser = sub.add_parser('verify', help='compare an archive with the tree')
    verify_parser.add_argument('--zip', required=True, type=Path, help='archive to check')
    args = parser.parse_args(argv[1:])

    if args.command == 'build':
        count = build(args.repo, args.tag, args.out)
        print(f'{args.out}: {count} files')
        return 0
    problems = verify(args.repo, args.zip)
    for problem in problems:
        print(problem)
    if problems:
        print(f'{len(problems)} problem(s): the archive does not match the tree.', file=sys.stderr)
        return 1
    print(f'{args.zip}: the archive matches the tree.')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
