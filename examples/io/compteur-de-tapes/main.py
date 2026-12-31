"""Activité « Compteur de tapes » : les tapes des sept boutons, en direct à l'écran, pendant 20 s.

Un compte à rebours 3-2-1, puis 20 secondes pendant lesquelles l'écran montre combien de
fois chaque bouton (A, B, MENU et les quatre directions du D-PAD) a été tapé, et les
secondes restantes. Un bouton tapé au moins une fois est dessiné plus clair. À la fin,
l'écran garde les totaux et « MENU pour rejouer » : un appui sur MENU recommence au compte
à rebours. Les tapes faites pendant le compte à rebours ne sont pas comptées. La console
série (`mpremote`) écrit chaque tape et les totaux.

Cela vérifie que chaque tape brève est comptée, sur chaque bouton : `get_presses()` rend
toutes les tapes faites depuis sa dernière lecture, là où `was_pressed()` n'en rendrait
qu'une pour plusieurs. Dessiner une image est lent : l'écran n'est redessiné que quand un
compte change ou quand les secondes restantes changent, et les boutons sont lus entre deux.

Matériel : les boutons A, B et MENU, le D-PAD (expandeur MCP23009E) et l'écran (SSD1327
128x128 sur V1a et V1b, GC9A01 rond 240x240 sur V1c). Ni LED ni buzzer. Un humain qui tape
sur les boutons, le plus vite qu'il peut.

Fonctionnement :
  Comptage     `buttons.get_presses(nom)` rend le nombre de tapes de ce bouton depuis son
               dernier appel, puis repart de 0. Juste avant la fenêtre, le programme en lit
               un par bouton pour oublier les tapes du compte à rebours.
  Recommencer  `buttons.wait_for_press()` rend le nom du prochain bouton pressé et ignore
               les appuis faits avant l'appel ; le programme attend qu'il rende « MENU ».
  Écran        créé et démarré avant les boutons : son image demande un gros bloc de RAM.
               Les lignes sont placées avec `screen.u()` et `screen.text_height()` : la
               même mise en page sert les deux tailles d'écran.

Limites : A, B et MENU sont suivis par interruption, aucune tape n'est manquée, même
pendant un dessin. Le D-PAD (HAUT, BAS, GAUCHE, DROITE) passe par l'expandeur, qui ne garde
que le premier changement depuis sa dernière lecture : deux tapes du même bouton pendant
un seul dessin comptent pour une. Toute l'API `Buttons` :
https://github.com/steamicc/micropython-steami-lib/tree/main/lib/steami#function-classes

Réglages :
  DUREE_MS         20000 ms : compter plus ou moins longtemps
  COMPTE_A_REBOURS 3 s : lancer la fenêtre plus tôt ou plus tard

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms, ticks_diff, ticks_ms

from steami import Buttons, Screen
from steami_screen import GRAY, GREEN, LIGHT, WHITE, YELLOW

# Les noms que comprend `Buttons`, et ceux de l'écran (comme le croquis Arduino).
NOMS_BOUTONS = ('A', 'B', 'MENU', 'UP', 'DOWN', 'LEFT', 'RIGHT')
NOMS = ('A', 'B', 'MENU', 'HAUT', 'BAS', 'GAUCHE', 'DROITE')
COMPTE_A_REBOURS = 3  # secondes
DUREE_MS = 20000  # durée du comptage
PAUSE_MS = 5  # entre deux lectures des boutons
CARACTERES_PAR_LIGNE = 10  # « GAUCHE  12 » : le nom, puis son compte

# L'écran en premier : son image demande un gros bloc de RAM.
ecran = Screen()
ecran.begin()

boutons = Buttons()
if not boutons.begin():
    print('D-pad unavailable:', boutons.error())

# Positions des lignes, calculées une fois.
X = (ecran.width - CARACTERES_PAR_LIGNE * 8) // 2  # 8 px par caractère, sur les deux écrans
Y = ecran.u(30)
PAS = ecran.text_height() + ecran.u(2)


def dessiner_compte_a_rebours(n):
    ecran.clear()
    ecran.title('COMPTEUR')
    ecran.value(n, label='Prêt ?', color=YELLOW, scale=3)
    ecran.subtitle('Taper pendant {} s'.format(DUREE_MS // 1000))
    ecran.show()


def dessiner_comptes(titre, comptes, bas, couleur_bas):
    # Une ligne par bouton, son nom à gauche et son compte à droite, en colonne au centre.
    # Un bouton tapé au moins une fois est dessiné plus clair.
    ecran.clear()
    ecran.title(titre)
    for i, nom in enumerate(NOMS):
        ligne = '{:<6}{:>4}'.format(nom, comptes[i])
        ecran.text(ligne, (X, Y + i * PAS), WHITE if comptes[i] else GRAY)
    ecran.subtitle(bas, color=couleur_bas)
    ecran.show()


def oublier_tapes():
    # get_presses() rend les tapes depuis son dernier appel : une lecture les jette.
    for bouton in NOMS_BOUTONS:
        boutons.get_presses(bouton)


def lire_tapes(comptes):
    # Ajoute les tapes de chaque bouton depuis la dernière lecture ; vrai si un compte a changé.
    change = False
    for i, bouton in enumerate(NOMS_BOUTONS):
        n = boutons.get_presses(bouton)
        if n:
            comptes[i] += n
            change = True
            print('{} +{} (total {})'.format(NOMS[i], n, comptes[i]))
    return change


def compter():
    # Lit les boutons jusqu'à la fin de la fenêtre ; redessine quand un compte ou les
    # secondes restantes changent. Rend les comptes.
    comptes = [0] * len(NOMS_BOUTONS)
    oublier_tapes()
    debut = ticks_ms()
    reste_affiche = None
    change = True
    while True:
        ecoule = ticks_diff(ticks_ms(), debut)
        if ecoule >= DUREE_MS:
            # Une dernière lecture : les tapes du dernier dessin comptent encore.
            lire_tapes(comptes)
            return comptes
        if lire_tapes(comptes):
            change = True
        reste = (DUREE_MS - ecoule + 999) // 1000  # secondes entières, arrondies en haut
        if change or reste != reste_affiche:
            dessiner_comptes('reste {} s'.format(reste), comptes, 'Tapez !', LIGHT)
            reste_affiche = reste
            change = False
        sleep_ms(PAUSE_MS)


def ecrire_totaux(comptes):
    print('Totaux :')
    for i, nom in enumerate(NOMS):
        print('  {:<6} {}'.format(nom, comptes[i]))
    print('  total  {}'.format(sum(comptes)))


while True:
    print('Prêt...')
    for n in range(COMPTE_A_REBOURS, 0, -1):
        t0 = ticks_ms()
        dessiner_compte_a_rebours(n)
        print(n)
        while ticks_diff(ticks_ms(), t0) < 1000:
            sleep_ms(10)
    print("C'est parti : {} s".format(DUREE_MS // 1000))
    comptes = compter()
    ecrire_totaux(comptes)
    dessiner_comptes('TOTAL {}'.format(sum(comptes)), comptes, 'MENU pour rejouer', GREEN)
    print('MENU pour recommencer')
    # wait_for_press() ignore les appuis faits avant l'appel.
    while boutons.wait_for_press() != 'MENU':
        pass
