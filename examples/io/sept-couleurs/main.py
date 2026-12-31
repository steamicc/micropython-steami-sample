"""IO : les sept couleurs de la LED avec les broches.

Allume la LED RVB de la carte dans sept couleurs, 0,8 s chacune : rouge, vert, bleu, jaune,
cyan, magenta et blanc, puis l'éteint. Le nom de la couleur s'écrit sur la console série
(`mpremote`). Le programme se termine ensuite ; la LED est éteinte aussi en cas d'interruption
(Ctrl-C).

Matériel : la LED RVB de la carte, sur toutes les révisions. Aucun montage.

Les trois canaux sont des broches (`LED_RED`, `LED_GREEN`, `LED_BLUE`) mises à 0 ou à 1, sans
variation d'intensité : les autres couleurs se font en allumant plusieurs canaux. Une LED
allumée longtemps est très lumineuse : ne pas prolonger l'essai.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from machine import Pin

rouge = Pin('LED_RED', Pin.OUT)
vert = Pin('LED_GREEN', Pin.OUT)
bleu = Pin('LED_BLUE', Pin.OUT)

COULEURS = (
    ('rouge', 1, 0, 0),
    ('vert', 0, 1, 0),
    ('bleu', 0, 0, 1),
    ('jaune', 1, 1, 0),
    ('cyan', 0, 1, 1),
    ('magenta', 1, 0, 1),
    ('blanc', 1, 1, 1),
)

try:
    for nom, r, v, b in COULEURS:
        print(nom)
        rouge.value(r)
        vert.value(v)
        bleu.value(b)
        sleep_ms(800)
finally:
    rouge.off()
    vert.off()
    bleu.off()
