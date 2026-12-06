"""Activité « Consommation de l'écran ».

Mesure le courant moyen de la batterie avec l'écran vide (noir), avec un texte
centré, puis tout blanc (10 mesures chacune, une par seconde, après 2 s de
stabilisation). Affiche les trois moyennes, puis recommence 15 s plus tard.

Matériel : jauge de batterie BQ27441 et écran de la carte.

L'écran reste allumé dans les trois cas. Sur l'écran OLED (V1a, V1b), un pixel noir
est éteint : l'écart entre vide et blanc est net. Sur l'écran rond rétroéclairé
(V1c), la couleur change peu la consommation.

Mesures valables sur batterie, USB débranché : avec l'USB, la jauge voit la charge
(courant positif). Le courant est négatif en décharge, le programme change son signe
pour afficher une consommation positive.

Sans jauge de batterie (BQ27441 absente, erreur E10), le programme le dit sur la console et
à l'écran au lieu de mesurer 0 mA, puis attend sans rien faire (RESET le relance).

Firmware STeaMi MicroPython v0.63.3 ou plus récent.
"""

from time import sleep

from show_lines import show_lines
from steami import Battery, Screen
from steami_screen import WHITE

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


def mesurer_moyenne():
    """Moyenne de N_MESURES lectures du courant, une par seconde, 2 s après avoir
    dessiné l'écran à mesurer."""
    sleep(2)  # stabilisation
    somme = 0
    for _ in range(N_MESURES):
        somme += -batterie.current()  # négatif en décharge : consommation positive
        sleep(1)
    return somme / N_MESURES


while True:
    ecran.clear()
    ecran.show()
    print("=== Mesure de consommation d'energie ===")

    # 1. Écran vide : allumé, aucun pixel dessiné
    ecran.clear()
    ecran.show()
    vide = mesurer_moyenne()
    print(f"1. Moyenne consommation ecran vide : {vide:.2f} mA")

    # 2. Écran avec un texte
    ecran.clear()
    ecran.text("Consommation:", "CENTER")
    ecran.show()
    texte = mesurer_moyenne()
    print(f"2. Moyenne consommation ecran avec texte : {texte:.2f} mA")

    # 3. Écran plein : tous les pixels en blanc
    ecran.clear(WHITE)
    ecran.show()
    plein = mesurer_moyenne()
    print(f"3. Moyenne consommation plein ecran : {plein:.2f} mA")

    ecran.clear()
    show_lines(
        ecran,
        [
            "Moyennes:",
            f"pour {N_MESURES} mesures",
            f"Off : {vide:.1f} mA",
            f"Texte : {texte:.1f} mA",
            f"Full : {plein:.1f} mA",
        ],
        gap=6,
    )
    ecran.show()

    print("========================================")
    sleep(15)  # avant une nouvelle série de mesures
