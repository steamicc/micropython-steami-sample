"""D-PAD : le lecteur de musique.

Chaque flèche du D-PAD joue une mélodie de jeu vidéo sur le buzzer :
  UP    -> Tetris
  DOWN  -> Mario
  LEFT  -> Zelda
  RIGHT -> Pokemon
Chaque note est jouée par `tone()`, qui s'arrête d'elle-même à la fin de sa durée ; la note
suivante part au bout de 1,3 fois cette durée, ce qui laisse un court silence entre les notes.
Une fréquence de 0 est un silence. Si plusieurs boutons sont tenus, le premier de la liste
RIGHT, DOWN, LEFT, UP l'emporte. Tant qu'un bouton reste tenu, sa mélodie recommence. Ctrl-C
arrête le lecteur et coupe le buzzer.

Matériel : le D-PAD de la carte (expandeur MCP23009E sur le bus I2C interne, `0x20`) et le
buzzer, sur toutes les révisions. Aucun montage. Si l'expandeur ne répond pas, le programme
l'écrit et s'arrête.

`Buttons` lit le D-PAD de la couche steami, `tone()` et `no_tone()` pilotent le buzzer.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Buttons, no_tone, tone

# Fréquences des notes (Hz)
NOTE_MI4 = 330
NOTE_FA4 = 349
NOTE_SOL4 = 392
NOTE_LA4 = 440
NOTE_SI4 = 494
NOTE_DO5 = 523
NOTE_RE5 = 587
NOTE_MI5 = 659
NOTE_FA5 = 698
NOTE_SOL5 = 784

# Mélodies en paires (fréquence, durée en ms) ; 0 Hz est un silence
TETRIS = (
    (NOTE_MI5, 200),
    (NOTE_SI4, 100),
    (NOTE_DO5, 100),
    (NOTE_RE5, 200),
    (NOTE_DO5, 100),
    (NOTE_SI4, 100),
    (NOTE_LA4, 200),
    (NOTE_LA4, 100),
    (NOTE_DO5, 100),
    (NOTE_MI5, 200),
    (NOTE_RE5, 100),
    (NOTE_DO5, 100),
    (NOTE_SI4, 150),
    (NOTE_DO5, 100),
    (NOTE_RE5, 200),
    (NOTE_MI5, 200),
    (NOTE_DO5, 200),
    (NOTE_LA4, 200),
    (NOTE_LA4, 400),
)

MARIO = (
    (NOTE_MI5, 150),
    (NOTE_MI5, 150),
    (0, 150),
    (NOTE_MI5, 150),
    (0, 150),
    (NOTE_DO5, 150),
    (NOTE_MI5, 150),
    (0, 150),
    (NOTE_SOL5, 300),
    (0, 300),
    (NOTE_SOL4, 300),
    (0, 300),
)

ZELDA = (
    (NOTE_LA4, 300),
    (NOTE_FA4, 300),
    (NOTE_DO5, 400),
    (NOTE_LA4, 300),
    (NOTE_FA4, 300),
    (NOTE_DO5, 400),
    (NOTE_LA4, 200),
    (NOTE_SOL4, 200),
    (NOTE_MI4, 600),
)

POKEMON = (
    (NOTE_RE5, 200),
    (NOTE_RE5, 200),
    (NOTE_RE5, 200),
    (NOTE_SOL4, 400),
    (NOTE_RE5, 200),
    (NOTE_DO5, 200),
    (NOTE_SI4, 200),
    (NOTE_LA4, 400),
    (NOTE_SOL4, 200),
    (NOTE_RE5, 200),
    (NOTE_MI5, 200),
    (NOTE_FA5, 200),
    (NOTE_SOL4, 600),
)

# Bouton du D-PAD -> mélodie, testés dans cet ordre (celui des broches de l'expandeur : RIGHT,
# DOWN, LEFT, UP) : si plusieurs boutons sont tenus, le premier l'emporte.
MELODIES = (
    ('RIGHT', POKEMON),
    ('DOWN', MARIO),
    ('LEFT', ZELDA),
    ('UP', TETRIS),
)

boutons = Buttons()


def jouer(melodie):
    """Joue une mélodie note par note, et ne rend la main qu'à sa fin."""
    for frequence, duree_ms in melodie:
        tone(frequence, duree_ms)  # s'arrête d'elle-même ; 0 Hz est un silence
        sleep_ms(duree_ms * 13 // 10)
        no_tone()


def lecteur_de_musique():
    """Boucle principale : joue la mélodie du premier bouton tenu."""
    if not boutons.begin():
        print("L'expandeur MCP23009E (I2C 0x20) n'a pas répondu.")
        return

    print('Lecteur de mélodies — UP : Tetris, DOWN : Mario, LEFT : Zelda, RIGHT : Pokémon.')

    try:
        while True:
            for nom, melodie in MELODIES:
                if boutons.is_pressed(nom):
                    jouer(melodie)
                    break
            sleep_ms(100)
    except KeyboardInterrupt:
        print('\nLecteur arrêté.')
    finally:
        no_tone()


lecteur_de_musique()
