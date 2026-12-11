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

    def __init__(self, incoming=INCOMING):
        self.incoming = list(incoming)
        self.calls = 0
        self.receives = 0
        self.sent = []  # (text of the call, length of the body in bytes)
        self.scrolled = []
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
                message = rig.incoming.pop(0)
                rig.incoming.append(message)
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
            pass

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

    module = types.ModuleType('steami')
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
def test_ch07_sender_sends_the_password_and_another_text(program):
    rig = run(KIT / 'ch07-emettrice' / program, [])
    assert set(sent_texts(rig)) == {'password', 'NIMPORTE QUOI'}


@pytest.mark.parametrize('program', PROGRAMS)
def test_ch08_attacker_sends_the_50_words_in_order_then_stops(program):
    rig = run(KIT / 'ch08-attaquante' / program, [])
    assert sent_texts(rig) == DICTIONARY
    assert len(DICTIONARY) == 50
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
