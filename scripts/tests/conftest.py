# SPDX-License-Identifier: GPL-3.0-or-later
"""Load the scripts of scripts/ (their names have a hyphen) as modules."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

SCRIPTS = Path(__file__).resolve().parents[1]


def load_script(filename: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        filename.replace('-', '_')[:-3], SCRIPTS / filename
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
