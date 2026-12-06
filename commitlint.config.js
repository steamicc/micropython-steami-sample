// Commit messages: `type(scope): Capitalized description ending with a period.`
// The header holds at most 78 characters. Pull requests are squash-merged, so
// the same rules apply to their title (.github/workflows/pr-title.yml).
module.exports = {
  extends: ['@commitlint/config-conventional'],
  parserPreset: {
    parserOpts: {
      issuePrefixes: ['#'],
    },
  },
  rules: {
    'subject-case': [2, 'always', ['sentence-case']],
    'subject-full-stop': [2, 'always', '.'],
    'header-max-length': [2, 'always', 78],
    'scope-enum': [
      2,
      'always',
      [
        // Pages of examples/<page>/, named like the pages of
        // arduino-steami-sample.
        'activites',
        'avance',
        'batterie',
        'ble',
        'boussole',
        'carte',
        'communication',
        'distance',
        'ecran',
        'environnement',
        'installation',
        'io',
        'lumiere',
        'mcp23009e',
        'microphone',
        'mouvement',
        'premiers-programmes',
        'stockage',
        // Areas of the repository.
        'ci',
        'deps',
        'docs',
        'examples',
        'hooks',
        'modules',
        'readme',
        'scripts',
        'tests',
      ],
    ],
    // The types of the pull request title check (scripts/check-pr-title.sh).
    'type-enum': [
      2,
      'always',
      [
        'build',
        'chore',
        'ci',
        'docs',
        'feat',
        'fix',
        'perf',
        'refactor',
        'revert',
        'style',
        'test',
      ],
    ],
    'body-max-line-length': [1, 'always', 100],
  },
};
