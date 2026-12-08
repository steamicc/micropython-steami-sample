"""Activité « Auto-test du buzzer », version en blocs Vittascience.

Même test que `main.py` : la carte joue 2000, 3000 et 4000 Hz sur son buzzer, mesure pour
chaque son la fréquence entendue par le microphone, et écrit PASS ou FAIL (avec la raison) sur
la console et à l'écran. Un son réussit quand la fréquence mesurée est à 1 % près de celle
jouée ; la médiane de trois mesures est gardée. Le test tourne une fois : appuyer sur RESET
pour le relancer. Garder la pièce silencieuse pendant qu'il tourne.

Il diffère de `main.py` :
  - les trois sons sont testés par trois appels de fonction au lieu d'une boucle sur un tuple ;
  - les trois mesures vont dans une liste et la médiane est la somme moins le minimum et le
    maximum, au lieu d'un tri ;
  - une mesure `nan` (son trop faible) compte pour 0 Hz. Avec trois mesures réelles, le
    résultat visible est le même que dans `main.py` ; il ne diffère que si une mesure est
    trop faible (une seule peut changer la médiane, deux sur trois donnent « too quiet ») ;
  - les deux lignes sous la valeur sont écrites par le bloc « sous-titre » (une ligne par
    argument) ;
  - la console écrit les nombres arrondis au lieu de `{:.1f}` ; un niveau en dB SPL `nan` est
    écrit 0 (`round(nan)` lève une erreur), alors que `main.py` écrit `nan` ;
  - l'écran n'est pas en couleur (PASS et FAIL en blanc) ;
  - il n'y a pas de constantes en tête.

Matériel : buzzer, microphone PDM IMP34DT05 et écran de la carte, sur toutes les révisions.
Écran créé avant le microphone, comme dans `main.py` (le microphone prend environ 6600 octets
de RAM et l'image de l'écran demande un gros bloc).

Lancer depuis le dossier du programme : `mpremote mount . run main-vittascience.py`.
"""

from steami import Screen
from steami import Microphone
from steami import tone
from steami import no_tone
import utime

steami_screen = Screen()
steami_screen.begin()
steami_microphone = Microphone()


def afficher_son(jouee):
    steami_screen.clear()
    steami_screen.title('BUZZER TEST')
    steami_screen.value(str(jouee), unit='Hz')
    steami_screen.subtitle('Playing')
    steami_screen.show()


def afficher_bilan(reussis, verdict):
    steami_screen.clear()
    steami_screen.title('BUZZER TEST')
    steami_screen.value(verdict)
    steami_screen.subtitle(str(reussis) + '/3 tones', 'RESET: again')
    steami_screen.show()


def tester_son(jouee):
    """Joue un son, le mesure, écrit le résultat et rend 1 quand il réussit."""
    afficher_son(jouee)
    tone(int(jouee), int(0))
    utime.sleep_ms(100)
    mesures = []
    for count in range(3):
        mesure = steami_microphone.frequency()
        if mesure != mesure:
            mesure = 0
        mesures.append(mesure)
    niveau = steami_microphone.read()
    no_tone()
    if niveau != niveau:
        niveau = 0
    entendue = sum(mesures)
    entendue = entendue - min(mesures)
    entendue = entendue - max(mesures)
    resultat = 0
    if entendue >= jouee * 0.99 and entendue <= jouee * 1.01:
        verdict = 'PASS'
        resultat = 1
    elif entendue == 0:
        verdict = 'FAIL (too quiet)'
    else:
        verdict = 'FAIL'
        rang = round(entendue / jouee)
        multiple = rang * jouee
        if rang >= 2:
            if entendue >= multiple * 0.99 and entendue <= multiple * 1.01:
                verdict = 'FAIL (harmonic x' + str(rang) + ')'
    print(
        'Played '
        + str(jouee)
        + ' Hz, heard '
        + str(round(entendue, 1))
        + ' Hz ('
        + str(round(niveau))
        + ' dB SPL): '
        + verdict
    )
    utime.sleep_ms(150)
    return resultat


if not steami_microphone.begin():
    print('No microphone: ' + steami_microphone.error())
    steami_screen.clear()
    steami_screen.title('BUZZER TEST')
    steami_screen.subtitle('No microphone', steami_microphone.error())
    steami_screen.show()
else:
    steami_microphone.set_window(50)
    utime.sleep_ms(200)
    print('Background level: ' + str(round(steami_microphone.read(), 1)) + ' dB SPL')
    reussis = 0
    reussis = reussis + tester_son(2000)
    reussis = reussis + tester_son(3000)
    reussis = reussis + tester_son(4000)
    if reussis == 3:
        print('Result: 3/3 tones recognised - SELF-TEST PASSED')
        afficher_bilan(reussis, 'PASS')
    else:
        print('Result: ' + str(reussis) + '/3 tones recognised - SELF-TEST FAILED')
        afficher_bilan(reussis, 'FAIL')
