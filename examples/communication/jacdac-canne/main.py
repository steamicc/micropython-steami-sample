"""Communication : canne vibrante Jacdac.

Se diriger les yeux fermés : plus l'obstacle est proche, plus les vibrations sont rapprochées et
fortes. Au-delà de 150 cm, rien ; à moins de 20 cm, presque continu. L'écran montre la distance et
une jauge à la personne qui guide. Le bouton A met en pause (un bip), puis reprend (un bip aigu).
Sonar ou vibreur absent : deux bips graves toutes les 2 secondes, et l'écran le dit. Le silence
ne doit pas faire croire que la voie est libre.

C'est un jeu à faire à deux, dans une pièce dégagée et avec un guide, pas une aide pour de vrais
déplacements : le sonar peut manquer un obstacle mou, fin ou de biais.

Matériel : le module Sonar Sensor du Climate Action Kit de Forward Education et le module Haptic
Output du kit Jacdac B de KittenBot, branchés sur le connecteur Jacdac de la carte, l'écran, le
bouton A et le buzzer. Tenir le sonar pointé vers l'avant, et le vibreur dans la main.

Alimentation : par le connecteur Jacdac ; la bibliothèque ne demande le module Power pour aucun
de ces deux modules.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.87.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Pas encore essayé avec les vrais modules.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme et la vibration ; Ctrl-] quitte mpremote.
"""

from time import sleep_ms, ticks_add, ticks_diff, ticks_ms

from steami import Buttons, Screen, no_tone, tone
from steami_screen import GREEN, LIGHT, RED, YELLOW

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()

from jacdac import Haptic, SonarSensor  # noqa: E402

LOIN = 150  # cm : au-delà, pas de vibration
PRES = 20  # cm : en dessous, presque continu
IMPULSION = 80  # ms : durée d'une vibration
INTERVALLE_CONTINU = 90  # ms d'un début de vibration au suivant, sous PRES
INTERVALLE_PRES = 160  # ms, à la distance PRES
INTERVALLE_LOIN = 900  # ms, à la distance LOIN
FORCE_LOIN = 40  # %, à la distance LOIN ; 100 % à la distance PRES
PAS_ECRAN = 5  # cm : la distance affichée ne change pas pour moins
REDESSIN_MS = 300  # pas plus d'un dessin de l'écran dans ce temps
ALARME_MS = 2000  # module absent : deux bips graves à chaque fois
ECART_BIPS = 250  # ms entre les deux bips
NOTE_GRAVE = 220  # Hz

capteur = SonarSensor()
vibreur = Haptic()


def rythme(distance):
    """(intervalle en ms, force en %) des vibrations, ou None pour ne pas vibrer."""
    if distance != distance or distance > LOIN:  # nan : pas de mesure
        return None
    if distance < PRES:
        return INTERVALLE_CONTINU, 100
    part = (distance - PRES) / (LOIN - PRES)  # 0 tout près, 1 au loin
    intervalle = INTERVALLE_PRES + part * (INTERVALLE_LOIN - INTERVALLE_PRES)
    return round(intervalle), round(100 - part * (100 - FORCE_LOIN))


def palier(affichee, distance):
    """La distance à afficher ; affichee est celle qui est à l'écran (None : aucune)."""
    if distance != distance:
        return None
    if affichee is not None and abs(distance - affichee) < PAS_ECRAN:
        return affichee
    return round(distance / PAS_ECRAN) * PAS_ECRAN


def afficher(distance, message):
    ecran.clear()
    ecran.title('CANNE')
    if distance is not None and distance <= LOIN:
        couleur = RED if distance <= PRES else YELLOW if distance <= LOIN / 2 else GREEN
        ecran.value(distance, unit='cm', color=couleur)
        ecran.bar(LOIN - distance, LOIN, color=couleur)
    elif message is None:
        message = 'Rien à 150 cm'
    if message is not None:
        ecran.subtitle(message, color=LIGHT)
    ecran.show()


pause = False
affichee = None  # la distance à l'écran
ecrit = None  # ce que montre l'écran
derniere = ticks_add(ticks_ms(), -INTERVALLE_LOIN)  # début de la dernière vibration
alarme = ticks_add(ticks_ms(), -ALARME_MS)  # premier bip de la dernière alarme
second_bip = False
dessine = ticks_add(ticks_ms(), -REDESSIN_MS)
try:
    while True:
        if boutons.was_pressed('A'):
            pause = not pause
            second_bip = False
            vibreur.vibrate(0)
            tone(880 if pause else 1320, 100)
        distance = capteur.distance()
        sonar_absent = distance != distance
        vibreur_absent = not vibreur.is_connected()
        maintenant = ticks_ms()
        message = None
        if pause:
            message = 'Pause : A'
        elif sonar_absent or vibreur_absent:
            message = 'Sonar absent' if sonar_absent else 'Vibreur absent'
            if ticks_diff(maintenant, alarme) >= ALARME_MS:
                tone(NOTE_GRAVE, 120)
                alarme = maintenant
                second_bip = True
            elif second_bip and ticks_diff(maintenant, alarme) >= ECART_BIPS:
                tone(NOTE_GRAVE, 120)
                second_bip = False
        else:
            vibration = rythme(distance)
            # Comparé à l'intervalle du moment : un obstacle qui approche agit tout de suite.
            if vibration is not None and ticks_diff(maintenant, derniere) >= vibration[0]:
                vibreur.vibrate(IMPULSION, vibration[1])
                derniere = maintenant
        affichee = None if pause else palier(affichee, distance)
        nouveau = (affichee, message)
        if nouveau != ecrit and ticks_diff(maintenant, dessine) >= REDESSIN_MS:
            ecrit = nouveau
            dessine = maintenant
            afficher(affichee, message)
        sleep_ms(20)
finally:
    vibreur.vibrate(0)
    no_tone()
