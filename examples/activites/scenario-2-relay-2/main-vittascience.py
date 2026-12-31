"""Activité « Scénario 2 : second relais » (STeaMi-R2), version en blocs Vittascience.

Même relais que `main.py` : il écoute le code d'un octet du premier relais STeaMi-R1, allume
la LED qui lui correspond (0 rouge, 1 verte, sinon bleue) et réannonce ce code sous son nom,
toutes les 150 ms. Tout code autre que 0 et 1 est réannoncé comme 2. L'écran montre le
courant de la batterie et 4 cartes entendues (distance, ou code reçu d'un relais) ; la
console série (`mpremote`) écrit les distances et les codes reçus, et chaque code
réannoncé. Les autres cartes : scenario-2-peripheral-1 (capteur), scenario-2-relay-1
(STeaMi-R1) et scenario-2-peripheral-2 (actionneur), avec `main.py` ou leur version en
blocs. Il faut 4 cartes pour essayer le scénario 2.

Attention : le code 0 veut dire « proche » dans ce scénario, et « loin » dans le scénario 1
(scenario-1-*). Ne pas faire tourner les deux scénarios à portée l'un de l'autre.

C'est le programme en blocs de la page Activités du wiki, écrit comme les blocs le régénèrent
avec les blocs Bluetooth (`steami.Radio`) ; `main.py` est la version complète (aioble et
asyncio). Les trames sont les mêmes (code reçu et réannoncé sur 1 octet) : ce relais parle au
premier relais et à l'actionneur de `main.py` comme à ceux des blocs. Il diffère de
`main.py` :
  - la radio alterne d'elle-même écoute et annonce, de 0,2 à 0,7 s par cycle, au lieu du
    cycle 500 ms d'écoute, 550 ms de pause, 500 ms d'annonce, 200 ms de pause ; la console
    n'écrit plus les étapes de ce cycle (« Tâche BLE : ... », « Annonce ... ») ;
  - un code nouveau de STeaMi-R1 met à jour le code annoncé et allume la LED 500 ms ;
    l'annonce continue avec le dernier code et ne s'arrête que quand STeaMi-R1 se tait
    depuis 3 s (au lieu d'une annonce de 500 ms par code reçu) ;
  - le premier relais est reconnu à son nom exact STeaMi-R1 (au lieu de tout nom qui
    commence par STeaMi-R), et une distance par un nom qui ne commence pas par STeaMi-R, au
    lieu de la longueur de la donnée (2 octets ou 1 octet) ;
  - une distance ou un code s'écrit une fois par tour de boucle et par carte, même si
    plusieurs trames sont arrivées ;
  - l'écran montre les 4 cartes au signal le plus fort (au lieu des 4 entendues le plus
    récemment), et une carte muette depuis 3 s en disparaît ; le courant s'écrit arrondi
    au centième (`round`) au lieu de `{:.2f}`.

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


NOM_CARTE = 'STeaMi-R2'
print('Nom de la carte : ' + NOM_CARTE)
radio.set_interval(150)
radio.listen()
while True:
    nouveau_code = False
    presence = 0
    lignes = []
    for nom in radio.devices('STeaMi'):
        valeur = radio.value(nom)
        if valeur is not None:
            if nom[:8] != 'STeaMi-R':
                if radio.received(nom):
                    print('Reçu de ' + nom + ' : ' + str(valeur) + ' mm')
            elif nom == 'STeaMi-R1':
                if radio.received(nom):
                    print('Présence reçue de ' + nom + ' : ' + str(valeur))
                    nouveau_code = True
                    presence = valeur
            if len(lignes) < 4:
                lignes.append(nom[-4:] + ': ' + str(valeur))
    courant = batterie.current()
    pas = ecran.text_height() + ecran.u(2)
    ecran.clear()
    ecran.text(str(NOM_CARTE), at='N')
    ecran.text('E:' + str(round(courant, 2)) + ' mA', at=(centrer_x('E:000.00 mA'), ecran.u(34)))
    y = ecran.u(48)
    for ligne in lignes:
        ecran.text(str(ligne), at=(centrer_x('XXXX: XXX'), y))
        y = pas + y
    ecran.show()
    if nouveau_code:
        print(NOM_CARTE + ' annonce la présence : ' + str(presence))
        if presence == 0:
            radio.advertise(NOM_CARTE, 0, size=1)
            leds.on(Led.RED)
        elif presence == 1:
            radio.advertise(NOM_CARTE, 1, size=1)
            leds.on(Led.GREEN)
        else:
            radio.advertise(NOM_CARTE, 2, size=1)
            leds.on(Led.BLUE)
        sleep_ms(500)
        leds.off()
    elif radio.value('STeaMi-R1') is None:
        radio.stop_advertising()
    sleep_ms(200)
