"""D-PAD : la navigation dans un menu, version en blocs.

Écrit comme les blocs le régénèrent. Haut et bas parcourent le menu, droite affiche la mesure
choisie, gauche revient au menu. Les valeurs sont mesurées, alors que `main.py` affiche des nombres
écrits d'avance.

Matériel : la croix et l'écran de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Battery
from steami import Buttons
from steami import Humidity
from steami import Pressure
from steami import Screen

steami_screen = Screen()
steami_screen.begin()
steami_buttons = Buttons()
steami_battery = Battery()
steami_humidity = Humidity()
steami_pressure = Pressure()


def dessiner_menu(choix):
    steami_screen.clear()
    steami_screen.title('MENU')
    steami_screen.menu(['Batterie', 'Pression', 'Humidité'], selected=int(choix))
    steami_screen.subtitle('Droite : voir')
    steami_screen.show()


def dessiner_mesure(choix):
    steami_screen.clear()
    if choix == 0:
        steami_screen.title('Batterie')
        steami_screen.value(steami_battery.percent(), unit='%')
    elif choix == 1:
        steami_screen.title('Pression')
        steami_screen.value(round(steami_pressure.read()), unit='hPa')
    else:
        steami_screen.title('Humidité')
        steami_screen.value(round(steami_humidity.read()), unit='%')
    steami_screen.subtitle('Gauche : retour')
    steami_screen.show()


choix = 0
dessiner_menu(choix)
while True:
    bouton = steami_buttons.wait_for_press()
    if bouton == 'UP':
        choix = (choix + 2) % 3
        dessiner_menu(choix)
    elif bouton == 'DOWN':
        choix = (choix + 1) % 3
        dessiner_menu(choix)
    elif bouton == 'RIGHT':
        dessiner_mesure(choix)
    elif bouton == 'LEFT':
        dessiner_menu(choix)
