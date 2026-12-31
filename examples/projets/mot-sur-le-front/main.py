"""Petit projet : deviner le mot sur son front.

Tenir la carte contre son front, l'écran vers les autres. Ils décrivent le mot sans le dire. Trouvé :
baisser la tête, écran vers le sol. Trop dur : lever la tête, écran vers le plafond. Il faut se
redresser entre deux mots. La partie dure une minute.

`MOTS` se remplace facilement : animaux, métiers, notions du cours. Les mots sortent dans le
désordre, et aucun ne revient avant que tous soient passés.

Pour aller plus loin : afficher à la fin la liste des mots passés, ou jouer en deux équipes.

Matériel : l'accéléromètre, l'écran, le buzzer et le bouton A de la carte, sur toutes les révisions. Sur
batterie, c'est plus pratique.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from random import randint
from time import sleep_ms, ticks_diff, ticks_ms

from steami import Accelerometer, Buttons, Screen, tone
from steami_screen import GREEN, YELLOW

DUREE_MS = 60000
MOTS = [
    'Volcan', 'Girafe', 'Robot', 'Pizza', 'Fusée', 'Piano', 'Hibou', 'Vélo', 'Château', 'Orage',
    'Pirate', 'Cactus', 'Guitare', 'Requin', 'Igloo', 'Tortue', 'Aimant', 'Lune', 'Phare', 'Jongleur',
]  # fmt: skip

ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()
accelerometre = Accelerometer()
accelerometre.begin()


def melanger(liste):
    """Une copie de la liste, dans le désordre."""
    copie = list(liste)
    for i in range(len(copie) - 1, 0, -1):
        j = randint(0, i)
        copie[i], copie[j] = copie[j], copie[i]
    return copie


def jouer():
    trouves = 0
    paquet = []
    debut = ticks_ms()
    mot = None
    redresse = False
    while True:
        reste = DUREE_MS - ticks_diff(ticks_ms(), debut)
        if reste <= 0:
            return trouves
        position = accelerometre.orientation()
        if position in ('SCREEN_DOWN', 'SCREEN_UP'):
            if mot and redresse:
                if position == 'SCREEN_DOWN':
                    trouves += 1
                    print('Trouvé :', mot)
                    tone(1320, 150)
                else:
                    print('Passé :', mot)
                    tone(220, 150)
                mot = None
                redresse = False
        else:
            redresse = True
            if mot is None:
                if not paquet:
                    paquet = melanger(MOTS)
                mot = paquet.pop()
        ecran.clear()
        if mot:
            ecran.gauge(reste / 1000, 0, DUREE_MS // 1000, color=YELLOW)
            # En grand, sauf si le mot est trop large pour l'écran
            en_grand = ecran.text_width(mot, 2) <= ecran.width * 3 // 4
            ecran.text(mot, scale=2 if en_grand else 1)
        else:
            ecran.text('Redresse-toi')
        ecran.show()
        sleep_ms(50)


ecran.clear()
ecran.title('Sur le front')
ecran.text('A : partir')
ecran.show()
print('A pour partir, puis carte contre le front')

while True:
    while not boutons.was_pressed('A'):
        sleep_ms(50)
    trouves = jouer()
    print('Mots trouvés :', trouves)
    tone(440, 800)
    ecran.clear()
    ecran.title('Fini !')
    ecran.value(trouves, unit='mots')
    ecran.subtitle('A : rejouer', color=GREEN)
    ecran.show()
    boutons.was_pressed('A')  # oublier un appui fait pendant la partie
