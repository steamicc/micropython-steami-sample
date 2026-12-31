"""Écran : une station climat avec un indice de confort.

Affiche en direct la température, l'humidité et la pression avec un indice de confort, avec les
éléments de `steami_screen`. Une jauge en anneau, ouverte en bas, suit le bord de l'écran, de 0 à
50 : elle se remplit en proportion de la température, dans une couleur qui dépend du confort. Au
centre, la température ; en bas, l'humidité et la pression, puis le verdict. L'image est refaite
chaque seconde. La console série (`mpremote`) écrit au démarrage, puis chaque seconde les trois
mesures :
  Station climat démarrée
  T:23.4C  H:45.2%  P:1008hPa

Le verdict et la couleur de la jauge suivent ces règles, dans cet ordre :
  IDEAL    vert        température de 18 à 26 °C, humidité de 40 à 60 %, pression de 1000 à 1025 hPa
  CHAUD    rouge       sinon, température au-dessus de 30 °C ou humidité au-dessus de 75 %
  FROID    gris        sinon, température sous 15 °C ou humidité sous 25 %
  P BASSE  gris        sinon, pression sous 1000 hPa
  P HAUTE  gris clair  sinon, pression au-dessus de 1025 hPa
  OK       blanc       dans les autres cas
Si un capteur ne répond pas, l'écran affiche `--` et `pas de mesure`, et la console n'écrit plus
de mesures. Boucle sans fin : Ctrl-C arrête le programme et efface l'écran.

Matériel : la carte seule, sans montage. Le même programme tourne sur toutes les révisions : les
classes `steami` choisissent les capteurs et l'écran.
  - V1a et V1b : WSEN-HIDS (température, humidité), WSEN-PADS (pression), OLED SSD1327 de 128 px ;
  - V1c : BME280 (température, humidité, pression), TFT GC9A01 de 240 px.

L'écran est créé avant les capteurs, au début du programme : l'image demande un grand bloc de
mémoire.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

import math
from time import sleep_ms

from steami import Humidity, Pressure, Screen, Temperature
from steami_screen import GRAY, GREEN, LIGHT, RED, WHITE

# --- Écran ---
ecran = Screen()
ecran.begin()  # réserve l'image en mémoire, au début du programme

# --- Capteurs ---
temperature = Temperature()
humidite = Humidity()
pression = Pressure()
for capteur in (temperature, humidite, pression):
    capteur.begin()

# --- Seuils de confort ---
TEMP_MIN, TEMP_MAX = 18.0, 26.0
HUM_MIN, HUM_MAX = 40.0, 60.0
PRES_MIN, PRES_MAX = 1000.0, 1025.0

PAUSE_MS = 1000


def verdict_confort(temp, hum, pres):
    """Rend un couple (texte, couleur) qui décrit le confort dans la pièce."""
    if TEMP_MIN <= temp <= TEMP_MAX and HUM_MIN <= hum <= HUM_MAX and PRES_MIN <= pres <= PRES_MAX:
        return 'IDEAL', GREEN
    if temp > 30 or hum > 75:
        return 'CHAUD', RED
    if temp < 15 or hum < 25:
        return 'FROID', GRAY
    if pres < PRES_MIN:
        return 'P BASSE', GRAY
    if pres > PRES_MAX:
        return 'P HAUTE', LIGHT
    return 'OK', WHITE


def dessiner(temp, hum, pres):
    """Dessine une image avec toutes les mesures et l'indice de confort."""
    texte, couleur = verdict_confort(temp, hum, pres)

    ecran.clear()
    ecran.gauge(int(temp), min_val=0, max_val=50, color=couleur)
    ecran.title('CLIMAT')
    ecran.value('{:.1f}'.format(temp), unit='C')
    ecran.subtitle(
        'H:{:.0f}%  P:{:.0f}hPa'.format(hum, pres),
        texte,
    )
    ecran.show()


def dessiner_absence():
    """Dessine une image quand un capteur ne donne pas de mesure."""
    ecran.clear()
    ecran.title('CLIMAT')
    ecran.value('--', unit='C')
    ecran.subtitle('pas de mesure')
    ecran.show()


# --- Boucle principale ---
print('Station climat démarrée')
print('Ctrl-C pour arrêter.')

try:
    while True:
        temp = temperature.read()
        hum = humidite.read()
        pres = pression.read()
        if math.isnan(temp) or math.isnan(hum) or math.isnan(pres):
            # Un capteur n'a pas répondu : la bibliothèque a écrit pourquoi, une fois.
            dessiner_absence()
        else:
            hum = max(0.0, min(100.0, hum))
            print('T:{:.1f}C  H:{:.1f}%  P:{:.0f}hPa'.format(temp, hum, pres))
            dessiner(temp, hum, pres)
        sleep_ms(PAUSE_MS)
except KeyboardInterrupt:
    print('\nStation climat arrêtée.')
finally:
    ecran.clear()
    ecran.show()
