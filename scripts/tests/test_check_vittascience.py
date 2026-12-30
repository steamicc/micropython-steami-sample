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


def test_classify_accepts_an_equivalent_program():
    status = ('OK', ['! regenerated code differs:', "  -print('a', x)", "  +print('a ' + str(x))"])
    equivalent = entry('x.py', equal=False) | {'equivalent': True}
    assert check.classify(equivalent, status) == ('pass', [])
    # Another program, or blocks that do not open the same: still a failure.
    assert check.classify(equivalent | {'equivalent': False}, status)[0] == 'differs'
    assert check.classify(equivalent, ('WARN', ['! sync diff: at 3']))[0] == 'not synced'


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


# The five indicators, with a fake py2vitta and a fake simulator in a fake interfaces folder

FAKE_PY2VITTA = r'''
import json
import sys
from pathlib import Path

# "--raw" is what check-vittascience.py looks for in this file.
argv = sys.argv[1:]
data = json.loads((Path(__file__).parent / 'fake.json').read_text())
mode = 'raw' if '--raw' in argv else 'normalized'
out_dir = Path(argv[argv.index('--out-dir') + 1])
report_path = Path(argv[argv.index('--report') + 1])
inputs, skip = [], False
for position, argument in enumerate(argv):
    if skip:
        skip = False
    elif argument in ('--out-dir', '--report'):
        skip = True
    elif not argument.startswith('--'):
        inputs.append(argument)
if data.get('crash') == mode:
    print('boom', file=sys.stderr)
    sys.exit(3)
report = []
for path in inputs:
    spec = data[mode].get(Path(path).name, {})
    entry = {
        'input': path,
        'output': str(out_dir / (Path(path).stem + '_vitta.py')),
        'blockCount': 3,
        'generic': spec.get('generic', []),
        'equal': spec.get('equal', True),
        'error': spec.get('error'),
    }
    report.append(entry)
    if entry['error']:
        print(f'[ERROR] {Path(path).name}: {entry["error"]}')
        continue
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / (Path(path).stem + '_vitta.py')
    regen = spec.get('regen', 'x = 1\n')
    out_path.write_text(
        '"""\nInterface: steami\nBlocks: <xml/>\n\n'
        "Projet généré par Vittascience.\nIl peut être importé de nouveau\n"
        'sur l\'interface http://vittascience.com/steami\n\n"""\n\n' + regen.rstrip() + '\n'
    )
    if spec.get('drop_output'):
        del entry['output']
    status = 'WARN' if spec.get('regen_error') else 'OK'
    print(f'[{status}] {Path(path).name} -> {out_dir} (3 blocks, generic=0, synced=True)')
    if spec.get('regen_error'):
        print(f'    ! regen error: {spec["regen_error"]}')
    if spec.get('reload_error'):
        print(f'    ! reload error: {spec["reload_error"]}')
    if spec.get('sync_diff'):
        print(f'    ! sync diff: {spec["sync_diff"]}')
report_path.write_text(json.dumps(report))
'''

FAKE_SIMULATOR = r"""
import json
import sys
import time
from pathlib import Path

argv = sys.argv
data = json.loads((Path(__file__).parent / 'fake.json').read_text())
sim = data.get('simulator', {})
programs = json.loads(Path(argv[argv.index('--programs') + 1]).read_text())
Path(__file__).parent.joinpath('seen.json').write_text(json.dumps(
    {'argv': argv[1:], 'programs': programs}
))
if sim.get('hang'):
    time.sleep(60)
if sim.get('crash'):
    print('Chrome DevTools: timeout', file=sys.stderr)
    sys.exit(3)
results = []
if sim.get('malformed'):
    results = [{'revision': 'V1c'}]
    programs = {}
for identifiant in programs:
    spec = sim.get('results', {}).get(identifiant, {})
    result = {'identifiant': identifiant, 'revision': 'V1c', 'status': spec.get('status', 'termine')}
    if 'error' in spec:
        result['error'] = spec['error']
    results.append(result)
report_dir = Path(argv[-1])
report_dir.mkdir(parents=True, exist_ok=True)
(report_dir / 'resultats.json').write_text(json.dumps(results))
bad = ('erreur', 'erreur_inventaire', 'demarrage_non_observe')
sys.exit(1 if any(r['status'] in bad for r in results) else 0)
"""

FAKE_LAUNCHER = '#!/usr/bin/env bash\nexec python3 "$(dirname "$0")/fake_simulator.py" "$@"\n'


def make_interfaces(
    tmp_path: Path,
    *,
    normalized=None,
    raw=None,
    simulator=None,
    crash=None,
    raw_option=True,
    programs_option=True,
) -> Path:
    scripts = tmp_path / 'interfaces' / '.github' / 'scripts'
    scripts.mkdir(parents=True)
    # An editor without --raw: its py2vitta only knows the normalized pass.
    py2vitta = FAKE_PY2VITTA
    if not raw_option:
        py2vitta = py2vitta.replace('"--raw"', 'the raw option').replace(
            "'--raw' in argv", 'False'
        )
    (scripts / 'py2vitta.py').write_text(py2vitta)
    (scripts / 'fake_simulator.py').write_text(FAKE_SIMULATOR)
    (scripts / 'with-steami-browser.sh').write_text(FAKE_LAUNCHER)
    option = 'programs' if programs_option else 'wiki'
    (scripts / 'test-steami-simulator.mjs').write_text(
        f"const {{values}} = parseArgs({{\n  options: {{\n    {option}: {{type: 'string'}},\n  }},\n}});\n"
    )
    (scripts / 'fake.json').write_text(
        json.dumps(
            {
                'normalized': normalized or {},
                'raw': raw or {},
                'simulator': simulator or {},
                'crash': crash,
            }
        )
    )
    return tmp_path / 'interfaces'


def make_root(tmp_path: Path, *identifiers: str) -> Path:
    root = tmp_path / 'sample'
    for identifier in identifiers:
        make_example(root, identifier, 'main.py')
    (root / 'modules').mkdir()
    (root / 'modules' / 'helper.py').write_text('def helper():\n    return 1\n')
    (root / 'interfaces.json').write_text(json.dumps({'ref': 'feat/x', 'commit': 'c' * 40}))
    return root


def run_check(tmp_path, interfaces, root, *options, capsys):
    code = check.main(['check-vittascience.py', str(interfaces), '--root', str(root), *options])
    return code, capsys.readouterr().out


def test_a_generic_block_on_opening_is_listed_and_fails_strict(tmp_path, capsys):
    root = make_root(tmp_path, 'io/leds', 'io/buzzer')
    interfaces = make_interfaces(
        tmp_path,
        raw={'io__leds.py': {'generic': ['untranslatable_block: a', 'call_expression: b']}},
    )
    code, report = run_check(tmp_path, interfaces, root, '--strict', capsys=capsys)
    assert code == 1
    assert '| Generic blocks on opening | 2 blocks in 1 example |' in report
    assert '`io/leds`' in report.split('### Generic blocks on opening')[1]
    assert report.index('| Generic blocks on opening') < report.index('**2 of 2**')


def test_a_rewritten_example_is_counted_and_does_not_fail(tmp_path, capsys):
    root = make_root(tmp_path, 'io/leds', 'io/buzzer')
    interfaces = make_interfaces(tmp_path, raw={'io__leds.py': {'equal': False}})
    code, report = run_check(tmp_path, interfaces, root, '--strict', capsys=capsys)
    assert code == 0
    assert '| Rewritten on opening | 1 of 2 |' in report
    assert '| Generic blocks on opening | 0 |' in report


def test_a_python_error_in_the_simulator_is_counted_and_does_not_fail(tmp_path, capsys):
    root = make_root(tmp_path, 'io/leds', 'io/buzzer', 'io/sensor', 'io/mic')
    interfaces = make_interfaces(
        tmp_path,
        simulator={
            'results': {
                'io/leds': {'status': 'erreur', 'error': 'NameError: name x is not defined'},
                'io/buzzer': {'status': 'erreur_inventaire', 'error': 'no code'},
                'io/sensor': {'status': 'capteur_absent', 'error': 'BME280NotFound'},
            }
        },
    )
    code, report = run_check(tmp_path, interfaces, root, '--strict', capsys=capsys)
    assert code == 0
    assert '| Python error in the simulator | 2 of 4 |' in report
    section = report.split('### Python errors in the simulator')[1]
    assert '`io/leds`' in section and 'NameError: name x is not defined' in section
    assert '`io/buzzer`' in section and '`io/sensor`' not in section


def test_a_program_that_did_not_start_is_not_an_error(tmp_path, capsys):
    root = make_root(tmp_path, 'io/leds', 'io/buzzer')
    interfaces = make_interfaces(
        tmp_path, simulator={'results': {'io/leds': {'status': 'demarrage_non_observe'}}}
    )
    code, report = run_check(tmp_path, interfaces, root, '--strict', capsys=capsys)
    assert code == 0
    assert '| Python error in the simulator | 0 of 2 (1 not started) |' in report


def test_the_simulator_runs_the_regenerated_code_with_the_modules(tmp_path, capsys):
    root = make_root(tmp_path, 'io/leds')
    (root / 'examples' / 'io' / 'leds' / 'pins.py').write_text('PIN = 1\n')
    interfaces = make_interfaces(tmp_path, raw={'io__leds.py': {'regen': 'y = 2\n'}})
    run_check(tmp_path, interfaces, root, capsys=capsys)
    seen = json.loads((interfaces / '.github' / 'scripts' / 'seen.json').read_text())
    assert seen['programs']['io/leds']['code'].endswith('y = 2\n')
    modules = seen['programs']['io/leds']['modules']
    assert modules['helper.py'].startswith('def helper')
    assert modules['pins.py'] == 'PIN = 1\n'
    assert 'main.py' not in modules
    assert seen['argv'][seen['argv'].index('--revision') + 1] == 'V1c'


def test_an_interfaces_without_raw_is_not_measured(tmp_path, capsys):
    root = make_root(tmp_path, 'io/leds')
    interfaces = make_interfaces(tmp_path, raw_option=False)
    code, report = run_check(tmp_path, interfaces, root, '--strict', capsys=capsys)
    assert code == 1
    assert '| Generic blocks on opening | not measured: py2vitta has no --raw' in report
    assert '| Rewritten on opening | not measured: py2vitta has no --raw' in report
    assert '| Python error in the simulator | not measured: py2vitta has no --raw' in report
    assert '| Round trip equivalent | 1 of 1 |' in report


def test_an_interfaces_without_programs_is_not_measured(tmp_path, capsys):
    root = make_root(tmp_path, 'io/leds')
    interfaces = make_interfaces(tmp_path, programs_option=False)
    code, report = run_check(tmp_path, interfaces, root, '--strict', capsys=capsys)
    assert code == 0
    assert (
        '| Python error in the simulator | not measured: the simulator has no --programs' in report
    )
    assert '| Generic blocks on opening | 0 |' in report


def test_a_crash_of_the_raw_pass_is_not_measured_with_its_reason(tmp_path, capsys):
    root = make_root(tmp_path, 'io/leds')
    interfaces = make_interfaces(tmp_path, crash='raw')
    code, report = run_check(tmp_path, interfaces, root, '--strict', capsys=capsys)
    assert code == 1
    assert (
        '| Generic blocks on opening | not measured: py2vitta wrote no report (exit 3)' in report
    )


def test_a_crash_of_the_simulator_is_not_measured_with_its_reason(tmp_path, capsys):
    root = make_root(tmp_path, 'io/leds')
    interfaces = make_interfaces(tmp_path, simulator={'crash': True})
    code, report = run_check(tmp_path, interfaces, root, '--strict', capsys=capsys)
    assert code == 0
    assert (
        '| Python error in the simulator | not measured: the simulator wrote no report' in report
    )
    assert '(exit 3)' in report


def test_a_timeout_of_the_simulator_is_not_measured(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(check, 'SIMULATOR_TIMEOUT', 1)
    root = make_root(tmp_path, 'io/leds')
    interfaces = make_interfaces(tmp_path, simulator={'hang': True})
    code, report = run_check(tmp_path, interfaces, root, '--strict', capsys=capsys)
    assert code == 0
    assert 'not measured: the simulator did not finish within 1 s' in report


def test_a_conversion_failure_of_the_raw_pass_fails_strict(tmp_path, capsys):
    root = make_root(tmp_path, 'io/leds', 'io/buzzer')
    interfaces = make_interfaces(
        tmp_path, raw={'io__leds.py': {'error': 'parse failed: SyntaxError: x'}}
    )
    code, report = run_check(tmp_path, interfaces, root, '--strict', capsys=capsys)
    assert code == 1
    assert '| Conversion failure or invalid Python | 1 |' in report
    assert 'parse failed: SyntaxError: x' in report
    assert '`io/leds`: ` as written: parse failed' in report.split('### To fix')[1]
    assert run_check(tmp_path, interfaces, root, capsys=capsys)[0] == 0


def test_a_regenerated_python_that_does_not_parse_fails_strict(tmp_path, capsys):
    root = make_root(tmp_path, 'io/leds')
    interfaces = make_interfaces(tmp_path, raw={'io__leds.py': {'regen': 'def (:\n'}})
    code, report = run_check(tmp_path, interfaces, root, '--strict', capsys=capsys)
    assert code == 1
    assert '| Conversion failure or invalid Python | 1 |' in report
    seen = interfaces / '.github' / 'scripts' / 'seen.json'
    assert not seen.exists() or 'io/leds' not in json.loads(seen.read_text())['programs']


def test_the_present_failures_still_fail_with_strict(tmp_path, capsys):
    root = make_root(tmp_path, 'io/leds', 'io/buzzer', 'io/sensor')
    interfaces = make_interfaces(
        tmp_path,
        normalized={'io__leds.py': {'error': 'boom'}},
    )
    code, report = run_check(tmp_path, interfaces, root, '--strict', capsys=capsys)
    assert code == 1
    assert '| Round trip equivalent | 2 of 3 |' in report
    code, _ = run_check(tmp_path, interfaces, root, capsys=capsys)
    assert code == 0
    interfaces = make_interfaces(
        tmp_path / 'b', normalized={'io__buzzer.py': {'generic': ['x'], 'equal': False}}
    )
    code, _ = run_check(tmp_path, interfaces, root, '--strict', capsys=capsys)
    assert code == 1


def test_a_generic_block_on_opening_fails_strict_and_names_what_to_do(tmp_path, capsys):
    root = make_root(tmp_path, 'io/leds', 'io/buzzer')
    interfaces = make_interfaces(
        tmp_path, raw={'io__leds.py': {'generic': ['x = foo(1)', 'bar()']}}
    )
    code, report = run_check(tmp_path, interfaces, root, '--strict', capsys=capsys)
    assert code == 1
    assert '| Generic blocks on opening | 2 blocks in 1 example | fails the job' in report
    advice = report.split('### To fix')[1].split('###')[0]
    assert '`io/leds`' in advice and '`io/buzzer`' not in advice
    assert '` x = foo(1) `' in advice and '` bar() `' in advice
    assert 'main-vittascience.py' in advice
    assert run_check(tmp_path, interfaces, root, capsys=capsys)[0] == 0


def test_a_clean_report_has_no_to_fix_section(tmp_path, capsys):
    root = make_root(tmp_path, 'io/leds')
    code, report = run_check(tmp_path, make_interfaces(tmp_path), root, '--strict', capsys=capsys)
    assert code == 0
    assert '### To fix' not in report


def test_strict_does_not_pass_a_blocking_indicator_that_was_not_measured(tmp_path, capsys):
    root = make_root(tmp_path, 'io/leds')
    for name, options in (('a', {'raw_option': False}), ('b', {'crash': 'raw'})):
        interfaces = make_interfaces(tmp_path / name, **options)
        code, report = run_check(tmp_path, interfaces, root, '--strict', capsys=capsys)
        assert code == 1
        advice = report.split('### To fix')[1]
        assert 'not measured' in advice and 'generic blocks on opening' in advice
        assert run_check(tmp_path, interfaces, root, capsys=capsys)[0] == 0


def test_the_simulator_and_rewritten_indicators_stay_counted_when_not_measured(tmp_path, capsys):
    root = make_root(tmp_path, 'io/leds')
    for name, options in (
        ('a', {'programs_option': False}),
        ('b', {'simulator': {'crash': True}}),
    ):
        interfaces = make_interfaces(tmp_path / name, **options)
        code, _ = run_check(tmp_path, interfaces, root, '--strict', capsys=capsys)
        assert code == 0
    code, _ = run_check(tmp_path, interfaces, root, '--strict', '--no-simulator', capsys=capsys)
    assert code == 0


def test_regenerated_python_is_what_follows_the_header():
    project = (
        '"""\nInterface: steami\nBlocks: <x a="1"/>\n\nProjet généré par Vittascience.\n'
        'Il peut être importé\n\n"""\n\ns = """a"""\nprint(s)\n'
    )
    assert check.regenerated_python(project) == 's = """a"""\nprint(s)\n'
    with pytest.raises(ValueError, match='header'):
        check.regenerated_python('print(1)\n')


def test_capabilities_are_read_from_the_editor_sources(tmp_path):
    with_both = make_interfaces(tmp_path / 'a')
    assert check.has_raw(with_both) and check.has_programs(with_both)
    without = make_interfaces(tmp_path / 'b', raw_option=False, programs_option=False)
    assert not check.has_raw(without) and not check.has_programs(without)


def test_no_simulator_leaves_the_simulator_indicator_not_measured(tmp_path, capsys):
    root = make_root(tmp_path, 'io/leds')
    interfaces = make_interfaces(
        tmp_path, simulator={'results': {'io/leds': {'status': 'erreur', 'error': 'boom'}}}
    )
    code, report = run_check(
        tmp_path, interfaces, root, '--strict', '--no-simulator', capsys=capsys
    )
    assert code == 0
    assert (
        '| Python error in the simulator | not measured: not run here, see the blocs-simulator '
        'workflow |'
    ) in report
    assert '| Rewritten on opening | 0 of 1 |' in report
    assert not (interfaces / '.github' / 'scripts' / 'seen.json').exists()


def test_a_failed_regeneration_is_a_blocking_failure_not_a_rewrite(tmp_path, capsys):
    root = make_root(tmp_path, 'io/leds', 'io/buzzer')
    interfaces = make_interfaces(
        tmp_path,
        raw={'io__leds.py': {'equal': False, 'regen_error': 'TypeError: x is undefined'}},
    )
    code, report = run_check(tmp_path, interfaces, root, '--strict', capsys=capsys)
    assert code == 1
    assert '| Rewritten on opening | 0 of 2 |' in report
    assert '| Conversion failure or invalid Python | 1 |' in report
    assert 'regen error: TypeError: x is undefined' in report


def test_a_project_that_does_not_reopen_the_same_is_a_blocking_failure(tmp_path, capsys):
    root = make_root(tmp_path, 'io/leds', 'io/buzzer')
    interfaces = make_interfaces(tmp_path, raw={'io__leds.py': {'sync_diff': 'at 3: reload="a"'}})
    code, report = run_check(tmp_path, interfaces, root, '--strict', capsys=capsys)
    assert code == 1
    assert '| Conversion failure or invalid Python | 1 |' in report
    assert 'as written: sync diff: at 3: reload="a"' in report


def test_a_project_that_does_not_reopen_at_all_is_a_blocking_failure(tmp_path, capsys):
    # py2vitta then prints the error of the editor, and no difference.
    root = make_root(tmp_path, 'io/leds', 'io/buzzer')
    interfaces = make_interfaces(tmp_path, raw={'io__leds.py': {'reload_error': 'Error: boom'}})
    code, report = run_check(tmp_path, interfaces, root, '--strict', capsys=capsys)
    assert code == 1
    assert '| Conversion failure or invalid Python | 1 |' in report
    assert 'as written: reload error: Error: boom' in report


def test_an_empty_regenerated_program_is_a_blocking_failure_not_a_rewrite(tmp_path, capsys):
    root = make_root(tmp_path, 'io/leds')
    interfaces = make_interfaces(tmp_path, raw={'io__leds.py': {'equal': False, 'regen': ''}})
    code, report = run_check(tmp_path, interfaces, root, '--strict', capsys=capsys)
    assert code == 1
    assert '| Rewritten on opening | 0 of 1 |' in report
    assert '| Conversion failure or invalid Python | 1 |' in report


def test_a_regen_error_of_the_normalized_pass_is_counted_and_still_fails(tmp_path, capsys):
    root = make_root(tmp_path, 'io/leds', 'io/buzzer')
    interfaces = make_interfaces(
        tmp_path, normalized={'io__leds.py': {'regen_error': 'TypeError: x'}}
    )
    code, report = run_check(tmp_path, interfaces, root, '--strict', capsys=capsys)
    assert code == 1
    assert '| Conversion failure or invalid Python | 1 |' in report
    assert 'normalized: regen error: TypeError: x' in report


def test_a_record_without_output_or_error_is_a_failure_not_a_crash(tmp_path, capsys):
    root = make_root(tmp_path, 'io/leds', 'io/buzzer')
    interfaces = make_interfaces(
        tmp_path,
        normalized={'io__leds.py': {'drop_output': True}},
        raw={'io__buzzer.py': {'drop_output': True}},
    )
    code, report = run_check(tmp_path, interfaces, root, capsys=capsys)
    assert code == 0
    assert '| Conversion failure or invalid Python | 2 |' in report


def test_a_malformed_record_of_the_simulator_is_not_measured(tmp_path, capsys):
    root = make_root(tmp_path, 'io/leds')
    interfaces = make_interfaces(tmp_path, simulator={'malformed': True})
    code, report = run_check(tmp_path, interfaces, root, '--strict', capsys=capsys)
    assert code == 0
    assert '| Python error in the simulator | not measured: the report of the simulator' in report


def test_nothing_checked_is_not_a_good_zero(tmp_path, capsys):
    root = make_root(tmp_path, 'io/leds')
    (root / 'blocs-exemptes.txt').write_text('io  # nothing to check here\n')
    interfaces = make_interfaces(tmp_path)
    code, report = run_check(tmp_path, interfaces, root, '--strict', capsys=capsys)
    assert code == 1
    assert 'No example was checked: the job cannot pass without one.' in report
    assert '| Round trip equivalent | nothing checked |' in report
    assert '| Rewritten on opening | nothing checked |' in report
    assert '0 of 0' not in report


def test_the_examples_left_out_of_the_simulator_are_counted(tmp_path, capsys):
    root = make_root(tmp_path, 'io/leds', 'io/buzzer', 'io/sensor')
    interfaces = make_interfaces(
        tmp_path,
        raw={'io__leds.py': {'error': 'boom'}, 'io__buzzer.py': {'regen': 'def (:\n'}},
    )
    _, report = run_check(tmp_path, interfaces, root, capsys=capsys)
    assert (
        '| Python error in the simulator | 0 of 1 (2 left out: no regenerated Python) |' in report
    )
    interfaces = make_interfaces(
        tmp_path / 'b',
        raw={
            name: {'error': 'boom'} for name in ('io__leds.py', 'io__buzzer.py', 'io__sensor.py')
        },
    )
    _, report = run_check(tmp_path, interfaces, root, capsys=capsys)
    assert '| Python error in the simulator | no program to run (3 left out' in report
