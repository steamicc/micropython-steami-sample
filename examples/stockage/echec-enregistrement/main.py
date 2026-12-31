"""Stockage : l'échec d'un enregistrement.

Réécrit toute la zone de configuration : nom STeaMi-07. Le programme appelle `save()` jusqu'à
trois fois : il affiche `Enregistré` et s'arrête au premier succès ; sur une erreur
`SteamiConfigSaveError`, il affiche `Échec :` suivi du texte de l'erreur, et s'arrête sans
réessayer quand la zone n'a pas été touchée. Puis le programme se termine.

Ne pas interrompre le programme pendant `save()` : entre l'effacement et l'écriture, la zone est
vide. Quand `zone_may_be_empty` vaut `True`, le code de révision, le nom et les calibrations
enregistrés peuvent être perdus ; la copie en mémoire les garde, et un nouveau `save()` peut les
réécrire. Lancer d'abord `show_config.py` de `steami_config` et noter ce qu'il affiche.

Matériel : zone de configuration du DAPLink, aucun montage. Même programme sur toutes les
révisions.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Steami
from steami_config import SteamiConfigSaveError

config = Steami.config()
if config is None:
    print('Pas de zone de configuration : mettre à jour le DAPLink')
else:
    # Une lecture ratée ressemble à une zone vide : relire avant d'écrire, car save() réécrit tout.
    for _ in range(3):
        if not config.is_empty():
            break
        sleep_ms(200)
        config.load_strict()  # refuse un contenu qui n'est pas du JSON valide
    config.board_name = 'STeaMi-07'
    for essai in range(3):
        try:
            config.save()
            print('Enregistré')
            break
        except SteamiConfigSaveError as erreur:
            print('Échec :', erreur)
            if not erreur.zone_may_be_empty:
                break  # la zone n'a pas été touchée : inutile de réessayer
