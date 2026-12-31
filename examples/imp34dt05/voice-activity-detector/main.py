"""Microphone : la détection d'activité vocale.

La LED verte s'allume tant que quelqu'un parle. Le programme lit les échantillons du microphone
(IMP34DT05, 16 kHz) par trames de 20 ms et distingue la voix du silence avec trois règles
simples :

  - assez fort : la trame dépasse de `MARGE_DB` le bruit de fond, dont le programme suit le
    niveau (et elle dépasse `VOIX_MIN_DBFS`) ;
  - proche d'une voix : peu de passages par zéro. Les sons voisés (les voyelles) portent
    l'essentiel de leur énergie sous 1 kHz, alors qu'un souffle ou un froissement passent par
    zéro bien plus souvent ;
  - assez long : `TRAMES_ATTAQUE` trames de voix de suite (80 ms), pour qu'un claquement ou un
    coup ne compte pas.

La LED reste allumée `MAINTIEN_MS` après la dernière trame de voix, pour passer les courtes
pauses entre les mots.

La console série (`mpremote`) écrit chaque début et chaque fin de parole, et deux fois par
seconde le niveau, le bruit de fond et le taux de passages par zéro : s'en servir pour régler
les constantes selon la pièce :
  Voix
    niveau -32.5 dBFS  fond -48.1 dBFS  passages par zéro 0.08
  Silence (parole de 1240 ms)
Ctrl-C arrête le programme, éteint la LED et arrête le microphone.

Matériel : le microphone PDM IMP34DT05 et la LED verte de la carte, sur toutes les révisions.
Aucun montage. Si le microphone ne répond pas, le programme l'écrit et s'arrête.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from array import array
from time import ticks_diff, ticks_ms

from im34dt05 import IMP34DT05, compute_rms, rms_to_dbfs
from steami import Led

TAILLE_TRAME = 320  # 20 ms à 16 kHz
MARGE_DB = 10.0  # niveau de la trame au-dessus du fond
VOIX_MIN_DBFS = -55.0  # les trames plus faibles ne sont jamais de la voix
TAUX_PASSAGES_MAX = 0.25  # passages par zéro par échantillon
TRAMES_ATTAQUE = 4  # 80 ms de voix avant que la LED s'allume
MAINTIEN_MS = 400  # la LED reste allumée pendant les courtes pauses
TRAMES_BILAN = 25  # une ligne d'état toutes les 500 ms

# Le niveau de fond descend vite quand la pièce devient plus calme, monte lentement quand elle
# devient plus bruyante, et encore plus lentement pendant les trames de voix : un long discours
# n'est pas pris pour du bruit de fond, alors qu'un nouveau bruit continu (un ventilateur) finit
# par y entrer.
FOND_BAISSE = 0.2
FOND_MONTE = 0.01  # environ 2 s
FOND_MONTE_VOIX = 0.001  # environ 20 s


def taux_passages_par_zero(echantillons):
    """Part des échantillons consécutifs dont le signe change (une sinusoïde de f Hz
    donne 2 * f / 16000)."""
    passages = 0
    precedent = echantillons[0] < 0
    for echantillon in echantillons:
        negatif = echantillon < 0
        if negatif != precedent:
            passages += 1
        precedent = negatif
    return passages / (len(echantillons) - 1)


led = Led()
led.off()

micro = IMP34DT05()
if not micro.begin():
    print("Microphone absent : vérifier qu'il s'agit d'une carte STeaMi.")
    raise SystemExit

print('Parler près de la carte.')

trame = array('h', [0] * TAILLE_TRAME)
vue = memoryview(trame)
remplis = 0

fond = None  # dBFS, None jusqu'à la première trame
serie_voix = 0  # trames de voix de suite
parle = False
debut_parole_ms = 0
derniere_voix_ms = 0
trames_depuis_bilan = 0

try:
    while True:
        # Le pilote garde 64 ms d'échantillons : les lire assez souvent.
        # block=True attend la fin de la trame (20 ms au plus).
        remplis += micro.readinto(vue[remplis:], True)
        if remplis < TAILLE_TRAME:
            continue
        remplis = 0

        dbfs = rms_to_dbfs(compute_rms(trame))
        taux = taux_passages_par_zero(trame)
        maintenant = ticks_ms()

        if fond is None:
            fond = dbfs  # première trame

        fort = dbfs >= fond + MARGE_DB and dbfs >= VOIX_MIN_DBFS
        voise = taux <= TAUX_PASSAGES_MAX
        trame_de_voix = fort and voise

        # Suivre le bruit de fond.
        if dbfs < fond:
            fond += FOND_BAISSE * (dbfs - fond)
        else:
            fond += (FOND_MONTE_VOIX if trame_de_voix else FOND_MONTE) * (dbfs - fond)

        if trame_de_voix:
            serie_voix = min(serie_voix + 1, TRAMES_ATTAQUE)
            if serie_voix >= TRAMES_ATTAQUE:
                derniere_voix_ms = maintenant
                if not parle:
                    parle = True
                    debut_parole_ms = maintenant
                    led.on(Led.GREEN)
                    print('Voix')
        else:
            serie_voix = 0

        if parle and ticks_diff(maintenant, derniere_voix_ms) >= MAINTIEN_MS:
            parle = False
            led.off(Led.GREEN)
            print(
                'Silence (parole de {} ms)'.format(ticks_diff(derniere_voix_ms, debut_parole_ms))
            )

        trames_depuis_bilan += 1
        if trames_depuis_bilan >= TRAMES_BILAN:
            trames_depuis_bilan = 0
            print(
                '  niveau {:.1f} dBFS  fond {:.1f} dBFS  passages par zéro {:.2f}'.format(
                    dbfs, fond, taux
                )
            )
except KeyboardInterrupt:
    pass
finally:
    led.off()
    micro.end()
