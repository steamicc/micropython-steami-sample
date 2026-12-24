# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for modules/xiaomi_ble.py.

The frames follow the formats that pvvx documents
(https://github.com/pvvx/ATC_MiThermometer): "custom", "atc1441" and BTHome v2.
"""

from __future__ import annotations

import struct
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'modules'))

from xiaomi_ble import decode, humidity_at  # noqa: E402

MAC = bytes.fromhex('A4C138AABBCC')  # display order


def ad(ad_type, data):
    return bytes([len(data) + 1, ad_type]) + data


FLAGS = ad(0x01, b'\x06')


def pvvx_frame(t_hundredths, h_hundredths, mv=2950, percent=87, counter=5):
    # UUID 0x181A, reversed MAC, int16 t x0.01, uint16 h x0.01, uint16 mV, uint8 %, counter, flags
    body = (
        b'\x1a\x18'
        + MAC[::-1]
        + struct.pack('<hHHBBB', t_hundredths, h_hundredths, mv, percent, counter, 0)
    )
    return FLAGS + ad(0x16, body)


def atc1441_frame(t_tenths, h, percent=87, mv=2950, counter=5):
    # UUID 0x181A, MAC in order, int16 t x0.1 big-endian, uint8 h, uint8 %, uint16 mV big-endian, counter
    body = b'\x1a\x18' + MAC + struct.pack('>hBBHB', t_tenths, h, percent, mv, counter)
    return FLAGS + ad(0x16, body)


def bthome_frame(objects, info=0x40):
    # UUID 0xFCD2, information byte (version 2, not encrypted), then id + value
    return FLAGS + ad(0x16, b'\xd2\xfc' + bytes([info]) + objects)


def test_pvvx():
    m = decode(pvvx_frame(2143, 4567))
    assert m['format'] == 'pvvx'
    assert m['temperature'] == pytest.approx(21.43)
    assert m['humidity'] == pytest.approx(45.67)
    assert m['battery'] == 87
    assert m['mac'] == 'A4:C1:38:AA:BB:CC'


def test_pvvx_negative_temperature():
    assert decode(pvvx_frame(-512, 3000))['temperature'] == pytest.approx(-5.12)


def test_atc1441():
    m = decode(atc1441_frame(214, 46))
    assert m['format'] == 'atc1441'
    assert m['temperature'] == pytest.approx(21.4)
    assert m['humidity'] == pytest.approx(46)
    assert m['battery'] == 87
    assert m['mac'] == 'A4:C1:38:AA:BB:CC'


def test_bthome_hundredths():
    objects = (
        bytes([0x00, 7, 0x01, 87])
        + b'\x02'
        + struct.pack('<h', 2143)
        + b'\x03'
        + struct.pack('<H', 4567)
    )
    objects += b'\x0c' + struct.pack('<H', 2950)
    m = decode(bthome_frame(objects))
    assert m['format'] == 'bthome'
    assert m['temperature'] == pytest.approx(21.43)
    assert m['humidity'] == pytest.approx(45.67)
    assert m['battery'] == 87


def test_bthome_tenths_and_whole_humidity():
    objects = b'\x45' + struct.pack('<h', -15) + bytes([0x2E, 52])
    m = decode(bthome_frame(objects))
    assert m['temperature'] == pytest.approx(-1.5)
    assert m['humidity'] == pytest.approx(52)


def test_bthome_unknown_object_keeps_what_precedes():
    objects = b'\x02' + struct.pack('<h', 2000) + bytes([0xF0, 1, 2, 3])
    m = decode(bthome_frame(objects))
    assert m['temperature'] == pytest.approx(20.0)
    assert m['humidity'] is None


def test_bthome_encrypted_is_ignored():
    assert decode(bthome_frame(b'\x02\x00\x10', info=0x41)) is None


def test_original_mibeacon_is_reported():
    # original Xiaomi firmware: UUID 0xFE95, encrypted data
    m = decode(FLAGS + ad(0x16, b'\x95\xfe' + bytes(12)))
    assert m == {'format': 'mibeacon'}


def test_other_device():
    assert decode(FLAGS + ad(0x09, b'Headset')) is None
    assert decode(b'') is None


def test_truncated_frame():
    assert decode(FLAGS + ad(0x16, b'\x1a\x18' + MAC)) is None


def test_humidity_at_a_warmer_temperature():
    # trial of 2026-11-28: air at 24.0 °C and 35.3 % RH, board at 28.3 °C -> about 27.4 % RH
    assert humidity_at(24.0, 35.3, 28.3) == pytest.approx(27.4, abs=0.2)


def test_humidity_at_the_same_temperature():
    assert humidity_at(22.0, 50.0, 22.0) == pytest.approx(50.0)


def test_humidity_at_a_colder_temperature_rises():
    assert humidity_at(25.0, 40.0, 20.0) > 40.0


@pytest.mark.parametrize(
    'values', [(None, 40.0, 25.0), (25.0, None, 25.0), (25.0, 40.0, float('nan'))]
)
def test_humidity_at_missing_reading(values):
    assert humidity_at(*values) is None
