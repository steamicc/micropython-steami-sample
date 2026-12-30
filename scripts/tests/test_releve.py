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
    """The USB disk: `data` is the content, `disk` tells whether it works."""

    disk = True
    name_refused = False
    flash_none = False
    clear_works = True
    header_refused = False
    fail_after = None  # number of successful write_line() calls before failing
    data = ''
    writes: list[str] = []
    name = None

    @classmethod
    def reset(cls):
        cls.disk = True
        cls.name_refused = False
        cls.flash_none = False
        cls.clear_works = True
        cls.header_refused = False
        cls.fail_after = None
        cls.data = ''
        cls.writes = []
        cls.name = None

    @classmethod
    def lines(cls):
        return cls.data.split('\n')[:-1] if cls.data.endswith('\n') else cls.data.split('\n')

    @classmethod
    def put(cls, *lines, terminated=True):
        cls.data = '\n'.join(lines) + ('\n' if terminated else '')


class FakeFlash:
    reads: list[int] = []

    def read_sector(self, sector):
        if not Disk.disk:
            raise OSError('no bridge')
        FakeFlash.reads.append(sector)
        data = Disk.data.encode()[sector * 256 : (sector + 1) * 256]
        return data + b'\xff' * (256 - len(data))


class FakeUsbFile:
    def set_name(self, name, ext='CSV'):
        if Disk.name_refused:
            return False
        Disk.name = (name, ext)
        return Disk.disk

    def write_line(self, text):
        if not Disk.disk or (Disk.header_refused and text == HEADER):
            return False
        if Disk.fail_after is not None and len(Disk.writes) >= Disk.fail_after:
            return False
        Disk.writes.append(text)
        Disk.data += text + '\n'
        return True

    def clear(self):
        if not Disk.clear_works:
            return False
        Disk.data = ''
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
    width = 240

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
    FakeFlash.reads = []
    FakeButtons.held = set()
    FakeButtons.pending = []
    steami = types.ModuleType('steami')
    steami.UsbFile = FakeUsbFile
    steami.Buttons = FakeButtons
    steami.Steami = types.SimpleNamespace(
        daplink_flash=lambda: None if Disk.flash_none else FakeFlash()
    )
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
    assert Disk.lines() == [HEADER]
    make(releve)  # a restart appends: the same header is not written again
    assert Disk.lines() == [HEADER]


def test_button_b_held_at_start_erases_the_file(releve) -> None:
    Disk.put(HEADER, '1;2')
    FakeButtons.held = {'B'}
    recorder, screen = make(releve)
    assert Disk.lines() == [HEADER]
    assert recorder.ready is True
    assert 'Effacement' in screen.texts()


def test_button_b_held_with_another_activity_file_erases_without_asking(releve) -> None:
    Disk.put('autre;en-tete', '1;2')
    FakeButtons.held = {'B'}
    recorder, screen = make(releve)
    assert Disk.lines() == [HEADER]
    assert 'Autre fichier' not in screen.texts()
    assert recorder.ready is True


def test_button_b_held_with_an_empty_file_says_erasing_but_erases_nothing(releve) -> None:
    FakeButtons.held = {'B'}
    cleared = []
    orig = FakeUsbFile.clear
    FakeUsbFile.clear = lambda self: cleared.append(1) or orig(self)
    try:
        recorder, screen = make(releve)
    finally:
        FakeUsbFile.clear = orig
    assert 'Effacement' in screen.texts()
    assert cleared == []
    assert Disk.lines() == [HEADER]
    assert recorder.ready is True


def test_failed_erase_says_so_and_stops_the_recording(releve, capsys) -> None:
    Disk.put(HEADER, '1;2')
    Disk.clear_works = False
    FakeButtons.held = {'B'}
    recorder, screen = make(releve)
    assert recorder.ready is False
    assert 'Effacement' in screen.texts()
    assert 'impossible' in screen.texts()
    capsys.readouterr()
    assert recorder.record(3, 4) is False
    assert capsys.readouterr().out == '3;4\n'
    assert Disk.lines() == [HEADER, '1;2']


def test_file_of_another_activity_asks_and_b_erases_it(releve) -> None:
    Disk.put('essai;signal;distraction;temps_ms', '1;son;non;250')
    FakeButtons.pending = ['B']
    recorder, screen = make(releve)
    assert 'Autre fichier' in screen.texts()
    assert 'B : effacer' in screen.texts()
    assert 'A : sans fichier' in screen.texts()
    assert '?' in screen.texts()
    assert recorder.ready is True
    assert Disk.lines() == [HEADER]
    assert Disk.name == ('REACTION', 'CSV')


@pytest.mark.parametrize('title', ['Autre fichier', 'Fichier plein'])
def test_the_question_is_shorter_on_a_small_screen(releve, monkeypatch, title) -> None:
    # On 128 px, a line of 16 characters fits on the row of the centre only: over the « ? ».
    monkeypatch.setattr(FakeScreen, 'width', 128)
    if title == 'Autre fichier':
        Disk.put('essai;signal;distraction;temps_ms')
    else:
        Disk.put(HEADER, 'x' * 15950)
    FakeButtons.pending = ['A']
    _, screen = make(releve)
    assert screen.shown[-1] == [title, '?', 'B : effacer', 'A : continuer']


def test_file_of_another_activity_asks_and_a_leaves_it_intact(releve, capsys) -> None:
    old = ['essai;signal;distraction;temps_ms', '1;son;non;250']
    Disk.put(*old)
    FakeButtons.pending = ['A']
    recorder, _ = make(releve)
    assert recorder.ready is False
    assert Disk.lines() == old
    assert Disk.name is None
    capsys.readouterr()
    assert recorder.record(1, 2) is False
    assert capsys.readouterr().out == '1;2\n'
    assert Disk.lines() == old


def test_a_header_that_only_starts_like_ours_is_another_file(releve) -> None:
    Disk.put(HEADER + '_x')
    FakeButtons.pending = ['A']
    recorder, _ = make(releve)
    assert recorder.ready is False


def test_same_header_continues_after_it(releve) -> None:
    Disk.put(HEADER, '1;2')
    recorder, _ = make(releve)
    assert recorder.ready is True
    assert Disk.lines() == [HEADER, '1;2']


def test_same_header_followed_by_crlf_is_the_same_file(releve) -> None:
    Disk.data = HEADER + '\r\n1;2\r\n'
    recorder, _ = make(releve)
    assert recorder.ready is True
    assert Disk.writes == []


def test_refused_header_makes_the_recorder_not_ready(releve) -> None:
    Disk.header_refused = True
    recorder, screen = make(releve)
    assert recorder.ready is False
    assert 'Pas de disque' in screen.texts()


def test_a_refused_name_alone_makes_the_recorder_not_ready(releve) -> None:
    Disk.name_refused = True
    recorder, screen = make(releve)
    assert recorder.ready is False
    assert 'Pas de disque' in screen.texts()
    assert Disk.writes == []


def test_without_flash_driver_it_says_no_disk(releve) -> None:
    Disk.flash_none = True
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
    assert Disk.data == ''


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
    assert Disk.lines()[-1] == '1;0.25'
    assert capsys.readouterr().out == '1;0.25\n'


def test_first_write_after_reopening_starts_with_a_line_break(releve) -> None:
    Disk.put(HEADER, '1;2')
    recorder, _ = make(releve)
    assert Disk.writes == []  # nothing written: no line break
    recorder.record(3, 4)
    recorder.record(5, 6)
    assert Disk.writes == ['\n3;4', '5;6']
    assert Disk.data == HEADER + '\n1;2\n\n3;4\n5;6\n'


def test_a_cut_last_line_is_ended_by_the_line_break(releve) -> None:
    Disk.put(HEADER, '1;2', '3;', terminated=False)
    recorder, _ = make(releve)
    recorder.record(5, 6)
    assert Disk.data == HEADER + '\n1;2\n3;\n5;6\n'


def test_a_fresh_file_has_no_leading_line_break(releve) -> None:
    recorder, _ = make(releve)
    recorder.record(1, 2)
    assert Disk.data == HEADER + '\n1;2\n'


@pytest.mark.parametrize('bad', [float('nan'), 'nan', 'NaN', ' nan '])
def test_record_ignores_a_nan_value(releve, capsys, bad) -> None:
    recorder, _ = make(releve)
    capsys.readouterr()
    assert recorder.record(1, bad) is False
    assert Disk.lines() == [HEADER]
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
    assert Disk.lines()[-2:] == ['1;2', '3;4']
    assert capsys.readouterr().out == '1;2\n3;4\n'


def test_record_all_on_a_reopened_file_starts_with_a_line_break(releve) -> None:
    Disk.put(HEADER, '1;2')
    recorder, _ = make(releve)
    assert recorder.record_all([(3, 4), (5, 6)]) == 2
    assert Disk.writes == ['\n3;4\n5;6']


def test_record_all_writes_blocks_of_at_most_240_bytes(releve) -> None:
    recorder, _ = make(releve)
    rows = [(i, 1000 + i) for i in range(100)]  # lines of 7 to 9 bytes
    assert recorder.record_all(rows) == 100
    blocks = Disk.writes[1:]
    assert 3 <= len(blocks) <= 5
    assert all(len(block.encode()) + 1 <= 240 for block in blocks)
    assert sum(block.count('\n') + 1 for block in blocks) == 100
    assert Disk.lines()[1:] == [f'{i};{1000 + i}' for i in range(100)]


def test_block_size_counts_bytes_not_characters(releve) -> None:
    recorder, _ = make(releve)
    rows = [('é' * 10, 1)] * 30  # 10 accents = 20 bytes: 23 bytes per line with its break
    assert recorder.record_all(rows) == 30
    blocks = Disk.writes[1:]
    assert all(len(block.encode()) + 1 <= 240 for block in blocks)
    assert len(blocks) == 3  # 10 lines of 23 bytes = 230 bytes per block


def test_a_block_of_exactly_240_bytes_line_breaks_included_stays_one_block(releve) -> None:
    recorder, _ = make(releve)
    row = ('x' * 9, 1)  # 'xxxxxxxxx;1' = 11 bytes, 12 with its line break
    assert recorder.record_all([row] * 20) == 20
    assert len(Disk.writes) == 2  # the header and one block of 20 * 12 = 240 bytes
    assert len(Disk.writes[1].encode()) + 1 == 240


def test_one_more_byte_starts_a_second_block(releve) -> None:
    recorder, _ = make(releve)
    row = ('x' * 9, 1)
    assert recorder.record_all([row] * 21) == 21
    assert len(Disk.writes) == 3


def test_the_leading_line_break_counts_in_the_first_block(releve) -> None:
    Disk.put(HEADER, '1;2')
    recorder, _ = make(releve)
    row = ('x' * 9, 1)
    assert recorder.record_all([row] * 20) == 20  # 1 + 20 * 12 = 241 bytes: two blocks
    assert len(Disk.writes) == 2
    assert all(len(w.encode()) + 1 <= 240 for w in Disk.writes)


def test_record_all_skips_nan_rows(releve) -> None:
    recorder, _ = make(releve)
    assert recorder.record_all([(1, 2), (3, NAN), (5, 'nan'), (7, 8)]) == 2
    assert Disk.lines()[1:] == ['1;2', '7;8']


def test_record_all_stops_writing_after_a_failed_block(releve, capsys) -> None:
    recorder, screen = make(releve)
    Disk.fail_after = 2  # the header and the first block are written
    rows = [(i, 1000 + i) for i in range(100)]
    capsys.readouterr()
    written = recorder.record_all(rows)
    assert 0 < written < 100
    assert recorder.ready is False
    assert len(Disk.writes) == 2  # one refused attempt, then nothing more
    out = capsys.readouterr().out.splitlines()
    assert out == [f'{i};{1000 + i}' for i in range(100)]
    assert screen.shown[-1][-2:] == ['Écriture', 'impossible']


def test_a_single_block_refused_shows_the_failure_and_never_100_percent(releve) -> None:
    recorder, screen = make(releve)
    Disk.fail_after = 1  # the header only
    assert recorder.record_all([(1, 2), (3, 4)]) == 0
    assert screen.shown[-1][-2:] == ['Écriture', 'impossible']
    assert '100 %' not in screen.texts()


def test_record_all_counts_nothing_without_disk_and_prints(releve, capsys) -> None:
    Disk.disk = False
    recorder, _ = make(releve)
    capsys.readouterr()
    assert recorder.record_all([(7, 8), (9, 10)]) == 0
    assert capsys.readouterr().out == '7;8\n9;10\n'


def test_progress_is_drawn_before_each_write_with_the_reached_progress(releve) -> None:
    recorder, screen = make(releve)
    seen = []
    orig = FakeUsbFile.write_line

    def spy(self, text):
        seen.append(screen.shown[-1][1])
        return orig(self, text)

    FakeUsbFile.write_line = spy
    try:
        rows = [(i, 1000 + i) for i in range(100)]
        recorder.record_all(rows)
    finally:
        FakeUsbFile.write_line = orig
    assert seen[0] == '0 %'
    assert 0 < int(seen[1].split()[0]) < 100  # an intermediate percentage
    assert seen == sorted(seen, key=lambda t: int(t.split()[0]))
    assert screen.shown[-1][1] == '100 %'


def test_record_all_accepts_a_generator_and_shows_progress(releve) -> None:
    recorder, screen = make(releve)
    rows = ((i, i) for i in range(60))
    assert recorder.record_all(rows, total=60) == 60
    texts = screen.texts()
    assert 'Enregistrement' in texts
    assert '100 %' in texts
    assert Disk.lines()[1:] == [f'{i};{i}' for i in range(60)]


def test_a_generator_without_total_shows_no_percentage(releve) -> None:
    recorder, screen = make(releve)
    recorder.record_all((i, i) for i in range(60))
    assert not any('%' in text for text in screen.texts())
    assert 'Enregistrement' in screen.texts()


@pytest.mark.parametrize('total', [0, None])
def test_zero_total_shows_no_percentage(releve, total) -> None:
    recorder, screen = make(releve)
    recorder.record_all((i, i) for i in range(5)) if total is None else recorder.record_all(
        [(i, i) for i in range(5)], total=total
    )
    assert not any('%' in text for text in screen.texts())


def test_a_too_small_total_is_capped_at_100_percent(releve) -> None:
    recorder, screen = make(releve)
    recorder.record_all([(i, 1000 + i) for i in range(100)], total=10)
    percents = [int(t.split()[0]) for t in screen.texts() if t.endswith(' %')]
    assert percents and max(percents) == 100


def test_one_screen_update_per_block_at_most(releve) -> None:
    recorder, screen = make(releve)
    before = len(screen.shown)
    recorder.record_all([(i, 1000 + i) for i in range(100)])
    blocks = len(Disk.writes) - 1
    assert len(screen.shown) - before <= blocks + 1


def test_retry_after_a_refused_write_allows_a_new_attempt_with_a_line_break(releve) -> None:
    recorder, _ = make(releve)
    Disk.fail_after = 1  # the header only
    assert recorder.record(1, 2) is False
    assert recorder.ready is False
    writes_before = list(Disk.writes)
    assert recorder.retry() is True
    assert Disk.writes == writes_before  # retry() writes nothing
    assert recorder.ready is True
    Disk.fail_after = None
    assert recorder.record(3, 4) is True
    assert Disk.writes[-1] == '\n3;4'


def test_retry_without_effect_when_already_ready(releve) -> None:
    recorder, _ = make(releve)
    assert recorder.retry() is True
    recorder.record(1, 2)
    assert Disk.writes == [HEADER, '1;2']  # no line break added


def test_retry_fails_when_there_is_no_disk(releve) -> None:
    Disk.disk = False
    recorder, _ = make(releve)
    assert recorder.retry() is False
    assert recorder.ready is False


def test_retry_never_opens_the_file_of_another_activity(releve) -> None:
    old = ['autre;en-tete', '1;2']
    Disk.put(*old)
    FakeButtons.pending = ['A']
    recorder, _ = make(releve)
    Disk.disk = True
    assert recorder.retry() is False
    assert recorder.ready is False
    recorder.record(3, 4)
    assert Disk.lines() == old


def test_retry_fails_after_a_refused_erase_or_header(releve) -> None:
    Disk.put(HEADER, '1;2')
    Disk.clear_works = False
    FakeButtons.held = {'B'}
    recorder, _ = make(releve)
    assert recorder.retry() is False
    Disk.reset()
    Disk.header_refused = True
    recorder, _ = make(releve)
    assert recorder.retry() is False
    assert recorder.ready is False


def test_retry_after_a_failed_record_all_resumes(releve) -> None:
    recorder, _ = make(releve)
    Disk.fail_after = 1
    assert recorder.record_all([(1, 2)]) == 0
    Disk.fail_after = None
    assert recorder.retry() is True
    assert recorder.record_all([(3, 4)]) == 1
    assert Disk.writes[-1] == '\n3;4'


def file_of(size):
    """The content of a file of this activity, `size` bytes long, header first."""
    data = HEADER + '\n'
    while size - len(data) > 60:
        data += 'x' * 49 + '\n'
    rest = size - len(data)
    assert rest >= 2
    return data + 'x' * (rest - 1) + '\n'


# --- the line after B held (round 3, point 1) ---


def test_b_held_on_a_file_with_the_same_header_leaves_no_blank_line(releve) -> None:
    Disk.put(HEADER, '1;2')
    FakeButtons.held = {'B'}
    recorder, _ = make(releve)
    recorder.record(5, 6)
    assert Disk.data == HEADER + '\n5;6\n'


def test_b_held_then_record_all_leaves_no_blank_line(releve) -> None:
    Disk.put(HEADER, '1;2')
    FakeButtons.held = {'B'}
    recorder, _ = make(releve)
    recorder.record_all([(5, 6), (7, 8)])
    assert Disk.data == HEADER + '\n5;6\n7;8\n'


# --- the size limit (round 3, point 2) ---


@pytest.mark.parametrize('size', [20, 255, 256, 257, 512, 1000, 7424, 7680, 7900, 15872, 15900])
def test_the_size_of_an_existing_file_is_found(releve, size) -> None:
    Disk.data = file_of(size)
    assert len(Disk.data) == size
    recorder, _ = make(releve)
    assert recorder._size == size
    assert len(FakeFlash.reads) <= 9  # a binary search, not a full read


def test_a_line_right_at_the_limit_is_written(releve) -> None:
    Disk.data = file_of(15900)
    recorder, _ = make(releve)
    assert recorder.record('x' * 98) is True  # 1 + 98 + 1 = 100 bytes
    assert len(Disk.data.encode()) == 16000
    assert recorder.full is False


def test_one_byte_over_the_limit_is_not_sent_and_says_full(releve) -> None:
    Disk.data = file_of(15900)
    recorder, screen = make(releve)
    before = Disk.data
    assert recorder.record('x' * 99) is False
    assert Disk.data == before
    assert recorder.ready is False
    assert recorder.full is True
    assert screen.shown[-1][0] == 'Fichier plein'
    assert recorder.record(1) is False  # nothing more is written


def test_accents_count_as_bytes_against_the_limit(releve) -> None:
    Disk.data = file_of(15900)
    recorder, _ = make(releve)
    assert recorder.record('é' * 49 + 'xx') is False  # 51 characters, but 100 bytes + 2 = 102''

    assert recorder.full is True


def test_a_refused_write_counts_in_full_against_the_limit(releve) -> None:
    Disk.data = file_of(15900)
    recorder, _ = make(releve)
    Disk.fail_after = len(Disk.writes)
    assert recorder.record('x' * 58) is False  # 1 + 58 + 1 = 60 bytes, refused but counted
    assert recorder.ready is False and recorder.full is False
    Disk.fail_after = None
    assert recorder.retry() is True
    assert recorder.record('x' * 58) is False  # 15900 + 60 + 61 > 16000
    assert recorder.full is True


def test_record_all_writes_the_blocks_that_fit_then_stops(releve, capsys) -> None:
    Disk.data = file_of(15800)
    recorder, screen = make(releve)
    rows = [(i, 1000 + i) for i in range(100)]
    written = recorder.record_all(rows)
    assert 0 < written < 100
    assert len(Disk.data.encode()) <= 16000
    assert Disk.data.count(';') - 1 == written  # exact (the header holds one ';')
    assert recorder.full is True and recorder.ready is False
    assert screen.shown[-1][0] == 'Fichier plein'
    assert len(capsys.readouterr().out.splitlines()) >= 100  # the rest still goes to the console


def test_record_all_counts_the_lead_line_break_against_the_limit(releve) -> None:
    Disk.data = file_of(15900)
    recorder, _ = make(releve)
    row = ('x' * 8, 1)  # 'xxxxxxxx;1' = 10 bytes, 11 with its line break
    assert recorder.record_all([row] * 9) == 9  # 1 + 9 * 11 = 100 bytes: exactly the room
    assert len(Disk.data.encode()) == 16000


def test_record_all_one_line_too_many_is_not_sent(releve) -> None:
    Disk.data = file_of(15900)
    recorder, _ = make(releve)
    row = ('x' * 8, 1)
    assert recorder.record_all([row] * 10) == 9  # the tenth line does not fit
    assert len(Disk.data.encode()) == 16000
    assert recorder.full is True


def test_retry_returns_false_when_full(releve) -> None:
    Disk.data = file_of(15900)
    recorder, _ = make(releve)
    recorder.record('x' * 99)
    assert recorder.full is True
    assert recorder.retry() is False
    assert recorder.ready is False


def test_a_file_already_full_asks_and_b_erases_it(releve) -> None:
    Disk.data = file_of(15950)
    FakeButtons.pending = ['B']
    recorder, screen = make(releve)
    assert 'Fichier plein' in screen.texts()
    assert 'B : effacer' in screen.texts()
    assert recorder.ready is True and recorder.full is False
    assert Disk.lines() == [HEADER]


def test_a_file_already_full_asks_and_a_goes_on_without_file(releve) -> None:
    Disk.data = file_of(16100)
    before = Disk.data
    FakeButtons.pending = ['A']
    recorder, _ = make(releve)
    assert recorder.ready is False and recorder.full is True
    assert recorder.retry() is False
    assert Disk.data == before


def test_a_file_with_room_does_not_ask(releve) -> None:
    Disk.data = file_of(15890)
    recorder, screen = make(releve)
    assert recorder.ready is True
    assert 'Fichier plein' not in screen.texts()


def test_b_held_erases_a_full_file_without_asking(releve) -> None:
    Disk.data = file_of(16100)
    FakeButtons.held = {'B'}
    recorder, screen = make(releve)
    assert 'Fichier plein' not in screen.texts()
    assert recorder.ready is True
    assert Disk.lines() == [HEADER]
