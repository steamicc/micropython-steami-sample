# SPDX-License-Identifier: GPL-3.0-or-later
"""What the FizziQ example sends for the sensors of the board and for Jacdac modules."""

import struct
import sys
import time
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

EXAMPLE = Path(__file__).parents[2] / 'examples/communication/fizziq'
NAN = float('nan')
SONAR, LIGHT, MAGNET = 0x141A6B8A, 0x17DC9A1C, 0x12FE180F
TEMPERATURE, HUMIDITY = 0x1421BAC7, 0x16C810B8


def fake(name, **content):
    module = ModuleType(name)
    vars(module).update(content)
    return module


def driver(*methods):
    """A class of the jacdac library: it reads the device that the bus holds for its number."""

    class Driver:
        def __init__(self, number=0):
            self.number = number

    def reading(method):
        def read(self):
            held = BUS._holders[type(self), self.number]
            return next(d for d in BUS.plugged if d.id == held).values[method]

        return read

    for method in methods:
        setattr(Driver, method, reading(method))
    return Driver


class Bus:
    def __init__(self):
        self.reset()

    def reset(self):
        self.plugged = []
        self._holders = {}

    def poll(self):
        pass

    def devices(self):
        return sorted(self.plugged, key=lambda d: d.id)

    def plug(self, number, services, **values):
        device = SimpleNamespace(id=bytes([number] * 8), services=[0, *services], values=values)
        self.plugged.append(device)
        return device


BUS = Bus()


@pytest.fixture
def example(monkeypatch):
    BUS.reset()

    def sensor(value):
        class Sensor:
            present = True

            def begin(self):
                return self.present

            def read(self):
                return value

            strength = read

        return Sensor

    fakes = [
        fake('bluetooth', UUID=str),
        fake(
            'aioble',
            Service=lambda uuid: uuid,
            Characteristic=lambda service, uuid, **k: SimpleNamespace(uuid=uuid),
            register_services=lambda *services: None,
        ),
        fake(
            'jacdac',
            NAN=NAN,
            get_bus=lambda: BUS,
            _say=print,
            SonarSensor=driver('distance'),
            SolarSensor=driver('light_level'),
            MagnetSensor=driver('strength'),
            EnvSensor=driver('temperature', 'humidity'),
        ),
        fake(
            'steami',
            Accelerometer=sensor(1),
            Distance=sensor(250),
            Humidity=sensor(45),
            Pressure=sensor(1013),
            Temperature=sensor(21),
        ),
    ]
    for module in fakes:
        monkeypatch.setitem(sys.modules, module.__name__, module)
    monkeypatch.setattr(time, 'sleep_ms', lambda ms: None, raising=False)
    monkeypatch.setattr(time, 'ticks_ms', lambda: 1234, raising=False)
    monkeypatch.syspath_prepend(str(EXAMPLE))
    for name in ('fizziq', 'capteurs'):
        monkeypatch.delitem(sys.modules, name, raising=False)
    import capteurs
    import fizziq

    yield SimpleNamespace(capteurs=capteurs, fizziq=fizziq)
    for name in ('fizziq', 'capteurs'):
        sys.modules.pop(name, None)


def names(example, sensors):
    return [example.fizziq.nom_affiche(c.grandeur, c.canal) for c in sensors.liste]


def test_the_line_and_the_frame(example):
    fizziq = example.fizziq
    assert fizziq.ligne_usb(fizziq.TEMPERATURE, 21.04, 0, 1234) == 'FZ0:Tem:21.0:1234'
    (frame,) = fizziq.trames_ble([fizziq.bloc_ble(fizziq.DISTANCE, 250, 1, 1234)], None)
    assert struct.unpack('<BBBfI', frame) == (ord('&'), 1, 5, 250, 1234)
    assert len(frame) == 11


@pytest.mark.parametrize(
    'mtu,sizes',
    [
        (None, [11] * 7),  # nothing agreed: one measurement per notification
        (23, [11] * 7),
        (24, [21, 21, 21, 11]),
        (33, [21, 21, 21, 11]),
        (34, [31, 31, 11]),
        (185, [71]),
        (256, [71]),
    ],
)
def test_the_frames_fit_the_connection(example, mtu, sizes):
    blocks = [bytes([n] * 10) for n in range(7)]
    frames = example.fizziq.trames_ble(blocks, mtu)
    assert [len(f) for f in frames] == sizes
    assert all(len(f) <= (mtu or 23) - 3 for f in frames)
    assert b''.join(f[1:] for f in frames) == b''.join(blocks)


def test_the_measurements_of_a_round_leave_together(example):
    fizziq = example.fizziq.FizziQ()
    sent = []
    fizziq._mesures.notify = lambda connection, data: sent.append(data)
    fizziq.envoyer(example.fizziq.DISTANCE, 250)
    fizziq.expedier()
    assert sent == []  # nobody connected: nothing kept for later
    fizziq._connexion = SimpleNamespace(is_connected=lambda: True, mtu=185)
    fizziq.envoyer(example.fizziq.DISTANCE, 250)
    fizziq.envoyer(example.fizziq.TEMPERATURE, 21)
    fizziq.expedier()
    fizziq.expedier()
    assert [len(d) for d in sent] == [21]


def test_the_board_alone(example, capsys):
    sensors = example.capteurs.Capteurs()
    assert names(example, sensors) == [
        'Distance',
        'Accélération',
        'Température',
        'Humidité',
        'Pression atm',
    ]
    fizziq = example.fizziq.FizziQ()
    capsys.readouterr()
    for sensor in sensors.liste:
        fizziq.envoyer(sensor.grandeur, sensors.mesurer(sensor), sensor.canal)
    lines = capsys.readouterr().out.splitlines()
    assert lines[:2] == ['FZ0:Dis:250:1234', 'FZ0:Acc:9.8:1234']
    assert len(lines) == 5


def test_two_modules_of_a_kind_keep_the_order_of_their_ids(example):
    BUS.plug(9, [LIGHT], light_level=80)
    BUS.plug(3, [LIGHT], light_level=20)
    sensors = example.capteurs.Capteurs()
    assert names(example, sensors)[:2] == ['Analogique', 'Analogique (1)']
    assert [sensors.mesurer(c) for c in sensors.liste[:2]] == [20, 80]


def test_the_screen_tells_the_analog_modules_apart(example):
    BUS.plug(1, [LIGHT], light_level=80)
    BUS.plug(2, [MAGNET], strength=5)
    sensors = example.capteurs.Capteurs()
    assert names(example, sensors)[:2] == ['Analogique', 'Analogique (1)']
    assert [c.nom.split()[0] for c in sensors.liste[:2]] == ['lumière', 'aimant']


def test_a_module_replaces_the_sensor_of_the_board(example):
    BUS.plug(1, [TEMPERATURE, HUMIDITY], temperature=19, humidity=60)
    sensors = example.capteurs.Capteurs()
    assert sorted(names(example, sensors)) == [
        'Accélération',
        'Distance',
        'Humidité',
        'Pression atm',
        'Température',
    ]
    values = {c.grandeur[3]: sensors.mesurer(c) for c in sensors.liste}
    assert (values['Température'], values['Humidité']) == (19, 60)
    assert len(BUS._holders) == 1  # one object for both readings


def test_a_module_keeps_its_name_when_unplugged(example):
    first = BUS.plug(3, [LIGHT], light_level=20)
    sensors = example.capteurs.Capteurs()
    BUS.plugged.remove(first)
    BUS.plug(1, [LIGHT], light_level=50)
    sensors.chercher()
    assert names(example, sensors)[:2] == ['Analogique', 'Analogique (1)']
    assert [sensors.mesurer(c) for c in sensors.liste[:2]] == [None, 50]
    BUS.plugged.append(first)
    sensors.chercher()
    assert [sensors.mesurer(c) for c in sensors.liste[:2]] == [20, 50]


def test_the_seventh_module_of_a_kind_is_left_out(example):
    for number in range(7):
        BUS.plug(number + 1, [LIGHT], light_level=number)
    sensors = example.capteurs.Capteurs()
    assert [c.canal for c in sensors.liste if c.module] == [0, 1, 2, 3, 4, 5]


def test_the_sonar(example):
    device = BUS.plug(1, [SONAR], distance=50)
    sensors = example.capteurs.Capteurs()
    sonar = sensors.liste[0]
    seen = []
    for cm in (50, 90, 52, 1650, NAN):
        device.values['distance'] = cm
        seen.append(sensors.mesurer(sonar))
    assert seen == [500, 900, 520, None, None]


def test_a_missing_driver(example):
    del sys.modules['jacdac'].SolarSensor
    BUS.plug(1, [LIGHT], light_level=20)
    sensors = example.capteurs.Capteurs()
    assert sensors.pilotes_absents
    assert len(sensors.liste) == 5  # the board still measures


def test_a_board_without_the_driver_of_a_sensor(example):
    sys.modules['steami'].Temperature.present = False
    sensors = example.capteurs.Capteurs()
    assert sensors.pilotes_absents
    assert names(example, sensors) == ['Distance', 'Accélération', 'Humidité', 'Pression atm']


def test_the_messages_of_the_board_are_changed_before_the_first_one():
    # FizziQ Web takes any line with a colon for a measurement; begin() writes the first message.
    code = (EXAMPLE / 'main.py').read_text(encoding='utf-8')
    assert code.index('Steami.set_logger(') < code.index('ecran.begin()\n')


def test_the_library_writes_nothing(example, capsys):
    example.capteurs.Capteurs()
    sys.modules['jacdac']._say('Sonar sensor', 'not on the Jacdac bus', 'J01')
    assert capsys.readouterr().out == ''


@pytest.mark.parametrize(
    'device,expected',
    [
        ('0000000000000000', 'PW15'),
        ('0123456789abcdef', 'ET54'),
        ('fedcba9876543210', 'RI54'),
        ('ffffffffffffffff', 'TX31'),
        ('e0a1b2c3d4e5f607', 'TJ66'),
    ],
)
def test_the_short_id_is_the_one_of_jacdac_ts(example, device, expected):
    assert example.capteurs.id_court(bytes.fromhex(device)) == expected
