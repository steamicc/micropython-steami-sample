"""Petit projet : la course à l'œuf.

Tenir la carte à plat comme une cuillère, et marcher sans faire tomber l'œuf. Il roule du côté où la
carte penche, et prend de la vitesse. L'écran compte les secondes tenues ; A recommence.

À chaque image, l'inclinaison change la vitesse, et la vitesse change la position : c'est ainsi que
l'on simule un objet qui roule. Le frottement (`FREIN`) retire un peu de vitesse à chaque fois.

Pour aller plus loin : rendre l'œuf plus vif toutes les dix secondes, ou courir en équipe.

Matériel : l'accéléromètre, l'écran, le buzzer et le bouton A de la carte, sur toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from math import isnan
from time import sleep_ms, ticks_diff, ticks_ms

from steami import Accelerometer, Buttons, Screen, tone
from steami_screen import GRAY, RED, WHITE, YELLOW

ELAN = 0.03  # part du rayon gagnée en vitesse, par image, pour 1 g
FREIN = 0.97

ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()
accelerometre = Accelerometer()
accelerometre.begin()
cx, cy = ecran.center
r = ecran.radius
bord = 0.85 * r


def jouer():
    """Une partie ; renvoie le temps tenu, en secondes."""
    x = y = vx = vy = 0.0
    debut = ticks_ms()
    while x * x + y * y < bord * bord:
        a = accelerometre.read()
        if isnan(a.x):
            break  # le capteur ne répond pas : la partie s'arrête
        # Pencher à droite donne a.y > 0, pencher vers le haut de l'écran donne a.x > 0
        vx = (vx + a.y * ELAN * r) * FREIN
        vy = (vy - a.x * ELAN * r) * FREIN
        x += vx
        y += vy
        ecran.clear()
        ecran.circle(cx, cy, int(bord), GRAY)
        ecran.circle(int(cx + x), int(cy + y), r // 8, WHITE, fill=True)
        ecran.circle(int(cx + x), int(cy + y), r // 16, YELLOW, fill=True)
        ecran.subtitle(str(ticks_diff(ticks_ms(), debut) // 1000) + ' s')
        ecran.show()
        sleep_ms(20)
    return ticks_diff(ticks_ms(), debut) // 1000


record = 0
while True:
    ecran.clear()
    ecran.title('Oeuf')
    ecran.text('A : partir')
    ecran.subtitle('Record ' + str(record) + ' s')
    ecran.show()
    while not boutons.was_pressed('A'):
        sleep_ms(20)

    temps = jouer()
    record = max(record, temps)
    print('Tenu', temps, 's, record', record, 's')
    tone(150, 400)
    ecran.clear()
    ecran.title('Splash !', color=RED)
    ecran.value(temps, unit='s')
    ecran.show()
    sleep_ms(2000)
    boutons.was_pressed('A')  # oublier un appui fait pendant la partie
