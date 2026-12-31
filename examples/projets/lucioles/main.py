"""Petit projet : des lucioles qui s'accordent.

Chaque carte est une luciole qui s'allume toutes les trois secondes. Lancer ce programme sur deux
cartes ou plus, à des moments différents : en moins d'une minute, elles clignotent presque
ensemble, sans chef.

La règle est la même pour toutes : quand une luciole voit une voisine s'allumer, elle avance ou
retarde un peu son prochain éclat, pour s'en rapprocher par le plus court chemin. Des lucioles
d'Asie du Sud-Est s'accordent ainsi, par arbres entiers.

Chaque carte annonce par radio le nombre de fois où elle s'est allumée ; quand ce nombre change, les
autres savent qu'elle vient de briller. L'annonce met un tiers de seconde en moyenne à arriver : le
programme en tient compte avec `RETARD_MS`. Seules les voisines assez proches comptent
(`SIGNAL_MIN`).

Pour aller plus loin : changer `ELAN`, et chronométrer le temps qu'il faut pour s'accorder ; ou
mettre `RETARD_MS` à 0, et regarder ce qui arrive.

Matériel : deux cartes ou plus, toutes les révisions, avec la pile radio BLE HCI Layer : écran et LED.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from random import randint
from time import sleep_ms, ticks_add, ticks_diff, ticks_ms

from steami import Led, Radio, Screen
from steami_screen import DARK, GREEN, YELLOW

PERIODE_MS = 3000
ECLAT_MS = 400
ELAN = 0.3  # part de l'écart rattrapée à chaque éclat d'une voisine
RETARD_MS = 325  # ce que l'annonce d'une voisine met à arriver, en moyenne
SIGNAL_MIN = -85  # dBm : en dessous, la voisine est trop loin

# L'écran d'abord : la radio réserve de la mémoire vive sur le tas.
ecran = Screen()
ecran.begin()
led = Led()
radio = Radio()
radio.listen()
cx, cy = ecran.center
r = ecran.radius


def dessiner(allumee, voisines):
    ecran.clear()
    ecran.circle(cx, cy - r // 4, r // 5, DARK, fill=True)  # la tête
    ecran.circle(cx, cy + r // 6, r // 3, YELLOW if allumee else DARK, fill=True)
    ecran.line(cx - r // 10, cy - 2 * r // 5, cx - r // 4, cy - 3 * r // 4)  # les antennes
    ecran.line(cx + r // 10, cy - 2 * r // 5, cx + r // 4, cy - 3 * r // 4)
    ecran.subtitle('Voisines : ' + str(voisines), color=GREEN if voisines else DARK)
    ecran.show()


eclats = 0
comptes = {}  # le dernier nombre annoncé par chaque voisine
allumee = False
debut = ticks_add(ticks_ms(), -randint(0, PERIODE_MS))  # chacune part à un moment différent
dessiner(False, 0)
print('Luciole', radio.name())

while True:
    voisines = 0  # celles que j'entends en ce moment
    for carte in radio.devices('STeaMi-'):
        nombre = radio.value(carte)
        if nombre is None or radio.rssi(carte) is None or radio.rssi(carte) < SIGNAL_MIN:
            continue
        voisines += 1
        if carte in comptes and comptes[carte] != nombre:
            # Une voisine a brillé il y a RETARD_MS : l'écart avec moi, entre -1500 et 1500 ms
            ecart = RETARD_MS - ticks_diff(ticks_ms(), debut)
            ecart = (ecart + PERIODE_MS // 2) % PERIODE_MS - PERIODE_MS // 2
            debut = ticks_add(debut, -int(ELAN * ecart))
        comptes[carte] = nombre

    passe = ticks_diff(ticks_ms(), debut)
    if passe >= PERIODE_MS:
        debut = ticks_ms()
        eclats = (eclats + 1) % 1000
        radio.advertise(value=eclats)
        allumee = True
        print('Éclat', eclats)
        led.on(Led.GREEN)
        dessiner(True, voisines)
    elif allumee and passe >= ECLAT_MS:
        allumee = False
        led.off()
        dessiner(False, voisines)
    sleep_ms(20)
