# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for modules/show_lines.py, with a fake screen."""

from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("show_lines", ROOT / "modules" / "show_lines.py")
assert spec and spec.loader
show_lines = importlib.util.module_from_spec(spec)
spec.loader.exec_module(show_lines)


class FakeScreen:
    """A screen of `size` px, with 8 px glyphs of height `cell`."""

    def __init__(self, size=128, cell=8):
        self.width = self.height = size
        self.cell = cell
        self.drawn = []

    @property
    def center(self):
        return (self.width // 2, self.height // 2)

    @property
    def radius(self):
        return self.width // 2

    def text_height(self):
        return self.cell

    def text_width(self, text):
        return 8 * len(text)

    def text(self, text, at):
        self.drawn.append((text, at))


def test_lines_are_centred_and_stacked() -> None:
    screen = FakeScreen()
    show_lines.show_lines(screen, ["ab", "cdef"])
    (t1, (x1, y1)), (t2, (x2, y2)) = screen.drawn
    assert (t1, t2) == ("ab", "cdef")
    assert x1 == (128 - 16) // 2
    assert x2 == (128 - 32) // 2
    assert y2 > y1


def test_gap_shrinks_until_the_lines_fit_the_circle() -> None:
    wide = ["x" * 15] * 8  # too wide and too high for the circle at gap 2
    screen = FakeScreen()
    show_lines.show_lines(screen, wide, gap=2)
    ys = [at[1] for _, at in screen.drawn]
    assert ys == sorted(ys)
    assert ys[1] - ys[0] >= screen.cell
