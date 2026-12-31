"""Carte : une station météo sur quatre pages de l'écran.

  - Température : la température au centre ;
  - Humidité : l'humidité sur une jauge bleue ;
  - Pression : un graphe des 40 dernières pressions, de 950 à 1050 hPa ;
  - Boussole : la rose des vents, avec son aiguille vers le nord.

RIGHT ou A affiche la page suivante, LEFT ou B la page précédente. Sur une V1a ou une V1b, une
main qui balaie vers la droite au-dessus du capteur de gestes affiche aussi la page suivante.
Une liste garde les 40 dernières pressions : une lecture toutes les 200 ms environ, donc la courbe
montre les 8 dernières secondes et se décale vers la gauche. Au démarrage, la console série
(`mpremote`) écrit la liste des composants de la carte (`Steami.print_info()`). Sur une V1c, qui
n'a pas de capteur de gestes, la bibliothèque écrit aussi un message E20 et le programme continue
avec les boutons seuls. Boucle sans fin : Ctrl-C arrête le programme et efface l'écran.

Matériel : la carte seule, sans montage. Le même programme tourne sur toutes les révisions : les
classes `steami` choisissent les capteurs, et l'écran se met en page pour le panneau trouvé (OLED
de 128 px à 16 niveaux de gris sur une V1a ou une V1b, TFT couleur de 240 px sur une V1c). La
jauge bleue est dessinée en gris 10 sur l'écran gris : le bleu y donne le gris 6, celui du fond de
la jauge, et l'arc ne se verrait pas.

L'écran est créé avant les capteurs, au début du programme : l'image de la V1c est un grand bloc
de mémoire, plus facile à obtenir tant que le tas est vide.

Si un capteur ne répond pas, sa mesure vaut `nan` : la page affiche `--` à la place de la valeur,
la courbe a un trou, et la boussole dessine sa rose sans aiguille.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

import math
from time import sleep_ms

from steami import (
    Buttons,
    Compass,
    Gesture,
    Humidity,
    Pressure,
    Screen,
    Steami,
    Temperature,
)
from steami_screen import BLUE, RED

ecran = Screen()
ecran.begin()  # réserve l'image en mémoire, au début du programme
temperature = Temperature()
humidite = Humidity()
pression = Pressure()
boussole = Compass()
boutons = Buttons()
gestes = Gesture()  # V1a et V1b seulement
for fonction in (temperature, humidite, pression, boussole, boutons):
    fonction.begin()
a_des_gestes = gestes.begin()  # sur une V1c : écrit E20 et rend False
Steami.print_info()

# Le bleu est le gris 6 sur l'OLED, comme le fond de la jauge : le remonter au gris 10 sur l'OLED.
COULEUR_JAUGE = BLUE if Steami.is_v1c() else (170, 170, 170)
PAGES = ('Température', 'Humidité', 'Pression', 'Boussole')
TAILLE_HISTORIQUE = 40
historique = []  # les 40 dernières pressions
page = 0


def une_decimale(valeur):
    """La valeur avec une décimale, ou « -- » quand elle vaut nan."""
    return '{:.1f}'.format(valeur) if not math.isnan(valeur) else '--'


def dessiner(page):
    ecran.clear()
    if page == 0:
        ecran.title(PAGES[int(page)])
        ecran.value(une_decimale(temperature.read()), unit='C')
    elif page == 1:
        h = humidite.read()
        ecran.gauge(h, min_val=0, max_val=100, color=COULEUR_JAUGE)
        ecran.title(PAGES[int(page)])
        ecran.value(une_decimale(h), unit='%')
    elif page == 2:
        ecran.title(PAGES[int(page)])
        ecran.graph(historique, min_val=950, max_val=1050, color=RED)
        ecran.subtitle('hPa')
    else:
        ecran.compass(boussole.heading())  # la rose remplit l'écran : pas d'autre texte
    ecran.show()


try:
    while True:
        if boutons.was_pressed('RIGHT') or boutons.was_pressed('A'):
            page = (page + 1) % 4
        if boutons.was_pressed('LEFT') or boutons.was_pressed('B'):
            page = (page + 3) % 4
        if a_des_gestes and gestes.read() == Gesture.RIGHT:
            page = (page + 1) % 4
        historique.append(pression.read())
        if len(historique) > TAILLE_HISTORIQUE:
            historique.pop(0)
        dessiner(page)
        sleep_ms(200)
except KeyboardInterrupt:
    pass
finally:
    ecran.clear()
    ecran.show()
