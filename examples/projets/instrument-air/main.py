"""Petit projet : un instrument à air.

Jouer sans toucher la carte : la main, au-dessus du capteur de distance, choisit une note, et
l'inclinaison de la carte choisit l'octave.
  De 5 à 35 cm   cinq notes, une tous les 6 cm : DO, RE, MI, SOL, LA, de la plus grave à la plus aiguë
  Carte à plat   octave du milieu ; penchée à gauche, plus grave ; penchée à droite, plus aiguë
  Main retirée   silence
Ces cinq notes forment une gamme pentatonique : jouées dans n'importe quel ordre, elles vont bien
ensemble. L'écran montre cinq lames, comme celles d'un xylophone, et remplit celle qui joue. La
console écrit chaque nouvelle note :
  SOL medium : 784 Hz

Monter d'une octave, c'est doubler la fréquence : DO vaut 262, 523 ou 1046 Hz.

Une main n'est jamais immobile. À la limite entre deux notes, le son hésiterait : pour changer de
note, la main doit donc dépasser la limite d'un centimètre (`MARGE`).

Pour aller plus loin : remplacer la gamme par DO, RE, FA, SOL, LA, ou allumer la LED selon l'octave.

Matériel : le capteur de distance, l'accéléromètre, le buzzer et l'écran de la carte, sur toutes
les révisions.

Firmware STeaMi MicroPython v0.86.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme et coupe le son, Ctrl-] quitte mpremote.
"""

from steami import Accelerometer, Distance, Screen, no_tone, tone
from steami_screen import GREEN, LIGHT

NOTES = [('DO', 261.6), ('RE', 293.7), ('MI', 329.6), ('SOL', 392), ('LA', 440)]
OCTAVES = ['grave', 'medium', 'aigu']
DEBUT = 50  # en mm : plus près, silence
PAS = 60  # en mm : la place de chaque note
MARGE = 10  # en mm
ABSENCES = 3  # une ou deux mesures manquées ne coupent pas le son

ecran = Screen()
ecran.begin()
capteur = Distance()
accelerometre = Accelerometer()
if not (capteur.begin() and accelerometre.begin()):
    print('Un capteur ne répond pas')  # un SystemExit n'afficherait rien
    raise SystemExit
capteur.set_fast()  # une mesure toutes les 40 ms environ


def choisir_note(mm, note):
    """Le rang de la note à cette distance, ou None ; garde `note` tant que la main reste proche."""
    if note is not None:
        bas = DEBUT + note * PAS
        if bas - MARGE <= mm < bas + PAS + MARGE:
            return note
    if DEBUT <= mm < DEBUT + len(NOTES) * PAS:
        return (mm - DEBUT) // PAS
    return None


def choisir_octave(penche, octave):
    """0, 1 ou 2 ; il faut pencher un peu plus pour changer d'octave que pour y rester."""
    seuil = 0.35 if octave == 1 else 0.25  # en g : environ 20 et 15 degrés
    if penche < -seuil:
        return 0
    if penche > seuil:
        return 2
    return 1


def dessiner(note, octave):
    cx, cy = ecran.center
    pas = ecran.radius // 4
    ecran.clear()
    ecran.title('...' if note is None else NOTES[note][0], color=LIGHT)
    for i in range(len(NOTES)):
        hauteur = pas * (7 - i) // 2  # les lames longues sont les plus graves
        x = cx + (2 * i - len(NOTES)) * pas // 2
        ecran.rect(x, cy - hauteur // 2, pas * 3 // 4, hauteur, GREEN, fill=i == note)
    ecran.subtitle(OCTAVES[octave])
    ecran.show()


note = None
octave = 1
absences = 0
print('Placer la main au-dessus du capteur de distance')
dessiner(note, octave)

try:
    while True:
        nouvelle = choisir_note(capteur.read(), note)  # attend la mesure suivante
        absences = absences + 1 if nouvelle is None else 0
        if 0 < absences < ABSENCES:
            nouvelle = note
        inclinaison = choisir_octave(accelerometre.y(), octave)

        if (nouvelle, inclinaison) != (note, octave):
            note, octave = nouvelle, inclinaison
            if note is None:
                no_tone()
            else:
                nom, frequence = NOTES[note]
                frequence = round(frequence * 2**octave)
                tone(frequence)
                print(nom, OCTAVES[octave], ':', frequence, 'Hz')
            dessiner(note, octave)
finally:
    no_tone()
