"""Communication : partition à deux mains Jacdac.

Composer une mélodie de 8 notes avec deux curseurs Jacdac identiques : l'un choisit la note (do
à do aigu), l'autre sa durée (croche, noire ou blanche), et l'écran les affiche. Le bouton carré
ajoute la note à la partition et la fait entendre ; chaque note enregistrée allume une LED de
l'anneau, à la couleur de sa hauteur. Un appui sur le bouton rotatif joue toute la partition,
LED après LED. Une neuvième note recommence une nouvelle partition.

Au démarrage, le programme demande de bouger le curseur des notes, puis celui des durées :
`choose()` attache chaque objet au curseur que l'on a touché.

Matériel : deux modules Slider, un module Keycap Button, un module Rotary Button et le module
RGB Ring de KittenBot, branchés sur le connecteur Jacdac de la carte.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.74.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, éteint l'anneau et coupe le buzzer ; Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Screen, no_tone, tone
from steami_screen import LIGHT, WHITE

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

from jacdac import KeycapButton, RgbRing, RotaryButton, Slider  # noqa: E402

N = 8  # LED de l'anneau du kit A : une note par LED
NOMS = ('Do', 'Ré', 'Mi', 'Fa', 'Sol', 'La', 'Si', 'Do')
DEMI_TONS = (0, 2, 4, 5, 7, 9, 11, 12)
DUREES = ((150, 'Croche'), (300, 'Noire'), (600, 'Blanche'))  # en ms
# La couleur de chaque note, du rouge (grave) au violet (aigu).
COULEURS = (
    (255, 0, 0),
    (255, 120, 0),
    (255, 255, 0),
    (0, 255, 0),
    (0, 255, 255),
    (0, 0, 255),
    (120, 0, 255),
    (255, 0, 255),
)
GRAND = 4 if ecran.width > 128 else 2


def frequence(note):
    return int(261.63 * 2 ** (DEMI_TONS[note] / 12))


def consigne(quoi):
    ecran.clear()
    ecran.title('PARTITION')
    ecran.subtitle('Bouger le curseur', quoi, color=WHITE)
    ecran.show()


def afficher(note, duree, nombre):
    ecran.clear()
    ecran.title('PARTITION')
    nom = NOMS[note]
    x = (ecran.width - ecran.text_width(nom, GRAND)) // 2
    ecran.text(nom, (x, ecran.height // 2 - ecran.text_height(GRAND)), WHITE, GRAND)
    ecran.subtitle(DUREES[duree][1], str(nombre) + '/' + str(N) + ' notes', color=LIGHT)
    ecran.show()


def montrer(partition, jouee=None):
    for i in range(N):
        if i == jouee:
            anneau.set_pixel(i, (255, 255, 255))
        elif i < len(partition):
            anneau.set_pixel(i, COULEURS[partition[i][0]])
        else:
            anneau.set_pixel(i, (0, 0, 0))
    anneau.show()


consigne('des notes')
curseur_note = Slider.choose('Bouger le curseur des notes')
consigne('des durées')
curseur_duree = Slider.choose('Bouger le curseur des durées')
ajouter = KeycapButton()
jouer = RotaryButton()
anneau = RgbRing()

partition = []  # des (note, durée)
note, duree = 0, 1
affiche = None
try:
    while True:
        position = curseur_note.position()
        if position == position:  # nan si le curseur est débranché
            note = min(N - 1, int(position * N / 100))
        position = curseur_duree.position()
        if position == position:
            duree = min(2, int(position * 3 / 100))
        if (note, duree, len(partition)) != affiche:
            affiche = (note, duree, len(partition))
            afficher(note, duree, len(partition))
        if ajouter.was_pressed():
            if len(partition) == N:
                partition = []  # une neuvième note : nouvelle partition
            partition.append((note, duree))
            tone(frequence(note), DUREES[duree][0])
            montrer(partition)
        if jouer.was_pressed():
            for i, (n, d) in enumerate(partition):
                montrer(partition, i)
                tone(frequence(n), DUREES[d][0] * 9 // 10)  # un petit silence entre les notes
                sleep_ms(DUREES[d][0])
            montrer(partition)
        sleep_ms(30)
finally:
    no_tone()
    anneau.clear()
