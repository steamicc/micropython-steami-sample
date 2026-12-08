# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for scripts/check-vittascience.py, without a browser (py2vitta is not run)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from conftest import load_script

check = load_script('check-vittascience.py')

KNOWN = {'io', 'io/leds', 'io/buzzer', 'bme280', 'bme280/weather-station'}


# Exemptions


def test_exemptions_of_a_page_and_of_an_example():
    text = (
        '# Examples that stay out of the blocks.\n'
        '\n'
        'bme280  # exemple de pilote\n'
        'io/buzzer  # uses machine.PWM, which has no block\n'
    )
    assert check.parse_exemptions(text, KNOWN) == {
        'bme280': 'exemple de pilote',
        'io/buzzer': 'uses machine.PWM, which has no block',
    }


def test_a_page_entry_needs_no_reason():
    assert check.parse_exemptions('bme280\n', KNOWN) == {'bme280': ''}


def test_an_example_entry_needs_a_reason():
    with pytest.raises(ValueError, match='io/buzzer.*reason'):
        check.parse_exemptions('io/buzzer\n', KNOWN)
    with pytest.raises(ValueError, match='reason'):
        check.parse_exemptions('io/buzzer  #   \n', KNOWN)


def test_an_unknown_path_is_an_error():
    with pytest.raises(ValueError, match='unknown'):
        check.parse_exemptions('ecran  # exemple de pilote\n', KNOWN)
    with pytest.raises(ValueError, match='unknown'):
        check.parse_exemptions('io/nothing  # no block\n', KNOWN)


def test_a_malformed_or_repeated_entry_is_an_error():
    for text in ('io/leds/main.py  # no\n', 'io leds  # no\n', 'IO  # no\n'):
        with pytest.raises(ValueError, match='line 1'):
            check.parse_exemptions(text, KNOWN)
    with pytest.raises(ValueError, match='twice'):
        check.parse_exemptions('bme280\nbme280\n', KNOWN)


def test_an_example_of_an_exempted_page_is_redundant():
    with pytest.raises(ValueError, match='already exempted'):
        check.parse_exemptions('bme280\nbme280/weather-station  # x\n', KNOWN)


def test_every_problem_is_listed():
    with pytest.raises(ValueError) as error:
        check.parse_exemptions('nope\nio/buzzer\n', KNOWN)
    assert 'line 1' in str(error.value) and 'line 2' in str(error.value)


def test_is_exempted():
    exemptions = {'bme280': '', 'io/buzzer': 'x'}
    assert check.is_exempted('bme280/weather-station', exemptions)
    assert check.is_exempted('io/buzzer', exemptions)
    assert not check.is_exempted('io/leds', exemptions)


# Examples and sources


def make_example(root: Path, identifier: str, *names: str) -> Path:
    folder = root / 'examples' / identifier
    folder.mkdir(parents=True)
    for name in names:
        (folder / name).write_text('"""Doc."""\n', encoding='utf-8')
    return folder


def test_list_examples_takes_the_folders_with_a_main(tmp_path):
    make_example(tmp_path, 'io/leds', 'main.py')
    make_example(tmp_path, 'avance/timer', 'main.py', 'helper.py')
    make_example(tmp_path, 'io/empty')
    assert check.list_examples(tmp_path / 'examples') == ['avance/timer', 'io/leds']


def test_the_source_is_the_variant_when_there_is_one(tmp_path):
    plain = make_example(tmp_path, 'io/leds', 'main.py')
    variant = make_example(tmp_path, 'io/buzzer', 'main.py', 'main-vittascience.py')
    assert check.choose_source(plain).name == 'main.py'
    assert check.choose_source(variant).name == 'main-vittascience.py'


# Docstring

# Inputs and the outputs of stripSampleDocstring of the wiki (plugins/remark-code-file.js of
# steamicc/wiki_steami, main), computed by running the JavaScript function with node.
WIKI_CASES = [
    (
        '"""IO : LED.\n\nLong text.\n"""\n\n\nfrom steami import Led\n\nled = Led()\n',
        'from steami import Led\n\nled = Led()\n',
    ),
    (
        '"""Doc é."""\r\nimport time  \r\n\r\n\r\nx = "a"\t# c\r\n',
        'import time  \r\n\r\n\r\nx = "a"\t# c\r\n',
    ),
    ('# SPDX\n"""Doc."""\nx = 1\n', '# SPDX\n"""Doc."""\nx = 1\n'),
    ("'''Single.'''\nx = 1\n", 'x = 1\n'),
    ('"Doc."\nx = 1\n', '"Doc."\nx = 1\n'),
    ('r"""Raw."""\nx = 1\n', 'r"""Raw."""\nx = 1\n'),
    ('\n"""Doc."""\nx = 1\n', '\n"""Doc."""\nx = 1\n'),
    ('"""Doc."""\n\x0c\nx = 1\n', '\x0c\nx = 1\n'),
    ('"""Doc."""\r\rx = 1\r', '"""Doc."""\r\rx = 1\r'),
    ('"""Doc."""\n  \t\n \nx = 1\n', 'x = 1\n'),
    ('"""Esc \\""" still."""\nx = 1\n', 'x = 1\n'),
    ('"""Doc."""; x = 1\n', '"""Doc."""; x = 1\n'),
    ('"""Doc."""  # note\nx = 1\n', '"""Doc."""  # note\nx = 1\n'),
    ('"""Only a docstring."""\n', '"""Only a docstring."""\n'),
    ('"""Unclosed\nx = 1\n', '"""Unclosed\nx = 1\n'),
    ('x = 1\n', 'x = 1\n'),
    ('"""Écran : été."""\nx = 1\n', 'x = 1\n'),
    ('"""Doc."""', '"""Doc."""'),
]


@pytest.mark.parametrize(('text', 'expected'), WIKI_CASES)
def test_strip_docstring_does_what_the_wiki_does(text, expected):
    assert check.strip_docstring(text) == expected


# Pin


def test_read_pin(tmp_path):
    sha = 'a' * 40
    path = tmp_path / 'interfaces.json'
    path.write_text(json.dumps({'ref': 'feat/x', 'commit': sha}, indent=2) + '\n')
    assert check.read_pin(path) == {'ref': 'feat/x', 'commit': sha}
    for bad in ({'ref': 'feat/x', 'commit': 'abc'}, {'commit': sha}, ['x']):
        path.write_text(json.dumps(bad))
        with pytest.raises(ValueError):
            check.read_pin(path)


# py2vitta results


OUTPUT = """\
[OK] io__leds.py -> /out/io__leds.py (12 blocks, generic=0, synced=True, equal=True)
[WARN] io__buzzer.py -> /out/io__buzzer.py (9 blocks, generic=1, synced=True, equal=False)
    ! regenerated code differs from the normalized code:
      --- normalized
      +++ regenerated
      @@ -1,3 +1,3 @@
      -from steami import Led
      +from steami import Led, Buttons
       x = 1
       -x
    ! generic block: machine.PWM
[ERROR] io__broken.py: SyntaxError: invalid syntax
[WARN] io__sync.py -> /out/io__sync.py (4 blocks, generic=0, synced=False, equal=True)
    ! sync diff: at 3: reload="a"
"""


def entry(name, generic=(), equal=True, error=None):
    return {
        'input': f'/tmp/in/{name}',
        'output': f'/out/{name}',
        'blockCount': 3,
        'generic': list(generic),
        'equal': equal,
        'error': error,
    }


def test_parse_output_groups_the_lines_of_each_file():
    parsed = check.parse_py2vitta_output(OUTPUT)
    assert parsed['io__leds.py'] == ('OK', [])
    status, lines = parsed['io__buzzer.py']
    assert status == 'WARN'
    assert '  -from steami import Led' in lines
    assert '   -x' in lines
    assert parsed['io__broken.py'][0] == 'ERROR'
    assert parsed['io__sync.py'] == ('WARN', ['! sync diff: at 3: reload="a"'])


def test_classify():
    parsed = check.parse_py2vitta_output(OUTPUT)
    assert check.classify(entry('io__leds.py'), parsed.get('io__leds.py')) == ('pass', [])
    result, details = check.classify(
        entry('io__buzzer.py', generic=['machine.PWM'], equal=False), parsed['io__buzzer.py']
    )
    assert result == 'generic blocks'
    assert details[0] == 'machine.PWM'
    assert '-from steami import Led' in details
    assert '+from steami import Led, Buttons' in details
    assert '--- normalized' not in details
    assert '-x' not in details  # a context line of the difference
    result, details = check.classify(
        entry('io__broken.py', error='SyntaxError: invalid syntax'), parsed['io__broken.py']
    )
    assert (result, details) == ('error', ['SyntaxError: invalid syntax'])
    result, details = check.classify(entry('io__sync.py'), parsed['io__sync.py'])
    assert result == 'not synced'
    assert details == ['sync diff: at 3: reload="a"']


def test_classify_a_difference_only():
    status = ('WARN', ['! regenerated code differs:', '  -a = 1', '   -context', '  +a = 2'])
    assert check.classify(entry('x.py', equal=False), status) == (
        'differs',
        ['-a = 1', '+a = 2'],
    )


def test_classify_keeps_the_details_short():
    lines = ['! regenerated code differs:'] + [f'  -line {i} ' + 'x' * 300 for i in range(30)]
    _, details = check.classify(entry('x.py', equal=False), ('WARN', lines))
    assert len(details) == check.MAX_DETAIL_LINES
    assert all(len(line) <= check.MAX_DETAIL_WIDTH for line in details)


# Report


def test_report_counts_and_table():
    rows = [
        check.Row('io/leds', 'main.py', 'pass', []),
        check.Row('io/buzzer', 'main-vittascience.py', 'differs', ['-a | b', '+<c>']),
        check.Row('ecran/menu', 'main.py', 'error', ['boom']),
    ]
    report = check.build_report(
        rows,
        exemptions={'bme280': 'exemple de pilote'},
        exempted=['bme280/weather-station'],
        pin={'ref': 'feat/x', 'commit': 'b' * 40},
    )
    assert '**1 of 3** checked examples convert to blocks' in report
    assert '2 fail' in report and '1 exempted' in report
    assert '`' + 'b' * 7 + '`' in report
    assert '| io | 2 | 1 | 1 | 0 |' in report
    assert '| bme280 | 0 | 0 | 0 | 1 |' in report
    assert (
        '| `io/buzzer` | `main-vittascience.py` | differs | <code>-a \\| b<br>+&lt;c&gt;</code> |'
        in report
    )
    assert '| `io/leds` | `main.py` | pass |  |' in report
    assert '- `bme280` (1 example): exemple de pilote' in report
    # Failures come first, then the passes, each sorted by identifier.
    assert report.index('ecran/menu') < report.index('io/buzzer') < report.index('`io/leds`')


def test_classify_puts_a_multi_line_generic_block_on_one_line():
    generic = ['untranslatable_block: for a in b:\n    if a:\n        pass']
    _, details = check.classify(entry('x.py', generic=generic), ('WARN', []))
    assert details == ['untranslatable_block: for a in b: if a: pass']
    _, details = check.classify(entry('x.py', error='Bad\n  thing'), None)
    assert details == ['Bad', 'thing']


def test_run_py2vitta_stops_a_run_that_takes_too_long(tmp_path):
    script = tmp_path / 'interfaces' / check.PY2VITTA
    script.parent.mkdir(parents=True)
    script.write_text('import time\nprint("started", flush=True)\ntime.sleep(60)\n')
    with pytest.raises(RuntimeError, match='did not finish within 1 s'):
        check.run_py2vitta(tmp_path / 'interfaces', [], tmp_path, timeout=1)


def test_run_py2vitta_without_a_report_is_an_error(tmp_path):
    script = tmp_path / 'interfaces' / check.PY2VITTA
    script.parent.mkdir(parents=True)
    script.write_text('import sys\nsys.exit(3)\n')
    with pytest.raises(RuntimeError, match='no report .exit 3.'):
        check.run_py2vitta(tmp_path / 'interfaces', [], tmp_path)
