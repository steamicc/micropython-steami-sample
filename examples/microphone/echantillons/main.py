"""Microphone : les échantillons.

Lit 1600 échantillons du microphone (100 ms de son) dans un tampon, puis écrit sur la console
série (`mpremote`) leur nombre et les valeurs minimale et maximale :
  1600 échantillons, de -120 à 150
Puis le programme se termine. Si le microphone ne répond pas, il écrit la cause.

Matériel : le microphone PDM de la carte, sur toutes les révisions. Aucun montage.

`readinto()` remplit un `array("h")` (entiers de 16 bits signés) et bloque le temps de la
mesure, 100 ms ici. Il rend le nombre d'échantillons lus, 0 si le microphone est absent. Le
tampon de 3200 octets est alloué une fois, avant la mesure.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from array import array

from steami import Microphone

micro = Microphone()
tampon = array('h', bytes(2 * 1600))  # 1600 échantillons à zéro : 100 ms de son

n = micro.readinto(tampon)  # bloque 100 ms
if n == 0:
    print('Pas de microphone :', micro.error())
else:
    print(n, 'échantillons, de', min(tampon), 'à', max(tampon))
