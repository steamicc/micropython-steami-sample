"""Petit projet : un badge animé.

Affiche un nom, entouré de points de couleur qui tournent. A change de couleur, B ajoute ou retire
le visage. Posée écran vers le bas, la carte éteint son dessin ; elle le reprend quand on la
retourne.

Écrire son nom à la place de `NOM`, huit lettres au plus. Sur l'écran de 128 pixels (V1a et V1b), il
s'écrit en grand jusqu'à six lettres, et en petit au-delà.

Pour aller plus loin : ajouter une ligne avec sa classe ou son métier, ou envoyer la carte dire
bonjour par radio aux badges voisins.

Matériel : l'écran, l'accéléromètre et les boutons A et B de la carte, sur toutes les révisions. Sur
batterie pour la porter.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from math import cos, radians, sin
from time import sleep_ms

from steami import Accelerometer, Buttons, Screen
from steami_screen import BLUE, DARK, GREEN, RED, WHITE, YELLOW

NOM = 'Camille'
COULEURS = [YELLOW, GREEN, RED, BLUE, WHITE]
POINTS = 12

ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()
accelerometre = Accelerometer()
accelerometre.begin()
cx, cy = ecran.center
r = ecran.radius

# Calculer une fois la place des points : cosinus et sinus prennent du temps
places = []
for i in range(POINTS):
    angle = radians(i * 360 / POINTS)
    places.append((int(cx + 0.88 * r * cos(angle)), int(cy + 0.88 * r * sin(angle))))

# En grand si le nom tient entre les points de gauche et de droite, sinon en petit
echelle = 2 if ecran.text_width(NOM, 2) < 1.6 * r else 1

numero = 0
visage = False
image = 0
print('Badge de', NOM)

while True:
    if boutons.was_pressed('A'):
        numero = (numero + 1) % len(COULEURS)
    if boutons.was_pressed('B'):
        visage = not visage

    ecran.clear()
    if accelerometre.orientation() != 'SCREEN_DOWN':
        couleur = COULEURS[numero]
        for i in range(POINTS):
            # Trois points allumés sur douze, qui avancent d'un cran par image
            allume = (i - image) % 4 == 0
            ecran.circle(
                places[i][0], places[i][1], r // 15, couleur if allume else DARK, fill=True
            )
        if visage:
            ecran.title(NOM, color=couleur)
            ecran.face('happy', compact=True, color=couleur)
        else:
            ecran.text(NOM, color=couleur, scale=echelle)
        image += 1
    ecran.show()
    sleep_ms(120)
