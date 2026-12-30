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
  without a file (console only) and leaves the old file intact (« A : sans fichier », or
  « A : continuer » on the 128 px screen of the V1a and V1b);
- B held at start-up: the file is erased at once. Hold B **until the message « Effacement »**
  appears (erasing takes 0.4 s to 20 s).

**The file is limited to 16,000 bytes**, all start-ups together (800 to 1,600 lines of 10 to 20
bytes). Writing slows down as the file grows, and nothing was tried on a board above 16,320 bytes. **Firmware v0.86.1 or later**: before it, erasing a file of
more than 4 KB or writing around 12 KB could block the internal I2C bus (no sensor answers until
both the USB cable and the battery are disconnected). The recorder finds the size
of an existing file at start-up (binary search on its 256-byte sectors) and counts every write,
refused ones included. A write that would go over the limit is not sent: `ready` is `False`, the
public `full` is `True`, and the screen keeps « Fichier plein » (copy the file, then hold B at
start-up to erase). A file with less than 100 bytes free at start-up gives the same choice as
« Autre fichier » (B erases, A goes on without a file, `full` is `True`). `retry()` returns
`False` when `full`.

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

## `suivi.py`

`LongRecorder(name, header, screen, period_s=60)` paces the recordings that last hours or days, on
top of `releve.py`: copy **both** files next to the `main.py`. It adds two columns before the ones
of `header`: `temps_s`, the seconds since the start (pauses included, power cuts not included), and
`reprise`, 0 then one more after each restart. The program keeps its loop, its sensors and its
screen:

```python
suivi = LongRecorder('BRUIT', 'lieu;niveau_db', ecran)
while True:
    if suivi.update():
        suivi.record(lieu, niveau)
    if suivi.full:
        continue  # draw nothing: the screen keeps « Fichier plein »
```

- Empty file: A starts, and the first line is due at once. A then pauses and goes on.
- File that already holds lines (restart, power cut): the recording goes on alone after 30 s, from
  the time of the last complete line plus 1 s. A during these 30 s stops the countdown, the next A
  goes on. A counts as soon as the screen says « Lecture du fichier » (search of the last line, about
  15 sector reads), not before, during « Démarrage ».
- Disk that does not answer: tried for 10 s, then « Pas de disque » and `ready` is `False`. If a
  read fails later, while the file of this activity is opened, then during the search of the last
  line, each step is tried 6 times (about 1 min on a silent disk), with the same end: a line written
  without the last one would have a wrong time. With B held, the opening is tried once.

**Full file.** With the limit of `releve.py` and lines of about 22 bytes, a file holds 6 h at one line
per minute, 30 h at one line every 5 minutes: choose `period_s` for it. Then `full` is `True`, `ready`
and `running` are `False`, the waiting lines are lost, A does nothing and nothing is tried again.
`update()` draws « Fichier plein », with the number of lost lines, every 2 s: a program that draws
nothing while `full` keeps it on the screen. Same thing when the file is full at start-up and A is
chosen.

Attributes: `ready` (`False`: nothing is recorded until the restart, the program must keep saying
so on the screen), `full`, `lost` (lines that will never be written, to show when it is not 0),
`running`, `last` (the texts of the last line of the file at start-up, without the two common
columns, or `None`), `waiting` (lines not written yet), `time_s`, `resume_in` (seconds left before
the recording goes on alone, or 0) and `buttons`, the only `Buttons` object to use.

- `update(pressed=None) -> bool`: call it at each turn of the loop. A program that reads A itself
  gives the press (`True` or `False`): A must be read only once a turn. Returns `True` when a line
  is due. The deadlines are fixed; the missed ones are skipped.
- `record(*values) -> bool`: writes a line; `nan` gives an empty cell. A refused line waits in
  memory (10 lines at most; then the oldest is lost, and the screen says so for 2 s) and is tried
  again after 1, 2, then 5 periods. A pause tries at once, then `update()` goes on at the same pace:
  wait for `waiting` to be 0 before unplugging the board. A line may be written twice: `temps_s`
  tells. `False` while lines are waiting.
- `restart_period()`: waits for a whole period from now, without writing.
- `last_line(header) -> list | None`: the texts of the last complete line of the file, or `None`
  (no disk, no line, file of another activity). `header` is the whole first line of the file.
