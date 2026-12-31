"""Communication : boîte à rythmes Jacdac.

Les 8 LED de l'anneau sont les 8 pas d'un rythme qui tourne en boucle. La LED blanche avance
d'un pas à la fois : quand elle passe sur un pas allumé, le buzzer frappe ; sur un pas éteint,
c'est un silence. L'écran montre la grille des 8 pas et le tempo.

Pour composer un rythme :

1. écouter : les pas allumés sont bleus, sur l'anneau et à l'écran ;
2. tourner le bouton rotatif pour choisir un pas : sa LED est orange s'il est éteint, violette
   s'il est allumé, et l'écran l'entoure en jaune ;
3. appuyer sur le bouton carré pour allumer ou éteindre ce pas ;
4. recommencer avec les autres pas, et bouger le curseur pour régler le tempo, de 60 à 240
   battements par minute.

Matériel : les modules RGB Ring, Rotary Button, Keycap Button et Slider du kit Jacdac A de
KittenBot, branchés sur le connecteur Jacdac de la carte. Sans curseur, le tempo reste à 120.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.74.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, éteint l'anneau et coupe le buzzer ; Ctrl-] quitte mpremote.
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
REDESSIN_MS = 300  # dessiner l'écran est lent et retarde le rythme : pas plus souvent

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
            couleur = (200, 0, 255) if pas[i] else (255, 100, 0)
        else:
            couleur = (0, 0, 255) if pas[i] else (0, 0, 0)
        anneau.set_pixel(i, couleur)
    anneau.show()


pas = [True, False, False, False, True, False, True, False]  # un premier rythme
choisi = 0
tete = 0
tempo = 120
affiche = None  # ce que montre l'écran
montre = None  # ce que montre l'anneau
prochain = dessine = ticks_ms()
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
            duree = 60000 // tempo // 2  # deux pas par battement
            prochain = ticks_add(prochain, duree)  # un retard ne décale pas la suite
            if ticks_diff(ticks_ms(), prochain) >= 0:  # plus d'un pas de retard
                prochain = ticks_add(ticks_ms(), duree)  # repartir de maintenant
            if pas[tete]:
                tone(150 if tete % 4 == 0 else 400, 40)  # grave sur les temps forts
            dessiner(pas, choisi, tete)
        if montre != (tuple(pas), choisi):  # l'anneau répond tout de suite
            montre = (tuple(pas), choisi)
            dessiner(pas, choisi, tete)
        a_montrer = (tuple(pas), choisi, tempo // 5)
        if a_montrer != affiche and (
            affiche is None or ticks_diff(ticks_ms(), dessine) >= REDESSIN_MS
        ):
            affiche = a_montrer
            afficher(pas, choisi, tempo)
            dessine = ticks_ms()
        sleep_ms(5)
finally:
    no_tone()
    anneau.clear()
