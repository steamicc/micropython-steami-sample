"""Activité « Accordeur » : la fréquence du son et la note de musique la plus proche.

`frequency()` enregistre 512 échantillons (32 ms) et trouve leur fréquence la plus forte par
une FFT. Le programme la convertit en la note la plus proche de la gamme tempérée (la 4 =
A4 = 440 Hz) et en écart en cents (100 cents = un demi-ton). La note passe au vert à moins de
5 cents de la hauteur exacte. Siffler, chanter ou jouer une note près de la carte.

Écran : au centre, la note et son octave (« A4 »), verte à moins de 5 cents, jaune sinon, et
« -- » quand le son est trop faible ; en bas, la fréquence en Hz et l'écart en cents
(« +12 cents » : 12 centièmes de demi-ton trop haut). La console série (`mpremote`) écrit
la même mesure.

Matériel : microphone PDM IMP34DT05 et écran de la carte, et une source sonore : voix,
sifflement, instrument ou application de génération de sons sur un téléphone.

Sous MIN_DB (60 dB SPL, estimation sans étalonnage), `frequency()` rend nan : la fréquence la
plus forte d'un son faible n'est que du bruit. Dans une pièce un peu bruyante (environ
52 dB SPL), le bruit de fond a une composante la plus forte grave et instable, entre 20 et
120 Hz : à 50 dB SPL, environ 15 % des mesures affichaient une fausse note de G2 à B2. Trois
protections, qui n'enlèvent pas tout : une pièce plus bruyante peut encore produire des
fausses notes.
  MIN_DB   60 dB SPL : au-dessus du bruit d'une pièce calme ; une voix, un sifflement ou le
           haut-parleur d'un PC (84 dB SPL mesurés) passent largement.
  MIN_HZ   100 Hz : la fenêtre de 512 échantillons à 16 kHz donne des cases de 31 Hz, soit
           presque une quarte à 100 Hz, donc aucune note plus grave ne se lit juste ; les
           voix et les instruments courants (sifflet, flûte, ukulélé, guitare à partir de la
           corde de la, 110 Hz) restent au-dessus. Le mi grave de la guitare (82 Hz) n'est
           donc pas affiché.
  Stabilité  une note n'est affichée que si deux mesures consécutives donnent la même note
           (même nom et même octave) ; sinon l'écran montre « -- ». L'écart en cents est celui
           de la dernière mesure. La stabilité ajoute une mesure de retard (un peu
           plus de 130 ms, avec la pause et le dessin).

Calcul : chaque demi-ton multiplie la fréquence par 2^(1/12). Le numéro de note MIDI
`69 + 12 * log2(f / 440)` compte les demi-tons depuis A4 (69) ; son entier le plus proche
donne le nom et l'octave de la note, et le reste, fois 100, l'écart en cents.

À observer : une application à 440 Hz doit lire A4, à 261,6 Hz C4. Une voix est riche en
harmoniques : la plus forte n'est pas toujours le fondamental, et la note peut sortir une
octave (ou plus) trop haut. Le buzzer de la carte est une mauvaise source sous 2 kHz : il
résonne vers 3 kHz et une de ses harmoniques sort plus fort que le son joué (voir
buzzer-self-test).

Mémoire : la FFT se fait dans le pilote (environ 5 Ko sur la pile C) et ce programme ne lui
donne aucun tampon : à chaque tour, il n'alloue que les petits textes affichés.

Firmware STeaMi MicroPython v0.63.3 ou plus récent. Le microphone PDM IMP34DT05 de la carte
se lit avec `steami.Microphone`, sur toutes les révisions (V1a, V1b, V1c). Le pilote a une
partie en C, gelée dans le firmware : il faut flasher le firmware, copier des fichiers .py ne
suffit pas.

Créer l'écran avant le microphone : le microphone prend environ 6600 octets de RAM (tampons
DMA, anneau d'échantillons, filtre), et l'image de l'écran demande un gros bloc (28 800 octets
sur V1c, 8 192 sur V1a/V1b). Avec `Screen()` puis `begin()` en premier, l'image trouve son
bloc ; dans l'autre sens, les tampons du microphone peuvent morceler la RAM libre et l'écran
(ou le microphone) répond `not enough RAM` (E31).

Niveaux sonores : `read()` donne une estimation en dB SPL, sans étalonnage de l'instrument :
elle vient de la sensibilité de la fiche technique du microphone, d'environ 30 (une pièce
calme, le bruit du microphone) à 100 (la saturation numérique) au volume par défaut. Quand
la carte porte un étalonnage (clé `mi`, écrite par
`steami_config/examples/calibrate_microphone.py` de micropython-steami-lib contre un
sonomètre), `read()` l'inclut. Le niveau n'est pas pondéré A : un grondement grave paraît
plus fort que sur un sonomètre en dB(A). Chaque lecture couvre une fenêtre (`set_window(ms)`,
100 ms par défaut) : 200 ms convient à un sonomètre qui redessine l'écran, 10 à 20 ms attrape
les claquements de mains. `frequency()` enregistre 512 échantillons (32 ms) et rend la
fréquence la plus forte, ou `nan` quand le son est plus faible que son `min_db` (50 dB SPL par
défaut).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

import math
from time import sleep_ms

from steami import Microphone, Screen
from steami_screen import GRAY, GREEN, YELLOW

MIN_DB = 60  # dB SPL (estimation) : les sons plus faibles ne sont pas mesurés
MIN_HZ = 100  # Hz : cases FFT de 31 Hz, une note plus grave ne se lit pas juste
A4_HZ = 440.0
JUSTE_CENTS = 5  # la note passe au vert dans cet écart
PERIODE_MS = 100

NOMS_NOTES = ('C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B')
LN2 = math.log(2)  # math.log2 n'est pas dans tous les firmwares MicroPython

# L'écran en premier : son image demande un gros bloc de RAM, que les tampons du microphone
# (environ 6600 octets) morcelleraient.
ecran = Screen()
ecran.begin()

micro = Microphone()
if not micro.begin():
    print('Pas de microphone :', micro.error())
    ecran.clear()
    ecran.title('ACCORDEUR')
    ecran.subtitle('Pas de micro', micro.error())
    ecran.show()
    while True:
        sleep_ms(1000)


def note_de(hz):
    """(nom avec octave, écart en cents) de la note la plus proche de hz."""
    # Numéro de note MIDI : 69 pour A4, une unité par demi-ton.
    midi = 69 + 12 * math.log(hz / A4_HZ) / LN2
    proche = round(midi)
    cents = round((midi - proche) * 100)
    nom = NOMS_NOTES[proche % 12] + str(proche // 12 - 1)
    return nom, cents


def dessiner(hz, nom, cents):
    """La note (nom, cents) ou « -- » quand nom est None."""
    ecran.clear()
    ecran.title('ACCORDEUR')
    if nom is not None:
        couleur = GREEN if abs(cents) <= JUSTE_CENTS else YELLOW
        ecran.value(nom, color=couleur)
        ecran.subtitle('{:.1f} Hz'.format(hz), '{:+d} cents'.format(cents))
        print('{:.1f} Hz  {} {:+d} cents'.format(hz, nom, cents))
    else:
        ecran.value('--', color=GRAY)
        ecran.subtitle('Jouer une note')
    ecran.show()


print('Faire un son : siffler, chanter ou jouer une note.')
precedente = None  # la note de la mesure d'avant, None si elle n'en donnait pas
while True:
    hz = micro.frequency(MIN_DB)
    nom, cents = None, 0
    if hz >= MIN_HZ:  # faux pour nan et pour un grondement sous la plus basse note lisible
        nom, cents = note_de(hz)
    # Stable : la même note (nom et octave) que la mesure d'avant.
    dessiner(hz, nom if nom == precedente else None, cents)
    precedente = nom
    sleep_ms(PERIODE_MS)
