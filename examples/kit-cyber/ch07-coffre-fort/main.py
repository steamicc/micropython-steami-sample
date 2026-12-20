"""Kit cybersécurité, chapitre 7 : carte coffre-fort.

D'après le livret Kit cybersécurité de Vittascience, chapitre 7, CC BY-NC-SA.

Carte coffre-fort : un servomoteur sur P10 joue le verrou. Au démarrage, le verrou est fermé
(servo à -90°) et l'écran affiche « fermé ». Chaque chaîne reçue est comparée au mot de passe
(`MOT_DE_PASSE`) : si elle est identique, lettre pour lettre, le servo passe à 0° (verrou ouvert)
et l'écran affiche « ouvert ». Sinon rien ne change. Le verrou ne se referme pas seul : appuyer
sur RESET pour le refermer. Les angles sont ceux du bloc de servo (de -90° à 90°), le livret
donne 0° et 90° pour la micro:bit. L'écran affiche aussi le titre « Coffre-fort » et le nom radio
de la carte, avec les icônes d'activité radio en haut.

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
MOT_DE_PASSE = 'password'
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
        if genre == 0 and texte == MOT_DE_PASSE:
            tourner(OUVERT)
            afficher('ouvert')
    sleep_ms(50)
