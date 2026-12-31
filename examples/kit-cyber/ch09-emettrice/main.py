"""Kit cybersécurité, chapitre 9 : carte émettrice.

D'après le livret Kit cybersécurité de Vittascience, chapitre 9, CC BY-NC-SA.

Carte émettrice : elle n'envoie plus le mot de passe mais son empreinte, calculée par la fonction
`simple_hash` : le texte part de 12345678 ; pour chaque caractère, on ajoute son code (`ord`),
on multiplie par 37 et on garde le reste de la division par 100000000. `pad` complète le résultat
à 8 chiffres avec des zéros devant. Le bouton A envoie l'empreinte de `password` (`77323989`), le
bouton B celle de `NIMPORTE QUOI` (`74364386`). La carte coffre-fort compare l'empreinte reçue à
celle qu'elle garde. L'écran affiche le titre « Émettrice » et le nom radio de la carte, avec les
icônes d'activité radio en haut.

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


def simple_hash(message):
    """L'empreinte du message : 8 chiffres, toujours les mêmes pour le même message."""
    h = 12345678
    for c in message:
        h = h + ord(c)
        h = h * 37
        h = h % 100000000
    return pad(h)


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
        radio.send(simple_hash('password'))
    if boutons.was_pressed('B'):
        radio.send(simple_hash('NIMPORTE QUOI'))
    sleep_ms(50)
