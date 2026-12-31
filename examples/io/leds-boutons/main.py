"""Activité « LED et boutons » : A, B et MENU allument ou éteignent les LED rouge, verte et bleue.

Chaque appui sur un bouton change l'état d'une LED : A pour la rouge, B pour la verte, MENU
pour la bleue. Un appui est compté une fois, même s'il est tenu, et la console série
(`mpremote`) écrit une ligne par appui :
  A_BUTTON pressed
Les trois LED sont éteintes quand le programme s'arrête (Ctrl-C dans la console).

Matériel : les boutons A, B et MENU et la LED RVB de la carte, sur toutes les révisions.
Aucun montage. Les LED sont allumées ou éteintes, sans variation d'intensité.

`Buttons.was_pressed()` rend vrai une fois par appui, après un anti-rebond de 20 ms fait
par la couche steami : le programme n'a besoin ni de résistance de rappel, ni de pause
après un appui. Un appui qui tombe entre deux tours de boucle n'est pas manqué : A, B et
MENU sont suivis par interruption. `begin()` cherche aussi le D-pad, qui n'est pas utilisé
ici : s'il ne répond pas, les trois boutons marchent quand même.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Buttons, Led

PAUSE_MS = 10  # entre deux lectures des boutons

# Un bouton, sa LED et le texte écrit à chaque appui.
LIAISONS = (
    ('A', Led.RED, 'A_BUTTON pressed'),
    ('B', Led.GREEN, 'B_BUTTON pressed'),
    ('MENU', Led.BLUE, 'MENU_BUTTON pressed'),
)

boutons = Buttons()
boutons.begin()
leds = Led()

try:
    while True:
        for bouton, couleur, message in LIAISONS:
            if boutons.was_pressed(bouton):
                print(message)
                leds.toggle(couleur)
        sleep_ms(PAUSE_MS)
finally:
    leds.off()
