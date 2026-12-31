"""Petit projet : le jeu de réflexes.

Dix fois de suite, l'écran donne un ordre, et la carte mesure le temps mis pour obéir :
  PENCHER   pencher la carte du côté indiqué, à gauche ou à droite
  APPUYER   appuyer sur la flèche indiquée de la croix
  COUVRIR   approcher la main du capteur de distance
Sans réponse après 5 secondes, la manche compte 5000 ms. À la fin, la moyenne et le meilleur temps ;
A relance une partie. La console écrit une ligne par manche :
  Manche 1 : PENCHER à gauche, 640 ms

L'ordre suivant ne vient que si la carte est restée au repos : à plat, sans doigt sur la croix ni
main devant le capteur. Garder la carte penchée d'avance ne sert donc à rien. L'attente est tirée au
hasard, pour que l'on ne puisse pas deviner l'instant.

Une main posée sur le capteur donne 0, comme si rien n'était là : c'est la main qui approche, à
moins de 10 cm, qui compte. Le capteur mesure environ 25 fois par seconde, le temps de COUVRIR est
donc connu à 40 ms près.

Pour aller plus loin : compter 5000 ms aussi quand on appuie sur la mauvaise flèche.

Matériel : l'accéléromètre, le capteur de distance, la croix, l'écran, le buzzer et le bouton A de
la carte, sur toutes les révisions.

Firmware STeaMi MicroPython v0.86.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from random import choice, randint
from time import sleep_ms, ticks_diff, ticks_ms

from steami import Accelerometer, Buttons, Distance, Screen, tone
from steami_screen import BLUE, GREEN, RED, YELLOW

MANCHES = 10
LIMITE_MS = 5000
MAIN_MM = 100  # une main plus proche couvre le capteur
PENCHE = 0.4  # en g : environ 25 degrés

FLECHES = {'UP': 'en haut', 'DOWN': 'en bas', 'LEFT': 'à gauche', 'RIGHT': 'à droite'}

ecran = Screen()
ecran.begin()
boutons = Buttons()
accelerometre = Accelerometer()
distance = Distance()
if not (boutons.begin() and accelerometre.begin() and distance.begin()):
    print('Un capteur ne répond pas')  # un SystemExit n'afficherait rien
    raise SystemExit
distance.set_fast()
cx, cy = ecran.center
r = ecran.radius


def est_couvert():
    return 0 < distance.read() < MAIN_MM


def est_au_repos():
    a = accelerometre.read()
    if abs(a.x) > PENCHE / 2 or abs(a.y) > PENCHE / 2 or est_couvert():
        return False
    return not any(boutons.is_pressed(nom) for nom in FLECHES)


def attendre_repos():
    """Attend que la carte reste au repos pendant une durée tirée au hasard."""
    ecran.clear()
    ecran.text('Attention...')
    ecran.subtitle('Carte à plat', 'mains à côté')
    ecran.show()
    attente = randint(1500, 4000)
    debut = ticks_ms()
    while ticks_diff(ticks_ms(), debut) < attente:
        if not est_au_repos():
            debut = ticks_ms()
        sleep_ms(10)
    for nom in FLECHES:
        boutons.was_pressed(nom)  # oublier les appuis faits trop tôt


def dessiner_ordre(action, cote):
    d = r // 3
    ecran.clear()
    if action == 'PENCHER':
        # Une pente qui descend du côté à pencher
        ecran.title(action, color=YELLOW)
        haut = cx + d if cote == 'LEFT' else cx - d
        ecran.triangle(cx - d, cy + d // 2, cx + d, cy + d // 2, haut, cy - d // 2, YELLOW, True)
    elif action == 'APPUYER':
        # Une flèche, comme sur la croix
        ecran.title(action, color=GREEN)
        dx, dy = {'UP': (0, -d), 'DOWN': (0, d), 'LEFT': (-d, 0), 'RIGHT': (d, 0)}[cote]
        ecran.triangle(cx + dx, cy + dy, cx + dy, cy + dx, cx - dy, cy - dx, GREEN, True)
    else:
        ecran.title(action, color=BLUE)
        ecran.circle(cx, cy, d, BLUE, fill=True)
    ecran.subtitle(FLECHES.get(cote, 'le capteur'))
    ecran.show()


def a_obei(action, cote):
    if action == 'PENCHER':
        y = accelerometre.y()  # positif quand la carte penche à droite
        return y < -PENCHE if cote == 'LEFT' else y > PENCHE
    if action == 'APPUYER':
        return boutons.was_pressed(cote)
    return est_couvert()


def jouer_manche(numero):
    """Donne un ordre ; renvoie le temps de réaction, en millisecondes."""
    action = choice(('PENCHER', 'APPUYER', 'COUVRIR'))
    cote = ''
    if action == 'PENCHER':
        cote = choice(('LEFT', 'RIGHT'))
    elif action == 'APPUYER':
        cote = choice(('UP', 'DOWN', 'LEFT', 'RIGHT'))

    attendre_repos()
    dessiner_ordre(action, cote)
    debut = ticks_ms()
    temps = 0
    while temps < LIMITE_MS and not a_obei(action, cote):
        sleep_ms(5)
        temps = ticks_diff(ticks_ms(), debut)
    temps = min(ticks_diff(ticks_ms(), debut), LIMITE_MS)

    print('Manche', numero, ':', action, FLECHES.get(cote, 'le capteur') + ',', temps, 'ms')
    reussi = temps < LIMITE_MS
    tone(880 if reussi else 150, 150)
    ecran.clear()
    ecran.title('Bravo' if reussi else 'Trop tard', color=GREEN if reussi else RED)
    ecran.value(temps, unit='ms')
    ecran.subtitle(str(numero) + ' / ' + str(MANCHES))
    ecran.show()
    sleep_ms(1200)
    return temps


def attendre_a():
    boutons.was_pressed('A')  # oublier un appui fait pendant la partie
    while not boutons.was_pressed('A'):
        sleep_ms(20)


ecran.title('Réflexes')
ecran.text('A : partir')
ecran.subtitle('Pencher', 'appuyer', 'couvrir')
ecran.show()
print('A : partir')

while True:
    attendre_a()
    temps = [jouer_manche(numero) for numero in range(1, MANCHES + 1)]
    moyenne = sum(temps) // MANCHES
    print('Moyenne :', moyenne, 'ms, meilleur :', min(temps), 'ms')
    ecran.clear()
    ecran.title('Moyenne')
    ecran.value(moyenne, unit='ms')
    ecran.subtitle('Meilleur ' + str(min(temps)), 'A : rejouer')
    ecran.show()
