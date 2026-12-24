"""Enregistre des mesures dans un fichier CSV du disque USB de la carte et sur la console.

Module commun : la version de référence est dans `modules/`, chaque exemple en
garde une copie (voir `modules/README.md`).

    from releve import Recorder

    recorder = Recorder('REACTION', 'essai;temps_ms', ecran)
    recorder.record(1, 312)

Au démarrage, `Recorder` crée son propre `steami.Buttons` pour lire le bouton B : tenu pendant le
démarrage, il efface le fichier. L'en-tête s'écrit quand le fichier est vide, donc une seule fois :
après un redémarrage, les lignes s'ajoutent à la suite. L'écran sert seulement à dire
« Effacement » ou « Pas de disque ». Chaque ligne va dans le fichier (si le disque répond) et sur
la console série ; une ligne qui contient `nan` n'est ni écrite ni affichée.
"""

from steami import Buttons, UsbFile


def _has_nan(values):
    for value in values:
        if value != value:
            return True
    return False


class Recorder:
    """Un fichier `<name>.CSV` sur le disque USB, plus la console série."""

    def __init__(self, name, header, screen):
        self._file = UsbFile()
        self.ready = bool(self._file.set_name(name, 'CSV'))
        if self.ready:
            buttons = Buttons()
            buttons.begin()
            if buttons.is_pressed('B'):
                self._message(screen, '...', 'Effacement')
                self._file.clear()
            if self._file.is_empty():
                self._file.write_line(header)
        else:
            self._message(screen, '--', 'Pas de disque')
        print(header)

    @staticmethod
    def _message(screen, text, detail):
        screen.clear()
        screen.title('Relevé')
        screen.value(text)
        screen.subtitle(detail)
        screen.show()

    def record(self, *values):
        """Écrit une ligne `;`-séparée. Rend False si une valeur est `nan` ou si l'écriture échoue."""
        if _has_nan(values):
            return False
        line = ';'.join(str(value) for value in values)
        print(line)
        if not self.ready:
            return False
        return bool(self._file.write_line(line))

    def record_all(self, rows):
        """Écrit une liste de tuples d'un coup. Rend le nombre de lignes écrites dans le fichier."""
        written = 0
        for row in rows:
            if self.record(*row):
                written += 1
        return written
