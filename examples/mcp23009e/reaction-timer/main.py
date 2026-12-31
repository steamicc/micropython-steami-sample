"""D-PAD : le chronomètre de réaction.

Un jeu de réflexes : attendre que `GO !` s'écrive sur la console série (`mpremote`), puis
appuyer le plus vite possible sur n'importe quel bouton du D-PAD. Le programme mesure le temps
de réaction en millisecondes, sur 5 manches, puis écrit le meilleur temps et la moyenne :
  Bouton : UP
  Temps de réaction : 243 ms
Le délai avant `GO !` est tiré au hasard entre 1 et 5 secondes. Un bouton appuyé avant `GO !`
est un faux départ : la manche est perdue et ne compte pas. Le programme se termine après la
cinquième manche.

Matériel : le D-PAD de la carte (expandeur MCP23009E sur le bus I2C interne, `0x20`) et sa ligne
d'interruption `INT_EXPANDER`, sur toutes les révisions. Aucun montage.

Le temps est pris dans l'interruption de l'expandeur, au moment de l'appui. `Buttons` ne donne
pas cette heure et ne laisse pas la ligne d'interruption au programme : l'expandeur est donc
piloté directement avec le pilote `MCP23009E` (`interrupt_on_falling()`), sur le bus interne
de `Steami.i2c()`.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from random import getrandbits
from time import sleep_ms, ticks_diff, ticks_ms

from machine import Pin
from mcp23009e import MCP23009E
from mcp23009e.const import (
    MCP23009_BTN_DOWN,
    MCP23009_BTN_LEFT,
    MCP23009_BTN_RIGHT,
    MCP23009_BTN_UP,
    MCP23009_DIR_INPUT,
    MCP23009_I2C_ADDR,
    MCP23009_LOGIC_LOW,
    MCP23009_PULLUP,
)
from steami import Steami

NB_MANCHES = 5

reset = Pin('RST_EXPANDER', Pin.OUT)
interruption = Pin('INT_EXPANDER', Pin.IN)

mcp = MCP23009E(
    Steami.i2c(),
    address=MCP23009_I2C_ADDR,
    reset_pin=reset,
    interrupt_pin=interruption,
)

BOUTONS = {
    MCP23009_BTN_UP: 'UP',
    MCP23009_BTN_DOWN: 'DOWN',
    MCP23009_BTN_LEFT: 'LEFT',
    MCP23009_BTN_RIGHT: 'RIGHT',
}

bouton_appuye = None
heure_appui = None
attente_appui = False


def fabriquer_callback(numero_broche, nom):
    def callback():
        global bouton_appuye, heure_appui, attente_appui
        if attente_appui and bouton_appuye is None:
            bouton_appuye = nom
            heure_appui = ticks_ms()

    return callback


for numero_broche, nom in BOUTONS.items():
    mcp.setup(numero_broche, MCP23009_DIR_INPUT, pullup=MCP23009_PULLUP)
    mcp.interrupt_on_falling(numero_broche, fabriquer_callback(numero_broche, nom))

print('=================================')
print('Chronomètre de réaction')
print('=================================\n')
print("Appuyer sur un bouton du D-PAD quand GO ! s'écrit.")
print('Ne pas appuyer trop tôt.\n')

scores = []

for numero_manche in range(NB_MANCHES):
    print('Manche', numero_manche + 1)

    # Attendre que tous les boutons soient relâchés
    while True:
        tout_relache = True
        for numero_broche in BOUTONS:
            if mcp.get_level(numero_broche) == MCP23009_LOGIC_LOW:
                tout_relache = False
                break
        if tout_relache:
            break
        sleep_ms(20)

    delai_ms = 1000 + (getrandbits(12) % 4001)
    ecoule = 0
    faux_depart = False

    while ecoule < delai_ms:
        for numero_broche, nom in BOUTONS.items():
            if mcp.get_level(numero_broche) == MCP23009_LOGIC_LOW:
                print('Trop tôt ! Faux départ sur', nom)
                faux_depart = True
                break
        if faux_depart:
            break
        sleep_ms(10)
        ecoule += 10

    if faux_depart:
        print()
        continue

    bouton_appuye = None
    heure_appui = None
    attente_appui = True
    heure_go = ticks_ms()

    print('GO !')

    while bouton_appuye is None:
        sleep_ms(1)

    attente_appui = False
    reaction_ms = ticks_diff(heure_appui, heure_go)
    scores.append(reaction_ms)

    print('Bouton :', bouton_appuye)
    print('Temps de réaction :', reaction_ms, 'ms\n')

if scores:
    meilleur = min(scores)
    moyenne = sum(scores) // len(scores)
    print('Terminé !')
    print('Manches valides :', len(scores), '/', NB_MANCHES)
    print('Meilleur :', meilleur, 'ms')
    print('Moyenne :', moyenne, 'ms')
else:
    print('Aucune manche valide.')
