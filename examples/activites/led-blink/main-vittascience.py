"""Activité « Faire clignoter les LED », version en blocs Vittascience.

Même idée que `main.py` : en boucle, chaque LED seule (rouge, verte, bleue), puis chaque
paire (rouge et verte, rouge et bleue, verte et bleue), puis les trois ensemble, une
demi-seconde allumées et une demi-seconde éteintes. L'écran affiche « LED Allumée(s) » et
les couleurs allumées.

Il diffère de `main.py` : les blocs n'ont pas de tableaux de couleurs ni de retour à la ligne
automatique, donc les sept étapes sont écrites l'une après l'autre ; le texte est placé par
le bloc « sous-titre » (une ligne par couleur, séparées par un retour à la ligne) au lieu d'être
centré ligne par ligne avec `u()` ; et il n'y a pas de `finally` : après Ctrl-C, la LED qui
était allumée reste allumée.

Matériel : la LED RVB et l'écran de la carte, sur toutes les révisions. Aucun montage.

Lancer depuis le dossier du programme : `mpremote mount . run main-vittascience.py`.
"""

from steami import Screen
from steami import Led
import utime

steami_screen = Screen()
steami_screen.begin()
steami_led = Led()


def afficher(texte):
    steami_screen.clear()
    steami_screen.title('LED Allumée(s)')
    steami_screen.subtitle(texte)
    steami_screen.show()


while True:
    afficher('- LED Rouge')
    steami_led.on(Led.RED)
    utime.sleep_ms(500)
    steami_led.off(Led.RED)
    utime.sleep_ms(500)
    afficher('- LED Vert')
    steami_led.on(Led.GREEN)
    utime.sleep_ms(500)
    steami_led.off(Led.GREEN)
    utime.sleep_ms(500)
    afficher('- LED Bleu')
    steami_led.on(Led.BLUE)
    utime.sleep_ms(500)
    steami_led.off(Led.BLUE)
    utime.sleep_ms(500)
    afficher('- LED Rouge\n- LED Vert')
    steami_led.on(Led.RED)
    steami_led.on(Led.GREEN)
    utime.sleep_ms(500)
    steami_led.off(Led.RED)
    steami_led.off(Led.GREEN)
    utime.sleep_ms(500)
    afficher('- LED Rouge\n- LED Bleu')
    steami_led.on(Led.RED)
    steami_led.on(Led.BLUE)
    utime.sleep_ms(500)
    steami_led.off(Led.RED)
    steami_led.off(Led.BLUE)
    utime.sleep_ms(500)
    afficher('- LED Vert\n- LED Bleu')
    steami_led.on(Led.GREEN)
    steami_led.on(Led.BLUE)
    utime.sleep_ms(500)
    steami_led.off(Led.GREEN)
    steami_led.off(Led.BLUE)
    utime.sleep_ms(500)
    afficher('Toutes les LEDs')
    steami_led.on(Led.RED)
    steami_led.on(Led.GREEN)
    steami_led.on(Led.BLUE)
    utime.sleep_ms(500)
    steami_led.off(Led.RED)
    steami_led.off(Led.GREEN)
    steami_led.off(Led.BLUE)
    utime.sleep_ms(500)
