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
each line goes to `<name>.CSV` on the USB disk of the board (`;` separator) and to the serial
console. The DAPLink chip keeps **one user file only**, shared by every program, so at start-up
the recorder reads the start of the file:

- empty: it writes the header;
- same header: the lines are appended, even after a restart;
- another file: the screen says « Autre fichier »; B erases it and creates the new one, A goes on
  without a file (console only) and leaves the old file intact;
- B held at start-up: the file is erased at once. Hold B **until the message « Effacement »**
  appears (erasing takes 0.4 s to 20 s).

**The file is limited to 8,000 bytes**, all start-ups together (400 to 800 lines of 10 to 20 bytes).
Measured on a V1c on 2026-12-25: writing slows down as the file grows, fails around 12.3 KB, and
then the internal I2C bus stays blocked (no sensor answers any more). The recorder finds the size
of an existing file at start-up (binary search on its 256-byte sectors) and counts every write,
refused ones included. A write that would go over the limit is not sent: `ready` is `False`, the
public `full` is `True`, and the screen keeps « Fichier plein » (copy the file, then hold B at
start-up to erase). A file with less than 100 bytes free at start-up gives the same choice as
« Autre fichier » (B erases, A goes on without a file, `full` is `True`). `retry()` returns
`False` when `full`. Raise the limit when the DAPLink is fixed.

Failure messages stay on the screen for 2 s. `ready` is `False` when there is no disk and after
any failed write: the next lines are only printed.

- `retry() -> bool`: after a refused write, allows a new attempt and returns `ready`. No effect
  when `ready` is already true. Returns `False` and changes nothing when start-up never opened the
  file (no disk, « A : sans fichier », refused erase or header): the file of another activity is
  never written. After a successful `retry()` the next write starts with a line break (the refused
  line may have been written in part). It writes nothing itself. Without it, a failed write stops
  the recording until the restart.
- `record(*values) -> bool`: writes one line; `False` (nothing written) if a value is `nan` (or
  the text `'nan'`) or if the write failed.
- `record_all(rows, total=None) -> int`: joins the lines in blocks of at most 240 bytes, one write
  per block (a write costs about 150 ms per 30 bytes, full or not), shows « Enregistrement » with a
  percentage (`total`, or `len(rows)`; none for a generator without `total`), and returns the
  number of lines written. After a failed block it stops writing and only prints.
