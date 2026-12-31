"""Avancé : durée d'une boucle (`native` et `viper`).

Mesure avec `time.ticks_us()` le temps d'une somme de 10 000 entiers calculée par trois fonctions :
en bytecode, avec `@micropython.native` et avec `@micropython.viper`. Affiche les trois résultats
(49 995 000) et leurs durées, puis montre qu'avec `n = 100000` la somme (4 999 950 000) dépasse
32 bits : `somme_viper()` renvoie un résultat faux. Le programme se termine ensuite.

Matériel : aucun montage. Même programme sur toutes les révisions.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

import time

import micropython


def somme(n):
    total = 0
    for i in range(n):
        total += i
    return total


@micropython.native
def somme_native(n):
    total = 0
    for i in range(n):
        total += i
    return total


@micropython.viper
def somme_viper(n: int) -> int:
    total = 0
    for i in range(n):
        total += i
    return total


for nom, fonction in (('bytecode', somme), ('native', somme_native), ('viper', somme_viper)):
    debut = time.ticks_us()
    resultat = fonction(10000)
    duree = time.ticks_diff(time.ticks_us(), debut)
    print(nom, ':', resultat, 'en', duree, 'µs')

# Les entiers de viper font 32 bits : au-delà, le calcul déborde.
print('somme(100000) :', somme(100000))
print('somme_viper(100000) :', somme_viper(100000))
