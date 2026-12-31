"""Avancé : attendre en arrêtant le processeur.

Compte deux fois pendant une seconde. La première, `machine.idle()` arrête le processeur jusqu'à la
prochaine interruption : la boucle ne fait qu'un millier de tours environ, car le système compte le
temps avec une interruption par milliseconde. La seconde, le processeur tourne sans arrêt, pour
rien. Une attente écrite avec `idle()` ou `sleep_ms()` économise donc la batterie.

Matériel : aucun, les résultats s'affichent dans la console. Toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import ticks_diff, ticks_ms

from machine import idle

DUREE_MS = 1000

print('Une seconde avec idle(), puis une seconde sans')

reveils = 0
debut = ticks_ms()
while ticks_diff(ticks_ms(), debut) < DUREE_MS:
    idle()  # arrête le processeur jusqu'à la prochaine interruption
    reveils += 1

tours = 0
debut = ticks_ms()
while ticks_diff(ticks_ms(), debut) < DUREE_MS:
    tours += 1  # le processeur tourne sans arrêt

print('Réveils avec idle() :', reveils)
print('Tours sans idle() :', tours)
