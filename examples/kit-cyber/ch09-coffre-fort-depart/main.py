"""Kit cybersécurité, chapitre 9 : carte coffre-fort, programme de départ.

D'après le livret Kit cybersécurité de Vittascience, chapitre 9, CC BY-NC-SA.

Programme de départ de la carte coffre-fort : c'est le programme de comparaison du chapitre 7, mais
la carte compare ce qu'elle reçoit à une empreinte (`EMPREINTE`) laissée vide. Il reste à calculer
l'empreinte du mot de passe `password` avec la fonction `simple_hash` de la carte émettrice (en
l'affichant à l'écran ou dans la console) et à l'écrire à la place du texte vide. Tant que
l'empreinte est vide, un texte vide reçu par radio ouvre le coffre.
Correction : `../ch09-coffre-fort`.

Un servomoteur sur P10 joue le verrou. Au démarrage, le verrou est fermé (servo à -90°) et
l'écran affiche « fermé » ; quand l'empreinte reçue est la bonne, le servo passe à 0° (verrou
ouvert) et l'écran affiche « ouvert ». Le verrou ne se referme pas seul : appuyer sur RESET. L'écran
affiche aussi le titre « Coffre-fort » et le nom radio de la carte, avec les icônes d'activité
radio en haut.

Câblage du servomoteur : fil rouge sur 3V, fil noir sur GND, fil jaune sur P10.

Matériel : deux cartes STeaMi (coffre-fort et émettrice) et un servomoteur.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis `import main` à l'invite.
Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from machine import PWM, Pin
from steami import Radio, Screen

GROUPE = 0
EMPREINTE = ''
FERME = -90
OUVERT = 0

servo = PWM(Pin('P10'), freq=50, duty_u16=0)


def tourner(angle):
    """Oriente le servo de -90° à 90° (impulsion de 0,6 ms à 2,5 ms), comme le bloc de servo."""
    servo.duty_u16(int((1550 + min(max(angle, -90), 90) * 950 / 90) * 65535 / 20000))


def afficher(etat):
    """Redessine l'écran : le rôle, le nom radio de la carte et l'état du verrou."""
    ecran.clear()
    ecran.title('Coffre-fort')
    ecran.subtitle(*radio.name().split('\n'))
    ecran.text(etat, at='CENTER')
    ecran.show()


# L'écran d'abord : la radio prend de la mémoire.
ecran = Screen()
ecran.begin()
radio = Radio()
radio.set_group(GROUPE)

tourner(FERME)
afficher('fermé')
radio.show_activity(ecran)

while True:
    recu = radio.receive()
    if recu is not None:
        genre, _nom, texte, _expediteur = recu
        # Genre 0 : une chaîne ; les valeurs (genres 1 à 3) ne concernent pas ce programme.
        if genre == 0 and texte == EMPREINTE:
            tourner(OUVERT)
            afficher('ouvert')
    sleep_ms(50)
