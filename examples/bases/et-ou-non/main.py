"""Bases de Python : et, ou, non.

Deux boutons, trois réponses : A et B ensemble allument la LED en vert, un seul des deux l'allume
en bleu, aucun la laisse éteinte.

- `and` : les deux conditions sont vraies ;
- `or` : au moins une des deux est vraie ;
- `not` : le contraire d'une condition.

L'ordre des questions compte : A et B d'abord, car `or` est vrai aussi quand les deux sont appuyés.

Pour aller plus loin : allumer la LED en rouge quand aucun bouton n'est appuyé, avec `not`.

Matériel : les boutons A et B et la LED de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Buttons, Led

boutons = Buttons()
boutons.begin()
led = Led()

while True:
    a = boutons.is_pressed('A')
    b = boutons.is_pressed('B')
    led.off()
    if a and b:
        led.on(Led.GREEN)
    elif a or b:
        led.on(Led.BLUE)
    sleep_ms(50)
