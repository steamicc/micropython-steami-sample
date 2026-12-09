"""Sous-menu BUZZER : joue une mélodie sur le haut-parleur, avec un anneau de progression
autour de l'écran.

Le son passe par `steami.tone`. Comme le croquis Arduino, toutes les notes sont jouées (la
version d'origine arrêtait la mélodie dès que le temps écoulé, pauses et dessin compris,
dépassait la somme des durées, ce qui coupait les dernières notes) et l'anneau avance avec
la durée des notes déjà jouées. Il est tracé d'un coup par `ecran.arc()`.
"""

from time import sleep_ms

from pins import afficher_menu, attendre_bouton, boucler, ecran
from steami import tone
from steami_screen import WHITE

SONS = ['JOYEUX', 'TRISTE', 'ÉPIQUE', 'PIRATES', 'OCÉAN', 'QUITTER']

# (fréquence en Hz, durée en ms) ; une fréquence de 0 est un silence
MELODIE_HAPPY = (
    (523, 200),
    (659, 200),
    (784, 300),
    (659, 200),
    (784, 200),
    (880, 300),
    (0, 100),
    (784, 150),
    (880, 150),
    (988, 400),
    (0, 100),
    (880, 200),
    (784, 200),
    (659, 300),
)

MELODIE_SAD = (
    (659, 400),
    (0, 100),
    (587, 300),
    (0, 100),
    (523, 500),
    (0, 100),
    (494, 400),
    (523, 600),
    (0, 200),
    (440, 300),
    (392, 600),
    (0, 200),
    (440, 300),
)

MELODIE_EPIC = (
    (440, 100),
    (523, 100),
    (659, 200),
    (784, 200),
    (988, 300),
    (880, 100),
    (784, 100),
    (659, 200),
    (0, 100),
    (659, 100),
    (784, 100),
    (988, 300),
    (1047, 400),
    (988, 150),
    (880, 150),
    (784, 300),
)

MELODIE_PIRATES = (
    (440, 250),
    (494, 250),
    (523, 250),
    (440, 250),
    (440, 250),
    (494, 250),
    (523, 250),
    (440, 250),
    (440, 250),
    (494, 250),
    (523, 250),
    (587, 250),
    (523, 250),
    (494, 250),
    (440, 250),
    (392, 250),
    (440, 500),
    (0, 200),
    (440, 250),
    (494, 250),
    (523, 250),
    (440, 250),
    (440, 250),
    (494, 250),
    (523, 250),
    (440, 250),
    (440, 250),
    (494, 250),
    (523, 250),
    (587, 250),
    (523, 250),
    (494, 250),
    (440, 250),
    (392, 250),
    (440, 500),
    (0, 200),
    (587, 250),
    (659, 250),
    (698, 250),
    (784, 500),
    (659, 250),
    (698, 250),
    (784, 500),
    (698, 250),
    (784, 250),
    (880, 500),
    (784, 250),
    (880, 250),
    (988, 500),
)

# Sous l'océan (La Petite Sirène) simplifié
MELODIE_UNDERSEA = (
    (392, 300),
    (440, 300),
    (494, 300),
    (440, 300),
    (392, 300),
    (330, 300),
    (392, 400),
    (0, 100),
    (392, 200),
    (440, 200),
    (494, 200),
    (523, 400),
    (494, 200),
    (440, 200),
    (392, 200),
    (330, 400),
    (330, 300),
    (392, 300),
    (440, 300),
    (494, 300),
    (523, 500),
    (494, 250),
    (440, 250),
    (392, 500),
)

MELODIES = (MELODIE_HAPPY, MELODIE_SAD, MELODIE_EPIC, MELODIE_PIRATES, MELODIE_UNDERSEA)


def dessiner_anneau(cx, cy, rayon, pourcent):
    """Anneau de 2 px (en unités de 128 px) qui part de 3 h et tourne dans le sens des
    aiguilles d'une montre ; arc() compte ses angles depuis midi."""
    angle = int(360 * pourcent + 0.5)
    if angle > 0:
        ecran.arc(cx, cy, rayon, 90, angle, WHITE, 2 * ecran.k)


def jouer_note(frequence, duree_ms):
    if frequence > 0:
        tone(frequence, duree_ms)  # s'arrête seule après duree_ms, sans bloquer
    sleep_ms(duree_ms)


def jouer_melodie(melodie):
    duree_totale = sum(duree for _, duree in melodie)
    jouees = 0
    cx, cy = ecran.center
    rayon = ecran.radius - ecran.u(2)

    for frequence, duree in melodie:
        jouer_note(frequence, duree)
        sleep_ms(30)

        # Progression selon les durées des notes jouées : le temps écoulé compte aussi les
        # pauses et le dessin, et couperait la fin du morceau.
        jouees += duree
        dessiner_anneau(cx, cy, rayon, min(jouees / duree_totale, 1.0))
        ecran.show()


async def menu_buzzer():
    print('--- BUZZER ---')
    print('A/B : naviguer | MENU : choisir')

    index = 0
    afficher_menu('BUZZER', SONS, index)
    while True:
        print(f'> {SONS[index]}')
        bouton = await attendre_bouton()

        if bouton == 'A':
            index -= 1
        elif bouton == 'B':
            index += 1
        elif bouton == 'MENU':
            if SONS[index] == 'QUITTER':
                break
            jouer_melodie(MELODIES[index])

        index = boucler(index, len(SONS))
        afficher_menu('BUZZER', SONS, index)
