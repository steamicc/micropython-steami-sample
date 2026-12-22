# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for scripts/check-classement.py, on small trees built in a temporary folder."""

from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import SCRIPTS, load_script

check_classement = load_script('check-classement.py')

EXAMPLES = ('io/led', 'io/pwm', 'inovmicro/i01-led')
GOOD = {
    'entrees': [
        {
            'cle': 'apprendre',
            'nom': 'Apprendre',
            'rubriques': [
                {
                    'cle': 'premiers',
                    'nom': 'Premiers programmes',
                    'niveau': 'debutant',
                    'programmes': ['inovmicro/i01-led'],
                }
            ],
        },
        {
            'cle': 'explorer',
            'nom': 'Explorer la carte',
            'rubriques': [
                {
                    'cle': 'broches',
                    'nom': 'Broches et bus',
                    'niveau': 'intermediaire',
                    'programmes': ['io/pwm'],
                }
            ],
        },
    ],
    'variantes': {'io/led': 'inovmicro/i01-led', 'activites/x-radio': 'io/pwm'},
    'arduino': {'io/boutons': 'broches'},
    'materiel': {'io/pwm': 'une LED et une résistance'},
}


@pytest.fixture
def tree(tmp_path):
    for example in EXAMPLES:
        folder = tmp_path / 'examples' / example
        folder.mkdir(parents=True)
        (folder / 'main.py').write_text('"""Un exemple."""\n', encoding='utf-8')
    return tmp_path, copy.deepcopy(GOOD)


def problems(root: Path, data: dict) -> list[str]:
    text = json.dumps(data, ensure_ascii=False)
    (root / 'classement.json').write_text(text, encoding='utf-8')
    return check_classement.check(root)


def test_a_correct_classification_has_no_problem(tree):
    # activites/x-radio is a sketch of arduino-steami-sample: this repository does not have it.
    assert problems(*tree) == []


def test_an_example_that_is_not_classified_is_named(tree):
    root, data = tree
    data['entrees'][1]['rubriques'][0]['programmes'] = []
    data['materiel'] = {}
    data['variantes'] = {'io/led': 'inovmicro/i01-led'}
    (problem,) = problems(root, data)
    assert 'io/pwm' in problem and 'not classified' in problem


def test_an_example_in_two_places(tree):
    root, data = tree
    data['entrees'][0]['rubriques'][0]['programmes'].append('io/pwm')
    (problem,) = problems(root, data)
    assert 'io/pwm' in problem and 'twice' in problem


def test_a_variant_that_is_also_in_a_list(tree):
    root, data = tree
    data['entrees'][1]['rubriques'][0]['programmes'].append('io/led')
    (problem,) = problems(root, data)
    assert 'io/led' in problem and 'twice' in problem


def test_a_variant_of_an_example_that_is_in_no_list(tree):
    root, data = tree
    data['variantes']['activites/x-radio'] = 'io/led'
    (problem,) = problems(root, data)
    assert 'activites/x-radio' in problem and 'variant' in problem


def test_an_identifier_without_a_folder(tree):
    root, data = tree
    data['entrees'][0]['rubriques'][0]['programmes'].append('io/inconnu')
    (problem,) = problems(root, data)
    assert 'io/inconnu' in problem and 'no such example' in problem


def test_a_key_used_twice(tree):
    root, data = tree
    data['entrees'][1]['rubriques'][0]['cle'] = 'premiers'
    data['arduino'] = {}
    (problem,) = problems(root, data)
    assert 'premiers' in problem and 'duplicate' in problem


def test_a_sketch_in_an_unknown_group(tree):
    root, data = tree
    data['arduino'] = {'io/boutons': 'ailleurs'}
    (problem,) = problems(root, data)
    assert 'io/boutons' in problem and 'ailleurs' in problem


def test_hardware_of_an_example_that_is_not_classified(tree):
    root, data = tree
    data['materiel']['io/inconnu'] = 'un fil'
    (problem,) = problems(root, data)
    assert 'io/inconnu' in problem and 'materiel' in problem


def test_a_level_that_does_not_exist(tree):
    root, data = tree
    data['entrees'][0]['rubriques'][0]['niveau'] = 'facile'
    (problem,) = problems(root, data)
    assert 'premiers' in problem and 'facile' in problem


def test_a_missing_or_broken_file(tmp_path):
    (tmp_path / 'examples').mkdir()
    assert 'classement.json' in check_classement.check(tmp_path)[0]
    (tmp_path / 'classement.json').write_text('{', encoding='utf-8')
    assert 'classement.json' in check_classement.check(tmp_path)[0]
    (tmp_path / 'classement.json').write_text('{"entrees": [{}]}', encoding='utf-8')
    assert 'classement.json' in check_classement.check(tmp_path)[0]


def test_the_repository_is_classified():
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / 'check-classement.py')], capture_output=True, text=True
    )
    assert result.returncode == 0, result.stdout
    assert 'The classification of the examples is correct.' in result.stdout


def test_the_command_exits_with_1(tree):
    root, data = tree
    data['variantes'] = {}
    problems(root, data)
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / 'check-classement.py'), str(root)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1
    assert 'io/led' in result.stdout
