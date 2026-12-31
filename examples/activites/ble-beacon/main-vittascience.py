"""Balise BLE, version en blocs Vittascience.

Même balise que `main.py` : la carte annonce en BLE son nom STeaMi-XXXX (fin de son adresse
MAC) et sa température dans les données fabricant d'une annonce non connectable, toutes les
200 ms. L'écran montre la température et le nom annoncé. Une application de scan BLE (nRF
Connect, LightBlue...) lit la trame.

C'est le programme en blocs de la page Activités du wiki, écrit comme les blocs le régénèrent
avec les blocs Bluetooth (`steami.Radio`) ; `main.py` est la version complète (aioble et
asyncio). Il diffère de `main.py` :
  - la trame est celle des blocs Bluetooth : le nom complet (0x09), puis les données fabricant
    (0xFF) avec la seule température x 100 en int16 petit-boutiste, sans drapeaux (0x01) ni
    identifiant de fabricant 0xFFFF. Dans nRF Connect, une carte à 21,37 °C donne 0x5908 comme
    données fabricant (0x0859 = 2137), sans fabricant reconnu ;
  - l'annonce est continue, sans la pause de 100 ms toutes les 500 ms ;
  - une seule boucle lit le capteur, met à jour l'annonce et l'écran chaque seconde (au lieu de
    trois tâches asyncio, l'écran redessiné toutes les 500 ms).

Matériel : radio BLE, capteur de température (WSEN-HIDS sur V1a et V1b, BME280 sur V1c,
choisi par la couche `steami`) et écran de la carte (SSD1327 128x128 sur V1a et V1b,
GC9A01 240x240 sur V1c).

À observer : la balise apparaît dans l'application sous son nom STeaMi-XXXX ; chauffer le
capteur avec un doigt change les données fabricant en moins d'une seconde.

Firmware STeaMi MicroPython v0.64.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Radio, Screen, Temperature
from time import sleep_ms

ecran = Screen()
ecran.begin()
capteur_temperature = Temperature()
radio = Radio()

nom_appareil = radio.name()
print('Nom de la carte : ' + nom_appareil)
radio.set_interval(200)
temperature = 0.0
while True:
    valeur = capteur_temperature.read()
    # read() renvoie nan quand aucun capteur ne répond : garder la dernière valeur.
    if valeur == valeur:
        temperature = valeur
    centiemes = temperature * 100
    radio.advertise(nom_appareil, int(centiemes))
    ecran.clear()
    ecran.title('BALISE BLE')
    ecran.value(round(temperature, 1), unit='C')
    if ecran.width < 240:
        ecran.subtitle(nom_appareil, 'En annonce')
    else:
        ecran.subtitle(nom_appareil, 'Annonce en cours')
    ecran.show()
    sleep_ms(1000)
