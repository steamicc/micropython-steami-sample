# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for scripts/build-examples-archive.py, on small trees in a temporary folder."""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
import time
import zipfile
from pathlib import Path

import pytest
from conftest import SCRIPTS, load_script

archive = load_script('build-examples-archive.py')

FILES = {
    'examples/io/leds-boutons/main.py': b'"""LED."""\n',
    'examples/activites/led-blink/main.py': b'"""Blink."""\n',
    'examples/activites/led-blink/servo.py': b'x = 1\n',
}


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / 'repo'
    for name, data in FILES.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    (root / 'README.md').write_text('not an example\n')
    (root / 'examples' / 'stray.py').write_text('x = 1\n')
    return root


def build(repo: Path, out: Path, tag: str = 'v1.0.0') -> int:
    return archive.build(repo, tag, out)


def test_collect_takes_every_file_of_every_example_folder(repo):
    (repo / 'examples/io/leds-boutons/__pycache__').mkdir()
    (repo / 'examples/io/leds-boutons/__pycache__/main.pyc').write_bytes(b'x')
    (repo / 'examples/io/leds-boutons/main.mpy').write_bytes(b'x')
    assert sorted(archive.collect(repo)) == sorted(FILES)


def test_collect_keeps_subfolders(repo):
    path = repo / 'examples/io/leds-boutons/data/table.txt'
    path.parent.mkdir()
    path.write_bytes(b'1\n')
    assert 'examples/io/leds-boutons/data/table.txt' in archive.collect(repo)


def test_collect_takes_the_package_json_of_an_example(repo):
    package = repo / 'examples/io/leds-boutons/package.json'
    package.write_bytes(b'{"deps": []}\n')
    assert archive.collect(repo)['examples/io/leds-boutons/package.json'] == b'{"deps": []}\n'


def test_collect_adds_the_interfaces_pin_and_the_vittascience_variants(repo):
    (repo / 'interfaces.json').write_bytes(b'{"commit": "x"}\n')
    (repo / 'examples/io/leds-boutons/main-vittascience.py').write_bytes(b'"""V."""\n')
    files = archive.collect(repo)
    assert files['interfaces.json'] == b'{"commit": "x"}\n'
    assert 'examples/io/leds-boutons/main-vittascience.py' in files


def test_the_classification_is_in_the_archive(tmp_path):
    (tmp_path / 'examples').mkdir()
    (tmp_path / 'classement.json').write_bytes(b'{"entrees": []}\n')
    out = tmp_path / 'out.zip'
    archive.write_archive(archive.collect(tmp_path), out)
    with zipfile.ZipFile(out) as zf:
        assert zf.read('classement.json') == b'{"entrees": []}\n'


def test_verify_detects_a_changed_interfaces_pin(repo, tmp_path):
    (repo / 'interfaces.json').write_bytes(b'{"commit": "x"}\n')
    out = tmp_path / 'a.zip'
    build(repo, out)
    with zipfile.ZipFile(out) as zf:
        assert zf.namelist()[:2] == ['SHA256SUMS', 'examples/activites/led-blink/main.py']
        assert 'interfaces.json' in zf.namelist()
    assert archive.verify(repo, out) == []
    (repo / 'interfaces.json').write_bytes(b'{"commit": "y"}\n')
    assert archive.verify(repo, out) == ['interfaces.json: differs from the tree']


def test_archive_layout(repo, tmp_path):
    out = tmp_path / 'a.zip'
    assert build(repo, out) == 3
    with zipfile.ZipFile(out) as zf:
        assert zf.namelist() == ['SHA256SUMS', *sorted(FILES)]
        for name, data in FILES.items():
            assert zf.read(name) == data
        for info in zf.infolist():
            assert info.date_time == (1980, 1, 1, 0, 0, 0)
            assert info.external_attr >> 16 == 0o644
            assert info.compress_type == zipfile.ZIP_DEFLATED


def test_sums_are_in_the_sha256sum_format(repo, tmp_path):
    out = tmp_path / 'a.zip'
    build(repo, out)
    with zipfile.ZipFile(out) as zf:
        lines = zf.read('SHA256SUMS').decode().splitlines()
    assert lines == [
        f'{hashlib.sha256(FILES[name]).hexdigest()}  {name}' for name in sorted(FILES)
    ]


def test_archive_is_reproducible_across_builds(repo, tmp_path):
    a, b = tmp_path / 'a.zip', tmp_path / 'b.zip'
    build(repo, a)
    later = time.time() + 3600
    for path in repo.rglob('*'):
        os.utime(path, (later, later))
    time.sleep(2.1)  # the zip time slot is 2 s
    build(repo, b)
    assert a.read_bytes() == b.read_bytes()


@pytest.mark.parametrize('tag', ['1.0.0', 'v1.0', 'v1.0.0-rc1'])
def test_bad_tag_is_rejected(repo, tmp_path, tag):
    with pytest.raises(SystemExit):
        build(repo, tmp_path / 'a.zip', tag)


def test_no_example_is_an_error(tmp_path):
    (tmp_path / 'examples').mkdir()
    (tmp_path / 'interfaces.json').write_text('{}\n')
    with pytest.raises(SystemExit):
        build(tmp_path, tmp_path / 'a.zip')


def test_verify_accepts_the_archive_of_the_tree(repo, tmp_path):
    out = tmp_path / 'a.zip'
    build(repo, out)
    assert archive.verify(repo, out) == []


def test_verify_detects_a_changed_file(repo, tmp_path):
    out = tmp_path / 'a.zip'
    build(repo, out)
    (repo / 'examples/io/leds-boutons/main.py').write_bytes(b'"""Other."""\n')
    assert archive.verify(repo, out) == ['examples/io/leds-boutons/main.py: differs from the tree']


def test_verify_detects_a_missing_and_an_extra_file(repo, tmp_path):
    out = tmp_path / 'a.zip'
    build(repo, out)
    (repo / 'examples/activites/led-blink/servo.py').unlink()
    (repo / 'examples/io/leds-boutons/new.py').write_bytes(b'y = 2\n')
    problems = archive.verify(repo, out)
    assert 'examples/io/leds-boutons/new.py: missing from the archive' in problems
    assert 'examples/activites/led-blink/servo.py: not in the tree' in problems


def rewrite(source: Path, out: Path, edit) -> None:
    with zipfile.ZipFile(source) as zf:
        entries = [(i.filename, zf.read(i.filename)) for i in zf.infolist()]
    with zipfile.ZipFile(out, 'w') as zf:
        for name, data in edit(entries):
            zf.writestr(name, data)


def test_verify_detects_wrong_sums(repo, tmp_path):
    good, bad = tmp_path / 'good.zip', tmp_path / 'bad.zip'
    build(repo, good)
    rewrite(
        good, bad, lambda e: [(n, b'0' * 64 + b'  x\n' if n == 'SHA256SUMS' else d) for n, d in e]
    )
    assert archive.verify(repo, bad) == ['SHA256SUMS: does not match the files of the archive']


def test_verify_detects_missing_sums(repo, tmp_path):
    good, bad = tmp_path / 'good.zip', tmp_path / 'bad.zip'
    build(repo, good)
    rewrite(good, bad, lambda e: [(n, d) for n, d in e if n != 'SHA256SUMS'])
    assert archive.verify(repo, bad) == ['SHA256SUMS: missing from the archive']


def test_verify_detects_an_unreadable_archive(repo, tmp_path):
    bad = tmp_path / 'bad.zip'
    bad.write_bytes(b'not a zip')
    assert 'cannot open the archive' in archive.verify(repo, bad)[0]
    assert 'cannot open the archive' in archive.verify(repo, tmp_path / 'none.zip')[0]


def run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPTS / 'build-examples-archive.py'), *args],
        capture_output=True,
        text=True,
    )


def test_command_line(repo, tmp_path):
    out = tmp_path / 'a.zip'
    built = run('--repo', str(repo), 'build', '--tag', 'v1.0.0', '--out', str(out))
    assert built.returncode == 0 and '3 files' in built.stdout
    assert run('--repo', str(repo), 'verify', '--zip', str(out)).returncode == 0
    (repo / 'examples/io/leds-boutons/main.py').write_bytes(b'changed\n')
    assert run('--repo', str(repo), 'verify', '--zip', str(out)).returncode == 1


def test_the_real_examples_make_a_verifiable_archive(tmp_path):
    root = SCRIPTS.parent
    out = tmp_path / 'real.zip'
    assert archive.build(root, 'v1.0.0', out) > 40
    assert 'interfaces.json' in archive.collect(root)
    assert archive.verify(root, out) == []
