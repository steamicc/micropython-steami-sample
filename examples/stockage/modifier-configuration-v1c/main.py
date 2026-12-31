"""Stockage : modifier la configuration (V1c).

Réécrit toute la zone de configuration : code de révision 131 (V1c de série ; un prototype a le
code 130) et nom STeaMi-07. Le programme relit d'abord la zone avec `load_strict()` (jusqu'à trois
fois si elle paraît vide), affiche `Avant :` suivi du code et du nom actuels, enregistre avec
`save()`, affiche `Enregistré`, puis se termine. Il n'écrit rien quand la zone n'est pas du JSON
valide ou qu'elle paraît vide alors que la carte y avait lu des réglages.

Ne pas interrompre le programme (bouton Reset, câble USB, Ctrl-C) pendant `save()` : entre
l'effacement et l'écriture, la zone est vide. Lancer d'abord `show_config.py` de `steami_config` et
noter ce qu'il affiche.

Matériel : zone de configuration du DAPLink, aucun montage. Programme réservé à une carte V1c : un
code faux fait prendre la carte pour une autre révision. Il écrit le code d'une carte de série ; le
code de révision s'écrit une seule fois, par exemple par l'enseignant.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Steami

config = Steami.config()
if config is None:
    print('Pas de zone de configuration : mettre à jour le DAPLink')
else:
    reglages_au_demarrage = not config.is_empty()  # lus par la carte au démarrage
    try:
        # Une lecture ratée ressemble à une zone vide : relire avant d'écrire.
        for essai in range(3):
            if essai:
                sleep_ms(200)
            config.load_strict()  # refuse un contenu qui n'est pas du JSON valide
            if not config.is_empty():
                break
    except ValueError:
        print('La zone ne contient pas de JSON valide : rien changé')
    else:
        if reglages_au_demarrage and config.is_empty():
            print("La zone paraît vide alors qu'elle avait des réglages : rien écrit")
        else:
            print('Avant :', config.board_revision, config.board_name)
            config.board_revision = 131  # V1c de série
            config.board_name = 'STeaMi-07'
            config.save()  # réécrit toute la zone
            print('Enregistré')
