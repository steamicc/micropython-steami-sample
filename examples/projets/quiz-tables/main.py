"""Petit projet : un quiz des tables de multiplication.

Dix multiplications, deux réponses : A choisit celle de gauche, B celle de droite. L'arc autour de
l'écran montre le temps qui reste. À la fin, le score et un visage ; A relance une partie.

La mauvaise réponse n'est pas prise au hasard : c'est la bonne, plus ou moins un des deux nombres.
Elle ressemble donc à une vraie erreur, comme 42 au lieu de 48 pour 6 x 8.

Pour aller plus loin : ne réviser qu'une table, en remplaçant le premier nombre, ou raccourcir le
temps quand le joueur répond bien.

Matériel : les boutons A et B, la LED, l'écran et le buzzer de la carte, sur toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from random import choice, randint
from time import sleep_ms, ticks_diff, ticks_ms

from steami import Buttons, Led, Screen, tone
from steami_screen import GRAY, GREEN, RED, WHITE, YELLOW

QUESTIONS = 10
TEMPS_MS = 8000  # pour répondre

ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()
led = Led()
cx, cy = ecran.center


def ecrire(texte, x, y, color=WHITE, scale=1):
    """Un texte centré, à x et y centièmes de la largeur de l'écran depuis son centre."""
    gauche = cx + x * ecran.width // 100 - ecran.text_width(texte, scale) // 2
    ecran.text(texte, at=(gauche, cy + y * ecran.width // 100), color=color, scale=scale)


def poser(question, gauche, droite):
    """Le bouton choisi, 'A' ou 'B', ou None si le temps est écoulé."""
    boutons.was_pressed('A')  # oublier un appui fait trop tôt
    boutons.was_pressed('B')
    debut = ticks_ms()
    while True:
        reste = TEMPS_MS - ticks_diff(ticks_ms(), debut)
        if reste <= 0:
            return None
        ecran.clear()
        ecran.gauge(
            reste / 1000, 0, TEMPS_MS // 1000, color=YELLOW if reste > TEMPS_MS // 4 else RED
        )
        ecrire(question, 0, -24, scale=2)
        ecrire(str(gauche), -20, -2, scale=2)
        ecrire(str(droite), 20, -2, scale=2)
        ecrire('A', -20, 14, GRAY)
        ecrire('B', 20, 14, GRAY)
        ecran.show()
        # Lire les boutons plusieurs fois entre deux dessins
        for _ in range(5):
            if boutons.was_pressed('A'):
                return 'A'
            if boutons.was_pressed('B'):
                return 'B'
            sleep_ms(20)


def corriger(juste, question, produit):
    led.on(Led.GREEN if juste else Led.RED)
    tone(1320 if juste else 220, 200)
    ecran.clear()
    ecran.title('Juste !' if juste else 'Non')
    ecran.text(question + '=' + str(produit), color=GREEN if juste else RED, scale=2)
    ecran.show()
    sleep_ms(1500)
    led.off()


def jouer():
    score = 0
    for numero in range(QUESTIONS):
        a = randint(2, 9)
        b = randint(2, 9)
        produit = a * b
        erreur = produit + choice([-1, 1]) * choice([a, b])
        bonne = choice(['A', 'B'])
        gauche, droite = (produit, erreur) if bonne == 'A' else (erreur, produit)
        question = str(a) + 'x' + str(b)
        print(question, '? A', gauche, ' B', droite)

        juste = poser(question, gauche, droite) == bonne
        if juste:
            score += 1
        print('Juste' if juste else 'Non', ':', produit)
        corriger(juste, question, produit)
    return score


while True:
    score = jouer()
    print('Score :', score, 'sur', QUESTIONS)
    ecran.clear()
    ecran.title(str(score) + ' sur ' + str(QUESTIONS))
    ecran.face('happy' if score >= 8 else 'surprised' if score >= 5 else 'sad', compact=True)
    ecran.subtitle('A : rejouer')
    ecran.show()
    boutons.was_pressed('A')  # oublier un appui fait pendant la correction
    while not boutons.was_pressed('A'):
        sleep_ms(50)
