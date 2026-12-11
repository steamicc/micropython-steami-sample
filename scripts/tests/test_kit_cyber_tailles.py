# SPDX-License-Identifier: GPL-3.0-or-later
"""Run the programs of the cybersecurity kit under CPython, with a fake `steami`.

Every folder `examples/kit-cyber/<chapitre>/` holds two programs, `main.py` and
`main-vittascience.py`. Each one runs here with a fake radio, a fake screen and fake buttons:
the buttons are pressed and the messages arrive on a script, and the run stops after a bounded
number of turns of the loop. The test records the body of every `send` and `send_value` and
fails when one is longer than 128 bytes (MAX_BODY of the radio of the board), measured as the
library does: the UTF-8 text of a string, or the name, a NUL byte and the value as text.

The folders are found on disk, so a pull request that adds a chapter only adds a folder.
"""

from __future__ import annotations

import runpy
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
KIT = ROOT / 'examples' / 'kit-cyber'
PROGRAMS = ('main.py', 'main-vittascience.py')
MAX_BODY = 128
# Calls of the loop (sleeps, receive, was_pressed) after which the run is stopped.
MAX_CALLS = 400

# What the fake radio hears and which buttons are pressed, by the number of the call. The
# messages are in the form of Radio.receive(): (kind, name, value, sender), kind 0 for a text,
# 1 an int, 2 a float, 3 a text with a name.
INCOMING = [
    (0, None, 'Bonjour !', 'AAAA'),
    (1, 'demande_solde', '1025', 'BBBB'),
    (3, 'message', 'texte', 'CCCC'),
    (0, None, 'x' * 128, 'AAAA'),
]


class Stop(Exception):
    """The scripted run is over."""


class Rig:
    """The calls of one run: what was sent, shown and scrolled, and the count of turns."""

    def __init__(self, incoming=INCOMING):
        self.incoming = list(incoming)
        self.calls = 0
        self.sent = []  # (text of the call, length of the body in bytes)
        self.scrolled = []
        self.groups = []
        self.pressed = {'A': 0, 'B': 0}

    def tick(self):
        self.calls += 1
        if self.calls > MAX_CALLS:
            raise Stop


def body_length(name, value):
    """The length of the body of send_value(name, value), as body_of of the library."""
    if isinstance(value, float):
        text = '%g' % value
    else:
        text = str(value)
    return len(name.encode('utf-8')) + 1 + len(text.encode('utf-8'))


def fake_steami(rig):
    """A `steami` module with the Radio, Screen and Buttons the kit programs use."""

    class Radio:
        def begin(self):
            return True

        def name(self):
            return 'STeaMi-1234'

        def set_group(self, group):
            rig.groups.append(group)

        def listen(self, on=True):
            pass

        def show_activity(self, screen, on=True):
            pass

        def send(self, text):
            rig.sent.append((text, len(text.encode('utf-8'))))
            rig.tick()

        def send_value(self, name, value):
            rig.sent.append(((name, value), body_length(name, value)))
            rig.tick()

        def receive(self):
            rig.tick()
            # One message every 10th call, so that a program that sends has turns without any.
            if rig.calls % 10 == 0 and rig.incoming:
                message = rig.incoming.pop(0)
                rig.incoming.append(message)
                return message
            return None

    class Screen:
        width = height = 128

        def begin(self):
            return True

        def scroll(self, text, delay_ms=80, color=None):
            rig.scrolled.append(text)

        def __getattr__(self, name):
            # clear, title, subtitle, text, show, face... draw nothing here.
            return lambda *args, **kwargs: None

    class Buttons:
        def begin(self):
            return True

        def was_pressed(self, name):
            rig.tick()
            # Each button is pressed on every 7th call asking for it.
            rig.pressed[name] = rig.pressed.get(name, 0) + 1
            return rig.pressed[name] % 7 == 0

        def is_pressed(self, name):
            return self.was_pressed(name)

    module = types.ModuleType('steami')
    module.Radio = Radio
    module.Screen = Screen
    module.Buttons = Buttons
    return module


def fake_time(rig, name):
    module = types.ModuleType(name)

    def sleep_ms(ms):
        rig.tick()

    module.sleep_ms = sleep_ms
    module.sleep = lambda seconds: sleep_ms(int(seconds * 1000))
    module.ticks_ms = lambda: rig.calls * 50
    module.ticks_diff = lambda a, b: a - b
    return module


def run(path, incoming=INCOMING):
    """Run the program at `path` until the end of the script; the Rig of the run."""
    rig = Rig(incoming)
    fakes = {
        'steami': fake_steami(rig),
        'time': fake_time(rig, 'time'),
        'utime': fake_time(rig, 'utime'),
    }
    saved = {name: sys.modules.get(name) for name in fakes}
    sys.modules.update(fakes)
    try:
        runpy.run_path(str(path), run_name='__main__')
    except Stop:
        pass
    finally:
        for name, module in saved.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module
    return rig


def folders():
    return sorted(p for p in KIT.iterdir() if p.is_dir() and p.name != '__pycache__')


def test_the_kit_has_folders():
    assert folders(), 'examples/kit-cyber/ holds no chapter folder'


@pytest.mark.parametrize('folder', folders(), ids=lambda p: p.name)
def test_every_folder_has_both_programs(folder):
    for name in PROGRAMS:
        assert (folder / name).is_file(), f'{folder.name}: no {name}'


@pytest.mark.parametrize('program', PROGRAMS)
@pytest.mark.parametrize('folder', folders(), ids=lambda p: p.name)
def test_messages_fit_in_128_bytes(folder, program):
    rig = run(folder / program)
    assert rig.calls > 0, f'{folder.name}/{program}: the program did not run its loop'
    too_long = [(what, size) for what, size in rig.sent if size > MAX_BODY]
    assert not too_long, f'{folder.name}/{program}: body over {MAX_BODY} bytes: {too_long}'


@pytest.mark.parametrize('program', PROGRAMS)
@pytest.mark.parametrize('folder', folders(), ids=lambda p: p.name)
def test_the_radio_group_is_set_first_to_0(folder, program):
    rig = run(folder / program)
    assert rig.groups and rig.groups[0] == 0, f'{folder.name}/{program}: groups {rig.groups}'


def test_body_length_counts_name_nul_and_value():
    assert body_length('ab', 12) == 2 + 1 + 2
    assert body_length('é', 'ü') == 2 + 1 + 2
    assert body_length('x', 1.5) == 1 + 1 + 3


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch03_sends_bonjour_and_scrolls_what_it_receives(program):
    rig = run(KIT / 'ch03-premier-programme' / program)
    assert ('Bonjour !', len('Bonjour !')) in rig.sent
    # Only the strings (kind 0) scroll, the values do not.
    assert rig.scrolled
    assert set(rig.scrolled) == {'Bonjour !', 'x' * 128}
