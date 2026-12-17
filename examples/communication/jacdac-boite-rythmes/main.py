"""Communication : boîte à rythmes Jacdac.

Les 8 LED de l'anneau sont les 8 pas d'un rythme qui tourne en boucle : la LED blanche avance
d'un pas à chaque temps, et le buzzer frappe sur les pas allumés en bleu. Le bouton rotatif
choisit un pas (orange), le bouton carré l'allume ou l'éteint, et le curseur règle le tempo, de
60 à 240 battements par minute. L'écran montre la grille des 8 pas et le tempo.

Matériel : les modules RGB Ring, Rotary Button, Keycap Button et Slider du kit Jacdac A de
KittenBot, branchés sur le connecteur Jacdac de la carte. Sans curseur, le tempo reste à 120.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.74.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote mount . run main.py`. Ctrl-C arrête le
programme, éteint l'anneau et coupe le buzzer.
"""

from time import sleep_ms, ticks_add, ticks_diff, ticks_ms

from steami import Screen, no_tone, tone
from steami_screen import BLUE, DARK, LIGHT, YELLOW

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

from jacdac import KeycapButton, RgbRing, RotaryButton, Slider  # noqa: E402

N = 8  # LED de l'anneau du kit A : un pas par LED
CASE = ecran.width // 12  # côté d'une case de la grille

anneau = RgbRing()
molette = RotaryButton()
bouton = KeycapButton()
curseur = Slider()


def afficher(pas, choisi, tempo):
    ecran.clear()
    ecran.title('RYTHME')
    x0 = (ecran.width - N * (CASE + 2)) // 2
    y = (ecran.height - CASE) // 2
    for i in range(N):
        x = x0 + i * (CASE + 2)
        ecran.rect(x, y, CASE, CASE, BLUE if pas[i] else DARK, fill=True)
        if i == choisi:
            ecran.rect(x - 2, y - 2, CASE + 4, CASE + 4, YELLOW)
    ecran.subtitle(str(tempo) + ' battements/min', color=LIGHT)
    ecran.show()


def dessiner(pas, choisi, tete):
    for i in range(N):
        if i == tete:
            couleur = (255, 255, 255)
        elif i == choisi:
            couleur = (255, 120, 0) if pas[i] else (60, 30, 0)
        else:
            couleur = (0, 0, 255) if pas[i] else (0, 0, 0)
        anneau.set_pixel(i, couleur)
    anneau.show()


pas = [True, False, False, False, True, False, True, False]  # un premier rythme
choisi = 0
tete = 0
tempo = 120
affiche = None
prochain = ticks_ms()
try:
    while True:
        crans = molette.position()
        if crans == crans:  # nan si la molette est débranchée
            choisi = int(crans) % N
        if bouton.was_pressed():
            pas[choisi] = not pas[choisi]
        position = curseur.position()
        if position == position:
            tempo = 60 + int(position * 1.8)
        if ticks_diff(ticks_ms(), prochain) >= 0:  # temps du pas suivant
            tete = (tete + 1) % N
            prochain = ticks_add(ticks_ms(), 60000 // tempo // 2)  # deux pas par battement
            if pas[tete]:
                tone(150 if tete % 4 == 0 else 400, 40)  # grave sur les temps forts
            dessiner(pas, choisi, tete)
        if affiche != (tuple(pas), choisi, tempo // 5):
            affiche = (tuple(pas), choisi, tempo // 5)
            afficher(pas, choisi, tempo)
            dessiner(pas, choisi, tete)
        sleep_ms(5)
finally:
    no_tone()
    anneau.clear()
