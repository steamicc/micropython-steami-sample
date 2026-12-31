"""Fiche I-Novmicro : fabriquer une alarme de mouvement.

D'après la fiche Fabriquer une alarme de mouvement du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM, CC BY-SA 4.0.

Le bouton MENU arme ou désarme l'alarme, suivi d'une seconde d'attente le temps de retirer la main.
Une fois armée, l'alarme sonne et écrit la raison sur la console si un objet est détecté à moins de
`DISTANCE_ALERTE` (200 mm) ou si la somme des variations d'accélération sur les trois axes dépasse
`SEUIL_MOUVEMENT` (0,3 g). La première mesure après l'armement sert uniquement de référence et ne
déclenche pas l'alarme. Le haut-parleur est coupé à l'arrêt (Ctrl-C dans la console).

Matériel : le bouton MENU, le capteur de proximité, l'accéléromètre et le haut-parleur de la carte,
sur toutes les révisions. Aucun montage.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Accelerometer, Buttons, Proximity, no_tone, tone

DISTANCE_ALERTE = 200
SEUIL_MOUVEMENT = 0.3
FREQUENCE_ALARME = 2000
DUREE_ALARME_MS = 500
DELAI_ARMEMENT_MS = 1000
PAUSE_MS = 200

accelerometre = Accelerometer()
accelerometre.begin()
boutons = Buttons()
boutons.begin()
proximite = Proximity()
proximite.begin()


def sonner_alarme(raison):
    print(raison)
    tone(FREQUENCE_ALARME, DUREE_ALARME_MS)
    sleep_ms(DUREE_ALARME_MS)


print('Alarme prête. Appuyer sur MENU pour armer ou désarmer.')
alarme_armee = False
premiere_mesure = True
x_avant = 0.0
y_avant = 0.0
z_avant = 0.0

try:
    while True:
        if boutons.was_pressed('MENU'):
            alarme_armee = not alarme_armee
            premiere_mesure = True
            if alarme_armee:
                print('Alarme ARMÉE')
            else:
                print('Alarme DÉSARMÉE')
            sleep_ms(DELAI_ARMEMENT_MS)

        x, y, z = accelerometre.read()
        if premiere_mesure:
            variation = 0.0
            premiere_mesure = False
        else:
            variation = abs(x - x_avant) + abs(y - y_avant) + abs(z - z_avant)
        x_avant, y_avant, z_avant = x, y, z

        if alarme_armee:
            if proximite.is_near(DISTANCE_ALERTE):
                sonner_alarme('Présence détectée !')
            elif variation > SEUIL_MOUVEMENT:
                sonner_alarme('Mouvement détecté !')

        sleep_ms(PAUSE_MS)
finally:
    no_tone()
