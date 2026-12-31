# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for scripts/check-pr-title.sh, the check of the pull request title."""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / 'scripts' / 'check-pr-title.sh'
WORKFLOWS = ROOT / '.github' / 'workflows'


def check(title: str, author: str | None = None) -> subprocess.CompletedProcess[str]:
    env = {k: v for k, v in os.environ.items() if k != 'PR_AUTHOR'}
    if author is not None:
        env['PR_AUTHOR'] = author
    return subprocess.run(
        ['bash', str(SCRIPT), title], capture_output=True, text=True, check=False, env=env
    )


@pytest.mark.parametrize(
    'title',
    [
        'feat(io): Add the tap counter example.',
        'fix(deps): Pin mpy-cross to the firmware version.',
        'feat: Add the examples of the STeaMi wiki.',
        'refactor(modules): Share the BLE helpers between the examples.',
        'ci: Check the imports of the examples against the frozen modules.',
        'test: Cover the module synchronisation with temporary projects.',
        'docs: Explain the release.',
        'chore: ' + 'A' * 70 + '.',
    ],
)
def test_valid_titles(title: str) -> None:
    result = check(title)
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize(
    ('title', 'reason'),
    [
        ('Add the wiki examples.', 'type'),
        ('feature: Add an example.', 'type'),
        ('feat(Button): Add an example.', 'type'),
        ('feat (io): Add an example.', 'type'),
        ('feat:Add an example.', 'type'),
        ('feat!: Add an example.', '!'),
        ('feat(io)!: Add an example.', '!'),
        ('feat(io): add an example.', 'uppercase'),
        ('feat(io): Add an example', 'period'),
        ('feat(io): Add an example .', 'space'),
        ('feat(io): ', 'uppercase'),
        ('chore: ' + 'A' * 71 + '.', 'at most 78'),
        ('feat: Add an example.\nSecond line.', 'one line'),
    ],
)
def test_invalid_titles(title: str, reason: str) -> None:
    result = check(title)
    assert result.returncode == 1
    assert '::error::' in result.stdout
    assert reason in result.stdout


# Titles of .github/dependabot.yml (prefix chore(deps)): version updates,
# grouped or not, and security updates.
DEPENDABOT_TITLES = [
    'chore(deps): bump the github-actions group across 1 directory with 3 updates',
    'chore(deps): bump the npm group with 2 updates',
    'chore(deps): bump lodash from 4.17.20 to 4.17.21',
    'chore(deps): bump husky from 9.1.6 to 9.1.7 in the npm group across 1 directory',
    # Dependabot takes the capital letter of the commits of the repository.
    'chore(deps): Bump js-yaml from 4.3.2 to 4.3.3',
]


def test_dependabot_prefix_matches_the_script() -> None:
    text = (ROOT / '.github' / 'dependabot.yml').read_text(encoding='utf-8')
    prefixes = re.findall(r'^\s*prefix:\s*\"([^\"]*)\"', text, re.MULTILINE)
    assert prefixes, 'no commit-message prefix in dependabot.yml'
    assert set(prefixes) == {'chore(deps)'}


def test_workflow_passes_the_author() -> None:
    text = (WORKFLOWS / 'pr-title.yml').read_text(encoding='utf-8')
    assert 'PR_AUTHOR: ${{ github.event.pull_request.user.login }}' in text


def test_workflow_and_script_accept_the_same_dependabot_titles() -> None:
    pattern = "== 'chore(deps): '[![:space:]]* ]]"
    assert pattern in SCRIPT.read_text(encoding='utf-8')
    assert pattern in (WORKFLOWS / 'pr-title.yml').read_text(encoding='utf-8')


def test_each_folder_of_examples_is_a_scope() -> None:
    config = (ROOT / 'commitlint.config.js').read_text(encoding='utf-8')
    scopes = set(re.findall(r"^        '([a-z0-9-]+)',$", config, re.MULTILINE))
    folders = {path.name for path in (ROOT / 'examples').iterdir() if path.is_dir()}
    assert folders - scopes == set(), 'folders of examples/ missing from commitlint.config.js'


@pytest.mark.parametrize('title', DEPENDABOT_TITLES)
def test_dependabot_titles_pass_for_dependabot(title: str) -> None:
    result = check(title, 'dependabot[bot]')
    assert result.returncode == 0, result.stdout + result.stderr
    assert 'Dependabot' in result.stdout


@pytest.mark.parametrize('title', DEPENDABOT_TITLES)
@pytest.mark.parametrize('author', [None, '', 'nedseb', 'dependabot', 'github-actions[bot]'])
def test_dependabot_titles_fail_for_anyone_else(title: str, author: str | None) -> None:
    result = check(title, author)
    assert result.returncode == 1
    assert '::error::' in result.stdout


@pytest.mark.parametrize(
    ('title', 'reason'),
    [
        # A type that releases, or anything but chore(deps): the usual rules.
        ('fix(deps): bump lodash from 4.17.20 to 4.17.21', 'uppercase'),
        ('chore: bump lodash from 4.17.20 to 4.17.21', 'uppercase'),
        ('chore(deps):  bump lodash', 'uppercase'),
        ('chore(deps): ', 'uppercase'),
        ('chore(deps): bump lodash\nfeat: Second line.', 'one line'),
    ],
)
def test_other_dependabot_titles_follow_the_rules(title: str, reason: str) -> None:
    result = check(title, 'dependabot[bot]')
    assert result.returncode == 1
    assert reason in result.stdout


def test_retitled_dependabot_pull_request_is_checked() -> None:
    assert check('fix(deps): Bump lodash to 4.17.21.', 'dependabot[bot]').returncode == 0


def test_bad_call() -> None:
    result = subprocess.run(['bash', str(SCRIPT)], capture_output=True, text=True, check=False)
    assert result.returncode == 2
