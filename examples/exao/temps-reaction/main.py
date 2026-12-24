"""ExAO : mesurer son temps de réaction (son ou lumière, avec ou sans distraction).

D'après la fiche Temps de réaction d'une demi-seconde et la fiche Distraction et temps de réaction du projet The Dexter Lab (Wiki@LAB), CC BY-SA 4.0.

Chaque essai commence par une attente au hasard de 2 à 5 secondes, puis le signal : un bip (son) ou
l'anneau vert pendant 0,2 seconde (lumière). Appuyer le plus vite possible sur le Keycap Button : le
temps de réaction s'affiche en millisecondes, avec la moyenne de la série (tous les essais valables
depuis le démarrage). Un appui avant le signal affiche « Trop tôt » et l'essai n'est pas compté ; sans
appui dans les 3 secondes, « Pas de réponse ». Les essais s'enchaînent seuls.

Le bouton A de la carte choisit le signal (son ou lumière), le bouton B dit si l'essai se fait avec
une distraction (par exemple un téléphone ou une conversation) : « oui » ou « non ». Ce n'est qu'une
étiquette écrite dans le fichier, la distraction est créée par l'élève.

Chaque essai valable est écrit dans le fichier REACTION.CSV du disque USB de la carte et sur la
console série : `essai;signal;distraction;temps_ms`. Les nouveaux essais s'ajoutent à la suite, même
après un redémarrage ; pour commencer une nouvelle série dans un fichier vide, tenir le bouton B
pendant le démarrage. Pour voir le fichier sur le lecteur STEAMI, débrancher le câble USB, et aussi
la batterie si elle est branchée, puis rebrancher (le bouton Reset ne suffit pas).

Si le Keycap Button est débranché, l'écran le dit et les essais reprennent seuls au rebranchement.
Sans l'anneau RGB, le signal lumineux ne se voit pas : choisir le son. Le temps compte jusqu'à la
détection de l'appui par le programme (au centième de seconde près environ).

Matériel : le module Keycap Button et le module RGB Ring du kit Jacdac A de KittenBot, branchés sur
le connecteur Jacdac de la carte (le Keycap Button seul suffit avec le son), l'écran, le buzzer, les
boutons A et B et le disque USB de la carte.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.74.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis `import main` à l'invite.
Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from random import randint
from time import sleep_ms, ticks_diff, ticks_ms

from steami import Buttons, Screen, tone

ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()

from jacdac import KeycapButton, RgbRing  # noqa: E402
from releve import Recorder  # noqa: E402

ATTENTE_MIN_MS = 2000
ATTENTE_MAX_MS = 5000
SIGNAL_MS = 200
DELAI_MS = 3000
RESULTAT_MS = 2000
PAUSE_MS = 2

bouton = KeycapButton()
anneau = RgbRing()
releve = Recorder('REACTION', 'essai;signal;distraction;temps_ms', ecran)

son = True
distraction = False
essais = []


def afficher(valeur, detail, unite=None):
    ecran.clear()
    ecran.title('Réaction')
    ecran.value(valeur, unit=unite)
    ecran.subtitle(
        detail, f'{"son" if son else "lumière"} / distraction {"oui" if distraction else "non"}'
    )
    ecran.show()


def moyenne():
    return f'moy. {sum(essais) // len(essais)} ms' if essais else 'A signal, B distraction'


def gerer_boutons():
    """Les boutons A et B de la carte changent le signal et la distraction pour l'essai suivant."""
    global son, distraction
    if boutons.was_pressed('A'):
        son = not son
        afficher('--', 'Signal changé')
    if boutons.was_pressed('B'):
        distraction = not distraction
        afficher('--', 'Distraction changée')


def attendre_branche():
    """Attend le Keycap Button, en le disant à l'écran."""
    if bouton.is_connected():
        return
    afficher('--', 'Brancher Keycap')
    while not bouton.is_connected():
        gerer_boutons()
        sleep_ms(100)
    bouton.was_pressed()


def attendre_signal(duree):
    """Attend `duree` ms ; vrai si le bouton a été pressé trop tôt."""
    debut = ticks_ms()
    while ticks_diff(ticks_ms(), debut) < duree:
        gerer_boutons()
        if bouton.was_pressed():
            return True
        sleep_ms(PAUSE_MS)
    return False


def donner_signal():
    if son:
        tone(880, SIGNAL_MS)
    else:
        anneau.fill((0, 255, 0))


def attendre_reponse():
    """Rend le temps de réaction en ms, ou None sans appui dans le délai."""
    debut = ticks_ms()
    allume = not son
    try:
        while ticks_diff(ticks_ms(), debut) < DELAI_MS:
            if bouton.was_pressed():
                return ticks_diff(ticks_ms(), debut)
            if allume and ticks_diff(ticks_ms(), debut) >= SIGNAL_MS:
                anneau.clear()
                allume = False
            sleep_ms(PAUSE_MS)
        return None
    finally:
        anneau.clear()


def un_essai():
    attendre_branche()
    bouton.was_pressed()
    afficher('...', 'Attendre le signal')
    if attendre_signal(randint(ATTENTE_MIN_MS, ATTENTE_MAX_MS)):
        afficher('Trop tôt', moyenne())
        print('Trop tôt')
        sleep_ms(RESULTAT_MS)
        return
    signal = 'son' if son else 'lumiere'
    reponse = 'oui' if distraction else 'non'
    donner_signal()
    temps = attendre_reponse()
    if temps is None:
        afficher('--', 'Pas de réponse')
        print('Pas de réponse')
    else:
        essais.append(temps)
        releve.record(len(essais), signal, reponse, temps)
        afficher(temps, moyenne(), 'ms')
    sleep_ms(RESULTAT_MS)


afficher('--', moyenne())
try:
    while True:
        un_essai()
finally:
    anneau.clear()
