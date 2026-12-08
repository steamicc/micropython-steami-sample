"""Activité « Consommation des LED ».

Mesure le courant moyen de la batterie (10 mesures, une par seconde, après 2 s de
stabilisation) LED éteintes (témoin), puis avec la LED rouge, verte, bleue, les
paires et les trois ensemble. Affiche les 8 moyennes à l'écran et les écarts au
témoin sur la console série, puis recommence 10 s plus tard.

Matériel : jauge de batterie BQ27441, LED RVB et écran de la carte.

Mesures valables sur batterie, USB débranché : avec l'USB, la jauge voit la charge
(courant positif). Le courant est négatif en décharge, le programme change son signe
pour afficher une consommation positive. La jauge donne un entier en mA, moyenné sur
environ une seconde : l'écart dû à une LED reste près du bruit.

Les LED sont éteintes à la fin de chaque essai et à l'arrêt du programme.

Sans jauge de batterie (BQ27441 absente, erreur E10), le programme le dit sur la console et
à l'écran au lieu de mesurer 0 mA, puis attend sans rien faire (RESET le relance).

Firmware STeaMi MicroPython v0.63.3 ou plus récent.
"""

from time import sleep

from show_lines import show_lines
from steami import Battery, Led, Screen

N_MESURES = 10

ecran = Screen()
ecran.begin()  # en premier : l'image prend beaucoup de mémoire
batterie = Battery()
if not batterie.begin():
    print('No battery gauge:', batterie.error())
    ecran.clear()
    ecran.title('BATTERY')
    ecran.subtitle('No battery gauge', batterie.error())
    ecran.show()
    while True:
        sleep(1)
leds = Led()


def allumer(rouge, verte, bleue):
    """Allume ou éteint chaque LED selon son indicateur."""
    for couleur, allumee in ((Led.RED, rouge), (Led.GREEN, verte), (Led.BLUE, bleue)):
        if allumee:
            leds.on(couleur)
        else:
            leds.off(couleur)


def mesurer_moyenne():
    """Moyenne de N_MESURES lectures du courant, une par seconde."""
    somme = 0
    for _ in range(N_MESURES):
        somme += -batterie.current()  # négatif en décharge : consommation positive
        sleep(1)
    return somme / N_MESURES


def mesurer_leds(rouge, verte, bleue):
    """Moyenne avec les LED choisies allumées, après 2 s de stabilisation."""
    allumer(rouge, verte, bleue)
    sleep(2)  # stabilisation
    moyenne = mesurer_moyenne()
    allumer(False, False, False)
    return moyenne


def afficher_ecart(nom, courant, temoin):
    print(f"{nom}{courant:.2f} mA soit {courant - temoin:.2f} mA d'ecart avec temoin")


try:
    while True:
        ecran.clear()
        ecran.show()
        sleep(1)  # pause avant les mesures

        temoin = mesurer_moyenne()  # LED éteintes
        rouge = mesurer_leds(True, False, False)
        verte = mesurer_leds(False, True, False)
        bleue = mesurer_leds(False, False, True)
        rv = mesurer_leds(True, True, False)
        rb = mesurer_leds(True, False, True)
        vb = mesurer_leds(False, True, True)
        toutes = mesurer_leds(True, True, True)

        ecran.clear()
        show_lines(
            ecran,
            [
                f'T : {temoin:.1f} mA',
                f'R : {rouge:.1f} mA',
                f'V : {verte:.1f} mA',
                f'B : {bleue:.1f} mA',
                f'R+V : {rv:.1f} mA',
                f'R+B : {rb:.1f} mA',
                f'V+B : {vb:.1f} mA',
                f'All : {toutes:.1f} mA',
            ],
        )
        ecran.show()

        print('========== Resultats ==========')
        print(f'Temoin : {temoin:.2f} mA')
        afficher_ecart('Rouge: ', rouge, temoin)
        afficher_ecart('Vert : ', verte, temoin)
        afficher_ecart('Bleu : ', bleue, temoin)
        afficher_ecart('Rouge + Vert: ', rv, temoin)
        afficher_ecart('Rouge + Bleu: ', rb, temoin)
        afficher_ecart('Vert + Bleu : ', vb, temoin)
        afficher_ecart('Toutes LEDs: ', toutes, temoin)

        sleep(10)  # avant de relancer les mesures
finally:
    allumer(False, False, False)
