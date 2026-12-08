#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Check the layout of `examples/`.

An example is a folder `examples/<page>/<example>/` with a `main.py`. Its identifier
`page/example` is the one of its twin sketch in arduino-steami-sample: both parts are in lower
case kebab case. The script checks that:

  - every folder under `examples/` is exactly at the depth `<page>/<example>/`;
  - the identifier matches `^[a-z0-9]+(-[a-z0-9]+)*/[a-z0-9]+(-[a-z0-9]+)*$`;
  - every example folder holds a `main.py` that starts with a non-empty module docstring (it
    is the documentation of the example);
  - the optional `main-vittascience.py` of an example (the variant written the way the
    Vittascience blocks regenerate it, checked by check-vittascience.py) starts with a
    non-empty module docstring too;
  - no `.py` file sits directly under `examples/` or under `examples/<page>/`.

Every problem is listed, and the script exits with 1 if there is one. The standard library
only, so that it runs anywhere.

Usage: check-layout.py [ROOT]    (default: the root of the repository)
"""

from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

IDENTIFIER = re.compile(r'^[a-z0-9]+(-[a-z0-9]+)*/[a-z0-9]+(-[a-z0-9]+)*$')
# The program of an example written for the Vittascience blocks, beside main.py.
VARIANT = 'main-vittascience.py'


def docstring_problem(main: Path) -> str | None:
    """Why `main` has no usable module docstring, or None."""
    try:
        tree = ast.parse(main.read_text(encoding='utf-8'))
    except (SyntaxError, UnicodeDecodeError) as error:
        return f'cannot be read: {error}'
    docstring = ast.get_docstring(tree)
    if docstring is None:
        return 'does not start with a module docstring'
    if not docstring.strip():
        return 'starts with an empty module docstring'
    return None


def check_tree(root: Path) -> list[str]:
    """The problems of the layout of `root/examples`, one text each."""
    examples = root / 'examples'
    problems: list[str] = []
    if not examples.is_dir():
        return [f'{examples}: folder not found']

    for path in sorted(examples.glob('*.py')):
        problems.append(f'examples/{path.name}: a .py file directly under examples/')

    for page in sorted(p for p in examples.iterdir() if p.is_dir()):
        for path in sorted(page.glob('*.py')):
            problems.append(f'examples/{page.name}/{path.name}: a .py file directly under a page')
        for example in sorted(p for p in page.iterdir() if p.is_dir()):
            identifier = f'{page.name}/{example.name}'
            if not IDENTIFIER.match(identifier):
                problems.append(f'examples/{identifier}: the identifier is not in kebab case')
            for deeper in sorted(p for p in example.rglob('*') if p.is_dir()):
                if deeper.name == '__pycache__':
                    continue
                relative = deeper.relative_to(examples)
                problems.append(f'examples/{relative}: deeper than <page>/<example>/')
            main = example / 'main.py'
            if not main.is_file():
                problems.append(f'examples/{identifier}: no main.py')
                continue
            for program in (main, example / VARIANT):
                if not program.is_file():
                    continue
                reason = docstring_problem(program)
                if reason:
                    problems.append(f'examples/{identifier}/{program.name}: {reason}')
    return problems


def main(argv: list[str]) -> int:
    root = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parents[1]
    problems = check_tree(root)
    for problem in problems:
        print(problem)
    if problems:
        print(f'{len(problems)} problem(s) in the layout of the examples.')
        return 1
    print('The layout of the examples is correct.')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
