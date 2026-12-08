# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for scripts/check-layout.py, on small trees built in a temporary folder."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from conftest import SCRIPTS, load_script

check_layout = load_script('check-layout.py')

GOOD = '"""Un exemple."""\n\nprint("ok")\n'


def write(root: Path, name: str, text: str = GOOD) -> None:
    path = root / 'examples' / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def problems(root: Path) -> list[str]:
    return check_layout.check_tree(root)


def test_a_correct_tree_has_no_problem(tmp_path):
    write(tmp_path, 'io/leds-boutons/main.py')
    write(tmp_path, 'io/leds-boutons/helper.py', 'x = 1\n')
    write(tmp_path, 'activites/scenario-1-relay/main.py')
    assert problems(tmp_path) == []


def test_missing_examples_folder(tmp_path):
    assert len(problems(tmp_path)) == 1


def test_identifier_not_in_kebab_case(tmp_path):
    write(tmp_path, 'io/Leds_Boutons/main.py')
    write(tmp_path, 'Io/leds/main.py')
    write(tmp_path, 'io/-leds/main.py')
    assert len(problems(tmp_path)) == 3


def test_folder_deeper_than_an_example(tmp_path):
    write(tmp_path, 'io/leds/main.py')
    write(tmp_path, 'io/leds/sub/extra.py')
    assert problems(tmp_path) == ['examples/io/leds/sub: deeper than <page>/<example>/']


def test_missing_main(tmp_path):
    write(tmp_path, 'io/leds/other.py')
    assert problems(tmp_path) == ['examples/io/leds: no main.py']


def test_main_without_docstring(tmp_path):
    write(tmp_path, 'io/a/main.py', 'import sys\n')
    write(tmp_path, 'io/b/main.py', '"""   """\n')
    write(tmp_path, 'io/c/main.py', 'import sys\n"""Late docstring."""\n')
    found = problems(tmp_path)
    assert len(found) == 3
    assert 'empty' in found[1]


def test_vittascience_variant_with_a_docstring(tmp_path):
    write(tmp_path, 'io/leds/main.py')
    write(tmp_path, 'io/leds/main-vittascience.py')
    assert problems(tmp_path) == []


def test_vittascience_variant_without_docstring(tmp_path):
    write(tmp_path, 'io/a/main.py')
    write(tmp_path, 'io/a/main-vittascience.py', 'import sys\n')
    write(tmp_path, 'io/b/main.py')
    write(tmp_path, 'io/b/main-vittascience.py', '"""  """\n')
    assert problems(tmp_path) == [
        'examples/io/a/main-vittascience.py: does not start with a module docstring',
        'examples/io/b/main-vittascience.py: starts with an empty module docstring',
    ]


def test_vittascience_variant_without_main(tmp_path):
    write(tmp_path, 'io/a/main-vittascience.py')
    assert problems(tmp_path) == ['examples/io/a: no main.py']


def test_main_with_a_syntax_error(tmp_path):
    write(tmp_path, 'io/a/main.py', 'def (:\n')
    assert 'cannot be read' in problems(tmp_path)[0]


def test_python_files_outside_an_example(tmp_path):
    write(tmp_path, 'stray.py')
    write(tmp_path, 'io/stray.py')
    write(tmp_path, 'io/leds/main.py')
    assert len(problems(tmp_path)) == 2


def run(root: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPTS / 'check-layout.py'), str(root)],
        capture_output=True,
        text=True,
    )


def test_exit_codes(tmp_path):
    write(tmp_path, 'io/leds/main.py')
    assert run(tmp_path).returncode == 0
    write(tmp_path, 'io/Bad/main.py')
    assert run(tmp_path).returncode == 1
