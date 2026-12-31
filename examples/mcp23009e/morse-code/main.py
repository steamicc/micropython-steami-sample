"""D-PAD : le décodeur Morse.

Écrire un texte en code Morse avec la croix, l'écran sous les yeux :
  RIGHT appui court : un point
  RIGHT appui long  : un tiret (400 ms ou plus)
  LEFT              : terminer la lettre, la carte la traduit
  UP                : ajouter une espace (nouveau mot)
  DOWN              : effacer les signes en cours ; s'il n'y en a pas, la dernière lettre
Au centre de l'écran, les points et les tirets de la lettre en cours, un tiret long comme trois
points (les cinq derniers seulement : une lettre n'en a jamais plus de quatre) ; en dessous, la fin
du texte déjà écrit. Au départ, l'écran rappelle le rôle de la croix.

La console série (`mpremote`) écrit la même chose, avec le texte entier :
  Point -> .
  Tiret -> .-
  Lettre : A
  Texte  : A
Un code inconnu donne `?`. Boucle sans fin (Ctrl-C pour arrêter).

Matériel : la croix (D-PAD) et l'écran de la carte, sur toutes les révisions. Aucun montage. Si
la croix ne répond pas, le programme l'écrit et s'arrête.

`was_pressed()` retient un appui fait pendant que l'écran se dessine : un point très bref n'est pas
perdu. La durée est mesurée ensuite, tant que `is_pressed()` est vrai.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms, ticks_diff, ticks_ms

from steami import Buttons, Screen
from steami_screen import LIGHT, WHITE

ecran = Screen()
ecran.begin()
boutons = Buttons()
if not boutons.begin():
    print('D-PAD absent :', boutons.error())  # un SystemExit n'afficherait rien
    raise SystemExit

APPUI_LONG_MS = 400
LETTRES_VISIBLES = 11  # la fin du texte, qui tient en bas de l'écran rond

TABLE_MORSE = {
    '.-': 'A',
    '-...': 'B',
    '-.-.': 'C',
    '-..': 'D',
    '.': 'E',
    '..-.': 'F',
    '--.': 'G',
    '....': 'H',
    '..': 'I',
    '.---': 'J',
    '-.-': 'K',
    '.-..': 'L',
    '--': 'M',
    '-.': 'N',
    '---': 'O',
    '.--.': 'P',
    '--.-': 'Q',
    '.-.': 'R',
    '...': 'S',
    '-': 'T',
    '..-': 'U',
    '...-': 'V',
    '.--': 'W',
    '-..-': 'X',
    '-.--': 'Y',
    '--..': 'Z',
}

symbole = ''  # les points et les tirets de la lettre en cours
texte = ''


def dessiner_symbole():
    """Un rond par point, une barre par tiret, centrés sur l'écran."""
    signes = symbole[-5:]
    cx, cy = ecran.center
    r = ecran.radius // 20  # le rayon d'un point
    largeur = 2 * r * (len(signes) - 1)  # les vides entre les signes
    for signe in signes:
        largeur += 6 * r if signe == '-' else 2 * r
    x = cx - largeur // 2
    for signe in signes:
        if signe == '-':
            ecran.rect(x, cy - r, 6 * r, 2 * r, WHITE, fill=True)
            x += 8 * r
        else:
            ecran.circle(x + r, cy, r, WHITE, fill=True)
            x += 4 * r


def afficher():
    ecran.clear()
    ecran.title('MORSE')
    if symbole or texte:
        dessiner_symbole()
        ecran.subtitle(texte[-LETTRES_VISIBLES:], color=LIGHT)
    else:
        ecran.text('DROITE : . -')
        ecran.subtitle('GAUCHE:lettre', 'HAUT:espace', 'BAS:effacer')
    ecran.show()


def duree_appui(nom):
    """Attend que le bouton soit relâché ; rend la durée de l'appui, en millisecondes."""
    debut = ticks_ms()
    while boutons.is_pressed(nom):
        sleep_ms(10)
    return ticks_diff(ticks_ms(), debut)


print('Saisie en code Morse')
print('RIGHT court = point')
print('RIGHT long  = tiret')
print('LEFT        = valider la lettre')
print('UP          = espace')
print('DOWN        = effacer le symbole en cours, sinon la dernière lettre')
afficher()

while True:
    if boutons.was_pressed('RIGHT'):
        if duree_appui('RIGHT') >= APPUI_LONG_MS:
            symbole += '-'
            print('Tiret ->', symbole)
        else:
            symbole += '.'
            print('Point ->', symbole)
        afficher()

    if boutons.was_pressed('LEFT') and symbole:
        lettre = TABLE_MORSE.get(symbole, '?')
        texte += lettre
        symbole = ''
        print('Lettre :', lettre)
        print('Texte  :', texte)
        afficher()

    if boutons.was_pressed('UP'):
        texte += ' '
        print('Texte  :', texte)
        afficher()

    if boutons.was_pressed('DOWN'):
        if symbole:
            symbole = ''
            print('Symbole en cours effacé')
        else:
            texte = texte[:-1]
            print('Texte  :', texte)
        afficher()

    sleep_ms(10)
