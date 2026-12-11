"""Fiche I-Novmicro : utiliser des boutons-poussoirs.

D'après la fiche Utiliser des boutons-poussoirs du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM, CC BY-SA 4.0.

Un duel de réflexes : le premier des boutons A et B appuyé allume sa LED (A : rouge, B : bleue),
qui reste allumée tant que le bouton est tenu. Pendant ce tour, l'autre bouton est sans effet.
Un nouveau tour ne commence que quand les deux boutons sont relâchés : les LED s'éteignent alors.
Les LED sont éteintes quand le programme s'arrête (Ctrl-C avec `mpremote`).

Matériel : les boutons A et B et la LED RVB de la carte, sur toutes les révisions. Aucun montage.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . run main.py`.
"""

from time import sleep_ms

from steami import Buttons, Led

boutons = Buttons()
boutons.begin()
leds = Led()

# Drapeau : un appui est-il possible pour le tour en cours ?
# Tant qu'il est faux, aucune LED ne réagit avant que les deux boutons soient relâchés.
tour_libre = True

try:
    while True:
        a_actif = boutons.is_pressed('A')
        b_actif = boutons.is_pressed('B')

        if not a_actif and not b_actif:
            # Les deux boutons sont relâchés : LED éteintes, le tour suivant s'ouvre.
            leds.off()
            tour_libre = True
        elif tour_libre and a_actif:
            # Premier appui du tour, sur A : LED rouge.
            leds.on(Led.RED)
            tour_libre = False
        elif tour_libre and b_actif:
            # Premier appui du tour, sur B : LED bleue.
            leds.on(Led.BLUE)
            tour_libre = False

        sleep_ms(20)
finally:
    leds.off()
