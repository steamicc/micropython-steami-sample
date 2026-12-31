"""Communication : deux boutons Jacdac.

Demande d'appuyer sur le bouton de gauche, puis sur celui de droite : `choose()` attache chaque
objet au bouton touché. Ensuite, chaque appui affiche `gauche` ou `droite`. Ctrl-C arrête le
programme.

Matériel : deux modules Keycap Button de KittenBot, branchés sur le connecteur Jacdac de la
carte. `choose()` attend aussi longtemps qu'il faut et rappelle toutes les 5 s qu'il manque un
bouton libre (message J04).

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.74.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from jacdac import KeycapButton

gauche = KeycapButton.choose('Appuyer sur le bouton de gauche')
droite = KeycapButton.choose('Appuyer sur le bouton de droite')

while True:
    if gauche.was_pressed():
        print('gauche')
    if droite.was_pressed():
        print('droite')
    sleep_ms(20)
