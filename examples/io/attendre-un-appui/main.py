"""IO : attendre un appui.

Attend un appui sur l'un des sept boutons (A, B, MENU et les quatre flèches du D-PAD) et écrit
son nom sur la console série (`mpremote`) : `Bouton A`, `Bouton UP`... Le programme s'arrête
quand MENU est pressé, ou quand aucun bouton n'est pressé pendant 10 secondes.

Matériel : les boutons A, B et MENU et le D-PAD de la carte, sur toutes les révisions. Aucun
montage.

`wait_for_press(10000)` bloque jusqu'au prochain appui et rend le nom du bouton, ou `None` au
bout de 10 s. Les appuis faits avant l'appel sont ignorés.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from steami import Buttons

boutons = Buttons()
boutons.begin()

print('Appuyer sur un bouton (MENU pour finir)')
while True:
    nom = boutons.wait_for_press(10000)
    if nom is None:
        print('Aucun appui depuis 10 s : fin')
        break
    print('Bouton', nom)
    if nom == 'MENU':
        break
