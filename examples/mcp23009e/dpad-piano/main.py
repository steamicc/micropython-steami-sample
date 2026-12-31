"""D-PAD : le piano.

Chaque flèche du D-PAD joue une note sur le buzzer, tant qu'elle est tenue :
  UP    -> do
  RIGHT -> ré
  DOWN  -> mi
  LEFT  -> fa
Avec deux boutons ou plus tenus en même temps, la note du premier bouton de la liste (UP, RIGHT,
DOWN, LEFT) est jouée une octave plus haut. Le bouton MENU arrête le piano. La console série
(`mpremote`) écrit chaque nouvelle note :
  Note : UP - 262 Hz (octave basse)
Ctrl-C arrête aussi le programme, et le buzzer est alors coupé.

Matériel : le D-PAD de la carte (expandeur MCP23009E sur le bus I2C interne, `0x20`), le bouton
MENU et le buzzer, sur toutes les révisions. Aucun montage. Si l'expandeur ne répond pas, le
programme l'écrit et s'arrête.

`Buttons` lit le D-PAD et MENU de la couche steami, `tone()` et `no_tone()` pilotent le buzzer.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Buttons, no_tone, tone

boutons = Buttons()
if not boutons.begin():
    print('D-PAD absent :', boutons.error())  # un SystemExit n'afficherait rien
    raise SystemExit

# Les flèches, dans l'ordre où le premier bouton tenu donne la note.
NOMS = ('UP', 'RIGHT', 'DOWN', 'LEFT')

# Octave basse (Hz)
NOTES_GRAVES = {
    'UP': 262,  # do4
    'RIGHT': 294,  # ré4
    'DOWN': 330,  # mi4
    'LEFT': 349,  # fa4
}

# Octave haute (Hz)
NOTES_AIGUES = {
    'UP': 523,  # do5
    'RIGHT': 587,  # ré5
    'DOWN': 659,  # mi5
    'LEFT': 698,  # fa5
}


def boutons_appuyes():
    """Rend la liste des noms des flèches tenues."""
    return [nom for nom in NOMS if boutons.is_pressed(nom)]


def choisir_frequence(appuyes):
    """Rend (fréquence, nom de la note, octave) selon les boutons tenus."""
    if not appuyes:
        return 0, None, None

    nom = appuyes[0]

    if len(appuyes) >= 2:
        return NOTES_AIGUES[nom], nom, 'haute'

    return NOTES_GRAVES[nom], nom, 'basse'


def attendre_relachement_menu():
    while boutons.is_pressed('MENU'):
        sleep_ms(20)


def piano():
    print('=================================')
    print('Piano du D-PAD')
    print('=================================')
    print()
    print('UP    -> do')
    print('RIGHT -> ré')
    print('DOWN  -> mi')
    print('LEFT  -> fa')
    print('Deux flèches ou plus -> octave supérieure')
    print('MENU  -> quitter')
    print()

    derniere_note = None
    derniere_octave = None
    derniere_frequence = 0

    try:
        while True:
            if boutons.is_pressed('MENU'):
                print('Bouton MENU appuyé, arrêt du piano.')
                attendre_relachement_menu()
                break

            appuyes = boutons_appuyes()
            frequence, nom, octave = choisir_frequence(appuyes)

            if frequence == 0:
                if derniere_frequence != 0:
                    no_tone()
                derniere_note = None
                derniere_octave = None
                derniere_frequence = 0
                sleep_ms(20)
                continue

            if nom != derniere_note or octave != derniere_octave:
                print(
                    'Note :',
                    nom,
                    '-',
                    frequence,
                    'Hz',
                    '(octave ' + octave + ')',
                )
                tone(frequence)
                derniere_note = nom
                derniere_octave = octave
                derniere_frequence = frequence

            sleep_ms(20)

    except KeyboardInterrupt:
        print('\nPiano arrêté.')
    finally:
        no_tone()


piano()
