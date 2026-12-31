"""Activité « Consommation des LED », version en blocs Vittascience.

Même mesure que `main.py` : le courant moyen de la batterie (10 mesures, une par seconde,
après 2 s de stabilisation) LED éteintes (témoin), puis avec la LED rouge, verte, bleue, les
paires et les trois ensemble. Les 8 moyennes s'affichent à l'écran et les écarts au témoin
partent sur la console série, puis tout recommence 10 s plus tard. Mesures valables sur
batterie, USB débranché. Sans jauge de batterie, le programme le dit sur la console et à
l'écran, puis attend.

Il diffère de `main.py` :
  - `allumer()` allume ou éteint chaque LED par trois tests, sans boucle sur des couples
    (couleur, indicateur) ;
  - les huit lignes de bilan sont écrites par le bloc « sous-titre » (une ligne par argument)
    au lieu de `show_lines()` ;
  - le courant change de signe en le soustrayant de la somme ;
  - la console écrit des nombres arrondis (`round`) au lieu de `{:.2f}` ;
  - il n'y a pas de `finally` : après Ctrl-C en plein essai, une LED peut rester allumée.

Matériel : jauge de batterie BQ27441, LED RVB et écran de la carte.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-] quitte mpremote.
"""

from steami import Screen
from steami import Battery
from steami import Led
import utime

steami_screen = Screen()
steami_screen.begin()
steami_battery = Battery()
steami_led = Led()


def allumer(rouge, verte, bleue):
    """Allume ou éteint chaque LED selon son indicateur."""
    if rouge:
        steami_led.on(Led.RED)
    else:
        steami_led.off(Led.RED)
    if verte:
        steami_led.on(Led.GREEN)
    else:
        steami_led.off(Led.GREEN)
    if bleue:
        steami_led.on(Led.BLUE)
    else:
        steami_led.off(Led.BLUE)


def mesurer_moyenne():
    """Moyenne de 10 lectures du courant, une par seconde."""
    somme = 0
    for count in range(10):
        somme = somme - steami_battery.current()
        utime.sleep(1)
    return somme / 10


def mesurer_leds(rouge, verte, bleue):
    """Moyenne avec les LED choisies allumées, après 2 s de stabilisation."""
    allumer(rouge, verte, bleue)
    utime.sleep(2)
    moyenne = mesurer_moyenne()
    allumer(False, False, False)
    return moyenne


def afficher_ecart(nom, courant, temoin):
    print(
        nom
        + str(round(courant, 2))
        + ' mA soit '
        + str(round(courant - temoin, 2))
        + " mA d'écart avec témoin"
    )


if not steami_battery.begin():
    print('Pas de jauge : ' + str(steami_battery.error()))
    steami_screen.clear()
    steami_screen.title('BATTERIE')
    steami_screen.subtitle('Pas de jauge', steami_battery.error())
    steami_screen.show()
    while True:
        utime.sleep(1)
while True:
    steami_screen.clear()
    steami_screen.show()
    utime.sleep(1)
    temoin = mesurer_moyenne()
    rouge = mesurer_leds(True, False, False)
    verte = mesurer_leds(False, True, False)
    bleue = mesurer_leds(False, False, True)
    rv = mesurer_leds(True, True, False)
    rb = mesurer_leds(True, False, True)
    vb = mesurer_leds(False, True, True)
    toutes = mesurer_leds(True, True, True)
    steami_screen.clear()
    steami_screen.subtitle(
        'T : ' + str(round(temoin, 1)) + ' mA',
        'R : ' + str(round(rouge, 1)) + ' mA',
        'V : ' + str(round(verte, 1)) + ' mA',
        'B : ' + str(round(bleue, 1)) + ' mA',
        'R+V : ' + str(round(rv, 1)) + ' mA',
        'R+B : ' + str(round(rb, 1)) + ' mA',
        'V+B : ' + str(round(vb, 1)) + ' mA',
        'RVB : ' + str(round(toutes, 1)) + ' mA',
    )
    steami_screen.show()
    print('========== Résultats ==========')
    print('Témoin : ' + str(round(temoin, 2)) + ' mA')
    afficher_ecart('Rouge: ', rouge, temoin)
    afficher_ecart('Vert : ', verte, temoin)
    afficher_ecart('Bleu : ', bleue, temoin)
    afficher_ecart('Rouge + Vert: ', rv, temoin)
    afficher_ecart('Rouge + Bleu: ', rb, temoin)
    afficher_ecart('Vert + Bleu : ', vb, temoin)
    afficher_ecart('Toutes LEDs: ', toutes, temoin)
    utime.sleep(10)
