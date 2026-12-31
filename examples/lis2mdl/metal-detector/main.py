"""LIS2MDL : le détecteur de métaux.

Détecte un objet métallique proche d'après les variations de l'intensité du champ magnétique. Le
programme mesure d'abord une référence (30 mesures en 3 secondes, la carte loin de tout métal),
puis, en boucle, écrit sur la console série (`mpremote`) l'intensité |B|, l'écart avec la référence
et une barre d'intensité :
  ALERTE  |B|=58.20 uT  ecart=21.40 uT  [######--------------]
  CALME   |B|=36.80 uT  ecart=0.00 uT  [--------------------]
Au-dessus de 8 µT d'écart, le mot est `ALERTE` et le buzzer fait un bip, d'autant plus aigu (de 800
à 3000 Hz) et long que le champ est perturbé, comme un vrai détecteur de métaux. La boucle attend la
fin de chaque bip, qui est toujours suivi de 100 ms de silence : les bips ne se fondent jamais en
une seule note. `tone()` pilote le buzzer en PWM matériel et l'arrête tout seul. Boucle sans fin
(Ctrl-C pour arrêter).

Matériel : le magnétomètre LIS2MDL (I2C, `0x1E`) sur le bus interne (`Steami.i2c()`) et le buzzer,
aucun montage, sur toutes les révisions.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from lis2mdl import LIS2MDL
from steami import Steami, tone

MESURES_REFERENCE = 30
PAUSE_REFERENCE_MS = 100

ECART_ALERTE_MIN_UT = 8.0
ECART_ALERTE_MAX_UT = 60.0
LARGEUR_BARRE = 20


def faire_barre(valeur, valeur_max, largeur=20):
    """Construit une barre de texte pour l'intensité de l'alerte."""
    bornee = min(max(valeur, 0.0), valeur_max)
    remplie = int((bornee / valeur_max) * largeur)
    return '#' * remplie + '-' * (largeur - remplie)


def bip_alerte(ecart_ut):
    """Bipe plus aigu et plus long quand la perturbation magnétique est plus grande."""
    normalise = min(ecart_ut, ECART_ALERTE_MAX_UT) / ECART_ALERTE_MAX_UT
    freq = int(800 + normalise * 2200)  # de 800 à 3000 Hz
    duree_ms = int(40 + normalise * 80)
    tone(freq, duree_ms)
    sleep_ms(duree_ms)


capteur = LIS2MDL(Steami.i2c())

print('Exemple de détecteur de métaux LIS2MDL')
print('Garder la carte loin de tout métal pendant la mesure de référence.')
print()

valeurs_reference = []
for _ in range(MESURES_REFERENCE):
    valeurs_reference.append(capteur.magnitude_ut())
    sleep_ms(PAUSE_REFERENCE_MS)

reference_ut = sum(valeurs_reference) / len(valeurs_reference)

print('Intensité de référence : {:.2f} uT'.format(reference_ut))
print('Approcher un objet métallique du capteur.')
print('Ctrl-C pour arrêter.')
print()

while True:
    norme_ut = capteur.magnitude_ut()
    ecart_ut = abs(norme_ut - reference_ut)
    barre = faire_barre(ecart_ut, ECART_ALERTE_MAX_UT, LARGEUR_BARRE)

    if ecart_ut >= ECART_ALERTE_MIN_UT:
        print(
            'ALERTE  |B|={:.2f} uT  ecart={:.2f} uT  [{}]'.format(
                norme_ut,
                ecart_ut,
                barre,
            )
        )
        bip_alerte(ecart_ut)
    else:
        print(
            'CALME   |B|={:.2f} uT  ecart={:.2f} uT  [{}]'.format(
                norme_ut,
                ecart_ut,
                barre,
            )
        )
        sleep_ms(100)

    sleep_ms(100)
