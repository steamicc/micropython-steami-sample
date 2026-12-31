"""Communication : lampe animée Jacdac.

Cinq animations sur l'anneau de LED : arc-en-ciel qui tourne, comète, respiration, feu de camp
et gyrophare. Le bouton carré passe à l'animation suivante, le curseur règle la vitesse, et la
main au-dessus du capteur de lumière règle la luminosité : plus la main cache le capteur, plus
l'anneau baisse. L'écran affiche le nom de l'animation et la vitesse.

Matériel : les modules RGB Ring, Keycap Button, Slider et Light Sensor du kit Jacdac A de
KittenBot, branchés sur le connecteur Jacdac de la carte. Sans curseur, la vitesse reste
moyenne ; sans capteur de lumière, la luminosité ne change pas.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.74.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme et éteint l'anneau ; Ctrl-] quitte mpremote.
"""

import random
from math import sin
from time import sleep_ms, ticks_diff, ticks_ms

from steami import Screen
from steami_screen import LIGHT, WHITE

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

from jacdac import KeycapButton, LightSensor, RgbRing, Slider  # noqa: E402

N = 8  # LED de l'anneau du kit A
NOMS = ('Arc-en-ciel', 'Comète', 'Respiration', 'Feu de camp', 'Gyrophare')
GRAND = 2 if ecran.width > 128 else 1  # taille du texte
REDESSIN_MS = 300  # dessiner l'écran est lent et fige l'anneau : pas plus souvent

anneau = RgbRing()
bouton = KeycapButton()
curseur = Slider()
capteur = LightSensor()


def roue(t):
    """Couleur de l'arc-en-ciel pour t de 0 à 255."""
    t = int(t) % 256
    if t < 85:
        return (255 - 3 * t, 3 * t, 0)
    if t < 170:
        t -= 85
        return (0, 255 - 3 * t, 3 * t)
    t -= 170
    return (3 * t, 0, 255 - 3 * t)


def image(animation, t):
    """Prépare l'étape t de l'animation, pixel par pixel, puis l'envoie à l'anneau."""
    for i in range(N):
        if animation == 0:  # arc-en-ciel qui tourne
            couleur = roue(i * 256 // N + t * 8)
        elif animation == 1:  # comète : une tête blanche suivie d'une traîne bleue
            ecart = (t - i) % N
            couleur = (255, 255, 255) if ecart == 0 else (0, 0, 255 >> (2 * ecart))
        elif animation == 2:  # respiration : tout l'anneau monte et descend
            niveau = int(127 + 127 * sin(t / 6))
            couleur = (0, niveau, niveau)
        elif animation == 3:  # feu de camp : un orange qui vacille
            niveau = random.randint(60, 255)
            couleur = (niveau, niveau // 4, 0)
        else:  # gyrophare : une moitié bleue, une moitié rouge, qui s'échangent
            couleur = (0, 0, 255) if (i < N // 2) == (t % 2 == 0) else (255, 0, 0)
        anneau.set_pixel(i, couleur)
    anneau.show()


def afficher(animation, vitesse):
    ecran.clear()
    ecran.title('LAMPE')
    texte = NOMS[animation]
    x = (ecran.width - ecran.text_width(texte, GRAND)) // 2
    ecran.text(texte, (x, ecran.height // 2 - ecran.text_height(GRAND)), WHITE, GRAND)
    ecran.bar(vitesse, color=LIGHT)
    ecran.subtitle('Bouton : animation', 'Curseur : vitesse')
    ecran.show()


animation = 0
t = 0
affiche = None  # ce que montre l'écran : on ne le redessine que s'il change
dessine = ticks_ms()  # l'heure du dernier dessin
luminosite = None
try:
    while True:
        if bouton.was_pressed():
            animation = (animation + 1) % len(NOMS)
        vitesse = curseur.position()  # 0 à 100 %, nan sans curseur
        if vitesse != vitesse:
            vitesse = 50
        lumiere = capteur.light_level()  # nan sans capteur : la luminosité ne change pas
        if lumiere == lumiere and int(lumiere) // 5 != luminosite:
            luminosite = int(lumiere) // 5
            anneau.set_brightness(3 + lumiere * 30 / 100)  # 3 à 33 %, jamais en plein
        image(animation, t)
        t += 1
        a_montrer = (animation, int(vitesse) // 10)
        if a_montrer != affiche and (
            affiche is None or ticks_diff(ticks_ms(), dessine) >= REDESSIN_MS
        ):
            affiche = a_montrer
            afficher(animation, vitesse)
            dessine = ticks_ms()
        sleep_ms(200 - int(vitesse) * 19 // 10)  # 200 ms (lent) à 10 ms (rapide)
finally:
    anneau.clear()
