"""Fiche I-Novmicro : fabriquer un thérémine avec écran.

D'après la fiche Fabriquer un thérémine du wiki du LAB (I-Novmicro #2),
adaptée de Let's STEAM, CC BY-SA 4.0.

Un thérémine sans contact avec affichage à l'écran : la distance de la main devant le capteur
(entre 50 mm et 500 mm) fait varier la hauteur de la note jouée par le buzzer, du La 4
(440 Hz) au La 5 (880 Hz). L'écran affiche la distance en millimètres (ou « -- » hors plage)
et une barre de progression. Hors de cette plage (ou sans cible), le buzzer reste silencieux.
Le son est coupé quand le programme s'arrête (Ctrl-C dans la console).

Matériel : le capteur de distance, le buzzer et l'écran de la carte, sur toutes les révisions.
Aucun montage.

`tone(frequence)` est appelée sans durée (0 par défaut) : la note joue en continu et change
de hauteur sans coupure à chaque mesure, jusqu'à la note suivante ou jusqu'à `no_tone()`.
L'écran n'est redessiné que toutes les 100 ms : le dessin prend du temps, et le rafraîchir à
chaque tour ralentirait la boucle, si bien que la note suivrait la main moins vite.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms, ticks_diff, ticks_ms

from steami import Distance, Screen, no_tone, tone

DIST_MIN = 50  # mm : en dessous, silence, trop proche
DIST_MAX = 500  # mm : au-dessus, silence, trop loin
FREQ_MIN = 440  # Hz : La 4
FREQ_MAX = 880  # Hz : La 5, une octave au-dessus
AFFICHAGE_MS = 100  # ms entre deux rafraîchissements de l'écran

capteur = Distance()
ecran = Screen()
ecran.begin()


def map_val(val, in_min, in_max, out_min, out_max):
    """Convertit val de la plage [in_min, in_max] vers [out_min, out_max]."""
    rapport = (val - in_min) / (in_max - in_min)
    return int(out_min + rapport * (out_max - out_min))


print('Thérémine prêt. Bougez la main devant le capteur !')
dernier_affichage = ticks_ms()

try:
    while True:
        distance = capteur.read()
        en_plage = DIST_MIN <= distance <= DIST_MAX
        if en_plage:
            frequence = map_val(distance, DIST_MIN, DIST_MAX, FREQ_MIN, FREQ_MAX)
            tone(frequence)
        else:
            no_tone()
        maintenant = ticks_ms()
        if ticks_diff(maintenant, dernier_affichage) >= AFFICHAGE_MS:
            dernier_affichage = maintenant
            ecran.clear()
            ecran.title('Distance')
            if en_plage:
                ecran.value(distance, unit='mm')
                niveau = map_val(distance, DIST_MIN, DIST_MAX, 0, 100)
                ecran.bar(niveau, 100)
            else:
                ecran.value('--', unit='mm')
                ecran.bar(0, 100)
            ecran.show()
        sleep_ms(30)
finally:
    no_tone()
