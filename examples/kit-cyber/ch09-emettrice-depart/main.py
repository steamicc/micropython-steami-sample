"""Kit cybersécurité, chapitre 9 : carte émettrice, programme de départ.

D'après le livret Kit cybersécurité de Vittascience, chapitre 9, CC BY-NC-SA.

Programme de départ de la carte émettrice : c'est le programme du chapitre 7, avec la fonction `pad`
déjà écrite (elle complète un nombre à 8 chiffres avec des zéros devant). Il envoie encore les mots
de passe en clair. Il reste à écrire la fonction `simple_hash` et à envoyer l'empreinte au lieu du
mot de passe : le texte part de 12345678 ; pour chaque caractère, ajouter son code (`ord`),
multiplier par 37 et garder le reste de la division par 100000000, puis renvoyer le résultat
complété par `pad`. Correction : `../ch09-emettrice`.

Le bouton A envoie `password`, le bouton B envoie `NIMPORTE QUOI`. L'écran affiche le titre
« Émettrice » et le nom radio de la carte, avec les icônes d'activité radio en haut.

Un envoi bloque la carte environ 0,8 s pour un message de 22 octets au plus, puis 0,6 s par tranche
de 22 octets en plus (mesuré sur V1c), et jusqu'à 3 s de plus si d'autres cartes émettent : le
programme teste « a été appuyé » (le bouton appuyé depuis le dernier test), pas « est appuyé ».

Matériel : deux cartes STeaMi (coffre-fort et émettrice).

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Buttons, Radio, Screen

GROUPE = 0


def pad(nombre):
    """Complète le nombre avec des zéros devant, pour faire 8 chiffres."""
    texte = str(nombre)
    while len(texte) < 8:
        texte = '0' + texte
    return texte


# L'écran d'abord : la radio prend de la mémoire.
ecran = Screen()
ecran.begin()
boutons = Buttons()
radio = Radio()
radio.set_group(GROUPE)

ecran.clear()
ecran.title('Émettrice')
ecran.subtitle(*radio.name().split('\n'))
ecran.show()
radio.show_activity(ecran)

while True:
    if boutons.was_pressed('A'):
        radio.send('password')
    if boutons.was_pressed('B'):
        radio.send('NIMPORTE QUOI')
    sleep_ms(50)
