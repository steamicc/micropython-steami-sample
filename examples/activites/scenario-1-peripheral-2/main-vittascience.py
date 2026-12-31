"""Activité « Scénario 1 : actionneur » (STeaMi-A), version en blocs Vittascience.

Même actionneur que `main.py` : quand le relais STeaMi-R annonce une commande d'un octet, il
allume 200 ms la LED verte (commande 1 : présence proche, au plus 300 mm) ou la LED rouge
(commande 0 : loin, ou rien à portée). Il garde aussi les distances des cartes STeaMi qu'il
entend directement. L'écran montre 3 cartes entendues et le courant de la batterie ; la
console série (`mpremote`) écrit les distances et les commandes reçues. Les autres cartes :
scenario-1-peripheral-1 (capteur) et scenario-1-relay (relais), avec `main.py` ou leur
version en blocs. Il faut 3 cartes pour essayer le scénario 1.

C'est le programme en blocs de la page Activités du wiki, écrit comme les blocs le régénèrent
avec les blocs Bluetooth (`steami.Radio`) ; `main.py` est la version complète (aioble et
asyncio). Les trames sont les mêmes : cet actionneur comprend le relais de `main.py` comme
celui des blocs. Il diffère de `main.py` :
  - il écoute sans arrêt (au lieu de 500 ms d'écoute, puis 550 ms de pause) et regarde à
    chaque tour de boucle (300 ms) si une commande nouvelle est arrivée ; la console
    n'écrit plus les étapes du scan (« Tâche BLE : ... ») ;
  - il distingue la commande par le nom (le relais STeaMi-R exactement, au lieu d'un nom qui
    commence par STeaMi-R) et non plus par la longueur de la donnée (1 octet) ; une carte
    dont le nom commence par STeaMi-R n'entre ni sur l'écran ni dans la console des
    distances ;
  - la console écrit la commande reçue comme un nombre (« Présence reçue de STeaMi-R : 1 »)
    au lieu des octets (« b'\\x01' ») ;
  - une distance s'écrit une fois par tour de boucle et par carte, même si plusieurs trames
    sont arrivées ;
  - l'écran montre les 3 cartes au signal le plus fort (au lieu des 3 entendues le plus
    récemment), et une carte muette depuis 3 s en disparaît ; le courant s'écrit arrondi
    au dixième (`round`).

Matériel : jauge de batterie BQ27441, LED, radio BLE et écran de la carte.

Firmware STeaMi MicroPython v0.64.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Battery, Led, Radio, Screen
from time import sleep_ms

ecran = Screen()
ecran.begin()
batterie = Battery()
leds = Led()
radio = Radio()


def centrer_x(gabarit):
    return max((ecran.width - len(gabarit) * 8) // 2, 0)


NOM_CARTE = 'STeaMi-A'
print('Nom de la carte : ' + NOM_CARTE)
radio.listen()
while True:
    lignes = []
    for nom in radio.devices('STeaMi'):
        valeur = radio.value(nom)
        if nom[:8] != 'STeaMi-R' and valeur is not None:
            if radio.received(nom):
                print('Reçu de ' + nom + ' : ' + str(valeur) + ' mm')
            if len(lignes) < 3:
                lignes.append(nom[-4:] + ': ' + str(valeur))
    courant = batterie.current()
    pas = ecran.text_height() + ecran.u(2)
    ecran.clear()
    ecran.text(str(NOM_CARTE), at='N')
    y = ecran.u(36)
    for ligne in lignes:
        ecran.text(str(ligne), at=(centrer_x('XXXX: XXX'), y))
        y = pas + y
    ecran.text(
        'I: ' + str(round(courant, 1)) + ' mA', at=(centrer_x('I: XX.X mA'), y + ecran.u(5))
    )
    ecran.show()
    if radio.received('STeaMi-R') and radio.value('STeaMi-R') is not None:
        presence = radio.value('STeaMi-R')
        print('Présence reçue de STeaMi-R : ' + str(presence))
        if presence == 1:
            leds.on(Led.GREEN)
            print('Présence détectée !')
        else:
            leds.on(Led.RED)
            print('Aucune présence détectée.')
        sleep_ms(200)
        leds.off()
    sleep_ms(300)
