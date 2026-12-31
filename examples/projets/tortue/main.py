"""Petit projet : une tortue qui dessine.

Une tortue avance et tourne en laissant un trait derrière elle, comme dans le langage Logo. Quatre
ordres suffisent : `aller()`, `avancer()`, `tourner()` et `couleur()`. A passe au dessin suivant : un carré, une
étoile, une spirale, une rosace.

La classe `Tortue` garde la position et la direction : chaque ordre part de là où le précédent
s'est arrêté.

Pour aller plus loin : écrire une fonction `maison(tortue)`, et l'ajouter à la liste `DESSINS`.

Matériel : l'écran et le bouton A de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from math import cos, radians, sin
from time import sleep_ms

from steami import Buttons, Screen
from steami_screen import BLUE, GREEN, RED, WHITE, YELLOW

ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()


class Tortue:
    def __init__(self):
        self.x, self.y = ecran.center
        self.angle = 0  # degrés, 0 vers la droite
        self.trait = WHITE

    def avancer(self, longueur):
        """longueur en centièmes de la largeur de l'écran."""
        pas = longueur * ecran.width / 100
        x = self.x + pas * cos(radians(self.angle))
        y = self.y + pas * sin(radians(self.angle))
        ecran.line(int(self.x), int(self.y), int(x), int(y), self.trait)
        self.x, self.y = x, y
        ecran.show()

    def aller(self, x, y):
        """Se placer sans dessiner ; x et y en centièmes de l'écran, (50, 50) au centre."""
        self.x = x * ecran.width / 100
        self.y = y * ecran.height / 100

    def tourner(self, degres):
        """Vers la droite ; un nombre négatif tourne vers la gauche."""
        self.angle += degres

    def couleur(self, trait):
        self.trait = trait


def carre(tortue):
    tortue.aller(30, 28)
    for _ in range(4):
        tortue.avancer(40)
        tortue.tourner(90)


def etoile(tortue):
    tortue.couleur(YELLOW)
    tortue.aller(22, 40)
    for _ in range(5):
        tortue.avancer(56)
        tortue.tourner(144)


def spirale(tortue):
    tortue.couleur(GREEN)
    for i in range(48):
        tortue.avancer(i)
        tortue.tourner(91)


def rosace(tortue):
    for i in range(12):
        tortue.couleur(RED if i % 2 else BLUE)
        for _ in range(4):
            tortue.avancer(22)
            tortue.tourner(90)
        tortue.tourner(30)


DESSINS = [('Carré', carre), ('Étoile', etoile), ('Spirale', spirale), ('Rosace', rosace)]

numero = 0
while True:
    nom, dessin = DESSINS[numero]
    print(nom)
    ecran.clear()
    dessin(Tortue())
    ecran.subtitle(nom)
    ecran.show()
    while not boutons.was_pressed('A'):
        sleep_ms(50)
    numero = (numero + 1) % len(DESSINS)
