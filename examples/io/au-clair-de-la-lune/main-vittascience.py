"""IO : trois notes sur le buzzer, version en blocs.

Joue trois notes de 440, 660 et 880 Hz (200 ms, 200 ms et 300 ms), attend la fin de chacune, puis
écrit « fin » sur la console série (`mpremote`) et s'arrête. Contrairement à `main.py`, ce n'est
pas la mélodie « Au clair de la lune ».

Matériel : le buzzer de la carte, sur toutes les révisions. Aucun montage.

`tone(frequence, duree_ms)` lance la note et rend la main : la note s'arrête seule, d'où le
`sleep_ms()` qui attend la fin de sa durée.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from time import sleep_ms

from steami import tone

tone(int(440), int(200))
sleep_ms(200)
tone(int(660), int(200))
sleep_ms(200)
tone(int(880), int(300))
sleep_ms(300)
print('fin')
