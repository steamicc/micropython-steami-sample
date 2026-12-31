"""Petit projet : un visage pour le confort.

La carte mesure la température et l'humidité de la pièce, et un visage dit comment on s'y sent. Les
règles, dans cet ordre :
  CHAUD     en colère  plus de 30 °C
  FROID     triste     moins de 15 °C
  HUMIDE    en colère  plus de 75 % d'humidité
  SEC       triste     moins de 25 % d'humidité
  IDEAL     content    de 18 à 26 °C et de 40 à 60 % d'humidité
  CORRECT   neutre     tout le reste
Sous le visage, la température et l'humidité. La console les écrit aussi, une ligne par seconde :
  temp: 21.8 hum: 47 IDEAL

La carte chauffe : son capteur indique plus que l'air. Le programme retire `ECART` degrés. Il augmente
aussi l'humidité de 7 % par degré retiré, car le même air paraît plus sec quand il est réchauffé.
4,7 °C est un ordre de grandeur mesuré sur V1c, carte allumée depuis une dizaine de minutes ; juste
après l'allumage, la température affichée est donc trop basse. Pour régler `ECART`, comparer avec un
thermomètre posé à côté. Mettre 0 si l'étalonnage de température de la carte a été enregistré : il
corrige déjà la mesure.

Pour aller plus loin : allumer la LED de la couleur du visage, ou jouer une note quand il change.

Matériel : les capteurs de température et d'humidité et l'écran de la carte, sur toutes les
révisions. Sur V1a et V1b, l'écart n'a pas été mesuré, et le pilote du capteur s'installe une fois,
puis après chaque flash du firmware :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/wsen-hids`.

Firmware STeaMi MicroPython v0.89.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from math import isnan
from time import sleep_ms

from steami import Humidity, Screen, Temperature
from steami_screen import BLUE, GREEN, LIGHT, RED, YELLOW

ECART = 4.7  # °C que la carte indique en trop

ecran = Screen()
ecran.begin()
thermometre = Temperature()
thermometre.begin()
thermometre.set_offset(-ECART)
hygrometre = Humidity()
hygrometre.begin()


def afficher(mot, visage, couleur):
    print('temp:', round(temperature, 1), 'hum:', round(humidite), mot)
    ecran.clear()
    ecran.title(mot, color=couleur)
    ecran.face(visage, compact=True, color=couleur)
    ecran.subtitle(str(round(temperature, 1)) + ' C ' + str(round(humidite)) + ' %', color=LIGHT)
    ecran.show()


def afficher_panne():
    print('Le capteur ne répond pas')
    ecran.clear()
    ecran.text('Pas de mesure')
    ecran.show()


while True:
    temperature = thermometre.read()
    # Réchauffé d'un degré, l'air paraît 7 % plus sec
    humidite = hygrometre.read() * (1 + 0.07 * ECART)
    if isnan(temperature) or isnan(humidite):
        afficher_panne()
    else:
        humidite = min(humidite, 100)
        if temperature > 30:
            afficher('CHAUD', 'angry', RED)
        elif temperature < 15:
            afficher('FROID', 'sad', BLUE)
        elif humidite > 75:
            afficher('HUMIDE', 'angry', RED)
        elif humidite < 25:
            afficher('SEC', 'sad', BLUE)
        elif 18 <= temperature <= 26 and 40 <= humidite <= 60:
            afficher('IDEAL', 'happy', GREEN)
        else:
            afficher('CORRECT', 'neutral', YELLOW)
    sleep_ms(1000)
