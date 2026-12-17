# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for scripts/check-imports.py, on small projects built in a temporary folder."""

from __future__ import annotations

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
