#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Check `classement.json`, which says where each example goes in the editor and in the wiki.

The file sorts the examples by what one wants to do. It holds:

  - `entrees`: the entries, in the order of the page, each with its groups (`rubriques`), each
    with a level (`niveau`) and its examples (`programmes`), in the order of the list;
  - `variantes`: an example too close to another one to be in a list, and that other one;
  - `arduino`: the sketches of arduino-steami-sample without a twin here, and their group. They
    are not in this repository, nor are the sketches that `variantes` names;
  - `materiel`: what an example needs besides one board.

The script checks that every example is in one list, or is a variant of one that is, and that
every name of the file means something. Every problem is listed, and it exits with 1 if there is
one. The standard library only.

Usage: check-classement.py [ROOT]    (default: the root of the repository)
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

FILE = 'classement.json'
LEVELS = ('debutant', 'intermediaire', 'avance')


def check(root: Path) -> list[str]:
    """The problems of `root/classement.json`, one text each."""
    try:
        data = json.loads((root / FILE).read_text(encoding='utf-8'))
        groups = [g for entry in data['entrees'] for g in entry['rubriques']]
        entries = [entry['cle'] for entry in data['entrees'] if entry['nom']]
        levels = {g['cle']: g['niveau'] for g in groups if g['nom']}
        keys = Counter(entries + [g['cle'] for g in groups])
        listed = Counter(example for g in groups for example in g['programmes'])
        variants, sketches, hardware = data['variantes'], data['arduino'], data['materiel']
    except (OSError, ValueError, KeyError, TypeError) as error:
        return [f'{FILE}: cannot be read: {type(error).__name__}: {error}']

    examples = {
        path.parent.relative_to(root / 'examples').as_posix()
        for path in (root / 'examples').glob('*/*/main.py')
    }
    problems = [f'{key}: duplicate key' for key, count in keys.items() if count > 1]
    for key, level in levels.items():
        if level not in LEVELS:
            problems.append(f'{key}: unknown level {level!r}, expected {", ".join(LEVELS)}')
    for example, count in sorted(listed.items()):
        if count > 1 or example in variants:
            problems.append(f'{example}: classified twice')
        if example not in examples:
            problems.append(f'{example}: no such example')
    for example in sorted(examples - set(listed) - set(variants)):
        problems.append(f'{example}: not classified')
    for example, main in sorted(variants.items()):
        if main not in listed:
            problems.append(f'{example}: variant of {main}, which is in no list')
    for sketch, key in sorted(sketches.items()):
        if key not in levels:
            problems.append(f'{sketch}: unknown group {key}')
    for example in sorted(set(hardware) - set(listed)):
        problems.append(f'{example}: in materiel, but in no list')
    return problems


def main(argv: list[str]) -> int:
    root = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parents[1]
    problems = check(root)
    for problem in problems:
        print(problem)
    if problems:
        print(f'{len(problems)} problem(s) in the classification of the examples.')
        return 1
    print('The classification of the examples is correct.')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
