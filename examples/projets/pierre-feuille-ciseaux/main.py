"""Petit projet : pierre, feuille, ciseaux.

Se joue contre la carte, ou à deux avec deux cartes et ce même programme. Choisir avec la croix :
gauche pour pierre, haut pour feuille, droite pour ciseaux. MENU passe d'un mode à l'autre.

À deux, chaque carte annonce par radio la manche et son choix, sans arrêt : une annonce perdue est
donc remplacée par la suivante. Le résultat s'affiche quand les deux cartes ont choisi pour la même
manche. Pendant l'attente de l'autre carte, MENU abandonne le choix. L'adversaire est la carte la
plus proche au premier choix, jusqu'au prochain changement de mode.

Les choix sont numérotés 0, 1, 2 dans l'ordre pierre, feuille, ciseaux : chacun bat le précédent.
Le reste de (moi - autre) divisé par 3 dit donc tout : 0 pour une égalité, 1 si je gagne, 2 si je
perds.

Pour aller plus loin : arrêter la partie à 5 points, ou jouer un son selon le résultat.

Matériel : la croix, le bouton MENU et l'écran de la carte, sur toutes les révisions. À deux : deux
cartes, avec la pile radio BLE HCI Layer.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from random import randint
from time import sleep_ms

from steami import Buttons, Radio, Screen
from steami_screen import GREEN, RED, YELLOW

NOMS = ['Pierre', 'Feuille', 'Ciseaux']
TOUCHES = ['LEFT', 'UP', 'RIGHT']
PAS_CHOISI = 3  # annoncé avant de choisir
RESULTATS = [('Égalité', YELLOW), ('Gagné !', GREEN), ('Perdu', RED)]

# L'écran d'abord : la radio réserve de la mémoire vive sur le tas.
ecran = Screen()
ecran.begin()
cx, cy = ecran.center
boutons = Buttons()
boutons.begin()
radio = Radio()

a_deux = False
adversaire = None  # le nom de l'autre carte
manche = 1
mes_points = 0
ses_points = 0


def afficher(titre, texte, couleur=YELLOW):
    ecran.clear()
    ecran.title(titre)
    ecran.text(texte, color=couleur, scale=2)
    ecran.subtitle(str(mes_points) + ' - ' + str(ses_points))
    ecran.show()


def lire_autre():
    """La manche et le choix de l'autre carte ; manche 0 si elle n'annonce rien."""
    global adversaire
    cartes = radio.devices('STeaMi-')
    if adversaire is None and cartes:
        adversaire = cartes[0]  # la plus proche
    valeur = radio.value(adversaire) if adversaire else None
    if not isinstance(valeur, int):
        return 0, PAS_CHOISI
    return valeur // 4, valeur % 4


def annoncer(choix):
    radio.advertise(value=manche * 4 + choix)


def attendre_autre():
    """Le choix de l'autre pour cette manche, ou None si la manche s'arrête là."""
    while not boutons.was_pressed('MENU'):
        sa_manche, son_choix = lire_autre()
        if sa_manche == manche and son_choix != PAS_CHOISI:
            return son_choix
        if sa_manche > manche:
            return None  # l'autre carte est déjà à la manche suivante
        sleep_ms(100)
    return None


def inviter():
    ecran.clear()
    # Sur l'écran de 128 pixels, des textes plus courts
    grand = ecran.width > 200
    ecran.title('À deux' if a_deux else 'Contre la carte' if grand else 'Seul')
    largeur = ecran.text_width('^ Feuille')
    ecran.text('^ Feuille', at=(cx - largeur // 2, cy - ecran.height // 6))
    ecran.text('< Pierre' if grand else 'Pierre', at='W')
    ecran.text('Ciseaux >' if grand else 'Ciseaux', at='E')
    ecran.subtitle(str(mes_points) + ' - ' + str(ses_points))
    ecran.show()


inviter()
print('Croix : gauche pierre, haut feuille, droite ciseaux')

while True:
    if boutons.was_pressed('MENU'):
        a_deux = not a_deux
        mes_points = ses_points = 0
        if a_deux:
            adversaire = None
            radio.listen()
            annoncer(PAS_CHOISI)
        else:
            radio.stop_advertising()
        print('À deux' if a_deux else 'Contre la carte')
        inviter()

    mon_choix = None
    for numero, touche in enumerate(TOUCHES):
        if boutons.was_pressed(touche):
            mon_choix = numero

    if mon_choix is not None:
        if a_deux:
            # Rattraper l'autre carte si elle a déjà joué plus de manches
            manche = max(manche, lire_autre()[0])
            annoncer(mon_choix)
            afficher('Mon choix', NOMS[mon_choix])
            son_choix = attendre_autre()
        else:
            son_choix = randint(0, 2)

        if son_choix is not None:
            resultat = (mon_choix - son_choix) % 3
            if resultat == 1:
                mes_points += 1
            elif resultat == 2:
                ses_points += 1
            texte, couleur = RESULTATS[resultat]
            print(NOMS[mon_choix], 'contre', NOMS[son_choix], ':', texte)
            afficher(NOMS[son_choix], texte, couleur)
            # Laisser à l'autre carte le temps d'entendre l'annonce
            sleep_ms(2500)
            if a_deux:  # seules les manches à deux doivent rester d'accord
                manche += 1
        if a_deux:
            annoncer(PAS_CHOISI)
        inviter()
    sleep_ms(30)
