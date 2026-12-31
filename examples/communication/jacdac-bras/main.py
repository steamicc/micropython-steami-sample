"""Communication : bras qui apprend un geste Jacdac.

Un bras à deux servomoteurs que l'on conduit à la main : le curseur commande le premier, le
bouton rotatif le second. Le bouton carré change de mode, dans cet ordre :

1. LIBRE (anneau bleu) : conduire le bras ;
2. APPREND (anneau rouge) : le programme retient les mouvements, pendant 10 secondes au plus ;
3. REJOUE (anneau vert) : le bras refait le geste en boucle, tout seul.

C'est ainsi que l'on programme certains robots d'usine : en leur montrant le geste.

Matériel : les modules Slider, Rotary Button, Keycap Button et RGB Ring du kit Jacdac A de
KittenBot, le module Servo du kit B avec deux servomoteurs, sur les sorties 1 et 2, et un bras en
carton. Au retour en mode LIBRE, le bras peut bouger d'un coup : éloigner les doigts.

Alimentation : brancher aussi le module Power du kit B, avec son chargeur. Le connecteur de la
carte ne fournit pas assez de courant pour deux servomoteurs.

Pas encore essayé avec les vrais modules.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.85.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme et éteint l'anneau ; Ctrl-] quitte mpremote.
"""

from time import sleep_ms, ticks_add, ticks_diff, ticks_ms

from steami import Screen, tone
from steami_screen import LIGHT

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

from jacdac import KeycapButton, RgbRing, RotaryButton, Servo, Slider  # noqa: E402

PERIODE_MS = 100  # une position toutes les 100 ms
N = 100  # positions retenues au plus : 10 secondes
DEGRES_PAR_CRAN = 9

LIBRE, APPREND, REJOUE = 0, 1, 2
NOMS = ('LIBRE', 'APPREND', 'REJOUE')
COULEURS = ((0, 0, 255), (255, 0, 0), (0, 255, 0))

curseur = Slider()
molette = RotaryButton()
bouton = KeycapButton()
anneau = RgbRing()
servo1 = Servo(output=1)
servo2 = Servo(output=2)

geste1 = bytearray(N)  # les angles retenus, de 0 à 180
geste2 = bytearray(N)
nombre = 0  # positions retenues
angle1 = 90
angle2 = 90
cran_avant = float('nan')


def afficher():
    ecran.clear()
    ecran.title('BRAS')
    ecran.text(NOMS[mode], scale=2)
    ecran.subtitle('%d et %d degrés' % (angle1, angle2), 'Bouton : suite', color=LIGHT)
    ecran.show()


def lire_commandes():
    """Met à jour les deux angles ; une commande débranchée garde le sien."""
    global angle1, angle2, cran_avant
    position = curseur.position()
    if position == position:  # faux pour nan
        angle1 = int(position * 180 / 100)
    cran = molette.position()
    if cran == cran and cran_avant == cran_avant:
        angle2 = min(max(angle2 + int(cran - cran_avant) * DEGRES_PAR_CRAN, 0), 180)
    cran_avant = cran


mode = LIBRE
rang = 0  # la position à retenir ou à rejouer
tour = 0
montre = -1  # ce que l'écran montre
try:
    prochain = ticks_ms()
    while True:
        if bouton.was_pressed() or (mode == APPREND and rang == N):
            if mode == APPREND:
                nombre = rang
            mode = (mode + 1) % 3
            if mode == REJOUE and nombre == 0:  # rien n'a été retenu
                mode = LIBRE
            rang = 0
            montre = -1
            tone(660 + 220 * mode, 80)
        if mode == REJOUE:
            angle1 = geste1[rang]
            angle2 = geste2[rang]
            rang = (rang + 1) % nombre
        else:
            lire_commandes()
            if mode == APPREND:
                geste1[rang] = angle1
                geste2[rang] = angle2
                rang += 1
        servo1.set_angle(angle1)
        servo2.set_angle(angle2)
        # L'écran prend 74 ms sur la V1c : le refaire deux fois par seconde au plus.
        tour += 1
        if montre == -1 or (tour % 5 == 0 and montre != angle1 * 181 + angle2):
            montre = angle1 * 181 + angle2
            anneau.fill(COULEURS[mode])
            afficher()
        # Un horaire fixe : un tour trop long est rattrapé par les suivants.
        prochain = ticks_add(prochain, PERIODE_MS)
        attente = ticks_diff(prochain, ticks_ms())
        if attente > 0:
            sleep_ms(attente)
        elif attente < -PERIODE_MS:  # trop de retard : repartir de maintenant
            prochain = ticks_ms()
finally:
    anneau.clear()
