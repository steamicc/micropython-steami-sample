"""Enregistre des mesures dans le fichier CSV du disque USB de la carte et sur la console.

Module commun : la version de référence est dans `modules/`, chaque exemple en
garde une copie (voir `modules/README.md`).

    from releve import Recorder

    recorder = Recorder('REACTION', 'essai;temps_ms', ecran)
    recorder.record(1, 312)

La puce DAPLink de la carte ne garde **qu'un seul fichier utilisateur**, partagé par tous les
programmes : `Recorder` le nomme `<name>.CSV`. Au démarrage, il lit le début du fichier :

- vide : il écrit l'en-tête (`header`) ;
- il commence par ce même en-tête : les lignes s'ajoutent à la suite, même après un redémarrage ;
- c'est le fichier d'une autre activité : l'écran dit « Autre fichier » ; B l'efface et crée le
  nouveau, A continue sans fichier (console seulement) et laisse l'ancien intact ;
- B tenu pendant le démarrage : le fichier est effacé tout de suite. Tenir B **jusqu'au message
  « Effacement »** (l'effacement prend de 0,4 s à 20 s selon le fichier).

`Recorder` crée son propre `steami.Buttons` pour lire A et B ; l'écran sert aux messages seulement
(« Effacement », « Pas de disque »... visibles 2 s quand ils signalent un échec). Chaque ligne va
dans le fichier et sur la console série ; une ligne qui contient `nan` n'est ni écrite ni affichée.
`ready` devient faux dès qu'une écriture échoue (disque absent ou plein) : les lignes suivantes
restent affichées sur la console. L'écriture dure environ 6 ms par octet, et 150 ms par tranche de
30 octets : `record_all()` regroupe les lignes pour l'accélérer.
"""

import time

from steami import Buttons, Steami, UsbFile

_BLOCK_BYTES = 240
_MESSAGE_MS = 2000
_ERASED = 0xFF


def _is_nan(value):
    if isinstance(value, str):
        return value.strip().lower() == 'nan'
    return value != value


def _has_nan(values):
    for value in values:
        if _is_nan(value):
            return True
    return False


def _first_line(header):
    """Compare le début du fichier à `header` : 'none' (pas de disque), 'empty', 'same', 'other'."""
    try:
        flash = Steami.daplink_flash()
        if flash is None:
            return 'none'
        sector = bytes(flash.read_sector(0))
    except OSError:
        return 'none'
    if sector[0] == _ERASED:
        return 'empty'
    wanted = header.encode()
    start = sector[: len(wanted) + 2]
    if start.startswith(wanted) and start[len(wanted) :][:1] in (b'\n', b'\r'):
        return 'same'
    return 'other'


class Recorder:
    """Un fichier `<name>.CSV` sur le disque USB, plus la console série."""

    def __init__(self, name, header, screen):
        self._file = UsbFile()
        self._screen = screen
        self.ready = False
        print(header)
        state = _first_line(header)
        if state == 'none':
            self._failure('--', 'Pas de disque')
            return
        buttons = Buttons()
        buttons.begin()
        erase = buttons.is_pressed('B')
        if state == 'other' and not erase:
            self._message('A', 'Autre fichier', 'B : effacer / A : sans fichier')
            while True:
                if buttons.was_pressed('B'):
                    erase = True
                    break
                if buttons.was_pressed('A'):
                    return
                time.sleep_ms(20)
        if erase and state != 'empty':
            self._message('...', 'Effacement')
            if not self._file.clear():
                self._failure('--', 'Effacement impossible')
                return
            state = 'empty'
        if not self._file.set_name(name, 'CSV'):
            self._failure('--', 'Pas de disque')
            return
        if state == 'empty' and not self._file.write_line(header):
            self._failure('--', 'Pas de disque')
            return
        self.ready = True

    def _message(self, text, detail, more=None):
        screen = self._screen
        screen.clear()
        screen.title('Relevé')
        screen.value(text)
        if more is None:
            screen.subtitle(detail)
        else:
            screen.subtitle(detail, more)
        screen.show()

    def _failure(self, text, detail):
        self._message(text, detail)
        time.sleep_ms(_MESSAGE_MS)

    def record(self, *values):
        """Écrit une ligne `;`-séparée. Rend False si une valeur est `nan` ou si l'écriture échoue."""
        if _has_nan(values):
            return False
        line = ';'.join(str(value) for value in values)
        print(line)
        if not self.ready:
            return False
        if not self._file.write_line(line):
            self.ready = False
            return False
        return True

    def _flush(self, block, count, done, total):
        """Écrit un bloc de lignes ; rend le nombre de lignes écrites."""
        if not block:
            return 0
        written = count if self.ready and self._file.write_line('\n'.join(block)) else 0
        if not written:
            self.ready = False
        text = '...' if total is None else '{} %'.format(done * 100 // total)
        self._message(text, 'Enregistrement')
        return written

    def record_all(self, rows, total=None):
        """Écrit des tuples d'un coup, en blocs d'au plus 240 octets : une écriture par bloc.

        `rows` peut être un générateur ; `total` (nombre de lignes) sert au pourcentage affiché,
        qui sinon vient de `len(rows)`. Rend le nombre de lignes écrites dans le fichier. Après un
        échec, plus rien n'est écrit mais les lignes restent affichées sur la console.
        """
        if total is None:
            try:
                total = len(rows)
            except TypeError:
                pass
        written = 0
        block = []
        size = 0
        done = 0
        for row in rows:
            done += 1
            if _has_nan(row):
                continue
            line = ';'.join(str(value) for value in row)
            print(line)
            if not self.ready:
                continue
            if block and size + len(line) + 1 > _BLOCK_BYTES:
                written += self._flush(block, len(block), done - 1, total)
                block = []
                size = 0
                if not self.ready:
                    continue
            block.append(line)
            size += len(line) + 1
        written += self._flush(block, len(block), done, total)
        return written
