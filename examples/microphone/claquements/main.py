"""Microphone : les claquements.

Compte les claquements (sons brefs et forts, au-dessus de 70 dB SPL, estimation sans
étalonnage) et écrit sur la console série (`mpremote`) une ligne par claquement :
  Claquement 3
Boucle sans fin (Ctrl-C pour arrêter). Le seuil de 70 est à régler selon le bruit de la pièce.

Matériel : le microphone PDM de la carte, sur toutes les révisions. Aucun montage. Si le
microphone ne répond pas, le programme écrit la cause.

La fenêtre de mesure est réduite à 20 ms pour suivre un son bref ; `level_ready()` rend vrai
quand une fenêtre vient de se terminer. Un claquement n'est compté qu'au passage de « calme » à
« fort », même si le son dure plusieurs fenêtres.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Microphone

micro = Microphone()
if not micro.begin():
    print('Pas de microphone :', micro.error())
micro.set_window(20)

claquements = 0
fort = False
while True:
    if micro.level_ready():
        # seuil de 70 dB par défaut ; is_loud(seuil) pour l'adapter au bruit de la pièce
        maintenant = micro.is_loud()
        if maintenant and not fort:
            claquements += 1
            print('Claquement', claquements)
        fort = maintenant
    sleep_ms(5)
