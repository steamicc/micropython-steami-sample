"""Petit projet : simuler une épidémie par radio.

Chaque carte est une personne. Lancer ce programme sur toutes les cartes de la classe, puis appuyer
sur A sur une seule : elle tombe malade. Une carte saine proche d'une carte malade a chaque seconde
une chance sur dix de l'attraper. Une carte malade guérit après vingt secondes, et ne peut plus
l'attraper.

Les couleurs : vert, saine ; rouge, malade ; bleu, guérie. B vaccine : la carte passe directement au
bleu. MENU la rend saine.

En se promenant dans la salle, observer ce qui change quand on s'éloigne, ou quand la moitié de la
classe est vaccinée. La console donne, chaque seconde, le nombre de cartes de chaque sorte autour
de soi, seize au plus : l'onglet Courbes de STeaMi Python trace l'épidémie.

Pour aller plus loin : changer `RISQUE` ou `DUREE_S`, et comparer les courbes.

Matériel : deux cartes ou plus, toutes les révisions, avec la pile radio BLE HCI Layer : écran et
boutons.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from random import random
from time import sleep_ms, ticks_diff, ticks_ms

from steami import Buttons, Radio, Screen
from steami_screen import BLUE, GREEN, RED

SAINE, MALADE, GUERIE = 0, 1, 2
NOMS = ['Saine', 'Malade', 'Guérie']
COULEURS = [GREEN, RED, BLUE]
RISQUE = 0.1  # par seconde et par carte malade proche
DUREE_S = 20
SIGNAL_MIN = -80  # dBm : en dessous, la carte malade est trop loin

# L'écran d'abord : la radio réserve de la mémoire vive sur le tas.
ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()
radio = Radio()
radio.listen()
cx, cy = ecran.center
r = ecran.radius


def devenir(nouvel_etat):
    global etat, secondes
    etat = nouvel_etat
    secondes = 0
    radio.advertise(value=etat)
    print('Je suis', NOMS[etat].lower())


def afficher(nombres):
    ecran.clear()
    ecran.circle(cx, cy, 6 * r // 10, COULEURS[etat], fill=True)
    ecran.text(NOMS[etat])
    if etat == MALADE:
        ecran.subtitle(str(DUREE_S - secondes) + ' s')
    # Un point par carte entendue, en haut, de sa couleur. Nombreux, ils se serrent
    total = sum(nombres)
    ecart = r / max(14, 5 * total // 3)
    place = 0
    for sorte in range(3):
        for _ in range(nombres[sorte]):
            x = cx + int((2 * place - total + 1) * ecart)
            ecran.circle(x, cy - 3 * r // 4, int(min(r / 20, ecart)), COULEURS[sorte], fill=True)
            place += 1
    ecran.show()


etat = SAINE
secondes = 0
nombres = [0, 0, 0]  # cartes entendues, de chaque sorte
devenir(SAINE)
afficher(nombres)
derniere = ticks_ms()

while True:
    for bouton, sorte in (('A', MALADE), ('B', GUERIE), ('MENU', SAINE)):
        if boutons.was_pressed(bouton):
            devenir(sorte)
            afficher(nombres)

    if ticks_diff(ticks_ms(), derniere) >= 1000:
        derniere = ticks_ms()
        secondes += 1
        nombres = [0, 0, 0]
        for carte in radio.devices('STeaMi-'):
            sorte = radio.value(carte)
            if sorte not in (SAINE, MALADE, GUERIE):
                continue
            nombres[sorte] += 1
            signal = radio.rssi(carte)
            proche = signal is not None and signal >= SIGNAL_MIN
            if etat == SAINE and sorte == MALADE and proche and random() < RISQUE:
                devenir(MALADE)
        if etat == MALADE and secondes >= DUREE_S:
            devenir(GUERIE)
        print('saines:', nombres[0], 'malades:', nombres[1], 'gueries:', nombres[2])
        afficher(nombres)
    sleep_ms(50)
