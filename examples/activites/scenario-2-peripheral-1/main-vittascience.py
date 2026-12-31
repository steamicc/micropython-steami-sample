"""Activité « Scénario 2 : capteur » (STeaMi-S), version en blocs Vittascience.

Même capteur que `main.py` : la carte STeaMi-S mesure la distance chaque seconde et l'annonce
en BLE sans connexion possible : son nom, puis la distance en mm dans les données fabricant
(int16 petit-boutiste, sans identifiant de fabricant), toutes les 150 ms. L'écran montre le
nom, la distance (-1 quand le capteur ne voit rien) et le courant de la batterie.
Les autres cartes : scenario-2-relay-1, scenario-2-relay-2 et scenario-2-peripheral-2, avec
`main.py` ou leur version en blocs. Il faut 4 cartes pour essayer le scénario 2.

C'est le programme en blocs de la page Activités du wiki, écrit comme les blocs le régénèrent
avec les blocs Bluetooth (`steami.Radio`) ; `main.py` est la version complète (aioble et
asyncio). La trame est la même : cette carte parle au premier relais de `main.py` comme à
celui des blocs, et aux croquis Arduino. Il diffère de `main.py` :
  - l'annonce est continue, sans la pause de 200 ms après chaque seconde d'annonce ; la
    console n'écrit plus les étapes de l'annonce (« Tâche BLE : ... », « Annonce ... ») ;
  - une seule boucle lit le capteur et la batterie, met à jour l'annonce et l'écran chaque
    seconde (au lieu de quatre tâches asyncio, l'écran redessiné toutes les 300 ms) ;
  - le courant s'écrit arrondi au dixième (`round`) au lieu de `{:.1f}`.

Matériel : capteur de distance VL53L1X, jauge de batterie BQ27441, radio BLE et écran de
la carte.

Firmware STeaMi MicroPython v0.64.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Battery, Distance, Radio, Screen
from time import sleep_ms

ecran = Screen()
ecran.begin()
batterie = Battery()
capteur = Distance()
radio = Radio()


def centrer_x(gabarit):
    return max((ecran.width - len(gabarit) * 8) // 2, 0)


NOM_CARTE = 'STeaMi-S'
print('Nom de la carte : ' + NOM_CARTE)
radio.set_interval(150)
y = ecran.u(50)
pas = ecran.text_height() + ecran.u(2)
while True:
    distance_locale = capteur.read()
    courant = batterie.current()
    radio.advertise(NOM_CARTE, distance_locale)
    ecran.clear()
    ecran.text(str(NOM_CARTE), at=(centrer_x(NOM_CARTE), y))
    ecran.text('Moi : ' + str(distance_locale), at=(centrer_x('Moi : XXX'), y + pas))
    ecran.text('I: ' + str(round(courant, 1)) + ' mA', at=(centrer_x('I: XX.X mA'), y + 2 * pas))
    ecran.show()
    sleep_ms(1000)
