# Common modules

This folder holds the **reference copy** of the modules shared by several
examples (for example a BLE helper). An example runs alone on the board, so each
project folder that needs a module holds **its own copy**, next to its `main.py`.

The rule:

- Edit a module **here only**, never in a project.
- Run `python scripts/sync-modules.py` to copy it into every project folder that
  already holds a file of the same name.
- CI runs `python scripts/sync-modules.py --check` and fails when a copy differs
  from the reference.

To use a module in a new project, copy it next to the `main.py` of the project
(or run the script after creating an empty file of that name).
