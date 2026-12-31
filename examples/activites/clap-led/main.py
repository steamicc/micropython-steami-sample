"""Activité « Interrupteur à claquement » : chaque claquement de mains allume ou éteint la LED bleue.

Le microphone mesure le son sur des fenêtres courtes de 10 ms : un claquement (un son fort de
quelques millisecondes) ressort du bruit de fond, là où une fenêtre longue le moyennerait
avec le silence autour. Une fenêtre plus forte que CLAP_DB compte comme un claquement.
Après un claquement, le programme ignore le son pendant HOLD_OFF_MS, puis oublie la fenêtre
en attente, pour que l'écho du même claquement ne compte pas deux fois. L'écran montre
l'état de la LED (ON en bleu, OFF en gris) et le nombre de claquements ; la console série
(`mpremote`) écrit une ligne par claquement.

Matériel : microphone PDM IMP34DT05, LED bleue et écran de la carte. Un humain qui tape dans
les mains près de la carte, dans une pièce plutôt calme.

L'écran n'est redessiné qu'après un claquement, pendant la pause : dessiner une image peut
prendre plus longtemps qu'une fenêtre de 10 ms, et un claquement fait pendant le dessin
serait manqué. Les LED de la carte sont allumées ou éteintes, sans variation d'intensité.

Réglages :
  CLAP_DB      80 dB SPL (estimation sans étalonnage) ; le monter dans une pièce bruyante, le
               baisser quand les claquements lointains ne sont pas détectés. Il doit rester
               bien au-dessus du niveau de la pièce, que montre l'activité sound-meter.
  HOLD_OFF_MS  300 ms ; le monter si un claquement compte deux fois, le baisser si des
               claquements rapides sont manqués.

Firmware STeaMi MicroPython v0.63.3 ou plus récent. Le microphone PDM IMP34DT05 de la carte
se lit avec `steami.Microphone`, sur toutes les révisions (V1a, V1b, V1c). Le pilote a une
partie en C, gelée dans le firmware : il faut flasher le firmware, copier des fichiers .py ne
suffit pas.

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

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms, ticks_diff, ticks_ms

from steami import Led, Microphone, Screen
from steami_screen import BLUE, GRAY

FENETRE_MS = 10  # fenêtres courtes : un claquement en remplit une bonne part
CLAP_DB = 80  # dB SPL (estimation) ; plus haut en pièce bruyante
HOLD_OFF_MS = 300  # ignore l'écho d'un claquement

# L'écran en premier : son image demande un gros bloc de RAM, que les tampons du microphone
# (environ 6600 octets) morcelleraient.
ecran = Screen()
ecran.begin()

leds = Led()
leds.off(Led.BLUE)

micro = Microphone()
if not micro.begin():
    print('Pas de microphone :', micro.error())
    ecran.clear()
    ecran.title('CLAQUEMENTS')
    ecran.subtitle('Pas de micro', micro.error())
    ecran.show()
    while True:
        sleep_ms(1000)

micro.set_window(FENETRE_MS)

# Écran rond de 128 px (V1a, V1b) : des textes plus courts, pour tenir dans le cercle.
PETIT_ECRAN = ecran.width < 240
CONSIGNE = 'Applaudir' if PETIT_ECRAN else 'Taper des mains'


def dessiner(allumee, claquements):
    ecran.clear()
    ecran.title('CLAQUEMENTS')
    if allumee:
        ecran.value('ON', color=BLUE)
    else:
        ecran.value('OFF', color=GRAY)
    ecran.subtitle('Nombre : {}'.format(claquements), CONSIGNE)
    ecran.show()


allumee = False
claquements = 0
dessiner(allumee, claquements)
print('Taper des mains près de la carte.')

while True:
    if micro.level_ready() and micro.is_loud(CLAP_DB):
        instant = ticks_ms()
        claquements += 1
        allumee = not allumee
        if allumee:
            leds.on(Led.BLUE)
        else:
            leds.off(Led.BLUE)
        print('Claquement {} : LED {}'.format(claquements, 'allumée' if allumee else 'éteinte'))
        dessiner(allumee, claquements)
        # Attendre la fin de la pause, puis oublier les fenêtres de l'écho.
        while ticks_diff(ticks_ms(), instant) < HOLD_OFF_MS:
            sleep_ms(10)
        niveau = micro.read()
    sleep_ms(1)
