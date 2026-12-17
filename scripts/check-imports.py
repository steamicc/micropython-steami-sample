#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Check that every import of the examples can be resolved on the STeaMi board.

The examples run on the STeaMi MicroPython firmware, not on a PC. An import is
accepted when its top-level module is:

  - a MicroPython built-in module of the firmware (BUILTIN below);
  - a module frozen in the firmware (FROZEN below);
  - a library of micropython-steami-lib that is not frozen (INSTALLED below), when
    the module docstring of the program gives the command that installs it;
  - a .py file or a package of the same folder as the program: every example
    is standalone, so a local module is a file next to the `main.py` (the copies
    of the reference modules of `modules/` included). The parent folder does not
    count.

The reference modules of `modules/` are not checked on their own: their imports
are checked through the copies the examples hold.

Anything else (a PC-only module, a driver that is not frozen, a typo) is listed
and the script exits with 1. The standard library only, so that it runs
anywhere.

Usage: check-imports.py [ROOT]    (default: the root of the repository)

The lists come from the firmware of the STeaMi, branch
`stm32-steami-rev1d-final` of https://github.com/steamicc/micropython-steami
(MicroPython 1.29.0). Update them when the firmware changes.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

# Modules built into the firmware: py/, extmod/ and ports/stm32 of the fork.
BUILTIN = frozenset(
    {
        '__main__',
        '_asyncio',
        '_thread',
        'array',
        'binascii',
        'bluetooth',
        'builtins',
        'cmath',
        'collections',
        'cryptolib',
        'deflate',
        'errno',
        'framebuf',
        'gc',
        'hashlib',
        'heapq',
        'io',
        'json',
        'machine',
        'marshal',
        'math',
        'micropython',
        'network',
        'os',
        'platform',
        'pyb',
        'random',
        're',
        'select',
        'socket',
        'stm',
        'struct',
        'sys',
        'time',
        'uctypes',
        'vfs',
        'weakref',
    }
)

# `import ufoo` still loads the built-in `foo` for the extensible built-in
# modules (py/objmodule.c, mp_module_get_builtin); `usys` is a special case.
U_ALIASES = frozenset(
    'u' + name
    for name in (
        'array',
        'binascii',
        'bluetooth',
        'collections',
        'cryptolib',
        'errno',
        'hashlib',
        'heapq',
        'io',
        'json',
        'machine',
        'os',
        'platform',
        'random',
        're',
        'select',
        'socket',
        'struct',
        'sys',
        'time',
    )
)

# Modules frozen in the firmware, from
# ports/stm32/boards/STEAM32_WB55RG/manifest.py and what it includes:
#   - ports/stm32/boards/manifest.py: extmod/asyncio (asyncio, uasyncio), dht,
#     onewire;
#   - micropython-lib: aioble (and `time`, whose built-in module is above);
#   - micropython-steami-lib, one `require` per driver: the Python package of
#     each driver (wsen-hids is the package `wsen_hids`, wsen-pads `wsen_pads`)
#     and the C module `_im34dt05` of the microphone.
# The lib/ble folder of micropython-steami-lib is marked `.not-frozen`
# (examples only): `ble` is not importable on the board.
FROZEN = frozenset(
    {
        'aioble',
        'apds9960',
        'asyncio',
        'bme280',
        'bq27441',
        'daplink_bridge',
        'daplink_flash',
        'dht',
        'gc9a01',
        'im34dt05',
        '_im34dt05',
        'ism330dl',
        'lis2mdl',
        'mcp23009e',
        'onewire',
        'ssd1327',
        'steami',
        'steami_config',
        'steami_screen',
        'uasyncio',
        'vl53l1x',
        'wsen_hids',
        'wsen_pads',
    }
)

# Libraries of micropython-steami-lib that are not frozen (`.not-frozen`): the
# student installs them on the board, so the program must say how, in its module
# docstring, with this command.
INSTALL_COMMAND = 'mpremote mip install github:steamicc/micropython-steami-lib/lib/{}'
INSTALLED = frozenset({'jacdac'})

# Folders that do not hold board code.
SKIPPED_DIRS = frozenset({'scripts', 'modules', 'node_modules', '__pycache__', 'build', 'dist'})


def is_skipped(path: Path, root: Path) -> bool:
    parts = path.relative_to(root).parts[:-1]
    return any(part in SKIPPED_DIRS or part.startswith('.') for part in parts)


def is_local(name: str, folder: Path) -> bool:
    """A file or a package of `folder`, the folder of the program."""
    return (folder / f'{name}.py').is_file() or (folder / name / '__init__.py').is_file()


def imported_modules(tree: ast.AST) -> list[tuple[int, str]]:
    """(line, top-level module) of every absolute import of the tree."""
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.extend((node.lineno, alias.name.split('.')[0]) for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            found.append((node.lineno, node.module.split('.')[0]))
    return found


def check_file(path: Path) -> list[str]:
    try:
        tree = ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
    except (SyntaxError, UnicodeDecodeError) as error:
        return [f'{path}: cannot be parsed ({error})']
    problems = []
    docstring = ast.get_docstring(tree) or ''
    for line, name in imported_modules(tree):
        if name in BUILTIN or name in U_ALIASES or name in FROZEN or is_local(name, path.parent):
            continue
        if name in INSTALLED:
            command = INSTALL_COMMAND.format(name)
            if command not in docstring:
                problems.append(
                    f"{path}:{line}: import of '{name}', a library that is not frozen in the "
                    f'firmware: the module docstring must give the command `{command}`'
                )
            continue
        problems.append(
            f"{path}:{line}: import of '{name}', which is neither a MicroPython built-in "
            'module, a module frozen in the STeaMi firmware nor a file next to the program'
        )
    return problems


def check_tree(root: Path) -> list[str]:
    problems = []
    for path in sorted(root.rglob('*.py')):
        if not is_skipped(path, root):
            problems.extend(
                message.replace(str(path), str(path.relative_to(root)), 1)
                for message in check_file(path)
            )
    return problems


def main(argv: list[str]) -> int:
    if len(argv) > 2:
        print('Usage: check-imports.py [ROOT]', file=sys.stderr)
        return 2
    root = Path(argv[1]) if len(argv) == 2 else Path(__file__).resolve().parent.parent
    problems = check_tree(root.resolve())
    for problem in problems:
        print(problem)
    if problems:
        print(f'{len(problems)} import(s) cannot be resolved on the board.', file=sys.stderr)
        return 1
    print('All the imports can be resolved on the board.')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
