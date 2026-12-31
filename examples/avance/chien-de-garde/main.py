"""Avancé : le chien de garde.

Le chien de garde redémarre la carte si le programme ne le « nourrit » pas toutes les 5 secondes.
Tant que tout va bien, la boucle appelle `feed()`. Un appui sur A imite un programme bloqué : plus
de `feed()`, et la carte redémarre 5 secondes plus tard. Relancé sans redémarrage logiciel, le
programme dit alors que le dernier démarrage vient du chien de garde.

Une fois lancé, le chien de garde ne s'arrête plus : arrêter le programme redémarre donc aussi la
carte, au bout de 5 secondes. C'est normal.

Matériel : le bouton A de la carte, sur toutes les révisions. Aucun montage.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.

Après le redémarrage de la carte, quitter mpremote et relancer avec `mpremote resume mount . repl`,
puis `import main`. `soft-reset` ferait d'abord un redémarrage logiciel, et la carte oublierait que
le chien de garde l'a redémarrée ; `resume` l'évite avec les versions de mpremote avant la 1.30.
"""

from time import sleep_ms, ticks_diff, ticks_ms

from machine import WDT, WDT_RESET, reset_cause

from steami import Buttons

DELAI_MS = 5000

if reset_cause() == WDT_RESET:
    print('Redémarrage par le chien de garde')
else:
    print('Démarrage')

boutons = Buttons()
boutons.begin()
chien = WDT(timeout=DELAI_MS)
print('Chien de garde lancé (5 s) : appuyer sur A pour ne plus le nourrir')

while not boutons.was_pressed('A'):
    chien.feed()  # repart pour 5 s
    sleep_ms(10)

print('A : plus de feed(), redémarrage dans 5 s')
arret = ticks_ms()
while True:
    print('Sans feed() depuis', ticks_diff(ticks_ms(), arret) // 1000, 's')
    sleep_ms(1000)
