"""IO : « Dans l'antre du roi de la montagne » sur le buzzer.

Joue le thème de « Dans l'antre du roi de la montagne » (Edvard Grieg, 1875, domaine public),
extrait de Peer Gynt. Comme dans l'original, le même air revient de plus en plus vite et de plus
en plus haut, jusqu'aux accords de la fin. Le programme se termine tout seul, en une
quarantaine de secondes.

L'air n'est écrit qu'une fois. Trois tours le répètent, une octave plus haut à chaque fois
(multiplier une fréquence par 2 monte d'une octave), et chaque phrase raccourcit la croche :
c'est ce qui donne l'accélération. La console série (`mpremote`) affiche chaque tour.

À essayer : changer CROCHE_DEBUT et ACCELERATION, ou ajouter un quatrième tour.

Matériel : le buzzer de la carte, sur toutes les révisions. Aucun montage.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import no_tone, tone

# Fréquences des notes, en hertz
SI_2, DO_3, DO_D3, RE_3, MI_3, FA_3 = 123.5, 130.8, 138.6, 146.8, 164.8, 174.6
FA_D3, SOL_D3, LA_3, LA_D3, SI_3, DO_D4, RE_4 = 185, 207.7, 220, 233.1, 246.9, 277.2, 293.7

# Une note : sa fréquence, puis sa durée en croches
# fmt: off
PHRASE_1 = (
    (SI_2, 1), (DO_D3, 1), (RE_3, 1), (MI_3, 1), (FA_D3, 1), (RE_3, 1), (FA_D3, 2),
    (FA_3, 1), (DO_D3, 1), (FA_3, 2), (MI_3, 1), (DO_3, 1), (MI_3, 2),
    (SI_2, 1), (DO_D3, 1), (RE_3, 1), (MI_3, 1), (FA_D3, 1), (RE_3, 1), (FA_D3, 1), (SI_3, 1),
    (LA_3, 1), (FA_D3, 1), (RE_3, 1), (FA_D3, 1), (LA_3, 4),
)
PHRASE_2 = (
    (FA_D3, 1), (SOL_D3, 1), (LA_D3, 1), (SI_3, 1), (DO_D4, 1), (LA_D3, 1), (DO_D4, 2),
    (RE_4, 1), (LA_D3, 1), (RE_4, 2), (DO_D4, 1), (LA_D3, 1), (DO_D4, 2),
    (FA_D3, 1), (SOL_D3, 1), (LA_D3, 1), (SI_3, 1), (DO_D4, 1), (LA_D3, 1), (DO_D4, 2),
    (RE_4, 1), (LA_D3, 1), (RE_4, 2), (DO_D4, 4),
)
# fmt: on

TOURS = 3
CROCHE_DEBUT = 230  # durée d'une croche au début, en millisecondes
ACCELERATION = 0.87  # à chaque phrase, la croche dure 87 % de la précédente


def jouer(notes, octave, croche):
    for frequence, duree in notes:
        temps = int(duree * croche)
        # La note s'arrête un peu avant la fin de son temps, pour se détacher de la suivante
        tone(frequence * octave, temps * 3 // 4)
        sleep_ms(temps)


try:
    croche = CROCHE_DEBUT
    octave = 2
    for tour in range(1, TOURS + 1):
        print('Tour', tour, ': une croche dure', int(croche), 'ms')
        for phrase in (PHRASE_1, PHRASE_2, PHRASE_1):
            jouer(phrase, octave, croche)
            croche = croche * ACCELERATION
        octave = octave * 2

    print('Les accords de la fin')
    for _ in range(3):
        tone(SI_3 * 4, 90)
        sleep_ms(600)
    tone(SI_2 * 4, 700)
    sleep_ms(800)
finally:
    no_tone()
