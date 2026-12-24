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

## `releve.py`

`Recorder(name, header, screen)` records the measures of the ExAO activities (`examples/exao/`):
each line goes to `<name>.CSV` on the USB disk of the board (`;` separator, header written once,
button B held at start-up erases the file) and to the serial console.

- `record(*values) -> bool`: writes one line; `False` (nothing written) if a value is `nan` or if
  the disk is missing, in which case the line still goes to the console.
- `record_all(rows) -> int`: writes a list of tuples, returns the number of lines written (fast
  acquisitions kept in memory, written at the end).
- `ready`: `False` when there is no USB disk (the screen says « Pas de disque »).
