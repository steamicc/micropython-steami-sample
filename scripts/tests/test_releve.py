# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for modules/releve.py, with fakes of steami.UsbFile, steami.Buttons and steami.Steami."""

from __future__ import annotations

import importlib.util
import sys
import time
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
NAN = float('nan')
HEADER = 'essai;temps_s'


class Disk:
    """The USB disk: `lines` is the content, `disk` tells whether it works."""

    disk = True
    clear_works = True
    header_refused = False
    fail_after = None  # number of successful write_line() calls before failing
    lines: list[str] = []
    writes: list[str] = []
    name = None

    @classmethod
    def reset(cls):
        cls.disk = True
        cls.clear_works = True
        cls.header_refused = False
        cls.fail_after = None
        cls.lines = []
        cls.writes = []
        cls.name = None


class FakeFlash:
    def read_sector(self, sector):
        if not Disk.disk:
            raise OSError('no bridge')
        data = ''.join(line + '\n' for line in Disk.lines).encode()
        return data[:256] + b'\xff' * (256 - len(data[:256]))


class FakeUsbFile:
    def set_name(self, name, ext='CSV'):
        Disk.name = (name, ext)
        return Disk.disk

    def write_line(self, text):
        if not Disk.disk or (Disk.header_refused and text == HEADER):
            return False
        if Disk.fail_after is not None and len(Disk.writes) >= Disk.fail_after:
            return False
        Disk.writes.append(text)
        Disk.lines.extend(text.split('\n'))
        return True

    def clear(self):
        if not Disk.clear_works:
            return False
        Disk.lines = []
        return True


class FakeButtons:
    held: set[str] = set()
    pending: list[str] = []

    def begin(self):
        return True

    def is_pressed(self, name):
        return name in FakeButtons.held

    def was_pressed(self, name):
        if name in FakeButtons.pending:
            FakeButtons.pending.remove(name)
            return True
        return False


class FakeScreen:
    def __init__(self):
        self.shown = []
        self._current = []

    def clear(self):
        self._current = []

    def title(self, text):
        self._current.append(text)

    def value(self, text, unit=None):
        self._current.append(str(text))

    def subtitle(self, *texts):
        self._current.extend(texts)

    def show(self):
        self.shown.append(list(self._current))

    def texts(self):
        return [text for page in self.shown for text in page]


@pytest.fixture
def releve(monkeypatch):
    Disk.reset()
    FakeButtons.held = set()
    FakeButtons.pending = []
    steami = types.ModuleType('steami')
    steami.UsbFile = FakeUsbFile
    steami.Buttons = FakeButtons
    steami.Steami = types.SimpleNamespace(daplink_flash=lambda: FakeFlash())
    monkeypatch.setitem(sys.modules, 'steami', steami)
    monkeypatch.setattr(time, 'sleep_ms', lambda ms: None, raising=False)
    spec = importlib.util.spec_from_file_location('releve', ROOT / 'modules' / 'releve.py')
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def make(releve, header=HEADER):
    screen = FakeScreen()
    return releve.Recorder('REACTION', header, screen), screen


def test_opens_the_named_csv_file_and_writes_the_header_once(releve) -> None:
    recorder, _ = make(releve)
    assert recorder.ready is True
    assert Disk.name == ('REACTION', 'CSV')
    assert Disk.lines == [HEADER]
    make(releve)  # a restart appends: the same header is not written again
    assert Disk.lines == [HEADER]


def test_button_b_held_at_start_erases_the_file(releve) -> None:
    Disk.lines = [HEADER, '1;2']
    FakeButtons.held = {'B'}
    recorder, screen = make(releve)
    assert Disk.lines == [HEADER]
    assert recorder.ready is True
    assert 'Effacement' in screen.texts()


def test_failed_erase_says_so_and_stops_the_recording(releve, capsys) -> None:
    Disk.lines = [HEADER, '1;2']
    Disk.clear_works = False
    FakeButtons.held = {'B'}
    recorder, screen = make(releve)
    assert recorder.ready is False
    assert 'Effacement impossible' in screen.texts()
    capsys.readouterr()
    assert recorder.record(3, 4) is False
    assert capsys.readouterr().out == '3;4\n'
    assert Disk.lines == [HEADER, '1;2']


def test_file_of_another_activity_asks_and_b_erases_it(releve) -> None:
    Disk.lines = ['essai;signal;distraction;temps_ms', '1;son;non;250']
    FakeButtons.pending = ['B']
    recorder, screen = make(releve)
    assert 'Autre fichier' in screen.texts()
    assert 'B : effacer / A : sans fichier' in screen.texts()
    assert recorder.ready is True
    assert Disk.lines == [HEADER]
    assert Disk.name == ('REACTION', 'CSV')


def test_file_of_another_activity_asks_and_a_leaves_it_intact(releve, capsys) -> None:
    old = ['essai;signal;distraction;temps_ms', '1;son;non;250']
    Disk.lines = list(old)
    FakeButtons.pending = ['A']
    recorder, _ = make(releve)
    assert recorder.ready is False
    assert Disk.lines == old
    assert Disk.name is None
    capsys.readouterr()
    assert recorder.record(1, 2) is False
    assert capsys.readouterr().out == '1;2\n'
    assert Disk.lines == old


def test_a_header_that_only_starts_like_ours_is_another_file(releve) -> None:
    Disk.lines = [HEADER + '_x']
    FakeButtons.pending = ['A']
    recorder, _ = make(releve)
    assert recorder.ready is False


def test_same_header_continues_after_it(releve) -> None:
    Disk.lines = [HEADER, '1;2']
    recorder, _ = make(releve)
    assert recorder.ready is True
    assert Disk.lines == [HEADER, '1;2']


def test_refused_header_makes_the_recorder_not_ready(releve) -> None:
    Disk.header_refused = True
    recorder, screen = make(releve)
    assert recorder.ready is False
    assert 'Pas de disque' in screen.texts()


def test_without_disk_it_says_so_and_still_prints(releve, capsys) -> None:
    Disk.disk = False
    recorder, screen = make(releve)
    assert recorder.ready is False
    assert 'Pas de disque' in screen.texts()
    capsys.readouterr()
    assert recorder.record(1, 2) is False
    assert capsys.readouterr().out == '1;2\n'
    assert Disk.lines == []


def test_failure_message_stays_visible_two_seconds(releve, monkeypatch) -> None:
    pauses = []
    monkeypatch.setattr(time, 'sleep_ms', pauses.append, raising=False)
    Disk.disk = False
    make(releve)
    assert sum(pauses) >= 2000


def test_record_writes_a_semicolon_line_to_the_file_and_the_console(releve, capsys) -> None:
    recorder, _ = make(releve)
    capsys.readouterr()
    assert recorder.record(1, 0.25) is True
    assert Disk.lines[-1] == '1;0.25'
    assert capsys.readouterr().out == '1;0.25\n'


@pytest.mark.parametrize('bad', [float('nan'), 'nan', 'NaN', ' nan '])
def test_record_ignores_a_nan_value(releve, capsys, bad) -> None:
    recorder, _ = make(releve)
    capsys.readouterr()
    assert recorder.record(1, bad) is False
    assert Disk.lines == [HEADER]
    assert capsys.readouterr().out == ''


def test_a_failed_write_makes_the_recorder_not_ready(releve) -> None:
    recorder, _ = make(releve)
    Disk.disk = False
    assert recorder.record(1, 2) is False
    assert recorder.ready is False


def test_record_all_joins_the_rows_in_one_write(releve, capsys) -> None:
    recorder, _ = make(releve)
    capsys.readouterr()
    assert recorder.record_all([(1, 2), (3, 4)]) == 2
    assert Disk.writes[1:] == ['1;2\n3;4']
    assert Disk.lines[-2:] == ['1;2', '3;4']
    assert capsys.readouterr().out == '1;2\n3;4\n'


def test_record_all_writes_blocks_of_at_most_240_bytes(releve) -> None:
    recorder, _ = make(releve)
    rows = [(i, 1000 + i) for i in range(100)]  # lines of 7 to 9 bytes
    assert recorder.record_all(rows) == 100
    blocks = Disk.writes[1:]
    assert 3 <= len(blocks) <= 5
    assert all(len(block) <= 240 for block in blocks)
    assert sum(block.count('\n') + 1 for block in blocks) == 100
    assert Disk.lines[1:] == [f'{i};{1000 + i}' for i in range(100)]


def test_record_all_skips_nan_rows(releve) -> None:
    recorder, _ = make(releve)
    assert recorder.record_all([(1, 2), (3, NAN), (5, 'nan'), (7, 8)]) == 2
    assert Disk.lines[1:] == ['1;2', '7;8']


def test_record_all_stops_writing_after_a_failed_block(releve, capsys) -> None:
    recorder, _ = make(releve)
    Disk.fail_after = 2  # the header and the first block are written
    rows = [(i, 1000 + i) for i in range(100)]
    capsys.readouterr()
    written = recorder.record_all(rows)
    assert 0 < written < 100
    assert recorder.ready is False
    assert (
        len(Disk.writes) == 2
    )  # no write attempted after the failure... beyond the first refusal
    out = capsys.readouterr().out.splitlines()
    assert out == [f'{i};{1000 + i}' for i in range(100)]


def test_record_all_counts_nothing_without_disk_and_prints(releve, capsys) -> None:
    Disk.disk = False
    recorder, _ = make(releve)
    capsys.readouterr()
    assert recorder.record_all([(7, 8), (9, 10)]) == 0
    assert capsys.readouterr().out == '7;8\n9;10\n'


def test_record_all_accepts_a_generator_and_shows_progress(releve) -> None:
    recorder, screen = make(releve)
    rows = ((i, i) for i in range(60))
    assert recorder.record_all(rows, total=60) == 60
    texts = screen.texts()
    assert 'Enregistrement' in texts
    assert '100 %' in texts
    assert Disk.lines[1:] == [f'{i};{i}' for i in range(60)]


def test_record_all_shows_a_percentage_for_a_sized_list_only(releve) -> None:
    recorder, screen = make(releve)
    recorder.record_all([(i, i) for i in range(60)])
    assert '100 %' in screen.texts()
    screen2 = FakeScreen()
    recorder2 = releve.Recorder('REACTION', HEADER, screen2)
    recorder2.record_all((i, i) for i in range(60))
    assert not any('%' in text for text in screen2.texts())
    assert 'Enregistrement' in screen2.texts()


def test_one_screen_update_per_block_at_most(releve) -> None:
    recorder, screen = make(releve)
    before = len(screen.shown)
    recorder.record_all([(i, 1000 + i) for i in range(100)])
    assert len(screen.shown) - before <= len(Disk.writes) - 1 + 1
