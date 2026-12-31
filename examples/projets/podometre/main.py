"""Petit projet : un podomètre.

Compte les pas quand la carte est dans une poche ou tenue à la main. L'arc autour de l'écran avance
vers l'objectif ; un visage content le fête quand il est atteint. MENU remet le compteur à zéro.

Marcher secoue un peu la carte : la force mesurée par l'accéléromètre passe au-dessus de 1 g à
chaque pas, puis redescend. Un pas compte quand la force dépasse `SEUIL_HAUT`. Le suivant
n'est possible qu'une fois la force repassée sous `SEUIL_BAS`, et plus de 300 ms après le
précédent : sans ces deux règles, une seule secousse compterait plusieurs fois.

Au simulateur, le bouton Secouer fait un pas : attendre deux secondes entre deux secousses.

Pour aller plus loin : régler les deux seuils sur sa propre marche (compter 50 pas et comparer), ou
afficher la distance, avec la longueur d'un pas.

Matériel : l'accéléromètre, l'écran et le bouton MENU de la carte, sur toutes les révisions. Sur
batterie pour marcher avec.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms, ticks_diff, ticks_ms

from steami import Accelerometer, Buttons, Screen
from steami_screen import GREEN, YELLOW

OBJECTIF = 100  # pas
SEUIL_HAUT = 1.25  # g
SEUIL_BAS = 1.1  # g
ECART_MS = 300  # temps minimum entre deux pas

ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()
accelerometre = Accelerometer()
accelerometre.begin()


def afficher(pas):
    ecran.clear()
    if pas >= OBJECTIF:
        ecran.gauge(OBJECTIF, 0, OBJECTIF, color=GREEN)
        ecran.face('happy', compact=True)
    else:
        ecran.gauge(pas, 0, OBJECTIF, color=YELLOW)
        ecran.value(pas, unit='pas')
    ecran.show()


pas = 0
leve = False
dernier = ticks_ms()
afficher(pas)

while True:
    force = accelerometre.strength()
    maintenant = ticks_ms()
    if force > SEUIL_HAUT and not leve and ticks_diff(maintenant, dernier) > ECART_MS:
        leve = True
        dernier = maintenant
        pas += 1
        print('Pas :', pas)
        # Dessiner prend du temps : seulement quand le nombre change
        afficher(pas)
    elif force < SEUIL_BAS:
        leve = False

    if boutons.was_pressed('MENU'):
        pas = 0
        afficher(pas)
    sleep_ms(20)
