"""Activité « Consommation du scan et des annonces BLE », version en blocs Vittascience.

Même mesure que `main.py` : le courant moyen de la batterie (10 mesures, une toutes les
0,5 s) :
  T : témoin, sans scan ni annonce ;
  S : pendant un scan actif, qui affiche sur la console série la valeur reçue des
      autres cartes STeaMi-xxxx ;
  A : pendant une annonce non connectable (toutes les 150 ms) qui envoie une valeur
      aléatoire de 0 à 100.
S et A commencent par 2 s de stabilisation. L'écran affiche le nom de la carte,
STeaMi- suivi des 2 derniers octets de son adresse, et les 3 moyennes ; les écarts au
témoin partent sur la console série. Mesures valables sur batterie, USB débranché. Sans
jauge de batterie, le programme le dit sur la console et à l'écran, puis attend.

C'est le programme en blocs de la page Activités du wiki, écrit comme les blocs le régénèrent
avec les blocs Bluetooth (`steami.Radio`) ; `main.py` est la version complète (aioble et
asyncio). L'annonce a le même format (le nom complet, puis la valeur en int16 petit-boutiste
sans identifiant de fabricant) : une carte avec ce programme et une carte avec `main.py`
s'entendent pendant leur scan. Il diffère de `main.py` :
  - pendant S, la radio écoute en continu par fenêtres de 300 ms enchaînées (au lieu d'un
    seul scan de 20 s), et la valeur reçue d'une carte s'écrit au plus une fois par mesure
    (toutes les 0,5 s), avec son nom pris tel quel (une carte dont le nom commence par
    STeaMi et qui annonce une valeur) ;
  - l'écoute est arrêtée avant le premier témoin ;
  - les mesures attendent dans une fonction ordinaire au lieu d'une tâche asyncio ;
  - les lignes de l'écran sont écrites par le bloc « sous-titre » (une ligne par argument)
    au lieu de `show_lines()` ;
  - le courant change de signe en le soustrayant de la somme ;
  - la console et l'écran écrivent des nombres arrondis (`round`) au lieu de `{:.2f}`.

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


def mesurer_moyenne(stabiliser):
    """Moyenne de 10 lectures du courant, une toutes les 0,5 s, après 2 s de stabilisation
    quand `stabiliser` est vrai. Écrit la valeur reçue des autres cartes STeaMi."""
    if stabiliser:
        sleep(2)
    somme = 0
    for count in range(10):
        somme = somme - batterie.current()
        for nom in radio.devices('STeaMi'):
            if radio.received(nom) and radio.value(nom) is not None:
                print('Reçu de ' + nom + ' : ' + str(radio.value(nom)))
        sleep(0.5)
    return somme / 10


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
nom_carte = radio.name()
print('Nom de la carte : ' + nom_carte)
radio.set_interval(150)
radio.listen(False)
while True:
    print('Tâche BLE : début du scan...')
    ecran.clear()
    ecran.subtitle('Mesure en', 'cours ...')
    ecran.show()
    temoin = mesurer_moyenne(False)
    print('[Conso TÉMOIN] ' + str(round(temoin, 2)) + ' mA')
    print('>> SCAN : début')
    radio.listen()
    scan = mesurer_moyenne(True)
    print('>> SCAN : fin')
    radio.listen(False)
    afficher_ecart('[Conso SCAN] ', scan, temoin)
    sleep(1)
    print('>> ADV : début')
    valeur_annonce = random.randint(0, 100)
    radio.advertise(nom_carte, valeur_annonce)
    annonce = mesurer_moyenne(True)
    print('>> ADV : fin')
    radio.stop_advertising()
    print('Annonce terminée. Valeur aléatoire envoyée : ' + str(valeur_annonce))
    afficher_ecart('[Conso ADV] ', annonce, temoin)
    sleep(2)
    ecran.clear()
    ecran.subtitle(
        nom_carte,
        'T : ' + str(round(temoin, 2)) + ' mA',
        'S : ' + str(round(scan, 2)) + ' mA',
        'A : ' + str(round(annonce, 2)) + ' mA',
    )
    ecran.show()
    sleep(5)
    ecran.clear()
    ecran.show()
