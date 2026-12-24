# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for modules/releve.py, with fakes of steami.UsbFile and steami.Buttons."""

from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
NAN = float('nan')


class FakeUsbFile:
    """The USB disk: `lines` is the content, `disk` tells whether it works."""

    disk = True
    lines: list[str] = []
    name = None

    def set_name(self, name, ext='CSV'):
        FakeUsbFile.name = (name, ext)
        return FakeUsbFile.disk

    def write_line(self, text):
        if not FakeUsbFile.disk:
            return False
        FakeUsbFile.lines.append(text)
        return True

    def is_empty(self):
        return not FakeUsbFile.lines

    def clear(self):
        FakeUsbFile.lines = []
        return True


class FakeButtons:
    held: set[str] = set()

    def begin(self):
        return True

    def is_pressed(self, name):
        return name in FakeButtons.held


class FakeScreen:
    def __init__(self):
        self.shown = []
        self._current = []

    def clear(self):
        self._current = []

    def title(self, text):
        self._current.append(text)

    def value(self, text, unit=None):
        self._current.append(text)

    def subtitle(self, *texts):
        self._current.extend(texts)

    def show(self):
        self.shown.append(list(self._current))


@pytest.fixture
def releve(monkeypatch):
    FakeUsbFile.disk = True
    FakeUsbFile.lines = []
    FakeUsbFile.name = None
    FakeButtons.held = set()
    steami = types.ModuleType('steami')
    steami.UsbFile = FakeUsbFile
    steami.Buttons = FakeButtons
    monkeypatch.setitem(sys.modules, 'steami', steami)
    spec = importlib.util.spec_from_file_location('releve', ROOT / 'modules' / 'releve.py')
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


HEADER = 'essai;temps_s'


def test_opens_the_named_csv_file_and_writes_the_header_once(releve) -> None:
    recorder = releve.Recorder('REACTION', HEADER, FakeScreen())
    assert recorder.ready is True
    assert FakeUsbFile.name == ('REACTION', 'CSV')
    assert FakeUsbFile.lines == [HEADER]
    # a restart appends: the header is not written again
    releve.Recorder('REACTION', HEADER, FakeScreen())
    assert FakeUsbFile.lines == [HEADER]


def test_button_b_held_at_start_erases_the_file(releve) -> None:
    FakeUsbFile.lines = [HEADER, '1;2']
    FakeButtons.held = {'B'}
    screen = FakeScreen()
    releve.Recorder('REACTION', HEADER, screen)
    assert FakeUsbFile.lines == [HEADER]
    assert any('Effacement' in page for page in screen.shown)


def test_record_writes_a_semicolon_line_to_the_file_and_the_console(releve, capsys) -> None:
    recorder = releve.Recorder('REACTION', HEADER, FakeScreen())
    capsys.readouterr()
    assert recorder.record(1, 0.25) is True
    assert FakeUsbFile.lines[-1] == '1;0.25'
    assert capsys.readouterr().out == '1;0.25\n'


def test_record_ignores_a_nan_value(releve, capsys) -> None:
    recorder = releve.Recorder('REACTION', HEADER, FakeScreen())
    capsys.readouterr()
    assert recorder.record(1, float('nan')) is False
    assert FakeUsbFile.lines == [HEADER]
    assert capsys.readouterr().out == ''


def test_without_disk_it_says_so_and_still_prints(releve, capsys) -> None:
    FakeUsbFile.disk = False
    screen = FakeScreen()
    recorder = releve.Recorder('REACTION', HEADER, screen)
    assert recorder.ready is False
    assert any('Pas de disque' in page for page in screen.shown)
    capsys.readouterr()
    assert recorder.record(1, 2) is False
    assert capsys.readouterr().out == '1;2\n'
    assert FakeUsbFile.lines == []


def test_record_returns_false_when_the_write_fails_later(releve) -> None:
    recorder = releve.Recorder('REACTION', HEADER, FakeScreen())
    FakeUsbFile.disk = False
    assert recorder.record(1, 2) is False


def test_record_all_writes_the_rows_and_counts_them(releve, capsys) -> None:
    recorder = releve.Recorder('REACTION', HEADER, FakeScreen())
    capsys.readouterr()
    assert recorder.record_all([(1, 2), (3, 4)]) == 2
    assert FakeUsbFile.lines[-2:] == ['1;2', '3;4']
    assert capsys.readouterr().out == '1;2\n3;4\n'


def test_record_all_skips_nan_rows_and_counts_nothing_without_disk(releve, capsys) -> None:
    recorder = releve.Recorder('REACTION', HEADER, FakeScreen())
    assert recorder.record_all([(1, 2), (3, NAN), (5, 6)]) == 2
    FakeUsbFile.disk = False
    capsys.readouterr()
    assert recorder.record_all([(7, 8), (9, 10)]) == 0
    assert capsys.readouterr().out == '7;8\n9;10\n'
