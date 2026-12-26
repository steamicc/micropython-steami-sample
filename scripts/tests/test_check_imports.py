# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for scripts/check-imports.py, on small projects built in a temporary folder."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import SCRIPTS, load_script

check_imports = load_script('check-imports.py')


def write(root: Path, name: str, text: str) -> Path:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')
    return path


def problems(root: Path) -> list[str]:
    return check_imports.check_tree(root)


@pytest.mark.parametrize(
    'line',
    [
        'import time',
        'from machine import Pin, I2C',
        'import struct, math',
        'import bluetooth',
        'import aioble',
        'from aioble import core',
        'import asyncio',
        'import uasyncio',
        'import urandom',
        'import usys',
        'from steami import Steami',
        'from steami_screen import Screen',
        'from mcp23009e.const import MCP23009_PORT',
        'import wsen_hids',
        'import pyb',
        'import dht',
    ],
)
def test_builtin_and_frozen_modules_are_accepted(tmp_path: Path, line: str) -> None:
    write(tmp_path, 'led/blink/main.py', line + '\n')
    assert problems(tmp_path) == []


@pytest.mark.parametrize(
    'line',
    [
        'import numpy',
        'import ble',  # lib/ble of micropython-steami-lib is not frozen
        'from machine_typo import Pin',
        'import requests.adapters',
        'import tkinter',
    ],
)
def test_unknown_modules_are_refused(tmp_path: Path, line: str) -> None:
    write(tmp_path, 'led/blink/main.py', line + '\n')
    found = problems(tmp_path)
    assert len(found) == 1
    assert 'led/blink/main.py:1' in found[0]


INSTALL_JACDAC = 'mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac'


def test_installed_library_is_accepted_with_its_install_command(tmp_path: Path) -> None:
    write(
        tmp_path,
        'communication/jacdac-lumiere/main.py',
        f'"""Lumière.\n\nInstaller la bibliothèque : `{INSTALL_JACDAC}`.\n"""\n\n'
        'from jacdac import LightSensor\nimport jacdac\n',
    )
    assert problems(tmp_path) == []


def test_co2_library_is_installed_too(tmp_path: Path) -> None:
    source = 'github:steamicc/micropython-steami-lib/lib/scd4x'
    write(
        tmp_path,
        'exao/co2/main.py',
        f'"""CO2.\n\n`mpremote mip install {source}`\n"""\n\nfrom scd4x import SCD4X\n',
    )
    assert problems(tmp_path) == []


def test_installed_library_is_refused_without_its_install_command(tmp_path: Path) -> None:
    write(
        tmp_path,
        'communication/jacdac-lumiere/main.py',
        '"""Lumière, sans dire comment installer la bibliothèque."""\n\n'
        'from jacdac import LightSensor\n',
    )
    found = problems(tmp_path)
    assert len(found) == 1
    assert 'communication/jacdac-lumiere/main.py:3' in found[0]
    assert INSTALL_JACDAC in found[0]


def test_install_command_of_another_library_does_not_count(tmp_path: Path) -> None:
    write(
        tmp_path,
        'communication/jacdac-lumiere/main.py',
        '"""Lumière.\n\n`mpremote mip install github:steamicc/micropython-steami-lib/lib/ble`\n"""\n\n'
        'import jacdac\n',
    )
    assert len(problems(tmp_path)) == 1


# The libraries an example needs are declared in its package.json, in the format
# of `mip`, so that the wiki and the online editor install them in one click.
SOURCE = 'github:steamicc/micropython-steami-lib/lib/jacdac'
PACKAGE = {'deps': [[SOURCE, 'latest']]}
JACDAC_PROGRAM = f'"""Lumière.\n\n`{INSTALL_JACDAC}`\n"""\n\nfrom jacdac import LightSensor\n'
FOLDER = 'examples/communication/jacdac-lumiere'


def write_example(root: Path, package: object | str | None, **files: str) -> None:
    write(root, f'{FOLDER}/main.py', files.pop('main', JACDAC_PROGRAM))
    for name, text in files.items():
        write(root, f'{FOLDER}/{name.replace("_", "-")}.py', text)
    if package is not None:
        text = package if isinstance(package, str) else json.dumps(package)
        write(root, f'{FOLDER}/package.json', text)


def test_declaration_in_agreement_is_accepted(tmp_path: Path) -> None:
    write_example(tmp_path, PACKAGE)
    assert problems(tmp_path) == []


def test_missing_declaration_is_refused_and_shows_the_expected_content(tmp_path: Path) -> None:
    write_example(tmp_path, None)
    found = problems(tmp_path)
    assert len(found) == 1
    assert f'{FOLDER}/package.json' in found[0]
    assert 'missing' in found[0]
    assert json.loads(found[0].split('expected content:\n', 1)[1]) == PACKAGE


@pytest.mark.parametrize(
    'package',
    [
        {'deps': []},
        {
            'deps': [
                [SOURCE, 'latest'],
                ['github:steamicc/micropython-steami-lib/lib/ble', 'latest'],
            ]
        },
        {'deps': [['github:steamicc/micropython-steami-lib/lib/ble', 'latest']]},
        {'deps': [['github:someone/else/lib/jacdac', 'latest']]},
        {'deps': [[SOURCE, 'v1.0.0']]},
        {'deps': [[SOURCE]]},
        {'deps': [[SOURCE, 'latest', 'x']]},
        {'deps': [[SOURCE, 'latest'], [SOURCE, 'latest']]},
        {'deps': [SOURCE]},
        {'deps': SOURCE},
        {'deps': [[SOURCE, 'latest']], 'version': '1'},
        {'urls': [['jacdac.py', f'{SOURCE}/jacdac.py']]},
        {},
        [],
        '{not json',
        '',
    ],
)
def test_wrong_declaration_is_refused(tmp_path: Path, package: object) -> None:
    write_example(tmp_path, package)
    found = problems(tmp_path)
    assert len(found) == 1
    assert f'{FOLDER}/package.json' in found[0]
    assert 'expected content' in found[0]


def test_declaration_of_a_library_that_is_not_imported_is_refused(tmp_path: Path) -> None:
    write_example(tmp_path, PACKAGE, main='"""Rien."""\n\nimport time\n')
    found = problems(tmp_path)
    assert len(found) == 1
    assert f'{FOLDER}/package.json' in found[0]
    assert 'imports no installed library' in found[0]


def test_other_files_of_the_folder_count_as_imports(tmp_path: Path) -> None:
    write_example(
        tmp_path,
        PACKAGE,
        main='"""Rien."""\n\nimport helper\n',
        helper=f'"""`{INSTALL_JACDAC}`"""\nimport jacdac\n',
    )
    assert problems(tmp_path) == []
    write(tmp_path, f'{FOLDER}/package.json', '{"deps": []}')
    assert len(problems(tmp_path)) == 1


def test_vittascience_variant_counts_as_imports(tmp_path: Path) -> None:
    write_example(tmp_path, None, main='"""Rien."""\n')
    write(tmp_path, f'{FOLDER}/main-vittascience.py', JACDAC_PROGRAM)
    assert len(problems(tmp_path)) == 1
    write(tmp_path, f'{FOLDER}/package.json', json.dumps(PACKAGE))
    assert problems(tmp_path) == []


def test_local_file_of_the_same_name_needs_no_declaration(tmp_path: Path) -> None:
    write_example(tmp_path, None, jacdac='x = 1\n')
    assert problems(tmp_path) == []


def test_no_import_and_no_declaration_is_accepted(tmp_path: Path) -> None:
    write_example(tmp_path, None, main='"""Rien."""\n\nimport time\n')
    assert problems(tmp_path) == []


def test_declaration_is_not_required_outside_examples(tmp_path: Path) -> None:
    write(tmp_path, 'communication/jacdac-lumiere/main.py', JACDAC_PROGRAM)
    assert problems(tmp_path) == []


def test_sibling_file_and_package_are_accepted(tmp_path: Path) -> None:
    write(tmp_path, 'ble/talk/main.py', 'import helper\nimport pkg\nfrom helper import x\n')
    write(tmp_path, 'ble/talk/helper.py', 'x = 1\n')
    write(tmp_path, 'ble/talk/pkg/__init__.py', '')
    assert problems(tmp_path) == []


def test_parent_folder_file_is_refused(tmp_path: Path) -> None:
    write(tmp_path, 'battery/central/main.py', 'from pins import *\n')
    write(tmp_path, 'battery/pins.py', 'X = 1\n')
    found = problems(tmp_path)
    assert len(found) == 1
    assert 'battery/central/main.py:1' in found[0]


def test_reference_modules_are_not_checked_alone(tmp_path: Path) -> None:
    write(tmp_path, 'modules/base.py', 'import pins\n')
    write(tmp_path, 'led/main.py', 'import base\n')
    write(tmp_path, 'led/base.py', 'import pins\n')
    found = problems(tmp_path)
    assert len(found) == 1
    assert 'led/base.py:1' in found[0]


def test_file_of_another_folder_is_refused(tmp_path: Path) -> None:
    write(tmp_path, 'led/main.py', 'import helper\n')
    write(tmp_path, 'button/helper.py', 'x = 1\n')
    assert len(problems(tmp_path)) == 1


def test_imports_in_functions_and_conditions_are_checked(tmp_path: Path) -> None:
    write(
        tmp_path,
        'x/main.py',
        'def f():\n    import numpy\n\ntry:\n    import scipy\nexcept ImportError:\n    pass\n',
    )
    found = problems(tmp_path)
    assert len(found) == 2
    assert 'x/main.py:2' in found[0]


def test_words_in_comments_and_strings_are_not_imports(tmp_path: Path) -> None:
    write(tmp_path, 'x/main.py', '"""Receive from any scanner, import numpy."""\n# import scipy\n')
    assert problems(tmp_path) == []


def test_scripts_hidden_and_node_folders_are_skipped(tmp_path: Path) -> None:
    for folder in ('scripts', '.github/scripts', 'node_modules/pkg'):
        write(tmp_path, f'{folder}/tool.py', 'import numpy\n')
    assert problems(tmp_path) == []


def test_syntax_error_is_reported(tmp_path: Path) -> None:
    write(tmp_path, 'x/main.py', 'def (:\n')
    found = problems(tmp_path)
    assert len(found) == 1
    assert 'cannot be parsed' in found[0]


def test_command_line(tmp_path: Path) -> None:
    script = str(SCRIPTS / 'check-imports.py')
    write(tmp_path, 'x/main.py', 'import time\n')
    ok = subprocess.run([sys.executable, script, str(tmp_path)], capture_output=True, text=True)
    assert ok.returncode == 0

    write(tmp_path, 'y/main.py', 'import numpy\n')
    bad = subprocess.run([sys.executable, script, str(tmp_path)], capture_output=True, text=True)
    assert bad.returncode == 1
    assert 'y/main.py:1' in bad.stdout
