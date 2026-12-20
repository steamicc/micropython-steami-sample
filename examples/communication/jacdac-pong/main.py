"""Communication : Pong Jacdac.

Un Pong à un joueur sur l'écran, avec le curseur comme manette : il déplace la raquette en bas
du terrain. La balle rebondit sur les trois autres bords ; chaque renvoi rapporte un point et
accélère la balle. Une balle manquée coûte une vie : les vies restantes sont les LED rouges de
l'anneau. Après la troisième, un appui sur le bouton carré relance une partie.

Matériel : les modules Slider, RGB Ring et Keycap Button du kit Jacdac A de KittenBot, branchés
sur le connecteur Jacdac de la carte. L'écran envoie une image complète en 74 ms environ : le jeu
tourne à une dizaine d'images par seconde.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.74.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis `import main` à l'invite.
Ctrl-C arrête le programme et éteint l'anneau ; Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Screen, tone
from steami_screen import DARK, WHITE, YELLOW

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

from jacdac import KeycapButton, RgbRing, Slider  # noqa: E402

N = 8  # LED de l'anneau du kit A
COTE = ecran.width * 7 // 10  # le terrain : le carré qui tient dans l'écran rond
GAUCHE = HAUT = (ecran.width - COTE) // 2
DROITE = BAS = GAUCHE + COTE
LARGEUR = COTE // 4  # largeur de la raquette
R = max(2, ecran.width // 60)  # rayon de la balle

curseur = Slider()
anneau = RgbRing()
bouton = KeycapButton()


def montrer_vies(vies):
    for i in range(N):
        anneau.set_pixel(i, (255, 0, 0) if i < vies else (0, 0, 0))
    anneau.show()


def dessiner(raquette, x, y, score):
    ecran.clear()
    ecran.rect(GAUCHE, HAUT, COTE, COTE, DARK)
    ecran.rect(raquette, BAS - 4, LARGEUR, 4, YELLOW, fill=True)
    ecran.circle(int(x), int(y), R, WHITE, fill=True)
    texte = str(score)
    ecran.text(texte, ((ecran.width - ecran.text_width(texte)) // 2, HAUT + 4), WHITE)
    ecran.show()


try:
    while True:
        score = 0
        vies = 3
        montrer_vies(vies)
        raquette = (GAUCHE + DROITE - LARGEUR) // 2
        while vies > 0:
            x, y = ecran.width / 2, HAUT + 4 * R  # la balle repart du haut
            vitesse = COTE / 45
            vx, vy = vitesse * 0.7, vitesse
            while True:
                position = curseur.position()
                if position == position:  # nan : le curseur est débranché
                    raquette = GAUCHE + int(position * (COTE - LARGEUR) / 100)
                x += vx
                y += vy
                if x < GAUCHE + R or x > DROITE - R:
                    vx = -vx
                    x = max(GAUCHE + R, min(DROITE - R, x))
                if y < HAUT + R:
                    vy = abs(vy)
                if y > BAS - 4 - R and vy > 0:
                    if raquette - R <= x <= raquette + LARGEUR + R:
                        vx, vy = vx * 1.08, -vy * 1.08  # renvoyée : la balle accélère
                        score += 1
                        tone(880, 30)
                    elif y > BAS:  # manquée
                        break
                dessiner(raquette, x, y, score)
                sleep_ms(10)
            vies -= 1
            montrer_vies(vies)
            tone(150, 400)
            sleep_ms(800)
        ecran.clear()
        ecran.value(score, label='Perdu ! Score')
        ecran.subtitle('Bouton : rejouer')
        ecran.show()
        bouton.was_pressed()
        while not bouton.was_pressed():
            sleep_ms(50)
finally:
    anneau.clear()
