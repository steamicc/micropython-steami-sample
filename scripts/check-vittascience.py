#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Report which examples convert to Vittascience blocks.

Every example `examples/<page>/<example>/` that `blocs-exemptes.txt` does not exempt is given
to py2vitta (`.github/scripts/py2vitta.py` of steamicc/interfaces, at the commit pinned by
`interfaces.json`), with `--strict --require-equal`: the example converts when py2vitta builds
blocks with no generic block, the project reopens in block mode, and the blocks regenerate the
program exactly (once py2vitta has normalized it).

The program given to py2vitta is `main-vittascience.py` when the example has one (a variant
written the way the blocks regenerate it), else `main.py`, without its leading docstring and
the blank lines after it, by the rule of the wiki; the rest is kept byte for byte.

`blocs-exemptes.txt`, at the root of the repository, holds one entry per line: `<page>`
(the whole page, e.g. a driver page) or `<page>/<example>`, then `  # reason`. The reason is
mandatory for an example. Blank lines and lines starting with `#` are ignored. An entry that
names no page or example of `examples/` is an error.

The report is Markdown: the counts, the counts per page, then one row per example checked
(source, result, first lines of the difference or the error) and the exemptions. It is
written to stdout, and appended to `$GITHUB_STEP_SUMMARY` when that variable is set. The raw
output of py2vitta goes to stderr.

Usage: check-vittascience.py INTERFACES_DIR [--strict] [--root ROOT]

INTERFACES_DIR is a checkout of steamicc/interfaces (py2vitta needs Node.js and Chrome).
Exit codes: 0 report written (even with failures, unless --strict); 1 with --strict, at least
one example does not convert; 2 bad exemption file or pin, or py2vitta gave no report.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import signal
import subprocess
import sys
import tempfile

from pathlib import Path
from typing import NamedTuple

EXEMPTIONS = 'blocs-exemptes.txt'
PIN = 'interfaces.json'
VARIANT = 'main-vittascience.py'
PY2VITTA = Path('.github/scripts/py2vitta.py')

ENTRY = re.compile(
    r'^(?P<path>[a-z0-9]+(?:-[a-z0-9]+)*(?:/[a-z0-9]+(?:-[a-z0-9]+)*)?)\s*(?:#(?P<reason>.*))?$'
)
SHA = re.compile(r'^[0-9a-f]{40}$')
# The blank lines after the docstring, as the wiki removes them.
BLANK_LINES = re.compile(r'^(?:[ \t]*\r?\n)+')
# Header line of a file in the output of py2vitta: `[OK] name.py -> ...`, `[ERROR] name.py: ...`.
HEADER = re.compile(r'^\[(?P<status>OK|WARN|ERROR)\] (?P<name>\S+?\.py)(?: -> |: )')

# Seconds py2vitta may take on all the examples (about 35 s for 106 of them in 2026).
PY2VITTA_TIMEOUT = 15 * 60

MAX_DETAIL_LINES = 6
MAX_DETAIL_WIDTH = 120


class Row(NamedTuple):
    identifier: str
    source: str
    result: str
    details: list[str]


def parse_exemptions(text: str, known: set[str]) -> dict[str, str]:
    """The entries of `blocs-exemptes.txt`, path -> reason ('' for a page without one).

    `known` holds the pages and the `page/example` identifiers of `examples/`. Every problem is
    collected, and a ValueError lists them all.
    """
    exemptions: dict[str, str] = {}
    problems: list[str] = []
    for number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith('#'):
            continue
        match = ENTRY.match(stripped)
        if not match:
            problems.append(f'line {number}: expected `<page>` or `<page>/<example>  # reason`')
            continue
        path, reason = match['path'], (match['reason'] or '').strip()
        if path not in known:
            problems.append(f'line {number}: unknown page or example {path}')
        elif path in exemptions:
            problems.append(f'line {number}: {path} is listed twice')
        elif '/' in path and not reason:
            problems.append(f'line {number}: {path} needs a reason (`  # reason`)')
        else:
            exemptions[path] = reason
    for path in exemptions:
        page = path.split('/')[0]
        if '/' in path and page in exemptions:
            problems.append(f'{path}: already exempted by its page {page}')
    if problems:
        raise ValueError('\n'.join(f'{EXEMPTIONS}: {problem}' for problem in problems))
    return exemptions


def is_exempted(identifier: str, exemptions: dict[str, str]) -> bool:
    return identifier in exemptions or identifier.split('/')[0] in exemptions


def list_examples(examples: Path) -> list[str]:
    """The `page/example` identifiers of the folders of `examples` that hold a main.py."""
    return sorted(
        f'{main.parent.parent.name}/{main.parent.name}' for main in examples.glob('*/*/main.py')
    )


def choose_source(example: Path) -> Path:
    variant = example / VARIANT
    return variant if variant.is_file() else example / 'main.py'


def strip_docstring(text: str) -> str:
    """`text` without its leading docstring and the blank lines after it, as the wiki shows it.

    A literal port of stripSampleDocstring (plugins/remark-code-file.js of
    steamicc/wiki_steami): only a text that starts, at its first character, with triple quotes
    whose closing quotes end their line is changed; the rest is kept byte for byte. A comment,
    a blank line or a string prefix (`r`) before the quotes, code after the closing quotes, an
    unclosed docstring or a text left blank: nothing is removed.
    """
    quotes = text[:3]
    if quotes not in ('"""', "'''"):
        return text
    i = 3
    while i < len(text) and not text.startswith(quotes, i):
        i += 2 if text[i] == '\\' else 1
    if i >= len(text):
        return text
    end = i + 3
    end_of_line = text.find('\n', end)
    if end_of_line == -1 or text[end:end_of_line].strip():
        return text
    rest = BLANK_LINES.sub('', text[end_of_line + 1 :], count=1)
    return text if not rest.strip() else rest


def read_pin(path: Path) -> dict[str, str]:
    """The content of `interfaces.json`: `{"ref": ..., "commit": <40 hex>}`."""
    pin = json.loads(path.read_text(encoding='utf-8'))
    if (
        not isinstance(pin, dict)
        or not isinstance(pin.get('ref'), str)
        or not pin['ref']
        or not isinstance(pin.get('commit'), str)
        or not SHA.match(pin['commit'])
    ):
        raise ValueError(f'{path}: expected {{"ref": "<branch>", "commit": "<40 hex>"}}')
    return pin


def parse_py2vitta_output(stdout: str) -> dict[str, tuple[str, list[str]]]:
    """The status and the indented lines of each file in the output of py2vitta, by file name.

    The lines lose their first four spaces: a message then starts with `! `, a line of the
    difference with two spaces and the line of `difflib` (`-`, `+`, ` ` or `@@`).
    """
    parsed: dict[str, tuple[str, list[str]]] = {}
    current: list[str] | None = None
    for line in stdout.splitlines():
        header = HEADER.match(line)
        if header:
            current = []
            parsed[header['name']] = (header['status'], current)
        elif current is not None and line.startswith('    '):
            current.append(line[4:].rstrip())
    return parsed


def shorten(lines: list[str]) -> list[str]:
    return [
        line if len(line) <= MAX_DETAIL_WIDTH else line[: MAX_DETAIL_WIDTH - 1] + '…'
        for line in lines[:MAX_DETAIL_LINES]
    ]


def classify(entry: dict, output: tuple[str, list[str]] | None) -> tuple[str, list[str]]:
    """The result of one example (`pass` or why it fails) and the lines that explain it.

    `entry` is the record of the JSON report of py2vitta; `output` the status and the lines of
    the file in its stdout (the JSON report has neither the difference nor the sync state).
    """
    status, lines = output if output else ('', [])
    if entry.get('error'):
        return 'error', shorten([line.strip() for line in str(entry['error']).splitlines()])
    diff = [
        line[2:]
        for line in lines
        if line[:3] in ('  +', '  -')
        and not line.startswith(('  +++', '  ---'))
        and line[3:].strip()
    ]
    messages = [line[2:] for line in lines if line.startswith('! ') and 'differs' not in line]
    if entry.get('generic'):
        # A generic block can span several lines of code: one line each in the table.
        generic = [' '.join(str(g).split()) for g in entry['generic']]
        return 'generic blocks', shorten(generic + diff)
    if not entry.get('equal'):
        return 'differs', shorten(diff or messages)
    if status != 'OK':
        return 'not synced', shorten(messages)
    return 'pass', []


def cell(lines: list[str]) -> str:
    if not lines:
        return ''
    text = '<br>'.join(html.escape(line, quote=False) for line in lines)
    return '<code>' + text.replace('|', '\\|') + '</code>'


def build_report(
    rows: list[Row], exemptions: dict[str, str], exempted: list[str], pin: dict[str, str]
) -> str:
    passed = sum(row.result == 'pass' for row in rows)
    failed = len(rows) - passed
    out = [
        '## Vittascience blocks',
        '',
        f'py2vitta of steamicc/interfaces `{pin["ref"]}` at `{pin["commit"][:7]}`'
        ' (`--strict --require-equal`).',
        '',
        f'**{passed} of {len(rows)}** checked examples convert to blocks: '
        f'{failed} fail, {len(exempted)} exempted.',
        '',
        '| Page | Checked | Pass | Fail | Exempted |',
        '| --- | ---: | ---: | ---: | ---: |',
    ]
    pages = sorted(
        {row.identifier.split('/')[0] for row in rows} | {e.split('/')[0] for e in exempted}
    )
    for page in pages:
        mine = [row for row in rows if row.identifier.split('/')[0] == page]
        ok = sum(row.result == 'pass' for row in mine)
        skipped = sum(e.split('/')[0] == page for e in exempted)
        out.append(f'| {page} | {len(mine)} | {ok} | {len(mine) - ok} | {skipped} |')
    out += [
        '',
        '| Example | Source | Result | First lines of the difference or the error |',
        '| --- | --- | --- | --- |',
    ]
    for row in sorted(rows, key=lambda r: (r.result == 'pass', r.identifier)):
        out.append(f'| `{row.identifier}` | `{row.source}` | {row.result} | {cell(row.details)} |')
    if exemptions:
        out += ['', '### Exempted', '']
        for path, reason in sorted(exemptions.items()):
            count = sum(e == path or e.startswith(path + '/') for e in exempted)
            plural = 'example' if count == 1 else 'examples'
            out.append(f'- `{path}` ({count} {plural}): {reason or "no reason given"}')
    return '\n'.join(out) + '\n'


def prepared_name(identifier: str) -> str:
    return identifier.replace('/', '__') + '.py'


def run_py2vitta(
    interfaces: Path, inputs: list[Path], work: Path, timeout: int = PY2VITTA_TIMEOUT
) -> tuple[list[dict], str]:
    """The JSON report and the stdout of one run of py2vitta on every input."""
    report = work / 'report.json'
    # A session of its own: on a timeout, Chrome and the HTTP server that py2vitta started
    # are killed with it.
    process = subprocess.Popen(
        [
            sys.executable,
            '-B',
            str(interfaces / PY2VITTA),
            *map(str, inputs),
            '--out-dir',
            str(work / 'projects'),
            '--strict',
            '--require-equal',
            '--report',
            str(report),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    try:
        stdout, stderr = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        stdout, stderr = process.communicate()
        sys.stderr.write(stdout + stderr)
        raise RuntimeError(f'py2vitta did not finish within {timeout} s: stopped') from None
    sys.stderr.write(stdout + stderr)
    if not report.is_file():
        raise RuntimeError(f'py2vitta wrote no report (exit {process.returncode})')
    return json.loads(report.read_text(encoding='utf-8')), stdout


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('interfaces', type=Path, help='checkout of steamicc/interfaces')
    parser.add_argument(
        '--strict', action='store_true', help='exit 1 if an example does not convert'
    )
    parser.add_argument(
        '--root',
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help='root of the repository (default: this repository)',
    )
    args = parser.parse_args(argv[1:])
    root: Path = args.root

    examples = list_examples(root / 'examples')
    known = set(examples) | {identifier.split('/')[0] for identifier in examples}
    exemptions_file = root / EXEMPTIONS
    try:
        text = exemptions_file.read_text(encoding='utf-8') if exemptions_file.is_file() else ''
        exemptions = parse_exemptions(text, known)
        pin = read_pin(root / PIN)
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 2
    if not (args.interfaces / PY2VITTA).is_file():
        print(f'{args.interfaces / PY2VITTA}: not found', file=sys.stderr)
        return 2

    exempted = [i for i in examples if is_exempted(i, exemptions)]
    checked = [i for i in examples if not is_exempted(i, exemptions)]
    sources = {i: choose_source(root / 'examples' / i) for i in checked}
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        inputs = []
        for identifier, source in sources.items():
            with open(source, encoding='utf-8', newline='') as file:
                text = strip_docstring(file.read())
            prepared = work / 'inputs' / prepared_name(identifier)
            prepared.parent.mkdir(exist_ok=True)
            with open(prepared, 'w', encoding='utf-8', newline='') as file:
                file.write(text)
            inputs.append(prepared)
        try:
            entries, stdout = run_py2vitta(args.interfaces, inputs, work) if inputs else ([], '')
        except RuntimeError as error:
            print(error, file=sys.stderr)
            return 2

    by_name = {Path(entry['input']).name: entry for entry in entries}
    output = parse_py2vitta_output(stdout)
    rows = []
    for identifier, source in sources.items():
        name = prepared_name(identifier)
        entry = by_name.get(name, {'error': 'missing from the report of py2vitta'})
        result, details = classify(entry, output.get(name))
        rows.append(Row(identifier, source.name, result, details))

    report = build_report(rows, exemptions, exempted, pin)
    print(report, end='')
    summary = os.environ.get('GITHUB_STEP_SUMMARY')
    if summary:
        with open(summary, 'a', encoding='utf-8') as file:
            file.write(report)
    failed = sum(row.result != 'pass' for row in rows)
    return 1 if args.strict and failed else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
