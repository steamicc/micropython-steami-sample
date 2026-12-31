"""Communication : plante qui a soif Jacdac.

L'écran donne un visage à une plante en pot : content quand la terre est humide, triste quand elle
sèche, avec un bip au moment où la plante commence à avoir soif.

Chaque terre donne des valeurs différentes. Pour régler le programme : appuyer sur A quand la terre
est sèche, puis arroser, attendre quelques minutes et appuyer sur B. Le pourcentage affiché va alors
de 0 (la terre sèche mémorisée) à 100 (la terre arrosée mémorisée). Le réglage est oublié quand le
programme s'arrête.

Matériel : le module Moisture Sensor du Climate Action Kit de Forward Education, branché sur le
connecteur Jacdac de la carte, l'écran, les boutons A et B, et le buzzer. Seule la sonde va dans la
terre : garder les composants et la carte au sec. Sans le module, l'écran le dit.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.87.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Buttons, Screen, tone
from steami_screen import GREEN, LIGHT, YELLOW

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()

from jacdac import MoistureSensor  # noqa: E402

SOIF = 30  # en dessous, la plante a soif
ARROSEE = 40  # au-dessus, elle n'a plus soif : l'écart évite d'hésiter entre les deux

capteur = MoistureSensor()


def etalonner(humidite, sec, mouille):
    """L'humidité sur l'échelle de cette terre : 0 à la mesure de A, 100 à celle de B."""
    if mouille <= sec:  # réglage impossible : garder l'échelle du capteur
        return humidite
    return min(100, max(0, (humidite - sec) * 100 / (mouille - sec)))


def a_soif(soif, niveau):
    """True si la plante a soif ; soif dit si elle avait déjà soif."""
    return niveau < (ARROSEE if soif else SOIF)


def afficher(niveau, soif):
    ecran.clear()
    ecran.title('MA PLANTE')
    if niveau is None:
        ecran.subtitle('Module absent', color=LIGHT)
    else:
        ecran.face('sad' if soif else 'happy', compact=True, color=YELLOW if soif else GREEN)
        texte = "J'ai soif" if soif else 'Tout va bien'
        ecran.subtitle(texte, '{} %'.format(niveau), color=LIGHT)
    ecran.show()


sec, mouille = 0, 100  # l'échelle du capteur, avant le réglage
soif = False
affiche = None
while True:
    humidite = capteur.moisture()
    absent = humidite != humidite  # nan : le module est débranché
    regler_sec = boutons.was_pressed('A')
    regler_mouille = boutons.was_pressed('B')
    niveau = None
    if not absent:
        if regler_sec:
            sec = humidite
            print('Terre sèche :', round(sec))
        if regler_mouille:
            mouille = humidite
            print('Terre arrosée :', round(mouille))
        niveau = round(etalonner(humidite, sec, mouille))
        avant, soif = soif, a_soif(soif, niveau)
        if soif and not avant:
            tone(880, 200)
    if affiche != (niveau, soif):
        affiche = (niveau, soif)
        afficher(niveau, soif)
    sleep_ms(200)
