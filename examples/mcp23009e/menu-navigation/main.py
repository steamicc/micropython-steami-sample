"""D-PAD : la navigation dans un menu.

Un menu de trois lignes (batterie, pression, humidité) se parcourt avec le D-PAD :
  UP / DOWN -> monter ou descendre dans le menu (en boucle)
  RIGHT     -> choisir : la valeur de la ligne s'affiche
  LEFT      -> revenir au menu
Les valeurs sont écrites dans le programme (4,01 V, 1013 hPa, 48,6 %), pas mesurées. Boucle
sans fin (Ctrl-C pour arrêter). Si l'expandeur ne répond pas, le programme l'écrit et s'arrête.

Matériel : le D-PAD de la carte (expandeur MCP23009E sur le bus I2C interne, `0x20`) et l'écran,
sur toutes les révisions. Aucun montage.

Selon la révision : GC9A01 rond couleur de 240 px sur une V1c, SSD1327 rond de 128 px à 16
niveaux de gris sur une V1a ou une V1b. Le dessin s'adapte à l'écran de la carte.

L'écran est créé avant `Buttons`, au début du programme : l'image demande un grand bloc de
mémoire.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Buttons, Screen

# Écran de la carte (SSD1327 ou GC9A01, choisi selon la révision)
ecran = Screen()
ecran.begin()  # réserve l'image en mémoire, au début du programme

boutons = Buttons()
if not boutons.begin():
    print('D-PAD absent :', boutons.error())  # un SystemExit n'afficherait rien
    raise SystemExit

NOMS = ('UP', 'DOWN', 'LEFT', 'RIGHT')

ELEMENTS = [
    ('Batterie', 4.01, 'V'),
    ('Pression', 1013, 'hPa'),
    ('Humidité', 48.6, '%'),
]


def un_bouton_appuye():
    for nom in NOMS:  # noqa: SIM110
        if boutons.is_pressed(nom):
            return True
    return False


def attendre_relachement():
    while un_bouton_appuye():
        sleep_ms(20)


def attendre_bouton():
    # Rend le nom du bouton, une fois relâché.
    attendre_relachement()

    while True:
        for nom in NOMS:
            if boutons.is_pressed(nom):
                while boutons.is_pressed(nom):
                    sleep_ms(20)
                return nom
        sleep_ms(20)


def dessiner_menu(selection):
    libelles = [libelle for libelle, _, _ in ELEMENTS]
    ecran.clear()
    ecran.title('MENU')
    ecran.menu(libelles, selected=selection)
    ecran.subtitle('D:OK', 'G:Retour')
    ecran.show()


def dessiner_detail(selection):
    nom, valeur, unite = ELEMENTS[selection]
    ecran.clear()
    ecran.title(nom)
    ecran.value(valeur, unit=unite)
    ecran.subtitle('G:Retour')
    ecran.show()


def principal():
    selection = 0
    dans_le_detail = False

    dessiner_menu(selection)

    while True:
        bouton = attendre_bouton()

        if not dans_le_detail:
            if bouton == 'UP':
                selection = (selection - 1) % len(ELEMENTS)
                dessiner_menu(selection)

            elif bouton == 'DOWN':
                selection = (selection + 1) % len(ELEMENTS)
                dessiner_menu(selection)

            elif bouton == 'RIGHT':
                dessiner_detail(selection)
                dans_le_detail = True

        else:
            if bouton == 'LEFT':
                dessiner_menu(selection)
                dans_le_detail = False


principal()
