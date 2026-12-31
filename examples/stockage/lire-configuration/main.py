"""Stockage : lire la configuration.

Affiche le nom de la carte, le code de révision, la révision reconnue et la façon dont elle a été
trouvée (`config` ou `probe`), puis se termine. Ne modifie rien. Affiche un message quand le
firmware DAPLink n'a pas de zone de configuration : il faut alors le mettre à jour.

Matériel : zone de configuration du DAPLink, aucun montage. `board_name` et `board_revision` valent
`None` quand la zone ne contient pas ces valeurs. Même programme sur toutes les révisions.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from steami import Steami

Steami.begin()  # reconnaît la release, au besoin par la zone de configuration
config = Steami.config()
if config is None:
    print('Pas de zone de configuration : mettre à jour le DAPLink')
else:
    print('Nom de la carte :', config.board_name)
    print('Code de révision :', config.board_revision)
    print('Release :', Steami.release_name(), '- trouvée par :', Steami.origin())
