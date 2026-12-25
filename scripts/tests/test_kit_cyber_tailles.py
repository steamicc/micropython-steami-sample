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

import random
import re
import runpy
import sys
import textwrap
import threading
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
    (3, 'demande_solde', 'abcdef', 'AAAA'),
    (3, 'reponse_solde', 'mille trois cents quarante quatre', 'BBBB'),
    (3, 'demande_solde', 'mnopqr', 'AAAA'),
    (3, 'ghpdqgh_vrogh', 'pqrstu', 'AAAA'),  # demande_solde / mnopqr, Caesar shift 3
    (3, 'ghpdqgh_vrogh', 'defghi', 'AAAA'),
    (3, 'ghpdqgh_vrogh', 'inconnu', 'AAAA'),
]


class Stop(BaseException):
    """The scripted run is over (a BaseException: a program's `except Exception` or bare
    `except:` in its loop must not swallow it)."""


class Rig:
    """The calls of one run: what was sent, shown and scrolled, and the count of turns."""

    def __init__(self, incoming=INCOMING, repeat=True):
        # `incoming` holds messages, or functions of the Rig that return a message once it can
        # be built (None until then, for a reply that depends on what the program sent).
        self.incoming = list(incoming)
        self.repeat = repeat  # False: each message is heard once, in order
        self.calls = 0
        self.receives = 0
        self.sent = []  # (text of the call, length of the body in bytes)
        self.scrolled = []
        self.sleeps = []
        self.texts = []  # texts written at the center of the screen
        self.events = []  # 'face:<expression>' and 'show', in the order of the calls
        self.groups = []
        self.servo = []  # duty_u16 values written to the servo on P10
        self.pressed = {'A': 0, 'B': 0}
        self.over = threading.Event()
        self.error = None

    def tick(self):
        self.calls += 1
        if self.calls > MAX_CALLS:
            if self.over.is_set():
                # The program swallowed Stop (a bare `except:` catches even a BaseException):
                # park this thread for good, the test has already moved on.
                threading.Event().wait()
            self.over.set()
            raise Stop


def body_length(name, value):
    """The length of the body of send_value(name, value), as body_of of the library."""
    if isinstance(value, bool):  # the library sends True as 1
        value = int(value)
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
            # One message every 5th receive(), so that a program that sends has turns without any
            # (counted on receive(), not on all the calls: a loop of two calls would never hit).
            rig.receives += 1
            if rig.receives % 5 == 0 and rig.incoming:
                entry = rig.incoming.pop(0)
                message = entry(rig) if callable(entry) else entry
                if message is None:
                    rig.incoming.insert(0, entry)
                elif rig.repeat:
                    rig.incoming.append(entry)
                return message
            return None

    class Screen:
        """The steami_screen API of v0.70.0 (signatures included); anything else raises."""

        width = height = 128
        center = (64, 64)
        radius = 64

        def begin(self):
            return True

        def text_height(self, scale=1):
            return 8 * scale

        def text_width(self, text, scale=1):
            return 8 * scale * len(text)

        def title(self, text, color=None):
            rig.events.append(f'title:{text}')

        def subtitle(self, *lines, color=None):
            pass

        def value(self, val, unit=None, at='CENTER', label=None, color=None, scale=2, y_offset=0):
            pass

        def bar(self, val, max_val=100, y_offset=0, color=None):
            pass

        def gauge(self, val, min_val=0, max_val=100, color=None, arc_width=None):
            pass

        def graph(self, data, min_val=0, max_val=100, color=None):
            pass

        def menu(self, items, selected=0, color=None):
            pass

        def compass(self, heading, color=None):
            pass

        def watch(self, hours, minutes, seconds=0, color=None):
            pass

        def face(self, expression, compact=False, color=None):
            rig.events.append(f'face:{expression}')

        def text(self, text, at='CENTER', color=None, scale=1):
            rig.texts.append(text)

        def scroll(self, text, delay_ms=80, color=None):
            rig.scrolled.append(text)

        def line(self, x1, y1, x2, y2, color=None):
            pass

        def circle(self, x, y, r, color=None, fill=False):
            pass

        def rect(self, x, y, w, h, color=None, fill=False):
            pass

        def triangle(self, x0, y0, x1, y1, x2, y2, color=None, fill=False):
            pass

        def arc(self, cx, cy, r, start_deg, sweep_deg, color=None, width=1):
            pass

        def pixel(self, x, y, color=None):
            pass

        def clear(self, color=None):
            pass

        def show(self):
            rig.events.append('show')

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

    def key_from_text(text):
        """The key reader of steami (keys.py): '(n, e)', '[n, e]', 'n, e' or 'n e'; nothing is run."""
        source = text.strip() if isinstance(text, str) else None
        if source is None:
            raise ValueError("a key is a text such as '(n, e)'")
        if source[:1] + source[-1:] in ('()', '[]'):
            source = source[1:-1]
        parts = source.replace(',', ' ').split()
        if len(parts) != 2 or not all(part.isdigit() and part.isascii() for part in parts):
            raise ValueError(f"a key is two integers, such as '(n, e)': {text!r}")
        return int(parts[0]), int(parts[1])

    module = types.ModuleType('steami')
    module.key_from_text = key_from_text
    module.Radio = Radio
    module.Screen = Screen
    module.Buttons = Buttons
    return module


def fake_machine(rig):
    """A `machine` module with the Pin and the PWM of the servo on P10."""

    class Pin:
        def __init__(self, name, *args):
            self.name = name

    class PWM:
        def __init__(self, pin, freq=0, duty_u16=0):
            assert pin.name == 'P10', pin.name
            assert freq == 50, freq

        def duty_u16(self, value=None):
            if value is not None:
                rig.servo.append(value)

    module = types.ModuleType('machine')
    module.Pin = Pin
    module.PWM = PWM
    return module


def fake_time(rig, name):
    module = types.ModuleType(name)

    def sleep_ms(ms):
        rig.sleeps.append(ms)
        rig.tick()

    module.sleep_ms = sleep_ms
    module.sleep = lambda seconds: sleep_ms(int(seconds * 1000))
    module.ticks_ms = lambda: rig.calls * 50
    module.ticks_diff = lambda a, b: a - b
    return module


def run(path, incoming=INCOMING, repeat=True, seed=None):
    """Run the program at `path` until the end of the script; the Rig of the run.

    `repeat=False` plays each message once. `seed` seeds `random` first: a program draws its
    keys at the start, so the same seed gives it the same keys again.
    """
    rig = Rig(incoming, repeat)
    if seed is not None:
        random.seed(seed)
    fakes = {
        'steami': fake_steami(rig),
        'machine': fake_machine(rig),
        'time': fake_time(rig, 'time'),
        'utime': fake_time(rig, 'utime'),
    }
    saved = {name: sys.modules.get(name) for name in fakes}
    sys.modules.update(fakes)

    def target():
        try:
            runpy.run_path(str(path), run_name='__main__')
        except Stop:
            pass
        except BaseException as error:  # reported to the test below
            rig.error = error
        finally:
            rig.over.set()

    # A thread, so that a program that swallows Stop and loops on cannot hang the test.
    thread = threading.Thread(target=target, daemon=True)
    thread.start()
    if not rig.over.wait(timeout=30):
        raise AssertionError(f'{path}: the program did not stop')
    thread.join(timeout=0.2)
    for name, module in saved.items():
        if module is None:
            sys.modules.pop(name, None)
        else:
            sys.modules[name] = module
    if rig.error is not None:
        raise rig.error
    return rig


def folders():
    return sorted(
        p for p in KIT.iterdir() if p.is_dir() and p.name != '__pycache__' and p.name != 'ecouteur'
    )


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


def caesar(text, shift):
    """The caesar block of the editor: the letters move by `shift`, the rest stays."""
    out = ''
    for c in text:
        if c.isalpha():
            base = ord('A') if c.isupper() else ord('a')
            c = chr((ord(c) - base + shift) % 26 + base)
        out += c
    return out


def named(name, value, sender='AAAA'):
    """A message of the radio with a name, as Radio.receive() gives it."""
    return (3, name, value, sender)


def sent_values(rig):
    return [what for what, _size in rig.sent if isinstance(what, tuple)]


CH4_SERVER_IN = [
    named('demande_solde', 'abcdef'),
    named('demande_solde', 'mnopqr'),
    named('demande_solde', 'inconnu'),
]


@pytest.mark.parametrize('program', PROGRAMS)
@pytest.mark.parametrize('folder', ['ch04-serveur'])
def test_ch04_server_answers_the_balance_or_minus_999(folder, program):
    rig = run(KIT / folder / program, CH4_SERVER_IN)
    values = sent_values(rig)
    assert ('reponse_solde', 'cent vingt cinq') in values
    assert ('reponse_solde', 'mille trois cents quarante quatre') in values
    assert ('reponse_solde', -999) in values
    assert len(set(values)) == 3


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch04_client_asks_with_its_identifier_and_scrolls_the_answer(program):
    rig = run(
        KIT / 'ch04-client' / program,
        [named('reponse_solde', 'quarante six'), named('autre', 'x')],
    )
    assert ('demande_solde', 'abcdef') in sent_values(rig)
    assert set(rig.scrolled) == {'quarante six'}


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch05_eavesdropper_prints_everything_and_scrolls_identifier_and_balance(program, capsys):
    incoming = [named('demande_solde', 'ghijkl'), named('reponse_solde', 'quarante six', 'BBBB')]
    rig = run(KIT / 'ch05-malveillante' / program, incoming)
    assert not rig.sent
    assert set(rig.scrolled) == {'ghijkl : quarante six'}
    lines = capsys.readouterr().out.splitlines()
    assert 'demande_solde : ghijkl' in lines
    assert 'reponse_solde : quarante six' in lines
    assert 'ghijkl : quarante six' in lines


@pytest.mark.parametrize('program', PROGRAMS)
@pytest.mark.parametrize('folder', ['ch06-serveur'])
def test_ch06_server_deciphers_the_request_and_enciphers_the_answer(folder, program):
    incoming = [
        named(caesar('demande_solde', 3), caesar('abcdef', 3)),
        named(caesar('demande_solde', 3), caesar('mnopqr', 3)),
        named(caesar('demande_solde', 3), caesar('inconnu', 3)),
        named('demande_solde', 'abcdef'),  # in clear: not understood, no answer
    ]
    rig = run(KIT / folder / program, incoming)
    values = sent_values(rig)
    assert (caesar('reponse_solde', 3), caesar('mille trois cents quarante quatre', 3)) in values
    assert (caesar('reponse_solde', 3), caesar('cent vingt cinq', 3)) in values
    assert (caesar('reponse_solde', 3), caesar('erreur', 3)) in values
    assert len(set(values)) == 3


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch06_client_enciphers_the_request_and_deciphers_the_answer(program):
    incoming = [
        named(caesar('reponse_solde', 3), caesar('cent vingt cinq', 3)),
        named('reponse_solde', 'en clair'),
    ]
    rig = run(KIT / 'ch06-client' / program, incoming)
    assert (caesar('demande_solde', 3), caesar('abcdef', 3)) in sent_values(rig)
    assert set(sent_values(rig)) == {(caesar('demande_solde', 3), caesar('abcdef', 3))}
    assert 'cent vingt cinq' in rig.scrolled
    assert 'en clair' not in rig.scrolled


@pytest.mark.parametrize('program', PROGRAMS)
@pytest.mark.parametrize('folder', ['ch06-client-depart', 'ch06-serveur-depart'])
def test_ch06_starters_are_the_chapter_4_programs(folder, program):
    chapter4 = folder.replace('ch06', 'ch04').replace('-depart', '')
    body = lambda path: path.read_text(encoding='utf-8').split('"""', 2)[2]  # noqa: E731
    assert body(KIT / folder / program) == body(KIT / chapter4 / program)


def program(tmp_path, source):
    path = tmp_path / 'main.py'
    path.write_text(textwrap.dedent(source), encoding='utf-8')
    return path


def oversized(rig):
    return [(what, size) for what, size in rig.sent if size > MAX_BODY]


def test_send_of_129_bytes_is_caught_and_128_passes(tmp_path):
    for text, expected in (('x' * 129, True), ('x' * 128, False), ('é' * 65, True)):
        path = program(
            tmp_path,
            f"""
            from steami import Radio
            from time import sleep_ms
            radio = Radio()
            while True:
                radio.send({text!r})
                sleep_ms(1)
            """,
        )
        assert bool(oversized(run(path))) is expected, text[:3]


def test_send_value_name_nul_value_over_128_is_caught(tmp_path):
    # 10 + 1 + 117 = 128 passes, 10 + 1 + 118 = 129 fails.
    for size, expected in ((117, False), (118, True)):
        path = program(
            tmp_path,
            f"""
            from steami import Radio
            from time import sleep_ms
            radio = Radio()
            while True:
                radio.send_value('n' * 10, 'v' * {size})
                sleep_ms(1)
            """,
        )
        assert bool(oversized(run(path))) is expected, size


def test_body_length_of_a_bool_is_the_int():
    assert body_length('ab', True) == 2 + 1 + 1
    assert body_length('ab', False) == 2 + 1 + 1


def test_a_bare_except_does_not_swallow_the_end_of_the_run(tmp_path):
    path = program(
        tmp_path,
        """
        from steami import Radio
        from time import sleep_ms
        radio = Radio()
        while True:
            try:
                radio.receive()
                sleep_ms(1)
            except:
                pass
        """,
    )
    assert run(path).calls > MAX_CALLS


def test_the_fake_screen_refuses_unknown_methods(tmp_path):
    path = program(
        tmp_path,
        """
        from steami import Screen
        Screen().no_such_method()
        """,
    )
    with pytest.raises(AttributeError):
        run(path)


def duty(angle):
    """The duty_u16 the servo block writes for an angle of -90 to 90."""
    return int((1550 + min(max(angle, -90), 90) * 950 / 90) * 65535 / 20000)


def sent_texts(rig):
    return [what for what, _size in rig.sent if isinstance(what, str)]


def text(value):
    """A plain text message (kind 0), as Radio.receive() gives it."""
    return (0, None, value, 'AAAA')


HASH_PASSWORD = '77323989'
HASH_WRONG = '74364386'
DICTIONARY = (
    '123456 123456789 12345 000000 azerty qwerty motdepasse password bonjour soleil doudou '
    'chocolat camille julien football rugby marseille paris toulouse starwars dragon love '
    'iloveyou bienvenue maison ordinateur toto titi tata abc123 123abc papa maman bebe chien '
    'chat lapin voiture voiture123 argent argent123 argent2024 soleil123 coucou coucou123 '
    'password1 motdepasse1 azerty123 azertyuiop 1q2w3e4r'
).split()


@pytest.mark.parametrize('program', PROGRAMS)
@pytest.mark.parametrize(
    'folder, secret',
    [('ch07-coffre-fort', 'password'), ('ch09-coffre-fort', HASH_PASSWORD)],
)
def test_safe_opens_only_with_the_right_secret(folder, secret, program):
    # Starts closed and shows it, ignores a wrong text and a value, opens on the right text.
    closed = run(KIT / folder / program, [text('autre'), named('password', 'x')])
    assert set(closed.servo) == {duty(-90)}
    assert 'ouvert' not in closed.texts and closed.texts[0] == 'fermé'
    opened = run(KIT / folder / program, [text('autre'), text(secret)])
    assert opened.servo[0] == duty(-90) and set(opened.servo[1:]) == {duty(0)}
    assert opened.texts[0] == 'fermé' and 'ouvert' in opened.texts
    assert not opened.sent


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch09_safe_stays_closed_for_the_clear_password(program):
    rig = run(KIT / 'ch09-coffre-fort' / program, [text('password'), text(HASH_WRONG)])
    assert set(rig.servo) == {duty(-90)}


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch09_safe_starter_has_no_hash_yet_and_stays_closed(program):
    rig = run(KIT / 'ch09-coffre-fort-depart' / program, [text(HASH_PASSWORD), text('password')])
    assert set(rig.servo) == {duty(-90)}


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch09_an_empty_text_opens_the_starter_only(program):
    # The empty hash of the starter equals an empty text: its docstring says so.
    starter = run(KIT / 'ch09-coffre-fort-depart' / program, [text('')])
    assert starter.servo[0] == duty(-90) and set(starter.servo[1:]) == {duty(0)}
    finished = run(KIT / 'ch09-coffre-fort' / program, [text('')])
    assert set(finished.servo) == {duty(-90)}


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch07_sender_sends_the_password_and_another_text(program):
    rig = run(KIT / 'ch07-emettrice' / program, [])
    assert set(sent_texts(rig)) == {'password', 'NIMPORTE QUOI'}


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch08_attacker_sends_the_50_words_in_order_then_stops(program):
    rig = run(KIT / 'ch08-attaquante' / program, [])
    assert sent_texts(rig) == DICTIONARY
    assert len(DICTIONARY) == 50
    assert rig.sleeps == [50] * 50  # the pause between two words
    assert rig.texts == ['terminé']


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch09_sender_sends_the_hashes_of_the_two_texts(program):
    rig = run(KIT / 'ch09-emettrice' / program, [])
    assert set(sent_texts(rig)) == {HASH_PASSWORD, HASH_WRONG}


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch09_sender_starter_still_sends_the_clear_texts(program):
    rig = run(KIT / 'ch09-emettrice-depart' / program, [])
    assert set(sent_texts(rig)) == {'password', 'NIMPORTE QUOI'}


def test_the_hash_of_the_booklet():
    def simple_hash(message):
        h = 12345678
        for c in message:
            h = (h + ord(c)) * 37 % 100000000
        return str(h).zfill(8)

    assert simple_hash('password') == HASH_PASSWORD
    assert simple_hash('NIMPORTE QUOI') == HASH_WRONG


INJECTION = "1+1\nsteami_screen.face('skull')\nsteami_screen.show()"
CH10_CLIENTS = ('ch10-client', 'ch11-malveillante-depart')
CH10_SERVERS = ('ch10-serveur', 'ch12-serveur-depart')


def skull_drawn(rig):
    """True when the screen was given face('skull') and then show()."""
    return 'face:skull' in rig.events and 'show' in rig.events[rig.events.index('face:skull') :]


@pytest.mark.parametrize('program', PROGRAMS)
@pytest.mark.parametrize('folder', CH10_CLIENTS)
def test_ch10_client_asks_the_calculation_and_scrolls_the_result(folder, program):
    incoming = [named('RESULTAT', 27), named('autre', 'x'), text('texte')]
    rig = run(KIT / folder / program, incoming)
    assert set(sent_values(rig)) == {('CALCUL', '3*(2+7)')}
    # Asked at the start, before any button: the first call of the program sends.
    assert rig.sent[0][0] == ('CALCUL', '3*(2+7)')
    assert len(rig.sent) >= 2  # and again at each press of A
    assert set(rig.scrolled) == {'27'}


@pytest.mark.parametrize('program', PROGRAMS)
@pytest.mark.parametrize('folder', CH10_SERVERS)
def test_ch10_server_executes_the_expression_and_replies(folder, program):
    incoming = [
        named('CALCUL', '3*(2+7)'),
        named('CALCUL', '5/2'),
        named('CALCUL', '2+'),
        named('CALCUL', 'inconnu'),
        named('CALCUL', '1/0'),
        named('autre', '1+1'),
    ]
    rig = run(KIT / folder / program, incoming)
    assert set(sent_values(rig)) == {('RESULTAT', 27), ('RESULTAT', 2.5), ('RESULTAT', 'erreur')}
    assert not rig.scrolled


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch10_server_does_not_answer_without_a_request(program):
    rig = run(KIT / 'ch10-serveur' / program, [named('autre', '1+1'), text('3*(2+7)')])
    assert not rig.sent


def malicious_calculation(program):
    """The value of the CALCUL that the malicious board of chapter 11 sends."""
    rig = run(KIT / 'ch11-malveillante' / program, [])
    values = sent_values(rig)
    assert {name for name, _value in values} == {'CALCUL'}
    assert len({value for _name, value in values}) == 1
    return values[0][1]


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch11_malicious_board_sends_the_injected_text(program):
    assert malicious_calculation(program) == INJECTION
    rig = run(KIT / 'ch11-malveillante' / program, [named('RESULTAT', 2)])
    assert rig.sent[0][0] == ('CALCUL', INJECTION)  # at the start
    assert len(rig.sent) >= 2  # and at each press of A
    assert set(rig.scrolled) == {'2'}
    assert not skull_drawn(rig)  # the skull appears on the server, not on this board


@pytest.mark.parametrize('program', PROGRAMS)
@pytest.mark.parametrize('folder', CH10_SERVERS)
def test_ch11_injection_draws_the_skull_on_the_ch10_server(folder, program):
    injection = malicious_calculation(program)
    rig = run(KIT / folder / program, [named('CALCUL', injection)])
    assert skull_drawn(rig)
    assert set(sent_values(rig)) == {('RESULTAT', 2)}


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch10_server_draws_no_skull_for_a_plain_calculation(program):
    rig = run(KIT / 'ch10-serveur' / program, [named('CALCUL', '3*(2+7)')])
    assert not skull_drawn(rig)


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch12_server_rejects_the_injection_and_accepts_a_calculation(program):
    injection = malicious_calculation(program)
    rig = run(KIT / 'ch12-serveur' / program, [named('CALCUL', injection)])
    assert not skull_drawn(rig)
    assert set(sent_values(rig)) == {('RESULTAT', 'erreur')}
    rig = run(KIT / 'ch12-serveur' / program, [named('CALCUL', '3*(2+7)'), named('CALCUL', '5/2')])
    assert not skull_drawn(rig)
    assert set(sent_values(rig)) == {('RESULTAT', 27), ('RESULTAT', 2.5)}


@pytest.mark.parametrize('program', PROGRAMS)
@pytest.mark.parametrize(
    'calcul',
    ["steami_screen.face('skull')", '1+1\nsteami_screen.show()', '1 + 1', '1+a', 'abc'],
)
def test_ch12_server_refuses_any_character_outside_the_filter(calcul, program):
    rig = run(KIT / 'ch12-serveur' / program, [named('CALCUL', calcul)])
    assert not skull_drawn(rig)
    assert set(sent_values(rig)) == {('RESULTAT', 'erreur')}


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch12_server_ignores_other_requests_and_survives_a_bad_calculation(program):
    incoming = [named('autre', '3*(2+7)'), named('CALCUL', '2+'), named('CALCUL', '(1+2)*3')]
    rig = run(KIT / 'ch12-serveur' / program, incoming)
    assert set(sent_values(rig)) == {('RESULTAT', 'erreur'), ('RESULTAT', 9)}


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch12_starter_still_runs_the_injection(program):
    rig = run(KIT / 'ch12-serveur-depart' / program, [named('CALCUL', INJECTION)])
    assert skull_drawn(rig)


@pytest.mark.parametrize('program', PROGRAMS)
@pytest.mark.parametrize(
    'folder, chapter10, replaced',
    [
        ('ch11-malveillante-depart', 'ch10-client', ("title('Malveillante')", "title('Client')")),
        ('ch12-serveur-depart', 'ch10-serveur', None),
    ],
)
def test_ch11_and_ch12_starters_are_the_chapter_10_programs(folder, chapter10, replaced, program):
    body = lambda path: path.read_text(encoding='utf-8').split('"""', 2)[2]  # noqa: E731
    starter = body(KIT / folder / program)
    if replaced:
        starter = starter.replace(*replaced)
    assert starter == body(KIT / chapter10 / program)


# ---------------------------------------------------------------------------------------------
# Chapters 13 to 15: RSA keys, encrypted messages, certificates.


def parse_key(text):
    """A public or private key written as '(n, e)' or 'n e'."""
    numbers = [int(part) for part in text.strip('()[] ').replace(',', ' ').split()]
    assert len(numbers) == 2, text
    return tuple(numbers)


def private_key(public):
    """The private key (n, d) of a public key (n, e): n is small enough to factor here."""
    n, e = public
    p = next(i for i in range(2, n) if n % i == 0)
    q = n // p
    assert 128 <= p <= 255 and 128 <= q <= 255 and p != q, (n, p, q)  # two 8-bit primes
    return n, pow(e, -1, (p - 1) * (q - 1))


def rsa(text, key):
    """The RSA blocks: one number per character, separated by spaces."""
    n, exponent = key
    return ' '.join(str(pow(ord(c), exponent, n)) for c in text)


def unrsa(text, key):
    n, exponent = key
    return ''.join(chr(pow(int(number), exponent, n)) for number in text.split())


def sent_named(rig, name):
    return [value for sent_name, value in sent_values(rig) if sent_name == name]


def ciphered(rig):
    """The (name, value) of every message that is not one of the plain requests."""
    plain = {'CLE', 'CCERTIFICAT', 'SCERTIFICAT', 'CVALIDER', 'SVALIDER'}
    return [(name, value) for name, value in sent_values(rig) if name not in plain]


def only_numbers(*texts):
    return all(re.fullmatch(r'[0-9]+( [0-9]+)*', str(t)) for t in texts)


def source_without_docstring(folder, program):
    return (KIT / folder / program).read_text(encoding='utf-8').split('"""', 2)[2]


@pytest.mark.parametrize('program', PROGRAMS)
@pytest.mark.parametrize('folder', sorted(p.name for p in KIT.glob('ch1[345]-*')))
def test_ch13_to_15_never_run_received_text(folder, program):
    assert not re.search(r'\bexec\(', source_without_docstring(folder, program))


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch13_key_exchange_client_sends_its_key_and_shows_the_server_key(program):
    rig = run(KIT / 'ch13-client-cles' / program, [named('CLE', '(50429, 65537)')], False, seed=1)
    assert rig.sent[0][0][0] == 'CLE'
    own = parse_key(rig.sent[0][0][1])
    private_key(own)  # two 8-bit primes
    assert len(sent_values(rig)) == 1  # the client only asks once
    assert rig.scrolled == ['cle serveur recue : (50429, 65537)']


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch13_key_exchange_server_answers_a_key_with_its_own(program):
    rig = run(KIT / 'ch13-serveur-cles' / program, [named('CLE', '(3233, 17)')], False, seed=2)
    assert len(rig.sent) == 1  # nothing at the start, one answer
    own = parse_key(sent_named(rig, 'CLE')[0])
    private_key(own)
    assert rig.scrolled == ['cle client recue : (3233, 17)']
    silent = run(KIT / 'ch13-serveur-cles' / program, [text('CLE'), named('autre', 'x')], False)
    assert not silent.sent


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch13_key_exchange_between_the_two_real_programs(program):
    server = run(KIT / 'ch13-serveur-cles' / program, [named('CLE', '(3233, 17)')], False, seed=5)
    server_key = sent_named(server, 'CLE')[0]
    client = run(KIT / 'ch13-client-cles' / program, [named('CLE', server_key)], False, seed=6)
    client_key = sent_named(client, 'CLE')[0]
    answer = run(KIT / 'ch13-serveur-cles' / program, [named('CLE', client_key)], False, seed=5)
    assert sent_named(answer, 'CLE') == [server_key]  # same seed, same keys
    assert answer.scrolled == [f'cle client recue : {parse_key(client_key)}']
    assert client.scrolled == [f'cle serveur recue : {parse_key(server_key)}']


def with_password(tmp_path, folder, program, password):
    source = (KIT / folder / program).read_text(encoding='utf-8')
    assert "'saucisse'" in source
    path = tmp_path / folder / program
    path.parent.mkdir(exist_ok=True)
    path.write_text(source.replace("'saucisse'", repr(password)), encoding='utf-8')
    return path


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch13_message_encrypted_by_the_client_is_decrypted_by_the_server(
    program, tmp_path, capsys
):
    password = '~' * 10  # the longest password of the cards, and the highest character codes
    server_key = parse_key(
        sent_named(
            run(KIT / 'ch13-serveur' / program, [named('CLE', '(3233, 17)')], False, seed=11),
            'CLE',
        )[0]
    )
    client = run(
        with_password(tmp_path, 'ch13-client', program, password),
        [named('CLE', str(server_key))],
        False,
        seed=12,
    )
    client_key_text = sent_named(client, 'CLE')[0]
    client_key = parse_key(client_key_text)
    requests = ciphered(client)
    assert requests, 'the client sent no encrypted request'
    server_private = private_key(server_key)
    decrypted = [
        (unrsa(name, server_private), unrsa(value, server_private)) for name, value in requests
    ]
    assert ('MDP_SET', password) in decrypted
    assert ('MDP_GET', 'a') in decrypted
    # What passes on the air is only numbers, with no trace of the request or of the password.
    for name, value in requests:
        assert only_numbers(name, value)
        assert 'MDP' not in name + value and password not in name + value
    # The real server, with the same keys, decrypts them and answers with the key of the client.
    set_message = requests[decrypted.index(('MDP_SET', password))]
    get_message = requests[decrypted.index(('MDP_GET', 'a'))]
    incoming = [named('CLE', client_key_text), named(*set_message), named(*get_message)]
    server = run(KIT / 'ch13-serveur' / program, incoming, False, seed=11)
    answers = ciphered(server)
    assert [
        (unrsa(n, private_key(client_key)), unrsa(v, private_key(client_key))) for n, v in answers
    ] == [
        ('MDP_SET', 'a'),
        ('MDP_GET', password),
    ]
    assert all(only_numbers(n, v) for n, v in answers)
    # The console of the server shows the numbers, then the clear text.
    printed = capsys.readouterr().out.splitlines()
    assert f'chiffre : {set_message[0]}' in printed and 'clair : MDP_SET' in printed
    assert 'clair : MDP_GET' in printed
    # Every message of the exchange fits in 128 bytes.
    assert not oversized(client) and not oversized(server)
    # The answers, given back to the client (same seed, same keys), are understood.
    again = run(
        with_password(tmp_path, 'ch13-client', program, password),
        [named('CLE', str(server_key))] + [named(*a) for a in answers],
        False,
        seed=12,
    )
    assert again.scrolled == ['MDP SAUVEGARDE', password]


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch13_server_returns_nothing_before_a_password_is_set(program):
    server_key = parse_key(
        sent_named(
            run(KIT / 'ch13-serveur' / program, [named('CLE', '(3233, 17)')], False, seed=11),
            'CLE',
        )[0]
    )
    client_key = (50429, 65537)
    server = run(
        KIT / 'ch13-serveur' / program,
        [named('CLE', str(client_key)), named(rsa('MDP_GET', server_key), rsa('a', server_key))],
        False,
        seed=11,
    )
    assert ciphered(server) == []


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch13_buttons_do_nothing_until_the_server_key_arrived(program):
    rig = run(KIT / 'ch13-client' / program, [], False, seed=3)
    assert len(rig.sent) == 1 and sent_values(rig)[0][0] == 'CLE'


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch13_server_ignores_what_it_cannot_decrypt(program):
    garbage = [named('abc', 'def'), named('1 2 3', 'x'), named('9999999 1', '2 3'), text('CLE')]
    rig = run(KIT / 'ch13-serveur' / program, garbage, False, seed=11)
    assert not rig.sent


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch13_starters_only_exchange_the_keys(program):
    client = run(KIT / 'ch13-client-depart' / program, [named('CLE', '(3233, 17)')], False, seed=1)
    assert [name for name, _ in sent_values(client)] == ['CLE']  # the buttons do nothing yet
    assert not client.scrolled
    server = run(
        KIT / 'ch13-serveur-depart' / program,
        [named('CLE', '(3233, 17)'), named(rsa('MDP_SET', (3233, 17)), rsa('x', (3233, 17)))],
        False,
        seed=1,
    )
    assert [name for name, _ in sent_values(server)] == ['CLE']  # the request is not understood


def starter_body(folder, program, replaced=()):
    body = source_without_docstring(folder, program)
    for old, new in replaced:
        body = body.replace(old, new)
    return body


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch14_and_ch15_starters_are_the_previous_chapter_programs(program):
    pairs = [
        ('ch14-client-depart', 'ch13-client', ()),
        ('ch14-serveur-depart', 'ch13-serveur', ()),
        (
            'ch14-malveillante-depart',
            'ch14-serveur',
            (("title('Serveur')", "title('Malveillante')"),),
        ),
        ('ch15-serveur-depart', 'ch14-serveur', ()),
    ]
    for starter, previous, replaced in pairs:
        expected = starter_body(previous, program, replaced)
        if starter == 'ch14-malveillante-depart':
            # The starter has neither the 10 sends nor the scroll of the password.
            expected = starter_body('ch14-serveur', program, replaced)
        assert starter_body(starter, program) == expected, starter
    # The client of chapter 15 starts from chapter 14's, plus the key of the CA written in the code.
    client = [
        line
        for line in starter_body('ch15-client-depart', program).splitlines()
        if not line.lower().startswith('cle_ca =')
    ]
    assert '\n'.join(client) == starter_body('ch14-client', program).rstrip('\n')
    assert any(
        line.lower().startswith('cle_ca = ')
        for line in starter_body('ch15-client-depart', program).splitlines()
    )


def certificate_of(program, folder, seed):
    """The SCERTIFICAT answers of a ch. 14 server or malicious board to a request."""
    rig = run(KIT / folder / program, [named('CCERTIFICAT', '(3233, 17)')], False, seed=seed)
    return rig, sent_named(rig, 'SCERTIFICAT')


def the_certificate(program, folder, seed):
    """The one certificate that this board (with this seed) sends, whatever the request."""
    return sorted(set(certificate_of(program, folder, seed)[1]))[0]


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch14_server_and_malicious_board_send_a_flat_text_certificate(program):
    for folder, seed in (('ch14-serveur', 21), ('ch14-malveillante', 22)):
        rig, certificates = certificate_of(program, folder, seed)
        assert certificates and set(certificates) == {certificates[0]}
        assert re.fullmatch(r'SRV;[0-9]+ [0-9]+', certificates[0]), certificates[0]
        private_key(parse_key(certificates[0].split(';')[1]))  # a real 8-bit RSA key
    # Mallory sends it 10 times at the start, before any request, then answers the request.
    rig = run(KIT / 'ch14-malveillante' / program, [], False, seed=22)
    assert [name for name, _ in sent_values(rig)] == ['SCERTIFICAT'] * 10
    assert len({value for _, value in sent_values(rig)}) == 1
    # The honest server sends nothing at the start.
    assert not run(KIT / 'ch14-serveur' / program, [], False, seed=21).sent


def client_run(program, certificates, seed=23, folder='ch14-client', repeat=False):
    """The client hears the certificates in order; the rig keeps what it sends and scrolls."""
    return run(
        KIT / folder / program, [named('SCERTIFICAT', c) for c in certificates], repeat, seed=seed
    )


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch14_client_keeps_the_first_certificate_so_mallory_started_first_wins(program, tmp_path):
    bob = the_certificate(program, 'ch14-serveur', 21)
    mallory = the_certificate(program, 'ch14-malveillante', 22)
    assert bob != mallory
    bob_key, mallory_key = (parse_key(c.split(';')[1]) for c in (bob, mallory))
    for first, second, key in ((mallory, bob, mallory_key), (bob, mallory, bob_key)):
        client = client_run(program, [first, second])
        # The first certificate received is the one kept: the requests use its key.
        requests = ciphered(client)
        assert requests
        clear = [(unrsa(n, private_key(key)), unrsa(v, private_key(key))) for n, v in requests]
        assert ('CMDP_SET', 'saucisse') in clear and ('CMDP_GET', 'a') in clear
        # Every request, to the last one, uses the key of the first certificate.
        assert {name for name, _ in clear} == {'CMDP_SET', 'CMDP_GET'}
        assert all(only_numbers(n, v) for n, v in requests)
        assert not oversized(client)
    # Mallory, with the same keys, reads the password of the client and shows it on her screen;
    # the honest server cannot understand it and stays silent.
    client = client_run(program, [mallory, bob])
    client_key_text = sent_named(client, 'CCERTIFICAT')[0]
    request = next(
        m for m in ciphered(client) if unrsa(m[0], private_key(mallory_key)) == 'CMDP_SET'
    )
    heard = [named('CCERTIFICAT', client_key_text), named(*request)]
    spy = run(KIT / 'ch14-malveillante' / program, heard, False, seed=22)
    assert spy.scrolled == ['saucisse']
    assert len(ciphered(spy)) == 1  # and she answers SMDP_SET to the client like a server
    answer = ciphered(spy)[0]
    assert unrsa(answer[0], private_key(parse_key(client_key_text))) == 'SMDP_SET'
    server = run(KIT / 'ch14-serveur' / program, heard, False, seed=21)
    assert ciphered(server) == [] and not server.scrolled
    # The client takes her SMDP_SET for the one of its server.
    reply = run(
        KIT / 'ch14-client' / program,
        [named('SCERTIFICAT', mallory), named(*answer)],
        False,
        seed=23,
    )
    assert reply.scrolled == ['MDP SAUVEGARDE']


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch14_client_with_the_honest_server_gets_its_answers(program):
    bob = the_certificate(program, 'ch14-serveur', 21)
    client = client_run(program, [bob])
    client_key_text = sent_named(client, 'CCERTIFICAT')[0]
    private_server = private_key(parse_key(bob.split(';')[1]))
    set_message = next(m for m in ciphered(client) if unrsa(m[0], private_server) == 'CMDP_SET')
    get_message = next(m for m in ciphered(client) if unrsa(m[0], private_server) == 'CMDP_GET')
    heard = [named('CCERTIFICAT', client_key_text), named(*set_message), named(*get_message)]
    server = run(KIT / 'ch14-serveur' / program, heard, False, seed=21)
    key = private_key(parse_key(client_key_text))
    assert [(unrsa(n, key), unrsa(v, key)) for n, v in ciphered(server)] == [
        ('SMDP_SET', 'a'),
        ('SMDP_GET', 'saucisse'),
    ]
    back = run(
        KIT / 'ch14-client' / program,
        [named('SCERTIFICAT', bob)] + [named(*a) for a in ciphered(server)],
        False,
        seed=23,
    )
    assert back.scrolled == ['MDP SAUVEGARDE', 'saucisse']


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch14_client_buttons_do_nothing_without_a_certificate(program):
    rig = run(KIT / 'ch14-client' / program, [], False, seed=23)
    assert [name for name, _ in sent_values(rig)] == ['CCERTIFICAT']


CA_PUBLIC = (50429, 65537)
CA_PRIVATE = (50429, 46793)


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch15_ca_key_is_a_valid_pair_of_8_bit_primes(program):
    assert private_key(CA_PUBLIC) == CA_PRIVATE
    for folder in ('ch15-ca', 'ch15-client'):
        source = (KIT / folder / program).read_text(encoding='utf-8')
        assert '50429' in source and '65537' in source


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch15_ca_signs_the_identity_for_the_right_password_only(program):
    request = 'SRV;3233 17;saucisse'
    rig = run(KIT / 'ch15-ca' / program, [named('CVALIDER', request)], False)
    [answer] = sent_named(rig, 'SVALIDER')
    identity, key, signature = answer.split(';')
    assert (identity, key) == ('SRV', '3233 17')
    assert unrsa(signature, CA_PUBLIC) == 'SRV'  # the client checks it with the public key
    assert signature == rsa('SRV', CA_PRIVATE)
    assert only_numbers(signature) and len(rig.sent) == 1
    for wrong in ('SRV;3233 17;autre', 'SRV;3233 17;'):
        rig = run(KIT / 'ch15-ca' / program, [named('CVALIDER', wrong)], False)
        assert sent_named(rig, 'SVALIDER') == ['validation echouee']
    ignored = run(KIT / 'ch15-ca' / program, [named('autre', request), text(request)], False)
    assert not ignored.sent


def honest_server_chain(program, seed=31):
    """The server asks the CA, the CA signs, the server hears the answer: its certificates."""
    probe = run(KIT / 'ch15-serveur' / program, [], False, seed=seed)
    name, request = sent_values(probe)[0]
    assert name == 'CVALIDER'
    assert re.fullmatch(r'SRV;[0-9]+ [0-9]+;saucisse', request), request
    ca = run(KIT / 'ch15-ca' / program, [named('CVALIDER', request)], False)
    [signed] = sent_named(ca, 'SVALIDER')
    unsigned = request.rsplit(';', 1)[0]
    return request, unsigned, signed


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch15_server_asks_the_ca_then_serves_only_the_signed_certificate(program):
    request, unsigned, signed = honest_server_chain(program)
    assert len(request) <= MAX_BODY - len('CVALIDER') - 1
    # Before the answer of the CA, the server serves its certificate without a signature.
    early = run(
        KIT / 'ch15-serveur' / program, [named('CCERTIFICAT', '(3233, 17)')], False, seed=31
    )
    assert sent_named(early, 'SCERTIFICAT') == [unsigned]
    late = run(
        KIT / 'ch15-serveur' / program,
        [named('SVALIDER', signed), named('CCERTIFICAT', '(3233, 17)')],
        False,
        seed=31,
    )
    assert sent_named(late, 'SCERTIFICAT') == [signed]
    # A refusal of the CA changes nothing.
    refused = run(
        KIT / 'ch15-serveur' / program,
        [named('SVALIDER', 'validation echouee'), named('CCERTIFICAT', '(3233, 17)')],
        False,
        seed=31,
    )
    assert sent_named(refused, 'SCERTIFICAT') == [unsigned]


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch15_client_accepts_the_certificate_validated_by_the_ca(program):
    _request, _unsigned, signed = honest_server_chain(program)
    client = client_run(program, [signed], folder='ch15-client')
    assert client.scrolled == ['certificat serveur valide']
    server_private = private_key(parse_key(signed.split(';')[1]))
    clear = [(unrsa(n, server_private), unrsa(v, server_private)) for n, v in ciphered(client)]
    assert ('CMDP_SET', 'saucisse') in clear and ('CMDP_GET', 'a') in clear
    # The real server, with the same keys, answers it.
    client_key_text = sent_named(client, 'CCERTIFICAT')[0]
    request = next(m for m in ciphered(client) if unrsa(m[0], server_private) == 'CMDP_SET')
    server = run(
        KIT / 'ch15-serveur' / program,
        [named('SVALIDER', signed), named('CCERTIFICAT', client_key_text), named(*request)],
        False,
        seed=31,
    )
    [answer] = ciphered(server)
    client_private = private_key(parse_key(client_key_text))
    assert (unrsa(answer[0], client_private), unrsa(answer[1], client_private)) == (
        'SMDP_SET',
        'a',
    )
    assert not oversized(client) and not oversized(server)
    back = run(
        KIT / 'ch15-client' / program,
        [named('SCERTIFICAT', signed), named(*answer)],
        False,
        seed=23,
    )
    assert back.scrolled == ['certificat serveur valide', 'MDP SAUVEGARDE']


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch15_client_refuses_the_certificate_of_the_malicious_board(program):
    mallory = the_certificate(program, 'ch14-malveillante', 22)
    assert mallory.count(';') == 1  # no signature: she cannot produce one
    client = client_run(program, [mallory] * 3, folder='ch15-client')
    assert not client.scrolled  # a refusal never scrolls: it would make the card miss Bob's reply
    assert 'title:Refuse' in client.events
    # Refused: no key kept, so the buttons send nothing.
    assert [name for name, _ in sent_values(client)] == ['CCERTIFICAT']
    # The CA turned Mallory cannot sign with the CA key, which she does not have: whatever she
    # puts in the signature field is refused, without stopping the card.
    own_key = parse_key(mallory.split(';')[1])
    forged = [
        f'{mallory};{rsa("SRV", private_key(own_key))}',  # signed with her own key
        f'{mallory};{rsa("SRV", (50429, 65537))}',  # signed with the public key of the CA
        f'{mallory};{rsa("XYZ", CA_PRIVATE)}',  # a real signature of another identity
        f'{mallory};abc',
        f'{mallory};',
        f'{mallory};1 2 3',
        'SRV',
        '',
    ]
    for certificate in forged:
        refused = client_run(program, [certificate], folder='ch15-client')
        assert not refused.scrolled and 'title:Refuse' in refused.events, certificate
        assert [name for name, _ in sent_values(refused)] == ['CCERTIFICAT'], certificate


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch15_client_refuses_mallory_then_keeps_the_signed_certificate_of_the_server(program):
    _request, _unsigned, signed = honest_server_chain(program)
    mallory = the_certificate(program, 'ch14-malveillante', 22)
    server_private = private_key(parse_key(signed.split(';')[1]))
    for order, scrolls in (
        ([mallory, signed], ['certificat serveur valide']),
        ([signed, mallory], ['certificat serveur valide']),
    ):
        client = client_run(program, order, folder='ch15-client')
        assert client.scrolled == scrolls
        assert ('title:Refuse' in client.events) == (order[0] == mallory)
        clear = [unrsa(n, server_private) for n, _ in ciphered(client)]
        assert set(clear) == {
            'CMDP_SET',
            'CMDP_GET',
        }  # always the key of the server, never Mallory's


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch15_signature_covers_the_identity_only(program):
    # A known limit, as in the booklet, which the README of the kit gives as a topic for the class:
    # the signature of Bob, copied behind the key of Mallory, is accepted by the client.
    _request, _unsigned, signed = honest_server_chain(program)
    mallory = the_certificate(program, 'ch14-malveillante', 22)
    replayed = f'{mallory};{signed.split(";")[2]}'
    client = client_run(program, [replayed], folder='ch15-client')
    assert client.scrolled == ['certificat serveur valide']
    mallory_private = private_key(parse_key(mallory.split(';')[1]))
    assert ('CMDP_SET', 'saucisse') in [
        (unrsa(n, mallory_private), unrsa(v, mallory_private)) for n, v in ciphered(client)
    ]
    # The server takes any SVALIDER as its certificate, even for the key of another board.
    server = run(
        KIT / 'ch15-serveur' / program,
        [named('SVALIDER', replayed), named('CCERTIFICAT', '(3233, 17)')],
        False,
        seed=31,
    )
    assert sent_named(server, 'SCERTIFICAT') == [replayed]


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch15_starters_still_trust_the_first_certificate(program):
    mallory = the_certificate(program, 'ch14-malveillante', 22)
    client = client_run(program, [mallory], folder='ch15-client-depart')
    mallory_private = private_key(parse_key(mallory.split(';')[1]))
    assert 'CMDP_SET' in [unrsa(n, mallory_private) for n, _ in ciphered(client)]
    assert not client.scrolled


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch15_client_still_accepts_bob_after_more_than_8_refused_messages(program):
    # Mallory keeps sending while the card handles each refusal. This run only checks that no
    # refusal scrolls and that Bob is accepted at the end: the fake radio has neither the queue of
    # 8 messages nor the duration of a scroll, which is why a refusal must be quick on a board.
    _request, _unsigned, signed = honest_server_chain(program)
    mallory = the_certificate(program, 'ch14-malveillante', 22)
    client = client_run(program, [mallory] * 12 + [signed], folder='ch15-client')
    assert client.scrolled == ['certificat serveur valide']
    assert client.events.count('title:Refuse') == 12
    server_private = private_key(parse_key(signed.split(';')[1]))
    assert {unrsa(n, server_private) for n, _ in ciphered(client)} == {'CMDP_SET', 'CMDP_GET'}


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch14_and_ch15_clients_survive_a_malformed_certificate(program):
    _request, _unsigned, signed = honest_server_chain(program)
    key_part = signed.split(';')[1]
    bad = ['SRV', 'junk;x', 'SRV;x y', f'SRV;x y;{rsa("SRV", CA_PRIVATE)}', '']
    for folder in ('ch14-client', 'ch15-client'):
        for certificate in bad:
            # the good one follows: the card is still running and keeps the first valid one
            good = signed if folder == 'ch15-client' else f'SRV;{key_part}'
            client = client_run(program, [certificate, good], folder=folder)
            server_private = private_key(parse_key(key_part))
            assert {unrsa(n, server_private) for n, _ in ciphered(client)} == {
                'CMDP_SET',
                'CMDP_GET',
            }, (
                folder,
                certificate,
            )


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch15_ca_answers_validation_echouee_to_any_malformed_request(program):
    for request in (
        'SRV',
        'SRV;3233 17',
        ';;',
        'SRV;3233 17;saucisse;x',
        'SRV;3233 17;saucisse;',
        '',
    ):
        rig = run(KIT / 'ch15-ca' / program, [named('CVALIDER', request)], False)
        assert sent_named(rig, 'SVALIDER') == ['validation echouee'], request
