"""Petit projet : solide, liquide, gaz.

Vingt particules réagissent à la température mesurée par la carte. Froide, la matière est solide :
elles vibrent sur place, bien rangées. Au-dessus de `FUSION`, elle fond : elles glissent les unes
sur les autres, au fond du récipient. Au-dessus d'`EBULLITION`, elle devient un gaz : elles
occupent toute la place.

Cette matière imaginaire fond à 26 °C et bout à 30 °C : souffler sur la carte, ou la tenir entre
ses mains, suffit pour la changer d'état.

Ce n'est qu'un modèle : les vraies particules sont bien plus nombreuses, et leur nombre ne change
pas non plus quand la matière change d'état.

Pour aller plus loin : mettre les températures de l'eau et utiliser le simulateur, ou compter les
chocs des particules contre le bord.

Matériel : le capteur de température et l'écran de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from math import isnan
from random import randint
from time import sleep_ms

from steami import Screen, Temperature
from steami_screen import BLUE, GRAY, RED, WHITE

FUSION = 26  # °C
EBULLITION = 30  # °C
NOMBRE = 20

ecran = Screen()
ecran.begin()
capteur = Temperature()
capteur.begin()
cx, cy = ecran.center
r = ecran.radius
demi = 54 * r // 100  # le récipient est un carré de côté 2 x demi
taille = r // 14

gauche, droite = cx - demi + taille, cx + demi - taille
haut, bas = cy - demi + taille, cy + demi - taille

# La place de chaque particule dans le solide : quatre rangées de cinq, au fond
places = []
for i in range(NOMBRE):
    places.append((cx + (i % 5 - 2) * 3 * taille, bas - (i // 5) * 3 * taille))
particules = [list(place) for place in places]


def tirer_vitesse():
    """Au hasard, mais jamais nulle : la particule resterait immobile dans le gaz."""
    x, y = 0, 0
    while x == 0 and y == 0:
        x, y = randint(-6, 6), randint(-6, 6)
    return [x, y]


vitesses = [tirer_vitesse() for _ in range(NOMBRE)]


def vibrer(i, force):
    """Solide : chacune reste autour de sa place, et tremble plus fort en chauffant."""
    for axe in range(2):
        ecart = places[i][axe] - particules[i][axe]
        particules[i][axe] += ecart // 3 + randint(-force, force)


def couler(i):
    """Liquide : elles se déplacent au hasard, sans dépasser la surface."""
    particules[i][0] += randint(-taille, taille)
    particules[i][1] += randint(-taille, taille)
    particules[i][1] = max(particules[i][1], cy + demi // 6)


def voler(i):
    """Gaz : elles filent tout droit et rebondissent sur les parois."""
    for axe, (debut, fin) in enumerate(((gauche, droite), (haut, bas))):
        particules[i][axe] += vitesses[i][axe]
        if not debut <= particules[i][axe] <= fin:
            vitesses[i][axe] = -vitesses[i][axe]


def afficher_panne():
    print('Le capteur ne répond pas')
    ecran.clear()
    ecran.text('Pas de mesure')
    ecran.show()


avant = ''
while True:
    temperature = capteur.read()
    if isnan(temperature):
        afficher_panne()
        sleep_ms(500)
        continue
    if temperature < FUSION:
        etat, couleur = 'Solide', BLUE
    elif temperature < EBULLITION:
        etat, couleur = 'Liquide', WHITE
    else:
        etat, couleur = 'Gaz', RED
    if etat != avant:
        avant = etat
        print(etat, 'à', round(temperature, 1), '°C')

    ecran.clear()
    ecran.rect(cx - demi, cy - demi, 2 * demi, 2 * demi, GRAY)
    for i in range(NOMBRE):
        if etat == 'Solide':
            vibrer(i, 1 if temperature < FUSION - 10 else 2)
        elif etat == 'Liquide':
            couler(i)
        else:
            voler(i)
        x = min(max(particules[i][0], gauche), droite)
        y = min(max(particules[i][1], haut), bas)
        particules[i][0], particules[i][1] = x, y
        ecran.circle(x, y, taille, couleur, fill=True)
    ecran.title(etat)
    ecran.subtitle(str(round(temperature, 1)) + ' C')
    ecran.show()
    sleep_ms(30)
