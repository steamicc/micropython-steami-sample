"""Activité « Faire clignoter les LED » : toutes les combinaisons de la LED RVB, en boucle.

Fait clignoter en boucle chaque LED seule (rouge, verte, bleue), puis chaque paire (rouge
et verte, rouge et bleue, verte et bleue), puis les trois ensemble. Chaque étape dure une
seconde : une demi-seconde allumée, une demi-seconde éteinte. L'écran affiche « LED
Allumée(s) » et la ou les couleurs allumées, au centre. Les LED sont éteintes quand le
programme s'arrête (Ctrl-C dans la console).

Matériel : la LED RVB (trois LED, allumées ou éteintes sans variation d'intensité) et
l'écran de la carte (SSD1327 128x128 sur V1a et V1b, GC9A01 rond 240x240 sur V1c). Aucun
montage.

Le texte est centré ligne par ligne et passe à la ligne entre deux mots quand il est trop
large ; sur l'écran rond de 240 px, une marge le garde dans le cercle. Les lignes sont
placées avec `u()`, `k` et `text_height()` de l'écran : la même mise en page sert les deux
tailles d'écran. Les accents sont dessinés par la police sur 240 px et ramenés à la lettre
simple par la bibliothèque sur 128 px.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep

from steami import Led, Screen

DUREE_S = 0.5  # allumé puis éteint, chacun

# L'écran en premier : la mémoire de l'image est allouée ici.
ecran = Screen()
ecran.begin()

leds = Led()

# Une ligne de texte toutes les hauteurs de caractère + 2k px ; le titre en u(50), la
# liste deux lignes plus bas.
INTERLIGNE = ecran.text_height() + 2 * ecran.k
HAUT = ecran.u(50)
CARACTERE = 8  # largeur d'un caractère, en pixels, sur les deux écrans


def ecrire(texte, y_debut):
    """Texte centré, avec retour à la ligne entre les mots."""
    largeur = ecran.width
    if ecran.k > 1:
        largeur -= ecran.u(10)  # marge pour rester dans le cercle de l'écran rond
    ligne = ''
    y = y_debut
    for mot in texte.split(' '):
        if ligne and (len(ligne) + 1 + len(mot)) * CARACTERE > largeur:
            ecran.text(ligne, ((ecran.width - len(ligne) * CARACTERE) // 2, y))
            y += INTERLIGNE
            ligne = mot
        else:
            ligne = ligne + ' ' + mot if ligne else mot
    ecran.text(ligne, ((ecran.width - len(ligne) * CARACTERE) // 2, y))


def afficher(*lignes):
    ecran.clear()
    ecrire('LED Allumée(s)', HAUT)
    for i, ligne in enumerate(lignes):
        ecrire(ligne, HAUT + (2 + i) * INTERLIGNE)
    ecran.show()


def clignoter(couleurs, noms):
    """Allume les LED, attend, les éteint et attend encore."""
    afficher(*noms)
    for couleur in couleurs:
        leds.on(couleur)
    sleep(DUREE_S)
    for couleur in couleurs:
        leds.off(couleur)
    sleep(DUREE_S)


ROUGE = (Led.RED, '- LED Rouge')
VERTE = (Led.GREEN, '- LED Vert')
BLEUE = (Led.BLUE, '- LED Bleu')

try:
    while True:
        for led in (ROUGE, VERTE, BLEUE):
            clignoter((led[0],), (led[1],))
        for a, b in ((ROUGE, VERTE), (ROUGE, BLEUE), (VERTE, BLEUE)):
            clignoter((a[0], b[0]), (a[1], b[1]))
        clignoter((Led.RED, Led.GREEN, Led.BLUE), ('Toutes les LEDs',))
finally:
    leds.off()
