"""Kit cybersécurité, chapitre 8 : carte attaquante, version en blocs Vittascience.

D'après le livret Kit cybersécurité de Vittascience, chapitre 8, CC BY-NC-SA.

Carte attaquante : attaque par dictionnaire. Au démarrage, elle envoie par radio, l'un après
l'autre, les 50 mots de passe courants du dictionnaire du livret (de `123456` à `1q2w3e4r`), avec
une pause de 50 ms entre deux envois. La carte coffre-fort du chapitre 7 s'ouvre dès qu'un mot
est le bon (`password`, le huitième) : environ 6 s après le début de l'attaque, sans attendre la
fin de l'envoi. L'écran affiche le titre « Attaquante » et le nom radio de la carte, avec les
icônes d'activité radio en haut, puis « terminé » après le dernier mot.

Durée : un envoi bloque la carte, environ 0,8 s pour un mot court (une trame radio). L'attaque des
50 mots dure donc environ 41 s (mesuré sur V1c), bien plus que sur micro:bit où elle prenait
quelques secondes. Le dictionnaire est gardé en entier, comme dans le livret : pour un essai plus
court, retirer des mots de la liste, ou mettre le bon mot de passe en tête.

Matériel : deux cartes STeaMi (coffre-fort du chapitre 7 et attaquante).

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Radio
from steami import Screen
import utime

steami_screen = Screen()
steami_screen.begin()
steami_radio = Radio()

steami_radio.set_group(0)
liste_mdp = ['123456', '123456789', '12345', '000000', 'azerty', 'qwerty', 'motdepasse', 'password', 'bonjour', 'soleil', 'doudou', 'chocolat', 'camille', 'julien', 'football', 'rugby', 'marseille', 'paris', 'toulouse', 'starwars', 'dragon', 'love', 'iloveyou', 'bienvenue', 'maison', 'ordinateur', 'toto', 'titi', 'tata', 'abc123', '123abc', 'papa', 'maman', 'bebe', 'chien', 'chat', 'lapin', 'voiture', 'voiture123', 'argent', 'argent123', 'argent2024', 'soleil123', 'coucou', 'coucou123', 'password1', 'motdepasse1', 'azerty123', 'azertyuiop', '1q2w3e4r']
steami_screen.clear()
steami_screen.title('Attaquante')
steami_screen.subtitle(*str(steami_radio.name()).split('\n'))
steami_screen.show()
steami_radio.show_activity(steami_screen)
for mdp in liste_mdp:
    steami_radio.send(str(mdp))
    utime.sleep_ms(50)
steami_screen.text('terminé', at='CENTER')
steami_screen.show()
