# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for modules/suivi.py, on the real releve.py, with the fakes of test_releve.py and a virtual clock."""

from __future__ import annotations

import importlib.util
import sys
import time
import types

import pytest
from test_releve import NAN, ROOT, Disk, FakeButtons, FakeScreen, FakeUsbFile

HEADER = 'lieu;niveau_db'
FULL = 'temps_s;reprise;' + HEADER
TICKS_PERIOD = 2**30
SECTOR_MS = 200
SECTORS = 32752


class Clock:
    """The time in ms; ticks_ms() wraps at 2**30 and ticks_diff() is right up to 2**29 only."""

    ms = 0

    @classmethod
    def ticks_ms(cls):
        return cls.ms % TICKS_PERIOD

    @staticmethod
    def ticks_diff(end, start):
        half = TICKS_PERIOD // 2
        return (end - start + half) % TICKS_PERIOD - half

    @classmethod
    def sleep_ms(cls, ms):
        cls.ms += ms


class Flash:
    """The sectors of the file; `mute_until` is the time (ms) the bridge starts to answer."""

    reads: list[int] = []
    mute_until = 0
    # The reads below are numbered from the first one of the search of the last line, so that the
    # reads Recorder makes before do not matter; from the start-up when `from_start` is True.
    from_start = False
    search_from = None  # number of reads before the search
    errors: list[int] = []  # numbers of the reads that fail once
    mute_at = None  # (number of the read, seconds): silent from this read, for this time
    press_at = None  # number of the read during which A is pressed

    def read_sector(self, sector):
        assert 0 <= sector < SECTORS
        Flash.reads.append(sector)
        first = 0 if Flash.from_start else Flash.search_from
        number = 0 if first is None else len(Flash.reads) - first
        if Flash.mute_at and number == Flash.mute_at[0]:
            Flash.mute_until = Clock.ms + Flash.mute_at[1] * 1000
        if number == Flash.press_at:
            FakeButtons.pending.append('A')
        Clock.sleep_ms(SECTOR_MS)
        if not Disk.disk or Clock.ms < Flash.mute_until or number in Flash.errors:
            raise OSError('no bridge')
        data = Disk.data.encode()[sector * 256 : (sector + 1) * 256]
        return data + b'\xff' * (256 - len(data))


class Bus:
    """The internal I2C bus, with the DAPLink bridge alone on it."""

    def readfrom_mem(self, address, register, size):
        assert (address, register, size) == (0x3B, 0x01, 1)
        if not Disk.disk or Clock.ms < Flash.mute_until:
            raise OSError('no bridge')
        return b'\x4c'


class FakeSteami:
    """As the real one, keeps the first answer of the bridge: absent once, absent for good."""

    def __init__(self):
        self._flash = False

    def i2c(self):
        return Bus()

    def daplink_flash(self):
        if self._flash is False:
            answers = Disk.disk and not Disk.flash_none and Clock.ms >= Flash.mute_until
            self._flash = Flash() if answers else None
        return self._flash


class PrimedButtons(FakeButtons):
    """As the real ones: the first call only takes the levels, the presses made before it are lost."""

    def __init__(self):
        self._primed = False

    def _prime(self):
        if not self._primed:
            self._primed = True
            FakeButtons.pending.clear()

    def is_pressed(self, name):
        self._prime()
        return super().is_pressed(name)

    def was_pressed(self, name):
        self._prime()
        return super().was_pressed(name)


class SlowUsbFile(FakeUsbFile):
    """A write that takes `write_ms`."""

    write_ms = 0

    def write_line(self, text):
        Clock.sleep_ms(SlowUsbFile.write_ms)
        return super().write_line(text)


@pytest.fixture
def suivi(monkeypatch):
    Disk.reset()
    FakeButtons.held = set()
    FakeButtons.pending = []
    Clock.ms = TICKS_PERIOD - 45_000  # ticks_ms() wraps early in every test
    Flash.reads = []
    Flash.mute_until = 0
    Flash.errors = []
    Flash.from_start = False
    Flash.search_from = None
    Flash.mute_at = None
    Flash.press_at = None
    SlowUsbFile.write_ms = 0
    steami = types.ModuleType('steami')
    steami.UsbFile = SlowUsbFile
    steami.Buttons = PrimedButtons
    steami.Steami = FakeSteami()
    monkeypatch.setitem(sys.modules, 'steami', steami)
    for name in ('ticks_ms', 'ticks_diff', 'sleep_ms'):
        monkeypatch.setattr(time, name, getattr(Clock, name), raising=False)
    for name in ('releve', 'suivi'):
        spec = importlib.util.spec_from_file_location(name, ROOT / 'modules' / f'{name}.py')
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        monkeypatch.setitem(sys.modules, name, module)
        spec.loader.exec_module(module)
    find_last = module._find_last

    def search(header):
        if Flash.search_from is None:
            Flash.search_from = len(Flash.reads)
        return find_last(header)

    monkeypatch.setattr(module, '_find_last', search)
    return module


def make(suivi, period_s=60, header=HEADER):
    screen = FakeScreen()
    return suivi.LongRecorder('BRUIT', header, screen, period_s), screen


def press(recorder, button='A'):
    FakeButtons.pending.append(button)
    return recorder.update()


def wait(recorder, seconds, step_ms=1000):
    """Calls update() every `step_ms`; returns how many times a line was due."""
    due = 0
    for _ in range(int(seconds * 1000 / step_ms)):
        Clock.sleep_ms(step_ms)
        due += recorder.update()
    return due


def next_line(recorder, *values):
    """Goes to the next period and writes its line."""
    for _ in range(10_000):
        Clock.sleep_ms(1000)
        if recorder.update():
            return recorder.record(*values)
    raise AssertionError('no line is due')


def rows():
    return [line for line in Disk.lines()[1:] if line]


def test_first_start_waits_for_a(suivi) -> None:
    recorder, _ = make(suivi)
    assert (recorder.ready, recorder.running, recorder.last) == (True, False, None)
    assert Disk.lines() == [FULL]
    assert wait(recorder, 300) == 0
    assert recorder.resume_in == 0
    assert press(recorder) is True
    assert recorder.running is True
    assert recorder.record(1, 60.5) is True
    assert rows() == ['0;0;1;60.5']
    assert recorder.update() is False


def test_one_line_per_period(suivi) -> None:
    recorder, _ = make(suivi, period_s=10)
    press(recorder)
    assert wait(recorder, 100) == 10
    assert recorder.time_s == 100


def test_pause_counts_in_the_time(suivi) -> None:
    recorder, _ = make(suivi)
    press(recorder)
    recorder.record(1, 60)
    wait(recorder, 30)
    assert press(recorder) is False
    assert recorder.running is False
    assert wait(recorder, 90) == 0
    assert press(recorder) is True  # the line missed during the pause, once
    recorder.record(1, 61)
    next_line(recorder, 1, 62)
    assert rows() == ['0;0;1;60', '120;0;1;61', '180;0;1;62']


def test_a_program_that_reads_a_itself_gives_the_press(suivi) -> None:
    recorder, _ = make(suivi)
    assert recorder.update(True) is True
    recorder.record(1, 60)
    FakeButtons.pending = ['A']
    assert recorder.update(False) is False
    assert recorder.running is True
    assert FakeButtons.pending == ['A']  # left for the program
    recorder.update(True)
    assert recorder.running is False


def test_time_stays_right_beyond_the_ticks_limit(suivi) -> None:
    recorder, _ = make(suivi, period_s=600)
    press(recorder)
    recorder.record(1, 60)
    for _ in range(8 * 24 * 6):
        Clock.sleep_ms(600_000)
        assert recorder.update() is True
    recorder.record(1, 61)
    assert rows()[-1] == '691200;0;1;61'


def test_deadlines_do_not_drift(suivi, monkeypatch) -> None:
    monkeypatch.setattr(sys.modules['releve'], '_MAX_BYTES', 100_000)  # room for 1,000 lines
    SlowUsbFile.write_ms = 300
    recorder, _ = make(suivi)
    lines = 0
    due = press(recorder)
    while lines < 1000:
        if due:
            recorder.record(1, 60)
            lines += 1
        Clock.sleep_ms(70)
        due = recorder.update()
    assert rows()[-1] == '59940;0;1;60'


def test_missed_deadlines_are_skipped(suivi) -> None:
    recorder, _ = make(suivi)
    press(recorder)
    Clock.sleep_ms(200_000)
    assert recorder.update() is True
    assert recorder.update() is False
    assert wait(recorder, 39) == 0
    assert wait(recorder, 1) == 1  # 240 s: back on the fixed deadlines


def test_restart_period_waits_for_a_whole_period(suivi) -> None:
    recorder, _ = make(suivi)
    recorder.restart_period()  # before the start: the first line still comes at once
    assert press(recorder) is True
    wait(recorder, 40)
    recorder.restart_period()
    assert Disk.writes == [FULL]
    assert wait(recorder, 59) == 0
    assert wait(recorder, 1) == 1


def test_resume_after_a_reboot(suivi) -> None:
    Disk.put(FULL, '60;0;3;60', '120;0;3;61.2')
    recorder, screen = make(suivi)
    assert recorder.last == ['3', '61.2']
    assert 'Lecture' in screen.texts()
    assert recorder.resume_in == 30
    assert wait(recorder, 29) == 0
    assert (recorder.running, recorder.resume_in) == (False, 1)
    assert wait(recorder, 1) == 1
    assert (recorder.running, recorder.resume_in) == (True, 0)
    recorder.record(3, 62)
    next_line(recorder, 3, 63)
    assert rows()[-2:] == ['121;1;3;62', '181;1;3;63']


def test_a_stops_the_resume(suivi) -> None:
    Disk.put(FULL, '120;0;3;61.2')
    recorder, _ = make(suivi)
    wait(recorder, 10)
    assert press(recorder) is False
    assert recorder.resume_in == 0
    assert wait(recorder, 600) == 0
    assert Disk.writes == []
    assert press(recorder) is True
    recorder.record(3, 62)
    assert rows()[-1] == '121;1;3;62'


def test_resume_ignores_a_cut_line(suivi) -> None:
    Disk.put(FULL, '120;0;3;61.2', '180;0;3;6', terminated=False)
    recorder, _ = make(suivi)
    assert recorder.last == ['3', '61.2']
    wait(recorder, 30)
    recorder.record(3, 62)
    assert Disk.lines()[-2:] == ['180;0;3;6', '121;1;3;62']


def test_resume_ignores_a_cut_line_ended_by_a_line_break(suivi) -> None:
    # A second cut right after the line break Recorder writes first: '18' is now a whole line.
    Disk.put(FULL, '120;0;3;61.2', '18')
    assert make(suivi)[0].last == ['3', '61.2']


@pytest.mark.parametrize('size', range(505, 520))
def test_resume_reads_a_line_across_two_sectors(suivi, size) -> None:
    last = '120;0;3;61.2'
    padding = size - len(FULL) - len(last) - 2 - len('60;0;1;\n')
    Disk.put(FULL, '60;0;1;' + 'x' * padding, last)
    assert len(Disk.data) == size
    assert make(suivi)[0].last == ['3', '61.2']


def test_last_line_finds_the_end_of_a_long_file_in_few_reads(suivi) -> None:
    # Far above the limit of Recorder, which would ask what to do with the file.
    Disk.put(FULL, *(f'{60 * i};0;1;{i}' for i in range(20_000)))
    assert suivi.last_line(FULL) == ['1199940', '0', '1', '19999']
    assert len(Flash.reads) < 25


def test_resume_skips_empty_lines(suivi) -> None:
    Disk.put(FULL, '120;0;3;61.2', '', '', '')
    assert make(suivi)[0].last == ['3', '61.2']


def test_resume_keeps_the_empty_cells(suivi) -> None:
    Disk.put(FULL, '120;4;3;')
    recorder, _ = make(suivi)
    assert recorder.last == ['3', '']
    wait(recorder, 30)
    recorder.record(3, NAN)
    assert rows()[-1] == '121;5;3;'


def test_resume_with_the_header_alone_waits_for_a(suivi) -> None:
    Disk.put(FULL)
    recorder, _ = make(suivi)
    assert (recorder.last, recorder.resume_in) == (None, 0)
    assert wait(recorder, 60) == 0
    assert press(recorder) is True
    recorder.record(1, 60)
    assert rows() == ['0;0;1;60']


def test_resume_survives_a_failed_read(suivi) -> None:
    Disk.put(FULL, *(f'{60 * i};0;1;{i}' for i in range(200)))
    Flash.errors = [1, 3, 7, 8]
    assert make(suivi)[0].last == ['1', '199']


def test_resume_waits_for_a_disk_silent_during_the_search(suivi) -> None:
    Disk.put(FULL, *(f'{60 * i};0;3;{i}' for i in range(200)))
    Flash.mute_at = (3, 12)
    recorder, _ = make(suivi)
    assert (recorder.ready, recorder.last, recorder.resume_in) == (True, ['3', '199'], 30)
    assert wait(recorder, 30) == 1
    recorder.record(3, 200)
    assert rows()[-1] == '11941;1;3;200'


def test_search_that_never_ends_is_told_and_writes_nothing(suivi) -> None:
    Disk.put(FULL, *(f'{60 * i};0;3;{i}' for i in range(200)))
    Flash.mute_at = (3, 600)
    start = Clock.ms
    recorder, screen = make(suivi)
    assert Clock.ms - start < 90_000
    assert (recorder.ready, recorder.last, recorder.resume_in) == (False, None, 0)
    assert 'Pas de disque' in screen.shown[-1]
    wait(recorder, 600)
    press(recorder)
    assert recorder.record(3, 200) is False
    assert Disk.writes == []  # never a line with a wrong time and a wrong restart number


@pytest.mark.parametrize('number', range(1, 24))
def test_resume_survives_a_failed_read_at_any_time(suivi, number) -> None:
    Disk.put(FULL, *(f'{60 * i};0;3;{i}' for i in range(200)))
    Flash.from_start = True
    Flash.errors = [number]
    recorder, _ = make(suivi)
    assert (recorder.ready, recorder.last, recorder.resume_in) == (True, ['3', '199'], 30)
    assert wait(recorder, 30) == 1
    assert recorder.record(3, 200) is True
    assert rows()[-1] == '11941;1;3;200'


def test_resume_waits_for_a_disk_silent_while_the_file_is_opened(suivi) -> None:
    Disk.put(FULL, *(f'{60 * i};0;3;{i}' for i in range(200)))
    Flash.from_start = True
    Flash.mute_at = (4, 25)
    recorder, _ = make(suivi)
    assert (recorder.ready, recorder.last, recorder.resume_in) == (True, ['3', '199'], 30)


def test_file_that_never_opens_is_told_and_writes_nothing(suivi) -> None:
    Disk.put(FULL, *(f'{60 * i};0;3;{i}' for i in range(200)))
    Flash.from_start = True
    Flash.mute_at = (4, 600)
    start = Clock.ms
    recorder, screen = make(suivi)
    assert Clock.ms - start < 90_000
    assert (recorder.ready, recorder.last, recorder.resume_in) == (False, None, 0)
    assert 'Pas de disque' in screen.shown[-1]
    wait(recorder, 600)
    assert Disk.writes == []


def test_refused_erasing_is_not_followed_by_a_resume(suivi, monkeypatch) -> None:
    Disk.put(FULL, '120;0;3;61.2')
    FakeButtons.held = {'B'}

    def clear(self):
        FakeButtons.held = set()  # B is released during the erasing
        return False

    monkeypatch.setattr(SlowUsbFile, 'clear', clear)
    recorder, screen = make(suivi)
    assert (recorder.ready, recorder.last, recorder.resume_in) == (False, None, 0)
    assert 'impossible' in screen.shown[-1]


def test_a_pressed_before_the_first_update_stops_the_resume(suivi) -> None:
    Disk.put(FULL, '120;0;3;61.2')
    recorder, _ = make(suivi)
    assert press(recorder) is False
    assert recorder.resume_in == 0
    assert wait(recorder, 600) == 0


def test_a_pressed_during_the_search_stops_the_resume(suivi) -> None:
    Disk.put(FULL, *(f'{60 * i};0;3;{i}' for i in range(200)))
    Flash.press_at = 6
    recorder, _ = make(suivi)
    assert recorder.resume_in == 30
    assert wait(recorder, 600) == 0


def test_a_counts_as_soon_as_the_screen_says_reading(suivi, monkeypatch) -> None:
    Disk.put(FULL, *(f'{60 * i};0;3;{i}' for i in range(200)))
    Flash.from_start = True
    show = FakeScreen.show

    def press_next(self):
        show(self)
        if 'Lecture' in self.shown[-1]:
            Flash.press_at = len(Flash.reads) + 1

    monkeypatch.setattr(FakeScreen, 'show', press_next)
    recorder, _ = make(suivi)
    assert recorder.resume_in == 30
    assert wait(recorder, 600) == 0


def test_button_b_held_at_start_erases_and_waits_for_a(suivi) -> None:
    Disk.put(FULL, '120;0;3;61.2')
    FakeButtons.held = {'B'}
    recorder, _ = make(suivi)
    assert (recorder.last, recorder.resume_in, recorder.ready) == (None, 0, True)
    assert Disk.lines() == [FULL]


def test_nan_becomes_an_empty_cell(suivi) -> None:
    recorder, _ = make(suivi)
    press(recorder)
    assert recorder.record(NAN, 5) is True
    assert rows() == ['0;0;;5']


def test_refused_lines_are_written_later_in_order(suivi, monkeypatch) -> None:
    recorder, _ = make(suivi)
    press(recorder)
    recorder.record(1, 0)
    tried = []
    write_line = SlowUsbFile.write_line

    def spy(self, text):
        tried.append(recorder.time_s // 60)
        return write_line(self, text)

    monkeypatch.setattr(SlowUsbFile, 'write_line', spy)
    Disk.fail_after = len(Disk.writes)
    for i in range(1, 16):
        assert next_line(recorder, 1, i) is False
        assert recorder.waiting == min(i, 10)
    assert tried == [1, 2, 4, 9, 14]  # 1, 2, then 5 periods between two attempts
    assert recorder.ready is True
    Disk.fail_after = None
    results = [next_line(recorder, 1, i) for i in range(16, 20)]
    assert results == [False, False, False, True]
    assert recorder.waiting == 0
    assert rows() == ['0;0;1;0'] + [f'{60 * i};0;1;{i}' for i in range(10, 20)]
    tried.clear()
    Disk.fail_after = len(Disk.writes)
    next_line(recorder, 1, 20)
    next_line(recorder, 1, 21)
    assert tried == [20, 21]  # the spacing starts again after a success


def test_pause_writes_the_waiting_lines_at_once(suivi) -> None:
    recorder, _ = make(suivi)
    press(recorder)
    Disk.fail_after = len(Disk.writes)
    recorder.record(1, 0)
    for i in range(1, 6):  # the next attempt is now several periods away
        next_line(recorder, 1, i)
    Disk.fail_after = None
    assert press(recorder) is False
    assert (recorder.running, recorder.waiting, recorder.lost) == (False, 0, 0)
    assert rows() == [f'{60 * i};0;1;{i}' for i in range(6)]


def test_refused_lines_are_tried_again_during_a_pause(suivi, monkeypatch) -> None:
    recorder, _ = make(suivi)
    press(recorder)
    Disk.fail_after = len(Disk.writes)
    recorder.record(1, 0)
    tried = []
    write_line = SlowUsbFile.write_line

    def spy(self, text):
        tried.append(recorder.time_s // 60)
        return write_line(self, text)

    monkeypatch.setattr(SlowUsbFile, 'write_line', spy)
    press(recorder)
    assert wait(recorder, 900) == 0
    assert tried == [0, 2, 7, 12]  # at the pause, then 2 and 5 periods between two attempts
    Disk.fail_after = None
    assert wait(recorder, 300) == 0
    assert (recorder.waiting, rows()) == (0, ['0;0;1;0'])
    assert press(recorder) is True  # the line missed during the pause is still due
    assert recorder.record(1, 1) is True


def test_full_file_during_a_pause_says_so(suivi) -> None:
    nearly_full(15880)
    recorder, screen = make(suivi)
    wait(recorder, 30)
    Disk.fail_after = len(Disk.writes)
    recorder.record(3, 'y' * 70)
    assert (recorder.full, recorder.waiting) == (False, 1)
    assert press(recorder) is False  # the refused attempt counted in the size: no room is left
    assert (recorder.full, recorder.ready, recorder.waiting, recorder.lost) == (True, False, 0, 1)
    assert screen.shown[-1] == full_page('1')


def test_a_lost_line_is_told_on_the_screen(suivi) -> None:
    recorder, screen = make(suivi)
    press(recorder)
    Disk.fail_after = len(Disk.writes)
    recorder.record(1, 0)
    for i in range(1, 10):
        next_line(recorder, 1, i)
    assert (recorder.waiting, recorder.lost) == (10, 0)
    assert 'Écriture refusée' not in screen.texts()
    for i in range(1, 3):
        start = Clock.ms
        recorder.record(1, 9 + i)
        assert Clock.ms - start >= 2000  # long enough to be read
        assert (recorder.waiting, recorder.lost) == (10, i)
        assert screen.shown[-1] == ['Relevé', str(i), 'Écriture refusée']


def test_a_lost_line_is_told_on_two_lines_on_a_small_screen(suivi, monkeypatch) -> None:
    # On 128 px, « Écriture refusée » fits on the row of the centre only: over the number.
    monkeypatch.setattr(FakeScreen, 'width', 128)
    recorder, screen = make(suivi)
    press(recorder)
    Disk.fail_after = len(Disk.writes)
    recorder.record(1, 0)
    for i in range(1, 11):
        next_line(recorder, 1, i)
    assert recorder.lost == 1
    assert screen.shown[-1] == ['Relevé', '1', 'Écriture', 'refusée']


def full_page(lost):
    return ['Fichier plein', lost, 'Copier le CSV', 'puis B efface']


def nearly_full(size):
    """A file of `size` bytes of this activity, with a last line at 120 s."""
    last = '120;0;3;61.2'
    padding = size - len(FULL) - len(last) - 3 - len('60;0;1;')
    Disk.put(FULL, '60;0;1;' + 'x' * padding, last)
    assert len(Disk.data) == size


def test_full_file_stops_the_record_and_says_so(suivi) -> None:
    recorder, screen = make(suivi, period_s=300)
    assert recorder.full is False
    written = 0
    due = press(recorder)
    while recorder.full is False:
        if due:
            written += recorder.record(1, 60.5)
        Clock.sleep_ms(1000)
        due = recorder.update()
    assert 600 < written == len(rows())
    assert 15900 < len(Disk.data) <= 16000
    assert (recorder.ready, recorder.running, recorder.lost) == (False, False, 1)
    assert screen.shown[-1] == full_page('1')
    before, writes = Disk.data, len(Disk.writes)
    for _ in range(3):  # the message comes back over what the program draws
        screen.clear()
        screen.title('Niveau')
        screen.show()
        assert wait(recorder, 2) == 0
        assert screen.shown[-1] == full_page('1')
    assert press(recorder) is False
    assert recorder.running is False
    assert wait(recorder, 3600) == 0
    assert recorder.record(1, 61) is False
    assert (Disk.data, len(Disk.writes), recorder.lost) == (before, writes, 1)


def test_full_file_loses_the_waiting_lines_and_counts_them(suivi) -> None:
    nearly_full(15880)
    recorder, screen = make(suivi)
    wait(recorder, 30)
    Disk.fail_after = len(Disk.writes)
    lines = 0
    while not recorder.full:  # each refused write counts in the size of the file
        next_line(recorder, 3, 'y' * 40)
        lines += 1
    assert (recorder.lost, recorder.waiting) == (lines, 0)
    assert lines > 1
    assert screen.shown[-1] == full_page(str(recorder.lost))


def test_file_full_at_start_says_so_when_a_goes_on_without_it(suivi, monkeypatch) -> None:
    nearly_full(15950)
    before = Disk.data
    show = FakeScreen.show

    def answer(self):
        show(self)
        if 'B : effacer' in self.shown[-1]:
            FakeButtons.pending.append('A')

    monkeypatch.setattr(FakeScreen, 'show', answer)
    recorder, screen = make(suivi)
    assert (recorder.full, recorder.ready, recorder.resume_in) == (True, False, 0)
    assert recorder.update() is False
    assert screen.shown[-1] == full_page('--')
    assert press(recorder) is False
    assert (recorder.running, wait(recorder, 600)) == (False, 0)
    assert Disk.data == before


def test_disk_absent_at_start_is_tried_for_ten_seconds(suivi, capsys) -> None:
    Disk.disk = False
    start = Clock.ms
    recorder, screen = make(suivi)
    assert 10_000 <= Clock.ms - start < 15_000
    assert 'Pas de disque' in screen.shown[-1]
    assert recorder.ready is False
    assert press(recorder) is True
    capsys.readouterr()
    assert recorder.record(1, NAN) is False
    assert capsys.readouterr().out == '0;0;1;\n'  # the console still gets the lines
    assert recorder.waiting == 0


def test_disk_that_answers_after_five_seconds_is_used(suivi) -> None:
    Disk.put(FULL, '120;0;3;61.2')
    Flash.mute_until = Clock.ms + 5000
    recorder, screen = make(suivi)
    assert recorder.ready is True
    assert recorder.last == ['3', '61.2']
    assert 'Pas de disque' not in screen.texts()


def test_never_writes_in_the_file_of_another_activity(suivi, monkeypatch) -> None:
    old = ['temps_s;reprise;temperature_c;humidite_pct', '600;0;21;40']
    Disk.put(*old)
    show = FakeScreen.show

    def answer(self):
        show(self)
        if 'Autre fichier' in self.shown[-1]:
            FakeButtons.pending.append('A')

    monkeypatch.setattr(FakeScreen, 'show', answer)
    recorder, _ = make(suivi)
    assert (recorder.ready, recorder.last, recorder.resume_in) == (False, None, 0)
    press(recorder)
    for i in range(20):
        recorder.record(1, i)
        wait(recorder, 60)
    assert Disk.lines() == old


def test_last_line_gives_the_values_of_any_header(suivi) -> None:
    Disk.put('releve;lieu;lumiere_pct', '1;1;40', '2;5;12')
    assert suivi.last_line('releve;lieu;lumiere_pct') == ['2', '5', '12']


@pytest.mark.parametrize(
    'content', ['', FULL + '\n', FULL, 'autre;x;y;z\n1;2;3;4\n', FULL + 'x\n1;2;3;4\n']
)
def test_last_line_is_none_without_a_line_of_this_activity(suivi, content) -> None:
    Disk.data = content
    assert suivi.last_line(FULL) is None


@pytest.mark.parametrize('attribute', ['disk', 'flash_none'])
def test_last_line_is_none_without_disk(suivi, attribute) -> None:
    Disk.put(FULL, '120;0;3;61.2')
    setattr(Disk, attribute, attribute == 'flash_none')
    assert suivi.last_line(FULL) is None
