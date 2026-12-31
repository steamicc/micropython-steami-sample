"""Kit cybersécurité, chapitre 7 : carte coffre-fort.

D'après le livret Kit cybersécurité de Vittascience, chapitre 7, CC BY-NC-SA.

Carte coffre-fort : un servomoteur, sur la sortie 1 du module Jacdac Servo, joue le verrou. Au
démarrage, le verrou est fermé (servo à 0°) et l'écran affiche « fermé ». Chaque chaîne reçue est
comparée au mot de passe (`MOT_DE_PASSE`) : si elle est identique, lettre pour lettre, le servo
passe à 90° (verrou ouvert) et l'écran affiche « ouvert ». Sinon rien ne change. Le verrou ne se
referme pas seul : appuyer sur RESET pour le refermer. Les angles sont ceux du livret : 0° et 90°.
L'écran affiche aussi le titre « Coffre-fort » et le nom radio de la carte, avec les icônes
d'activité radio en haut.

Matériel : deux cartes STeaMi (coffre-fort et émettrice), les modules Servo et Power du kit Jacdac B
de KittenBot et un servomoteur.

Branchement : les deux modules sur le connecteur Jacdac de la carte, le servomoteur sur la sortie 1
du module Servo, le chargeur sur le module Power. Le connecteur de la carte ne fournit pas assez de
courant pour un servomoteur : sans le module Power, le programme affiche une ligne J05.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.85.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Radio, Screen

GROUPE = 0
MOT_DE_PASSE = 'password'
FERME = 0
OUVERT = 90


def effacer_sous_icones():
    """Efface l'écran sauf la bande du haut (un dixième de la hauteur), où la radio dessine.

    ecran.clear() effacerait aussi l'icône de réception.
    """
    bande = ecran.height // 10
    ecran.rect(0, bande, ecran.width, ecran.height - bande, color=(0, 0, 0), fill=True)


def afficher(etat):
    """Redessine l'écran : le rôle, le nom radio de la carte et l'état du verrou."""
    effacer_sous_icones()
    ecran.title('Coffre-fort')
    ecran.subtitle(*radio.name().split('\n'))
    ecran.text(etat, at='CENTER')
    ecran.show()


# L'écran d'abord : la bibliothèque jacdac et la radio prennent de la mémoire.
ecran = Screen()
ecran.begin()

from jacdac import Servo  # noqa: E402

servo = Servo(output=1)
radio = Radio()
radio.set_group(GROUPE)

servo.set_angle(FERME)
afficher('fermé')
radio.show_activity(ecran)

while True:
    recu = radio.receive()
    if recu is not None:
        genre, _nom, texte, _expediteur = recu
        # Genre 0 : une chaîne ; les valeurs (genres 1 à 3) ne concernent pas ce programme.
        if genre == 0 and texte == MOT_DE_PASSE:
            servo.set_angle(OUVERT)
            afficher('ouvert')
    sleep_ms(50)
