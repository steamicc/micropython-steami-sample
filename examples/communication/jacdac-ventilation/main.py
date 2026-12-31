"""Communication : ventilation automatique Jacdac.

Le relais met en marche un petit ventilateur quand la température dépasse la consigne, et l'arrête
quand elle est redescendue d'un demi-degré : cet écart évite que le relais claque sans arrêt autour
de la consigne. Au départ, la consigne est 2 degrés au-dessus de la température mesurée ; le bouton
A la baisse d'un demi-degré, le bouton B la monte.

Pour essayer sans attendre : baisser la consigne avec A, ou réchauffer le module Env Sensor dans la
main.

Si le capteur est débranché, le programme arrête le ventilateur. Si le module Relay redémarre, son
contact s'ouvre : le programme le referme au tour suivant.

Matériel : les modules Env Sensor, Relay et Power du kit Jacdac B de KittenBot, branchés sur le
connecteur Jacdac de la carte, l'écran, les boutons A et B, et un ventilateur de 5 V avec sa pile
ou son alimentation, dont un fil passe par le contact du relais. Sans ventilateur, écouter le clic
du relais. Le module demande plus de courant que le connecteur de la carte n'en donne : brancher
aussi le module Power du kit, avec son chargeur. Sans lui, le programme affiche une ligne J05. Le
contact du relais accepte 5 V et 1 A au plus : ne jamais y brancher le secteur.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.85.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme et ouvre le contact ; Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Buttons, Screen
from steami_screen import GREEN, LIGHT, WHITE

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()

from jacdac import EnvSensor, Relay  # noqa: E402

ECART = 0.5  # degrés entre la mise en marche et l'arrêt
PAS = 0.5  # degrés par appui sur A ou B

capteur = EnvSensor()
relais = Relay()


def decider(marche, temperature, consigne):
    """True si le ventilateur doit tourner ; marche dit s'il tourne déjà."""
    if temperature != temperature:  # nan : le capteur est débranché
        return False
    if marche:
        return temperature > consigne - ECART
    return temperature > consigne


def afficher(temperature, consigne, marche):
    ecran.clear()
    ecran.title('VENTILATION')
    ecran.value(round(temperature, 1), unit='°C', color=GREEN if marche else WHITE)
    texte = 'Capteur absent' if consigne is None else 'Consigne {:.1f}'.format(consigne)
    ecran.subtitle(texte, 'En marche' if marche else 'Arrêt', color=LIGHT)
    ecran.show()


marche = False
consigne = None  # fixée à la première mesure
affiche = None
try:
    while True:
        temperature = capteur.temperature()
        if consigne is None and temperature == temperature:
            consigne = round(temperature) + 2
        if consigne is not None:
            consigne += PAS * (boutons.get_presses('B') - boutons.get_presses('A'))
            marche = decider(marche, temperature, consigne)
        if marche != relais.is_on():
            if marche:
                relais.on()
            else:
                relais.off()
        nouveau = ('{:.1f}'.format(temperature), consigne, marche)
        if nouveau != affiche:
            affiche = nouveau
            afficher(temperature, consigne, marche)
        sleep_ms(200)
finally:
    relais.off()
