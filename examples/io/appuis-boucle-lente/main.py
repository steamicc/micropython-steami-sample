"""IO : les appuis entre deux appels.

Pendant 10 secondes, compte les appuis sur A et sur la flèche UP du D-PAD, et écrit chaque
seconde le nombre d'appuis de la seconde écoulée sur la console série (`mpremote`) :
  A : 2 appui(s), UP : 0 appui(s)
Puis le programme se termine.

Matériel : le bouton A et le D-PAD de la carte, sur toutes les révisions. Aucun montage.

Le programme dort une seconde entre deux lectures, comme s'il faisait autre chose : les appuis
faits entre deux appels ne sont pas perdus. `get_presses()` rend le nombre d'appuis depuis son
appel précédent, puis repart de 0. Le premier appel, avant la boucle, sert de point de départ.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep

from steami import Buttons

boutons = Buttons()
boutons.begin()
a = boutons.get_presses('A')  # premier appel : les appuis comptent à partir d'ici

print('Taper plusieurs fois sur A ou sur UP, pendant 10 secondes')
for _ in range(10):
    sleep(1)  # une boucle lente : la carte fait autre chose pendant ce temps
    a = boutons.get_presses('A')
    haut = boutons.get_presses('UP')
    print('A : {} appui(s), UP : {} appui(s)'.format(a, haut))
