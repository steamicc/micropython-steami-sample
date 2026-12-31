"""Activité « Faire clignoter les LED », version en blocs Vittascience.

Même idée que `main.py` : en boucle, chaque LED seule (rouge, verte, bleue), puis chaque
paire (rouge et verte, rouge et bleue, verte et bleue), puis les trois ensemble, une
demi-seconde allumées et une demi-seconde éteintes. L'écran affiche « LED Allumée(s) » et
les couleurs allumées.

Il diffère de `main.py` :
  - les blocs n'ont pas de tableaux de couleurs, donc les sept étapes sont écrites l'une
    après l'autre ;
  - le texte est placé par le bloc « sous-titre » (une ligne par couleur) au lieu d'être centré
    ligne par ligne avec `u()` ;
  - il n'y a pas de `finally` : après Ctrl-C, la LED qui était allumée reste allumée.

Matériel : la LED RVB et l'écran de la carte, sur toutes les révisions. Aucun montage.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-] quitte mpremote.
"""

from steami import Screen
from steami import Led
import utime

steami_screen = Screen()
steami_screen.begin()
steami_led = Led()


def afficher(ligne1):
    steami_screen.clear()
    steami_screen.title('LED Allumée(s)')
    steami_screen.subtitle(ligne1)
    steami_screen.show()


def afficher_deux(ligne1, ligne2):
    steami_screen.clear()
    steami_screen.title('LED Allumée(s)')
    steami_screen.subtitle(ligne1, ligne2)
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
    afficher_deux('- LED Rouge', '- LED Vert')
    steami_led.on(Led.RED)
    steami_led.on(Led.GREEN)
    utime.sleep_ms(500)
    steami_led.off(Led.RED)
    steami_led.off(Led.GREEN)
    utime.sleep_ms(500)
    afficher_deux('- LED Rouge', '- LED Bleu')
    steami_led.on(Led.RED)
    steami_led.on(Led.BLUE)
    utime.sleep_ms(500)
    steami_led.off(Led.RED)
    steami_led.off(Led.BLUE)
    utime.sleep_ms(500)
    afficher_deux('- LED Vert', '- LED Bleu')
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
