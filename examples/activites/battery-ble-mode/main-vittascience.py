"""Activité « Consommation des annonces BLE », version en blocs Vittascience.

Même mesure que `main.py` : le courant moyen de la batterie (10 mesures, une toutes les
0,5 s, après 1 s de stabilisation) :
  T     : témoin, radio allumée mais sans annonce ;
  ADV R : annonce BLE rapide (toutes les 100 ms, nom STM32WB55_FAST) ;
  ADV L : annonce BLE lente (toutes les 1 s, nom STM32WB55_SLOW).
Chaque annonce, non connectable, porte une valeur aléatoire (0 à 255) en donnée
constructeur : 2 octets petit-boutistes sans identifiant de fabricant. L'annonce démarre
avant la stabilisation et s'arrête à la fin de sa série. Les 3 moyennes s'affichent à
l'écran et les écarts au témoin partent sur la console série, puis la série recommence 5 s
plus tard. Mesures valables sur batterie, USB débranché. Sans jauge de batterie, le
programme le dit sur la console et à l'écran, puis attend.

C'est le programme en blocs de la page Activités du wiki, écrit comme les blocs le régénèrent
avec les blocs Bluetooth (`steami.Radio`) ; `main.py` est la version complète (aioble et
asyncio). Il diffère de `main.py` :
  - la radio est allumée avant le témoin par le bloc « arrêter l'écoute Bluetooth », qui
    l'active sans écouter ni annoncer ;
  - l'annonce est celle des blocs : le nom complet, puis la valeur sur 2 octets, sans
    drapeaux (0x01) ;
  - les mesures attendent dans une fonction ordinaire au lieu d'une tâche asyncio ;
  - les trois lignes de bilan sont écrites par le bloc « sous-titre » (une ligne par
    argument) au lieu de `show_lines()` ;
  - le courant change de signe en le soustrayant de la somme ;
  - la console et l'écran écrivent des nombres arrondis (`round`) au lieu de `{:.2f}` et
    `{:.1f}`.

Matériel : jauge de batterie BQ27441, radio BLE et écran de la carte.

Firmware STeaMi MicroPython v0.64.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Battery, Radio, Screen
import random
from time import sleep

ecran = Screen()
ecran.begin()
batterie = Battery()
radio = Radio()


def mesurer_moyenne():
    """Moyenne de 10 lectures du courant, une toutes les 0,5 s, après 1 s de stabilisation."""
    sleep(1)
    somme = 0
    for count in range(10):
        somme = somme - batterie.current()
        sleep(0.5)
    return somme / 10


def annoncer(nom, intervalle_ms):
    """Annonce non connectable sous ce nom, avec une valeur aléatoire (0 à 255)."""
    radio.set_interval(intervalle_ms)
    radio.advertise(nom, random.randint(0, 255))


def afficher_ecart(nom, courant, temoin):
    print(
        nom
        + str(round(courant, 2))
        + ' mA soit '
        + str(round(courant - temoin, 2))
        + " mA d'écart du témoin"
    )


if not batterie.begin():
    print('Pas de jauge : ' + str(batterie.error()))
    ecran.clear()
    ecran.title('BATTERIE')
    ecran.subtitle('Pas de jauge', batterie.error())
    ecran.show()
    while True:
        sleep(1)
# Radio allumée dès le témoin, sans écoute ni annonce
radio.listen(False)
while True:
    print('>> TÉMOIN (repos)')
    temoin = mesurer_moyenne()
    print('[TÉMOIN] Consommation : ' + str(round(temoin, 2)) + ' mA')
    print('>> Annonce rapide (intervalle 100 ms)')
    annoncer('STM32WB55_FAST', 100)
    rapide = mesurer_moyenne()
    radio.stop_advertising()
    afficher_ecart('[ADV RAPIDE] Consommation : ', rapide, temoin)
    print('>> Annonce lente (intervalle 1 s)')
    annoncer('STM32WB55_SLOW', 1000)
    lente = mesurer_moyenne()
    radio.stop_advertising()
    afficher_ecart('[ADV LENT] Consommation : ', lente, temoin)
    ecran.clear()
    ecran.subtitle(
        'T: ' + str(round(temoin, 1)) + ' mA',
        'ADV R: ' + str(round(rapide, 1)) + ' mA',
        'ADV L: ' + str(round(lente, 1)) + ' mA',
    )
    ecran.show()
    sleep(5)
    ecran.clear()
    ecran.show()
