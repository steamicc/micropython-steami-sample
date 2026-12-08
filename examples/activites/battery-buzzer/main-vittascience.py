"""Activité « Consommation du buzzer », version en blocs Vittascience.

Même mesure que `main.py` : un témoin (buzzer muet), puis, pour 5 fréquences (200 à 4000 Hz)
et 3 durées de bip (200, 500 et 1000 ms), le courant moyen de la batterie et l'écart au
témoin (10 mesures, une toutes les 0,5 s, après 2 s de stabilisation). Chaque résultat reste
2 s à l'écran et part sur la console série. Un seul passage. Mesures valables sur batterie,
USB débranché. Sans jauge de batterie, le programme le dit sur la console et à l'écran, puis
attend.

Il diffère de `main.py` : le temps avance par pas de 100 ms comptés dans une variable, et le
buzzer est allumé ou éteint d'après ce compteur (au lieu de `ticks_ms()` et de `ticks_diff()`) ;
le texte des quatre lignes est écrit par le bloc « sous-titre » (une ligne par `\n`) au lieu
de `show_lines()` ; le courant change de signe en le soustrayant de la somme ; la console
écrit des nombres arrondis (`round`) au lieu de `{:.2f}` ; et il n'y a pas de `finally` : après
Ctrl-C en plein essai, le buzzer peut rester allumé.

Matériel : jauge de batterie BQ27441, buzzer et écran de la carte.

Lancer depuis le dossier du programme : `mpremote mount . run main-vittascience.py`.
"""

from steami import Screen
from steami import Battery
from steami import tone
from steami import no_tone
import utime

steami_screen = Screen()
steami_screen.begin()
steami_battery = Battery()


def attendre(pas):
    """Attend pas fois 100 ms en jouant les bips : duree ms de son, duree ms de silence."""
    global compteur, son_actif
    for pause in range(int(pas)):
        if frequence > 0:
            temps = compteur * 100
            son = temps % (2 * duree) < duree
            if son != son_actif:
                son_actif = son
                if son:
                    tone(int(frequence), int(0))
                else:
                    no_tone()
        utime.sleep_ms(100)
        compteur = compteur + 1


def mesurer_moyenne(f, d):
    """Moyenne de 10 lectures du courant, une toutes les 0,5 s, bips pendant la mesure."""
    global frequence, duree, compteur, son_actif
    frequence = f
    duree = d
    compteur = 0
    son_actif = False
    if frequence > 0:
        attendre(20)
    somme = 0
    for essai in range(10):
        somme = somme - steami_battery.current()
        attendre(5)
    frequence = 0
    no_tone()
    return somme / 10


if not steami_battery.begin():
    print('No battery gauge: ' + str(steami_battery.error()))
    steami_screen.clear()
    steami_screen.title('BATTERY')
    steami_screen.subtitle('No battery gauge' + '\n' + steami_battery.error())
    steami_screen.show()
    while True:
        utime.sleep(1)

frequence = 0
duree = 0
compteur = 0
son_actif = False


print('==== Mesure consommation buzzer ====')
temoin = mesurer_moyenne(0, 0)
print('Conso témoin (buzzer OFF): ' + str(round(temoin, 2)) + ' mA')
for f in [200, 500, 1000, 2000, 4000]:
    for d in [200, 500, 1000]:
        courant = mesurer_moyenne(f, d)
        print(
            'Freq: '
            + str(f)
            + ' Hz | Duree: '
            + str(d)
            + ' ms | Conso: '
            + str(round(courant, 2))
            + ' mA | Diff: '
            + str(round(courant - temoin, 2))
            + ' mA'
        )
        steami_screen.clear()
        steami_screen.subtitle(
            'Freq : '
            + str(f)
            + 'Hz'
            + '\n'
            + 'Duree: '
            + str(d)
            + 'ms'
            + '\n'
            + 'Conso: '
            + str(round(courant, 1))
            + 'mA'
            + '\n'
            + 'Diff : '
            + str(round(courant - temoin, 1))
            + 'mA'
        )
        steami_screen.show()
        utime.sleep(2)
        steami_screen.clear()
        steami_screen.show()
        utime.sleep(1)
print('==== Fin des mesures ====')
