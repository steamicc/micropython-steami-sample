"""Deux V1c, ce même programme sur les deux : durée des silences entre deux steami.Radio.

Lancer sur chaque carte : mpremote connect <port> run essai-banc/silences.py > silences-<carte>.txt
S'arrête seul après 30 minutes. Un silence : radio.value() vaut None alors que l'autre carte annonce.
"""

from time import sleep_ms, ticks_diff, ticks_ms

from steami import Radio

DUREE_S = 1800

radio = Radio()
radio.listen()
radio.advertise(value=1)
print('Je suis', radio.name())
autre = None
while autre is None:
    voisines = radio.devices('STeaMi-')
    if voisines:
        autre = voisines[0]
    sleep_ms(100)
print("J'entends", autre)

debut = ticks_ms()
silence = None
durees = []
while ticks_diff(ticks_ms(), debut) < DUREE_S * 1000:
    if radio.value(autre) is None:
        if silence is None:
            silence = ticks_ms()
    elif silence is not None:
        duree = ticks_diff(ticks_ms(), silence)
        durees.append(duree)
        print(ticks_diff(silence, debut) // 1000, 's : silence de', duree, 'ms après max_age')
        silence = None
    sleep_ms(20)
print('Silences :', len(durees), ', le plus long :', max(durees) if durees else 0, 'ms')
radio.end()
