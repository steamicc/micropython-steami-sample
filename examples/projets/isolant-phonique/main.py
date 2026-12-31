"""Petit projet : quel matériau arrête le mieux le bruit ?.

Compare des matériaux avec le microphone. Mettre un son régulier (une enceinte, un réveil) à une
distance fixe, puis :

1. A mesure le bruit sans rien : c'est la référence ;
2. entourer la source d'un matériau, puis B mesure de nouveau. Une barre montre combien de décibels
   il a retirés ;
3. recommencer avec un autre matériau : l'écran garde les six dernières barres.

Chaque mesure dure trois secondes et donne une moyenne, car le niveau varie sans cesse. Seule la
différence compte : le niveau lui-même n'est qu'une estimation, sans étalonnage. 10 dB de moins,
c'est un son qui paraît à peu près deux fois moins fort.

Pour aller plus loin : mesurer trois fois le même matériau, pour voir si le résultat se répète.

Matériel : le microphone, l'écran et les boutons A et B de la carte, sur toutes les révisions. Une source
de bruit et des matériaux : mousse, carton, tissu, papier bulle...

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from math import isnan
from time import sleep_ms, ticks_diff, ticks_ms

from steami import Buttons, Microphone, Screen
from steami_screen import GREEN, RED, YELLOW

DUREE_MS = 3000
BARRES = 6

ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()
micro = Microphone()
micro.begin()
cx, cy = ecran.center


def mesurer(titre):
    """Le niveau moyen, en dB, pendant DUREE_MS ; nan si le microphone ne répond pas."""
    ecran.clear()
    ecran.title(titre)
    ecran.text('Chut...', color=YELLOW, scale=2)
    ecran.show()
    sleep_ms(500)  # laisser passer le bruit du bouton
    somme = 0
    nombre = 0
    debut = ticks_ms()
    while ticks_diff(ticks_ms(), debut) < DUREE_MS:
        somme += micro.read()
        nombre += 1
        sleep_ms(50)
    return somme / nombre


def signaler_panne():
    print('Le microphone ne répond pas')
    ecran.clear()
    ecran.text('Pas de mesure')
    ecran.show()
    sleep_ms(1500)


def afficher(reference, ecarts, numero):
    ecran.clear()
    if reference is None:
        ecran.title('Isolant')
        ecran.text('A : sans rien')
        ecran.show()
        return
    ecran.title('Réf. ' + str(round(reference)) + ' dB')
    largeur = ecran.width // 10
    bas = cy + ecran.height // 5
    echelle = ecran.height * 4 // 10  # hauteur d'une barre de 30 dB
    ecran.line(cx - 3 * largeur, bas, cx + 3 * largeur, bas)
    for i, ecart in enumerate(ecarts):
        hauteur = int(min(max(ecart, 0), 30) * echelle / 30)
        meilleur = ecart == max(ecarts)
        x = cx + (i - 3) * largeur
        ecran.rect(
            x + 2, bas - hauteur, largeur - 4, hauteur, GREEN if meilleur else YELLOW, fill=True
        )
    if ecarts:
        ecran.subtitle('No ' + str(numero) + ' : ' + str(-round(ecarts[-1])) + ' dB')
    else:
        ecran.subtitle('B : avec isolant', color=RED)
    ecran.show()


reference = None
ecarts = []
numero = 0  # celui du dernier matériau
afficher(reference, ecarts, numero)
print('A : mesurer sans rien, puis B : avec un matériau')

while True:
    if boutons.was_pressed('A'):
        niveau = mesurer('Sans rien')
        if isnan(niveau):  # garder la référence d'avant
            signaler_panne()
        else:
            reference = niveau
            ecarts = []
            numero = 0
            print('Référence :', round(reference, 1), 'dB')
        afficher(reference, ecarts, numero)
    if boutons.was_pressed('B') and reference is not None:
        ecart = reference - mesurer('Avec isolant')
        if isnan(ecart):
            signaler_panne()
        else:
            ecarts = (ecarts + [ecart])[-BARRES:]
            numero += 1
            print('Matériau', numero, ':', round(ecart, 1), 'dB de moins')
        afficher(reference, ecarts, numero)
    sleep_ms(50)
