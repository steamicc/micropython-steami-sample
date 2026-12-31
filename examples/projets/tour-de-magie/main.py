"""Petit projet : un tour de magie.

Montrer le chapeau vide sur l'écran. Un camarade passe la main au-dessus : rien. Le magicien passe
la sienne, avec un petit aimant caché entre les doigts : un visage sort du chapeau !

Le magnétomètre sent l'aimant, que personne ne voit. Le programme mesure d'abord le champ sans
aimant, puis surveille l'écart : c'est ainsi qu'il ne confond pas l'aimant avec le champ de la
Terre ou un meuble en fer.

Pour aller plus loin : préparer deux tours, un pour chaque face de l'aimant. Le champ change de
sens quand on le retourne : comparer capteur.z() à sa valeur sans aimant, au-dessus pour une face,
au-dessous pour l'autre.

Matériel : le magnétomètre, l'écran et le buzzer de la carte, sur toutes les révisions. Un petit
aimant, à garder loin des cartes bancaires.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from math import isnan
from time import sleep_ms

from steami import Magnetometer, Screen, tone
from steami_screen import DARK, GRAY, RED, YELLOW

SEUIL_UT = 40  # microteslas

ecran = Screen()
ecran.begin()
capteur = Magnetometer()
capteur.begin()
cx, cy = ecran.center
r = ecran.radius


def dessiner_chapeau(hauteur):
    """hauteur du visage au-dessus du chapeau, de 0 (caché) à 10 (sorti)."""
    ecran.clear()
    bord = cy + r // 8
    if hauteur:
        y = bord - hauteur * r // 22
        ecran.circle(cx, y, r // 3, YELLOW, fill=True)
        for cote in (-1, 1):
            ecran.circle(cx + cote * (r // 9), y - r // 12, r // 24, DARK, fill=True)
        ecran.arc(cx, y, r // 5, 120, 120, DARK, width=3)
    ecran.rect(cx - 4 * r // 10, bord, 8 * r // 10, 5 * r // 10, GRAY, fill=True)
    ecran.rect(cx - 4 * r // 10, bord + r // 12, 8 * r // 10, r // 10, RED, fill=True)
    ecran.rect(cx - 6 * r // 10, bord - r // 20, 12 * r // 10, r // 10, GRAY, fill=True)
    ecran.show()


somme = 0
for _ in range(20):
    somme += capteur.strength()
    sleep_ms(50)
repos = somme / 20

dessiner_chapeau(0)
if isnan(repos):
    print('Le magnétomètre ne répond pas')
else:
    print('Prêt. Champ au repos :', round(repos), 'uT')

sorti = False
while True:
    aimant = abs(capteur.strength() - repos) > SEUIL_UT
    if aimant and not sorti:
        sorti = True
        print('Abracadabra !')
        for hauteur in range(1, 11):
            dessiner_chapeau(hauteur)
            tone(400 + 80 * hauteur, 40)
        sleep_ms(1500)
    elif sorti and not aimant:
        sorti = False
        for hauteur in range(9, -1, -1):
            dessiner_chapeau(hauteur)
    sleep_ms(50)
