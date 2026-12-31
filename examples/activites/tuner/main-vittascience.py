"""Activité « Accordeur », version en blocs Vittascience.

Même idée que `main.py` : `frequency()` donne la fréquence du son, que le programme
convertit en la note la plus proche de la gamme tempérée (la 4 = A4 = 440 Hz) et en écart en
cents (100 cents = un demi-ton). Une note n'est affichée que si deux mesures consécutives
donnent la même note ; sinon l'écran montre « -- ». Une mesure toutes les 100 ms ; sous 100 Hz
la note n'est pas lue. La fréquence et la note partent aussi sur la console série.

Il diffère de `main.py` :
  - `note_de()` ne rend pas un couple (nom, cents) mais écrit deux variables globales,
    `nom_note` et `cents` ;
  - les noms des notes sont une liste ;
  - le logarithme népérien de 2 est calculé par `math.log(2)` au lieu d'une constante ;
  - le texte de l'écart est assemblé avec son signe (`+`, ou rien devant le `-`) au lieu de
    `{:+d}` ;
  - la fréquence est arrondie par `round` au lieu de `{:.1f}` ;
  - les deux lignes sous la note passent par le bloc « sous-titre » (une ligne par argument) ;
  - l'écran n'est pas en couleur (la note ne devient ni verte ni jaune) ;
  - le seuil du son est celui par défaut de `frequency()`, 50 dB SPL, au lieu de 60, car le
    bloc « fréquence du microphone » n'a pas d'entrée pour `min_db` ;
  - il n'y a pas de constantes en tête.
Avec 50 dB SPL au lieu de 60, des sons plus faibles sont mesurés : des notes graves ou
fausses apparaissent plus souvent quand la pièce n'est pas silencieuse (le bruit de fond
passe le seuil).

Matériel : microphone PDM IMP34DT05 et écran de la carte, sur toutes les révisions. Écran créé
avant le microphone, comme dans `main.py`. Une source sonore : voix, sifflet, instrument.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Screen
from steami import Microphone
import math
import utime

steami_screen = Screen()
steami_screen.begin()
steami_microphone = Microphone()
noms_notes = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
nom_note = ''
cents = 0


def note_de(hz):
    """Écrit nom_note (nom avec octave) et cents (écart) pour la note la plus proche de hz."""
    global nom_note, cents
    logarithme = math.log(hz / 440) / math.log(2)
    midi = 69 + 12 * logarithme
    proche = round(midi)
    cents = round((midi - proche) * 100)
    indice = proche % 12
    lettre = noms_notes[int(indice)]
    octave = math.floor(proche / 12) - 1
    nom_note = lettre + str(octave)


def dessiner(hz, nom, ecart):
    """La note (nom, écart) ou « -- » quand nom est vide."""
    steami_screen.clear()
    steami_screen.title('ACCORDEUR')
    if nom != '':
        if ecart >= 0:
            signe = '+'
        else:
            signe = ''
        steami_screen.value(nom)
        steami_screen.subtitle(str(round(hz, 1)) + ' Hz', signe + str(ecart) + ' cents')
        print(str(round(hz, 1)) + ' Hz  ' + nom + ' ' + signe + str(ecart) + ' cents')
    else:
        steami_screen.value('--')
        steami_screen.subtitle('Jouer une note')
    steami_screen.show()


if not steami_microphone.begin():
    print('Pas de microphone : ' + str(steami_microphone.error()))
    steami_screen.clear()
    steami_screen.title('ACCORDEUR')
    steami_screen.subtitle('Pas de micro', steami_microphone.error())
    steami_screen.show()
    while True:
        utime.sleep_ms(1000)
print('Faire un son : siffler, chanter ou jouer une note.')
precedente = ''
while True:
    hz = steami_microphone.frequency()
    nom_note = ''
    cents = 0
    if hz >= 100:
        note_de(hz)
    if nom_note == precedente:
        nom_affiche = nom_note
    else:
        nom_affiche = ''
    dessiner(hz, nom_affiche, cents)
    precedente = nom_note
    utime.sleep_ms(100)
