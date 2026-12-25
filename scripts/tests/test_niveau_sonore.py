# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for examples/exao/niveau-sonore/main.py, on its real copies of releve.py and suivi.py."""

from __future__ import annotations

import sys
import time
import types

import pytest
from test_releve import NAN, ROOT, Disk, FakeButtons, FakeScreen
from test_suivi import Clock, FakeSteami, Flash, PrimedButtons, SlowUsbFile

FOLDER = ROOT / 'examples' / 'exao' / 'niveau-sonore'
HEADER = 'temps_s;reprise;lieu;niveau_db;max_db'
START_MS = 2**30 - 45_000  # ticks_ms() wraps early in every test
MAX_LINE = 14  # characters of a title or a subtitle, whole on the round screen and on 128 px
LONG_OK = ('A : sans fichier', 'Écriture refusée')  # pages of releve.py and suivi.py


class Stop(Exception):
    """Ends the simulated program."""


class World:
    """What happens around the board; the times are in seconds since the start-up."""

    def __init__(self):
        self.events = []  # (time, button)
        self.limit = 0
        self.sound = lambda second: 60.0  # level at a time
        self.mute = lambda second: False  # is the microphone silent at a time?
        self.pages = []  # (time, texts)
        self.mic_ends = 0
        self.order = []  # who takes its memory first
        self.at = []  # (time, function) called once

    @staticmethod
    def now():
        return (Clock.ms - START_MS) / 1000

    def tick(self):
        for event in list(self.events):
            if event[0] <= self.now():
                self.events.remove(event)
                FakeButtons.pending.append(event[1])
        for item in list(self.at):
            if item[0] <= self.now():
                self.at.remove(item)
                item[1]()
        if self.now() > self.limit:
            raise Stop

    def rows(self):
        return [line for line in Disk.lines()[1:] if line]

    def page(self, second):
        """The page on the screen at a time."""
        return [texts for at, texts in self.pages if at <= second][-1]


def make_microphone(world):
    class Microphone:
        """Windows as those of the C module: set_window() drops the one in progress."""

        def __init__(self):
            self._window = 100
            self._from = None  # start of the first window, ms
            self._done = None  # last window read (its end, ms)
            self._level = NAN

        def set_window(self, ms):
            self._window = ms
            if self._from is not None:
                self._last()
                self._from = Clock.ms

        def begin(self):
            world.order.append('micro')
            if world.mute(world.now()):
                self._from = None
                return False
            if self._from is None:
                self._from = Clock.ms
            return True

        def _last(self):
            """Takes the last window that ended; keeps the previous one when none did."""
            if self._from is None or world.mute(world.now()):
                return
            count = (Clock.ms - self._from) // self._window
            if count:
                end = self._from + count * self._window
                # A window that begins in one sound and ends in another takes the loudest.
                times = [(end - START_MS - d) / 1000 for d in (1, self._window)]
                self._level = max(world.sound(t) for t in times)
                self._from = end
                self._end = end

        _end = None

        def level_ready(self):
            self._last()
            return self._end is not None and self._end != self._done

        def read(self):
            self._last()
            self._done = self._end
            return self._level if self._from is not None else NAN

        def error(self):
            return 'no answer' if self._from is None else ''

        def end(self):
            world.mic_ends += 1

    return Microphone


@pytest.fixture
def world(monkeypatch):
    Disk.reset()
    FakeButtons.held = set()
    FakeButtons.pending = []
    Clock.ms = START_MS
    Flash.reads = []
    Flash.mute_until = 0
    Flash.errors = []
    Flash.from_start = False
    Flash.search_from = None
    Flash.mute_at = None
    Flash.press_at = None
    SlowUsbFile.write_ms = 300
    world = World()

    class Buttons(PrimedButtons):
        def is_pressed(self, name):
            world.tick()
            return super().is_pressed(name)

        def was_pressed(self, name):
            world.tick()
            return super().was_pressed(name)

    class Screen(FakeScreen):
        def begin(self):
            world.order.append('ecran')
            return True

        def title(self, text):
            assert len(text) <= MAX_LINE, text
            super().title(text)

        def value(self, text, unit=None):
            super().value(text)
            self._current.append(unit)

        def subtitle(self, *texts):
            assert all(len(text) <= MAX_LINE or text in LONG_OK for text in texts), texts
            super().subtitle(*texts)

        def show(self):
            world.pages.append((world.now(), list(self._current)))

    steami = types.ModuleType('steami')
    steami.UsbFile = SlowUsbFile
    steami.Buttons = Buttons
    steami.Screen = Screen
    steami.Microphone = make_microphone(world)
    steami.Steami = FakeSteami()
    monkeypatch.setitem(sys.modules, 'steami', steami)
    for name in ('ticks_ms', 'ticks_diff', 'sleep_ms'):
        monkeypatch.setattr(time, name, getattr(Clock, name), raising=False)

    def sleep_ms(ms):
        Clock.sleep_ms(ms)
        world.tick()  # also ends the program while the file is full, when nobody reads the buttons

    monkeypatch.setattr(time, 'sleep_ms', sleep_ms, raising=False)
    monkeypatch.syspath_prepend(str(FOLDER))

    def run(seconds, period_s=None):
        world.limit = seconds
        for name in ('releve', 'suivi'):
            monkeypatch.delitem(sys.modules, name, raising=False)
        source = (FOLDER / 'main.py').read_text(encoding='utf-8')
        if period_s:
            assert '\nPERIODE_S = 300 ' in source
            source = source.replace('\nPERIODE_S = 300 ', f'\nPERIODE_S = {period_s} ')
        with pytest.raises(Stop):
            exec(compile(source, 'main.py', 'exec'), {'__name__': '__main__'})

    world.run = run
    return world


def values(row):
    """(temps_s, lieu, niveau, max) of a line, as texts."""
    cells = row.split(';')
    assert len(cells) == 5
    return cells[0], cells[2], cells[3], cells[4]


def test_the_default_period_is_five_minutes(world) -> None:
    world.events = [(5, 'A')]
    world.run(620)
    assert Disk.name == ('BRUIT', 'CSV')
    assert Disk.lines()[0] == HEADER
    assert world.rows() == ['0;0;1;;', '300;0;1;60.0;60.0', '600;0;1;60.0;60.0']


def test_the_screen_takes_its_memory_before_the_microphone(world) -> None:
    world.run(5)
    assert world.order[:2] == ['ecran', 'micro']


def test_level_averages_the_energy(world) -> None:
    world.events = [(5, 'A')]
    # 60 and 80 dB, half of the period each: the mean of the energy is 77.0 dB, not 70.
    world.sound = lambda second: 80.0 if int(second // 75) % 2 else 60.0
    world.run(700)
    level = float(values(world.rows()[2])[2])
    assert level == pytest.approx(77.0, abs=0.1)
    assert values(world.rows()[2])[3] == '80.0'


def test_max_is_the_loudest_window(world) -> None:
    world.events = [(5, 'A')]
    world.sound = lambda second: 85.0 if 100 <= second < 101 else 50.0
    world.run(620)
    first, second = world.rows()[1:3]
    assert values(first)[3] == '85.0'
    assert 50 < float(values(first)[2]) < 70
    assert values(second)[2:] == ('50.0', '50.0')  # the maximum starts again at each line


def test_the_sound_before_the_start_is_not_counted(world) -> None:
    world.sound = lambda second: 90.0 if second < 5.2 else 50.0  # up to the click of A
    world.events = [(5, 'A')]
    world.run(320)
    assert world.rows()[0] == '0;0;1;;'
    assert values(world.rows()[1])[2:] == ('50.0', '50.0')


def test_b_drops_the_minute_and_changes_place(world) -> None:
    world.events = [(5, 'A'), (400, 'B')]
    world.sound = lambda second: 80.0 if second < 400.2 else 50.0
    world.run(720)
    rows = [values(row) for row in world.rows()]
    assert [row[1] for row in rows] == ['1', '1', '2', '2']
    assert rows[1][2:] == ('80.0', '80.0')
    assert rows[2][2:] == ('', '')  # written at once: the place survives a power cut
    assert int(rows[3][0]) - int(rows[2][0]) == 300  # a whole period in the new place
    assert rows[3][2:] == ('50.0', '50.0')  # nothing of the first place
    assert 'Lieu 2' in world.page(410)


def test_b_in_pause_changes_the_place_without_writing(world) -> None:
    world.events = [(5, 'A'), (400, 'A'), (450, 'B'), (500, 'A')]
    world.sound = lambda second: 90.0 if 400 <= second < 500.2 else 50.0  # the way to the place
    world.run(810)
    rows = [values(row) for row in world.rows()]
    assert [row[1] for row in rows] == ['1', '1', '2', '2']
    assert int(rows[2][0]) == pytest.approx(495, abs=2)
    assert rows[2][2:] == ('', '')
    assert rows[3][2:] == ('50.0', '50.0')
    assert int(rows[3][0]) - int(rows[2][0]) == 300
    page = world.page(460)
    assert 'Lieu 2' in page
    assert 'Pause 7 min' in page


def test_place_comes_back_after_a_reboot(world) -> None:
    Disk.put(HEADER, '0;0;3;;', '300;0;3;61.2;70.1')
    world.run(360)
    rows = world.rows()[2:]
    assert rows[0] == '301;1;3;;'
    assert rows[1] == '601;1;3;60.0;60.0'
    before = [texts for at, texts in world.pages if texts[0] == 'Lieu 3']
    assert before[0][3].startswith('Reprise : ')
    assert before[0][4] == 'A : attendre'


def test_b_during_the_countdown_resumes_alone_in_the_next_place(world) -> None:
    # The board was unplugged to be moved, even if B was pressed in pause before.
    Disk.put(HEADER, '0;0;1;;', '300;0;1;61.2;70.1')
    world.events = [(12, 'B')]
    world.run(360)
    assert world.rows()[2:] == ['301;1;2;;', '601;1;2;60.0;60.0']


def test_a_during_the_countdown_waits_for_a_second_a(world) -> None:
    Disk.put(HEADER, '0;0;1;;', '300;0;1;61.2;70.1')
    world.events = [(12, 'A'), (100, 'B'), (200, 'A')]
    world.run(210)
    assert world.rows()[2:] == ['301;1;2;;']  # nothing was written alone in place 1


def test_level_of_a_small_part_of_the_period_is_not_written(world) -> None:
    world.events = [(5, 'A')]
    world.mute = lambda second: 10 <= second < 290  # about 20 s heard out of 300
    world.run(620)
    rows = [values(row) for row in world.rows()]
    assert rows[1] == ('300', '1', '', '')
    assert rows[2] == ('600', '1', '60.0', '60.0')


def test_level_of_most_of_the_period_is_written(world) -> None:
    world.events = [(5, 'A')]
    world.mute = lambda second: 100 <= second < 200
    world.run(320)
    assert values(world.rows()[1])[2:] == ('60.0', '60.0')


def test_slow_writes_do_not_empty_the_short_periods(world) -> None:
    SlowUsbFile.write_ms = 2000  # the longest measured below 8,000 bytes is 1.7 s
    world.events = [(5, 'A')]
    world.run(100, period_s=10)
    rows = [values(row) for row in world.rows()]
    assert len(rows) > 5
    assert all(row[2:] == ('60.0', '60.0') for row in rows[1:])


def test_no_window_gives_empty_cells(world) -> None:
    world.events = [(5, 'A')]
    world.mute = lambda second: 300 <= second < 700
    world.run(1230)
    rows = [values(row) for row in world.rows()]
    assert rows[2] == ('600', '1', '', '')
    assert rows[4] == ('1200', '1', '60.0', '60.0')  # it is heard again


def test_silent_microphone_is_told_on_the_screen(world) -> None:
    world.mute = lambda second: True
    world.events = [(30, 'A')]
    world.run(50)
    for second in (20, 45):
        assert world.page(second)[0:3] == ['Lieu 1', '--', 'micro muet']
    assert 'A : démarrer' in world.page(20)


def test_microphone_that_stops_is_told_then_heard_again(world) -> None:
    world.events = [(5, 'A')]
    world.mute = lambda second: 50 <= second < 100
    world.run(120)
    assert world.page(49)[1:3] == ['60', 'dB']
    assert world.page(60)[1:3] == ['--', 'micro muet']
    assert world.page(110)[1:3] == ['60', 'dB']


def test_microphone_silent_at_the_start_is_tried_again(world) -> None:
    world.events = [(5, 'A')]
    world.mute = lambda second: second < 60
    world.run(320)
    assert world.page(55)[1:3] == ['--', 'micro muet']
    assert world.page(70)[1:3] == ['60', 'dB']
    assert values(world.rows()[1])[2:] == ('60.0', '60.0')


def test_a_slow_write_does_not_look_like_a_silent_microphone(world) -> None:
    SlowUsbFile.write_ms = 6000
    world.events = [(5, 'A')]
    world.run(100, period_s=10)
    assert not [texts for _, texts in world.pages if 'micro muet' in texts]


def test_screen_shows_the_time_and_the_waiting_lines(world) -> None:
    world.events = [(5, 'A'), (80, 'A')]
    world.at = [(20, lambda: setattr(Disk, 'fail_after', 0))]
    world.run(85, period_s=10)
    assert '12 s' in world.page(17.5) or '11 s' in world.page(17.5)
    assert world.page(28)[4] == '1 en attente'
    page = world.page(84)
    assert page[3].startswith('Pause 1 min')
    assert page[4].endswith(' en attente')


def test_lost_lines_are_told_once_nothing_waits(world) -> None:
    world.events = [(5, 'A')]
    world.at = [
        (20, lambda: setattr(Disk, 'fail_after', 0)),
        (160, lambda: setattr(Disk, 'fail_after', None)),
    ]
    world.run(300, period_s=10)
    assert world.page(299)[4].endswith((' perdue', ' perdues'))


def test_absent_disk_is_told_all_the_time(world) -> None:
    Disk.disk = False
    world.events = [(60, 'A')]
    world.run(400)
    assert 'Non enregistré' in world.page(50)
    assert 'Non enregistré' in world.page(200)
    assert Disk.data == ''


def test_full_file_keeps_its_message(world) -> None:
    Disk.put(HEADER, *(f'{n * 300};0;1;60.0;60.0' for n in range(750)))
    world.run(15000)
    assert len(Disk.data) <= 16000
    assert world.pages[-1][1][0] == 'Fichier plein'
    titles = [texts[0] for _, texts in world.pages]
    assert set(titles[titles.index('Fichier plein') :]) == {'Fichier plein'}


def test_the_microphone_is_stopped_at_the_end(world) -> None:
    world.run(5)
    assert world.mic_ends == 1
