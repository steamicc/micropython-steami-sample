"""Activité « Consommation de l'écran », version en blocs Vittascience.

Même mesure que `main.py` : le courant moyen de la batterie (10 mesures, une par seconde,
après 2 s de stabilisation) avec l'écran vide, avec un texte, puis tout blanc. Les trois
moyennes sont écrites sur la console série, puis affichées à l'écran ; la série recommence
15 s plus tard. Mesures valables sur batterie, USB débranché. Sans jauge de batterie, le
programme le dit sur la console et à l'écran, puis attend.

Il diffère de `main.py` :
  - les cinq lignes de bilan sont écrites par le bloc « sous-titre » (une ligne par argument)
    au lieu de `show_lines()` ;
  - le courant change de signe en le soustrayant de la somme ;
  - la console écrit des nombres arrondis (`round`) au lieu de `{:.2f}` ;
  - le texte de la deuxième mesure est posé en un point fixe (`u(12)`, `u(60)`) au lieu du
    centre : il n'est pas centré sur la V1c ;
  - il n'y a pas de constante `N_MESURES`.

Matériel : jauge de batterie BQ27441 et écran de la carte.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Screen
from steami import Battery
import utime

steami_screen = Screen()
steami_screen.begin()
steami_battery = Battery()


def mesurer_moyenne():
    """Moyenne de 10 lectures du courant, une par seconde, 2 s après l'écran à mesurer."""
    utime.sleep(2)
    somme = 0
    for count in range(10):
        somme = somme - steami_battery.current()
        utime.sleep(1)
    return somme / 10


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
    print("=== Mesure de consommation d'énergie ===")
    steami_screen.clear()
    steami_screen.show()
    vide = mesurer_moyenne()
    print('1. Moyenne consommation écran vide : ' + str(round(vide, 2)) + ' mA')
    steami_screen.clear()
    steami_screen.text('Consommation:', at=(steami_screen.u(12), steami_screen.u(60)))
    steami_screen.show()
    texte = mesurer_moyenne()
    print('2. Moyenne consommation écran avec texte : ' + str(round(texte, 2)) + ' mA')
    steami_screen.clear((255, 255, 255))
    steami_screen.show()
    plein = mesurer_moyenne()
    print('3. Moyenne consommation plein écran : ' + str(round(plein, 2)) + ' mA')
    steami_screen.clear()
    steami_screen.subtitle(
        'Moyennes:',
        'pour 10 mesures',
        'Vide : ' + str(round(vide, 1)) + ' mA',
        'Texte : ' + str(round(texte, 1)) + ' mA',
        'Plein : ' + str(round(plein, 1)) + ' mA',
    )
    steami_screen.show()
    print('========================================')
    utime.sleep(15)
