"""Activité « Consommation du capteur de distance ».

Compare le courant moyen de la batterie capteur de distance VL53L1X arrêté (OFF) et
en mesure (ON), 10 mesures chacune, une par seconde. Affiche les deux moyennes,
l'écart et la distance lue, puis recommence. Un tour dure environ 26 s.

Matériel : jauge de batterie BQ27441, capteur de distance VL53L1X et écran de la carte.

« OFF » arrête vraiment la mesure continue du capteur (`stop_ranging()` du pilote
VL53L1X) et « ON » lit la distance à chaque mesure du courant : `read()` relance la
mesure continue si elle est arrêtée.

Mesures valables sur batterie, USB débranché : avec l'USB, la jauge voit la charge
(courant positif). Le courant est négatif en décharge, le programme change son signe
pour afficher une consommation positive.

Sans jauge de batterie (BQ27441 absente, erreur E10), le programme le dit sur la console et
à l'écran au lieu de mesurer 0 mA, puis attend sans rien faire (RESET le relance).

Firmware STeaMi MicroPython v0.63.3 ou plus récent.
"""

from time import sleep

from show_lines import show_lines
from steami import Battery, Distance, Screen, Steami

N_MESURES = 10

ecran = Screen()
ecran.begin()  # en premier : l'image prend beaucoup de mémoire
batterie = Battery()
if not batterie.begin():
    print("No battery gauge:", batterie.error())
    ecran.clear()
    ecran.title("BATTERY")
    ecran.subtitle("No battery gauge", batterie.error())
    ecran.show()
    while True:
        sleep(1)
distance = Distance()
# Le pilote du capteur, pour arrêter la mesure continue ; None sans capteur.
capteur = Steami.vl53l1x() if distance.begin() else None

dist = -1  # dernière distance lue, en mm (-1 : pas de mesure)


def mesurer_moyenne(lire_distance):
    """Moyenne de N_MESURES lectures du courant, une par seconde.

    Avec lire_distance, la distance est lue juste avant chaque lecture du courant.
    """
    global dist
    somme = 0
    for _ in range(N_MESURES):
        if lire_distance:
            dist = distance.read()  # relance la mesure continue si elle est arrêtée
        somme += -batterie.current()  # négatif en décharge : consommation positive
        sleep(1)
    return somme / N_MESURES


while True:
    # Capteur arrêté
    if capteur is not None:
        capteur.stop_ranging()
    arret = mesurer_moyenne(False)
    print("================================")
    print(f"Consommation capteur OFF: {arret:.2f} mA")

    # Capteur en mesure
    marche = mesurer_moyenne(True)
    print(f"Distance: {dist} mm, consommation capteur ON: {marche:.2f} mA")

    ecran.clear()
    show_lines(
        ecran,
        [
            "Consommation",
            "capteur VL53L1X",
            f"OFF: {arret:.1f} mA",
            f"ON : {marche:.1f} mA",
            f"Diff: {marche - arret:.1f} mA",
            "Distance:",
            f"{dist} mm",
        ],
    )
    ecran.show()

    sleep(5)  # avant la prochaine mesure
    ecran.clear()
    ecran.show()
    sleep(1)
