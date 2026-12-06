"""Objets de la carte et aides communes aux menus de la démo (équivalent de pins.cpp).

Ce module ne définit aucune broche : la couche `steami` choisit la bonne puce selon la
révision de la carte (V1a, V1b ou V1c). Il garde le nom `pins` du croquis Arduino de même
nom, qui a un fichier pins.cpp.

L'écran est créé et démarré en premier : l'image de l'écran demande un gros bloc de RAM, à
réserver avant que le tas se morcelle. Les autres fichiers de la démo importent ce module
avant tout le reste.
"""

import asyncio
import math

from steami import Buttons, Distance, Humidity, Led, Light, Screen, Temperature
from steami_screen import WHITE

ecran = Screen()  # SSD1327 128 px sur V1a/V1b, GC9A01 rond 240 px sur V1c
ecran.begin()
boutons = Buttons()
boutons.begin()
leds = Led()  # leds.on(Led.RED), leds.toggle(Led.GREEN)...

# Capteurs : créés sans toucher au matériel
distance = Distance()  # distance.read() : distance en mm
temperature = Temperature()  # temperature.read() : température en °C
humidite = Humidity()  # humidite.read() : humidité relative en %
lumiere = Light()  # lumiere.read() : lumière ambiante brute (V1a/V1b seulement, 0 sur V1c)


async def attendre_bouton():
    """Attend un appui sur A, B ou MENU et renvoie son nom."""
    while True:
        for nom in ("A", "B", "MENU"):
            if boutons.was_pressed(nom):
                return nom
        await asyncio.sleep_ms(20)


def afficher_menu(nom, elements, index):
    """Efface l'écran, écrit le titre nom et la liste, l'élément index sélectionné."""
    ecran.clear()
    ecran.title(nom, WHITE)
    ecran.menu(elements, index)
    ecran.show()


def afficher_ligne(texte, y, couleur=WHITE):
    """Écrit texte centré sur la ligne y (en unités de 128 px), coupé pour tenir à l'écran.

    Une cellule fait 8 px de large sur les deux écrans et ecran.text_height() px de haut
    (police 8x8 sur 128 px, Spleen 8x16 sur 240 px). Sur l'écran rond, la ligne garde les
    caractères qui tiennent dans le cercle à cette hauteur.
    """
    y = ecran.u(y)
    r = ecran.radius
    cy = ecran.center[1]
    d = max(abs(y - cy), abs(y + ecran.text_height() - 1 - cy))
    place = 2 * int(math.sqrt(max(0, r * r - d * d))) - 2 * ecran.k
    texte = texte[: max(0, place) // 8]
    ecran.text(texte, ((ecran.width - len(texte) * 8) // 2, y), couleur)


def boucler(index, n):
    """Ramène index dans [0, n - 1] en bouclant."""
    if index >= n:
        return 0
    if index < 0:
        return n - 1
    return index
