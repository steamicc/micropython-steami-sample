"""APDS-9960 : la lampe de couleur.

Détecte la couleur d'un objet placé près du capteur APDS-9960. Le programme commence par une
calibration de la lumière ambiante (30 mesures en 3 secondes, capteur découvert), puis affiche sur
l'écran la couleur dominante (`ROUGE`, `VERT`, `BLEU`, `MIXTE` ou `SOMBRE`) et les valeurs brutes
R, G, B et C (clair) dans une grille de 2 x 2. Le fond de l'écran est un gris qui suit la lumière
ambiante, avec un texte noir sur fond clair et blanc sur fond sombre. La console série
(`mpremote`) écrit :
  Calibration terminée. Limite fixée à : 120
Boucle sans fin : Ctrl-C arrête le programme, éteint le capteur et vide l'écran.

Matériel : le capteur APDS-9960 (I2C, `0x39`), présent sur V1a et V1b seulement, aucun montage.
Sur une V1c, qui n'a pas de capteur de lumière ni de couleur, le programme s'arrête avec une
erreur `OSError` à la création du pilote.

L'écran est celui de la couche steami : SSD1327 sur V1a et V1b, GC9A01 rond sur V1c. La mise en
page est donnée en unités de 128 px et mise à l'échelle avec `screen.u()`.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from apds9960 import uAPDS9960 as APDS9960
from steami import Screen, Steami
from steami_screen import BLACK, WHITE

# L'écran d'abord : le tampon d'image est alloué tôt dans le programme
screen = Screen()
screen.begin()

# Constantes de mise en page (lignes et colonnes en unités de 128 px)
CLAIR_MIN = 10
SEUIL_DOMINANTE = 3  # seuil qui évite le scintillement des couleurs
TITRE_Y = 24
COULEUR_Y = 40
GRILLE_LIGNE1_Y = 70
GRILLE_LIGNE2_Y = 90
GRILLE_COL1_X = 20
GRILLE_COL2_X = 72

# Constantes de calibration
CALIB_TEXTE1_Y = 54
CALIB_TEXTE2_Y = 74
CALIB_COULEUR = WHITE
CALIB_BASE = 50
CALIB_MESURES = 30
CALIB_PAUSE_MS = 100
CALIB_DIVISEUR_MARGE = 10

# Initialisation du matériel
apds = APDS9960(Steami.i2c())
apds.enable_light_sensor()


def texte_en(texte, x, y, couleur):
    """Écrit le texte, son coin en haut à gauche en (x, y), en unités de 128 px."""
    screen.text(texte, at=(screen.u(x), screen.u(y)), color=couleur)


def texte_centre(texte, y, couleur):
    """Écrit le texte centré horizontalement, son haut sur la ligne y (unités de 128 px)."""
    largeur_car = screen.width // screen.max_chars  # 8 px sur 128 comme sur 240
    x = screen.width // 2 - len(texte) * largeur_car // 2
    screen.text(texte, at=(x, screen.u(y)), color=couleur)


print('=======================')
print('    Lampe de couleur   ')
print('=======================')
print('Ctrl-C pour arrêter.')

try:
    # Phase de calibration automatique
    print('Calibration de la lumière ambiante... Laisser le capteur découvert.')
    screen.clear()
    texte_centre('Calibration...', CALIB_TEXTE1_Y, CALIB_COULEUR)
    texte_centre('Ne pas couvrir', CALIB_TEXTE2_Y, CALIB_COULEUR)
    screen.show()

    total_c = 0
    # Une moyenne de plusieurs mesures résiste mieux au bruit
    for _ in range(CALIB_MESURES):
        total_c += apds.ambient_light()
        sleep_ms(CALIB_PAUSE_MS)

    clair_moyen = total_c // CALIB_MESURES

    # Une petite marge au-dessus du maximum calibré, pour que le fond ne sature pas trop vite
    clair_max = clair_moyen + (clair_moyen // CALIB_DIVISEUR_MARGE)

    if clair_max <= 0:
        clair_max = 1  # évite la division par zéro en lumière très faible

    print('Calibration terminée. Limite fixée à :', clair_max)
    sleep_ms(500)

    # Boucle principale
    while True:
        # Lecture des valeurs RGBC du capteur
        c = apds.ambient_light()
        r = apds.red_light()
        g = apds.green_light()
        b = apds.blue_light()

        # Niveau de gris du fond (0 à 15), en gris RGB
        clair_borne = max(CLAIR_MIN, min(c, clair_max))
        niveau_fond = (clair_borne * 15) // clair_max
        couleur_fond = (niveau_fond * 17,) * 3

        # Contraste du texte (texte sombre sur fond clair, et inversement)
        couleur_texte = BLACK if niveau_fond > 7 else WHITE

        # Couleur dominante
        nom_dominante = 'SOMBRE'
        if c > CLAIR_MIN:
            if r > g + SEUIL_DOMINANTE and r > b + SEUIL_DOMINANTE:
                nom_dominante = 'ROUGE'
            elif g > r + SEUIL_DOMINANTE and g > b + SEUIL_DOMINANTE:
                nom_dominante = 'VERT'
            elif b > r + SEUIL_DOMINANTE and b > g + SEUIL_DOMINANTE:
                nom_dominante = 'BLEU'
            else:
                nom_dominante = 'MIXTE'

        # Dessin
        screen.clear(couleur_fond)

        texte_centre('Dominante :', TITRE_Y, couleur_texte)
        texte_centre(nom_dominante, COULEUR_Y, couleur_texte)

        # Valeurs RGBC brutes dans une grille de 2 x 2
        texte_en('R:{}'.format(r), GRILLE_COL1_X, GRILLE_LIGNE1_Y, couleur_texte)
        texte_en('G:{}'.format(g), GRILLE_COL2_X, GRILLE_LIGNE1_Y, couleur_texte)
        texte_en('B:{}'.format(b), GRILLE_COL1_X, GRILLE_LIGNE2_Y, couleur_texte)
        texte_en('C:{}'.format(c), GRILLE_COL2_X, GRILLE_LIGNE2_Y, couleur_texte)

        screen.show()
        sleep_ms(100)  # lecture lente : pas de scintillement, texte lisible

except KeyboardInterrupt:
    print('\nLampe de couleur arrêtée.')
finally:
    # Éteint le capteur et vide l'écran à la sortie
    apds.disable_light_sensor()
    screen.clear()
    screen.show()
