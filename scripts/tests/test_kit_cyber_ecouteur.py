# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for the cybersecurity kit radio sniffer probe (`examples/kit-cyber/ecouteur/main.py`)."""

from __future__ import annotations

import runpy
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROBE = ROOT / 'examples' / 'kit-cyber' / 'ecouteur' / 'main.py'


class Stop(BaseException):
    """Stops the probe loop after the scripted frames have been read."""


def _run_probe(frames, *, has_sniff=True, radio_ok=True, max_sleeps=5, capsys=None):
    events = []
    titles = []
    subtitles = []
    sent = []
    sniff_calls = []
    clock = [1000]
    queue = list(frames)
    sleeps = [0]

    class FakeScreen:
        def begin(self):
            return True

        def clear(self):
            events.append('clear')

        def title(self, text):
            titles.append(text)

        def subtitle(self, *lines):
            subtitles.append(lines)

        def show(self):
            events.append('show')

    class FakeRadio:
        def begin(self):
            return radio_ok

        def name(self):
            return 'STeaMi-2C72'

        def send(self, *args, **kwargs):
            sent.append(('send', args, kwargs))

        def send_value(self, *args, **kwargs):
            sent.append(('send_value', args, kwargs))

        def advertise(self, *args, **kwargs):
            sent.append(('advertise', args, kwargs))

    if has_sniff:

        def sniff(self, on=True):
            sniff_calls.append(on)

        def receive_frame(self):
            if queue:
                item = queue.pop(0)
                if len(item) == 3:
                    clock[0] = item[2]
                    return item[0], item[1]
                return item
            return None

        FakeRadio.sniff = sniff
        FakeRadio.receive_frame = receive_frame

    fake_steami = types.ModuleType('steami')
    fake_steami.Radio = FakeRadio
    fake_steami.Screen = FakeScreen

    fake_time = types.ModuleType('time')

    def sleep_ms(ms):
        clock[0] += ms
        sleeps[0] += 1
        if sleeps[0] >= max_sleeps:
            raise Stop()

    fake_time.sleep_ms = sleep_ms
    fake_time.ticks_ms = lambda: clock[0]
    fake_time.ticks_diff = lambda a, b: a - b

    saved = {name: sys.modules.get(name) for name in ('steami', 'time')}
    sys.modules['steami'] = fake_steami
    sys.modules['time'] = fake_time
    try:
        try:
            runpy.run_path(str(PROBE), run_name='__main__')
        except Stop:
            pass
    finally:
        for name, mod in saved.items():
            if mod is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = mod

    out = capsys.readouterr().out.splitlines() if capsys is not None else []
    return {
        'out': out,
        'titles': titles,
        'subtitles': subtitles,
        'sent': sent,
        'sniff_calls': sniff_calls,
    }


def test_ecouteur_signals_old_firmware(capsys):
    res = _run_probe([], has_sniff=False, capsys=capsys)
    assert res['out'] == ['ECOUTEUR OLD_FIRMWARE']
    assert res['titles'] == ['Écouteur']
    assert res['sent'] == []


def test_ecouteur_signals_missing_radio(capsys):
    res = _run_probe([], radio_ok=False, capsys=capsys)
    assert res['out'] == ['ECOUTEUR NO_RADIO']
    assert res['sent'] == []


def test_ecouteur_sniffs_deduplicates_and_never_displays_content(capsys):
    # Two-frame message (sender 0x4CAE, msgid 7) repeated, plus a second message (msgid 8).
    f1 = bytes.fromhex('0300ae4c070200736563726574')  # "secret"
    f2 = bytes.fromhex('0300ae4c07120021')
    f3 = bytes.fromhex('0305ae4c0801006869')

    res = _run_probe(
        [
            (f1, -54, 1000),
            (f1, -56, 1200),  # duplicate frame within 10 s -> skipped
            (f2, -55, 1400),  # 2nd chunk of same message -> printed, counter stays 1
            (f3, -61, 2000),  # new message (group 5) -> printed, counter becomes 2
            (f3, -62, 13000),  # same frame after >10 s -> printed again, counter becomes 3
        ],
        capsys=capsys,
    )

    assert res['sniff_calls'] == [True]
    assert res['sent'] == []
    assert res['out'] == [
        'ECOUTEUR READY STeaMi-2C72',
        'F 0300AE4C070200736563726574 -54',
        'F 0300AE4C07120021 -55',
        'F 0305AE4C0801006869 -61',
        'F 0305AE4C0801006869 -62',
    ]
    assert res['titles'][-1] == 'Écouteur'
    assert res['subtitles'] == [
        ('STeaMi-2C72', '0 message'),
        ('STeaMi-2C72', '1 message'),
        ('STeaMi-2C72', '2 messages'),
        ('STeaMi-2C72', '3 messages'),
    ]
    # Message content is never shown on screen.
    all_screen = ' '.join(res['titles']) + ' ' + ' '.join(' '.join(s) for s in res['subtitles'])
    assert 'secret' not in all_screen
    assert 'hi' not in all_screen
