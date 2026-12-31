"""Activité « Scénario 2 : actionneur » (STeaMi-A), version en blocs Vittascience.

Même actionneur que `main.py` : il écoute le code d'un octet de STeaMi-R2 et allume 200 ms la
LED rouge (0 : sous 300 mm), verte (1 : de 300 à 600 mm) ou bleue (2 : au-delà de 600 mm,
ou rien à portée). Il garde aussi les distances des cartes STeaMi qu'il entend directement.
Comme l'original, il n'écoute que R2 : le code passe donc par les deux relais. L'écran
montre 4 cartes entendues et le courant de la batterie ; la console série (`mpremote`) écrit
les distances reçues et chaque présence. Les autres cartes : scenario-2-peripheral-1
(capteur), scenario-2-relay-1 (STeaMi-R1) et scenario-2-relay-2 (STeaMi-R2), avec `main.py`
ou leur version en blocs. Il faut 4 cartes pour essayer le scénario 2.

Attention : le code 0 veut dire « proche » dans ce scénario, et « loin » dans le scénario 1
(scenario-1-*). Ne pas faire tourner les deux scénarios à portée l'un de l'autre.

C'est le programme en blocs de la page Activités du wiki, écrit comme les blocs le régénèrent
avec les blocs Bluetooth (`steami.Radio`) ; `main.py` est la version complète (aioble et
asyncio). Les trames sont les mêmes : cet actionneur comprend le second relais de `main.py`
comme celui des blocs. Il diffère de `main.py` :
  - il écoute sans arrêt (au lieu de 500 ms d'écoute, puis 550 ms de pause) et regarde à
    chaque tour de boucle (300 ms) si un code nouveau est arrivé ; la console n'écrit plus
    les étapes du scan (« Tâche BLE : ... ») ;
  - il reconnaît le code par le nom (STeaMi-R2 exactement, au lieu d'un nom qui commence
    par STeaMi-R2) et non plus par la longueur de la donnée (1 octet) ; une distance vient
    d'une carte dont le nom ne commence pas par STeaMi-R ;
  - une distance s'écrit une fois par tour de boucle et par carte, même si plusieurs trames
    sont arrivées ;
  - l'écran montre les 4 cartes au signal le plus fort (au lieu des 4 entendues le plus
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
        if valeur is not None and (nom[:8] != 'STeaMi-R' or nom == 'STeaMi-R2'):
            if nom != 'STeaMi-R2':
                if radio.received(nom):
                    print('Reçu de ' + nom + ' : ' + str(valeur) + ' mm')
            if len(lignes) < 4:
                lignes.append(nom[-4:] + ': ' + str(valeur))
    courant = batterie.current()
    pas = ecran.text_height() + ecran.u(2)
    ecran.clear()
    ecran.text(str(NOM_CARTE), at='N')
    y = ecran.u(40)
    for ligne in lignes:
        ecran.text(str(ligne), at=(centrer_x('XXXX: XXX'), y))
        y = pas + y
    ecran.text(
        'I: ' + str(round(courant, 1)) + ' mA', at=(centrer_x('I: XX.X mA'), y + ecran.u(5))
    )
    ecran.show()
    if radio.received('STeaMi-R2') and radio.value('STeaMi-R2') is not None:
        presence = radio.value('STeaMi-R2')
        if presence == 0:
            leds.on(Led.RED)
            print('Présence détectée à moins de 300 mm !')
        elif presence == 1:
            leds.on(Led.GREEN)
            print('Présence détectée entre 300 mm et 600 mm !')
        elif presence == 2:
            leds.on(Led.BLUE)
            print('Présence détectée au-delà de 600 mm !')
        sleep_ms(200)
        leds.off()
    sleep_ms(300)
