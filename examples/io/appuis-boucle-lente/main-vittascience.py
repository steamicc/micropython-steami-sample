"""IO : les appuis entre deux appels, version en blocs Vittascience.

Même programme que `main.py` : pendant 10 secondes, compte les appuis sur A et sur la flèche
UP du D-PAD, et écrit chaque seconde le nombre d'appuis de la seconde écoulée sur la console
série (`mpremote`) :
  A : 2 appui(s), UP : 0 appui(s)
Puis le programme se termine.

Il diffère de `main.py` : les boutons gardent le nom `steami_buttons` (au lieu de `boutons`), la
pause utilise `utime.sleep`, la boucle garde le nom `count` que lui donne son bloc (au lieu de `_`)
et le premier appel de `get_presses()` range son résultat dans `a` (le bloc d'un appel isolé
n'existe pas).

Matériel : le bouton A et le D-PAD de la carte, sur toutes les révisions. Aucun montage.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-]
quitte mpremote.
"""

from steami import Buttons
import utime

steami_buttons = Buttons()
steami_buttons.begin()
a = steami_buttons.get_presses('A')
# ce premier appel remet les compteurs à zéro ; sa valeur, rangée dans a, ne sert pas

print('Taper plusieurs fois sur A ou sur UP, pendant 10 secondes')
for count in range(10):
    utime.sleep(1)
    # une boucle lente : la carte fait autre chose pendant ce temps
    a = steami_buttons.get_presses('A')
    haut = steami_buttons.get_presses('UP')
    print('A : {} appui(s), UP : {} appui(s)'.format(a, haut))
