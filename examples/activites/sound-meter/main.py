"""Activité « Sonomètre » : le niveau sonore en dB SPL sur une jauge, toutes les 200 ms.

Le microphone mesure le son sur des fenêtres de 200 ms. À chaque fenêtre finie, l'écran
montre son niveau sur une jauge de 30 à 100 dB SPL (verte sous 60, jaune à partir de 60,
rouge à partir de 80), au centre, et le niveau le plus fort depuis le départ en bas
(« -- » quand le niveau est indisponible). La console série (`mpremote`) écrit les deux.
Parler, taper dans les mains ou jouer de la musique près de la carte : la jauge suit en une
fenêtre. Au-dessus d'environ 100 dB SPL le microphone sature au volume par défaut : la jauge
reste pleine.

Matériel : microphone PDM IMP34DT05 et écran de la carte (SSD1327 128x128 sur V1a et V1b,
GC9A01 rond 240x240 sur V1c). Un environnement calme pour lire le bruit de fond, puis une
source sonore (voix, claquement, musique) pour voir la jauge monter.

`level_ready()` devient vrai à chaque fenêtre finie et `read()` rend son niveau : toujours
la dernière fenêtre finie, donc une boucle lente ne prend jamais de retard.

Le microphone PDM IMP34DT05 de la carte se lit avec `steami.Microphone`, sur toutes les
révisions (V1a, V1b, V1c). Il faut le firmware STeaMi MicroPython v0.44.0 ou plus récent
(micropython-steami-lib) : le pilote a une partie en C, gelée dans le firmware, donc copier
des fichiers .py sur un firmware plus ancien ne suffit pas. Avant la v0.43.0, `from steami
import Microphone` s'arrête sur `AttributeError: Microphone` ; la v0.43.0 a le microphone
mais n'applique pas l'étalonnage enregistré sur la carte.

Créer l'écran avant le microphone : le microphone prend environ 6600 octets de RAM (tampons
DMA, anneau d'échantillons, filtre), et l'image de l'écran demande un gros bloc (28 800 octets
sur V1c, 8 192 sur V1a/V1b). Avec `Screen()` puis `begin()` en premier, l'image trouve son
bloc ; dans l'autre sens, les tampons du microphone peuvent morceler la RAM libre et l'écran
(ou le microphone) répond `not enough RAM` (E31).

Niveaux sonores : `read()` donne une estimation en dB SPL, sans étalonnage de l'instrument :
elle vient de la sensibilité de la fiche technique du microphone, d'environ 30 (une pièce
calme, le bruit du microphone) à 100 (la saturation numérique) au volume par défaut. Quand
la carte porte un étalonnage (clé `mi`, écrite par
`steami_config/examples/calibrate_microphone.py` de micropython-steami-lib contre un
sonomètre), `read()` l'inclut. Le niveau n'est pas pondéré A : un grondement grave paraît
plus fort que sur un sonomètre en dB(A). Chaque lecture couvre une fenêtre (`set_window(ms)`,
100 ms par défaut) : 200 ms convient à un sonomètre qui redessine l'écran, 10 à 20 ms attrape
les claquements de mains. `frequency()` enregistre 512 échantillons (32 ms) et rend la
fréquence la plus forte, ou `nan` quand le son est plus faible que son `min_db` (50 dB SPL par
défaut).

Lancer depuis le dossier du programme : `mpremote mount . run main.py`.
"""

from time import sleep_ms

from steami import Microphone, Screen
from steami_screen import GREEN, RED, YELLOW

FENETRE_MS = 200  # une mesure par fenêtre
JAUGE_MIN = 30  # dB SPL : à peu près le bruit du microphone
JAUGE_MAX = 100  # dB SPL : la saturation numérique au volume par défaut
SEUIL_FORT_DB = 60  # couleur de la jauge : verte en dessous, jaune à partir d'ici
SEUIL_TRES_FORT_DB = 80  # rouge à partir d'ici

# L'écran en premier : son image demande un gros bloc de RAM, que les tampons du microphone
# (environ 6600 octets) morcelleraient.
ecran = Screen()
ecran.begin()

micro = Microphone()
if not micro.begin():
    print("No microphone:", micro.error())
    ecran.clear()
    ecran.title("SOUND METER")
    ecran.subtitle("No microphone", micro.error())
    ecran.show()
    while True:
        sleep_ms(1000)

micro.set_window(FENETRE_MS)
print("Microphone:", micro.chip())


def couleur(db):
    if db >= SEUIL_TRES_FORT_DB:
        return RED
    if db >= SEUIL_FORT_DB:
        return YELLOW
    return GREEN


def dessiner(db, le_plus_fort):
    ecran.clear()
    # La jauge d'abord : les textes sont dessinés par-dessus l'arc.
    ecran.gauge(db, JAUGE_MIN, JAUGE_MAX, color=couleur(db))
    ecran.title("SOUND")
    if db == db:  # faux pour nan
        ecran.value("{:.0f}".format(db), unit="dB SPL")
    else:
        ecran.value("--", unit="dB SPL")
    ecran.subtitle("max {:.0f}".format(le_plus_fort))
    ecran.show()


le_plus_fort = 0.0
while True:
    if micro.level_ready():
        db = micro.read()
        if db > le_plus_fort:  # faux pour nan
            le_plus_fort = db
        print("{:.1f} dB SPL (max {:.1f})".format(db, le_plus_fort))
        dessiner(db, le_plus_fort)
    sleep_ms(10)
