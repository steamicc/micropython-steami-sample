"""Kit cybersécurité, chapitre 11 : carte malveillante, programme de départ.

D'après le livret Kit cybersécurité de Vittascience, chapitre 11, CC BY-NC-SA.

Programme de départ de la carte malveillante : le client du chapitre 10, sans injection. Il reste à
remplacer le calcul par un texte en trois lignes (le calcul `1+1`, un saut de ligne, une instruction
Python, un saut de ligne, une instruction) qui dessine une tête de mort sur l'écran du serveur
du chapitre 10. Correction : `../ch11-malveillante`.

Au démarrage, et à chaque appui sur le bouton A, la carte envoie au serveur la requête `CALCUL`
avec l'expression `3*(2+7)`. Quand la réponse `RESULTAT` arrive, le résultat défile sur l'écran ;
les autres messages sont ignorés. L'écran affiche le titre « Malveillante » et le nom radio de la
carte, avec les icônes d'activité radio en haut.

Un envoi bloque la carte environ 0,8 s pour un message de 22 octets au plus, puis 0,6 s par tranche
de 22 octets en plus (mesuré sur V1c), et jusqu'à 3 s de plus si d'autres cartes émettent : le
programme teste « a été appuyé » (le bouton appuyé depuis le dernier test), pas « est appuyé ».

Matériel : deux cartes STeaMi (serveur du chapitre 10 et malveillante).

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Buttons, Radio, Screen

GROUPE = 0
CALCUL = '3*(2+7)'

# L'écran d'abord : la radio prend de la mémoire.
ecran = Screen()
ecran.begin()
boutons = Buttons()
radio = Radio()
radio.set_group(GROUPE)

ecran.clear()
ecran.title('Malveillante')
ecran.subtitle(*radio.name().split('\n'))
ecran.show()
radio.show_activity(ecran)

radio.send_value('CALCUL', CALCUL)

while True:
    if boutons.was_pressed('A'):
        radio.send_value('CALCUL', CALCUL)
    recu = radio.receive()
    if recu is not None:
        _genre, nom, valeur, _expediteur = recu
        if nom == 'RESULTAT':
            ecran.scroll(str(valeur))
    sleep_ms(50)
