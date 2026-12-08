"""Activité « Consommation du buzzer ».

Mesure un témoin (buzzer muet), puis, pour 5 fréquences (200 à 4000 Hz) et 3 durées
(200, 500 et 1000 ms), le courant moyen de la batterie et l'écart au témoin
(10 mesures, une toutes les 0,5 s, après 2 s de stabilisation). Chaque résultat
reste 2 s à l'écran et part sur la console série. Un seul passage : environ 2 min 45.

Matériel : jauge de batterie BQ27441, buzzer et écran de la carte.

Pendant tout un essai, le buzzer joue des bips de la durée choisie, séparés d'autant
de silence. `steami.tone()` joue le son avec un timer matériel et ne bloque pas : le
programme mesure pendant que le son joue, stabilisation comprise, jusqu'à `no_tone()`.

Mesures valables sur batterie, USB débranché : avec l'USB, la jauge voit la charge
(courant positif). Le courant est négatif en décharge, le programme change son signe
pour afficher une consommation positive.

Sans jauge de batterie (BQ27441 absente, erreur E10), le programme le dit sur la console et
à l'écran au lieu de mesurer 0 mA, puis attend sans rien faire (RESET le relance).

Firmware STeaMi MicroPython v0.63.3 ou plus récent.
"""

from time import sleep, sleep_ms, ticks_diff, ticks_ms

from show_lines import show_lines
from steami import Battery, Screen, no_tone, tone

N_MESURES = 10
FREQUENCES = (200, 500, 1000, 2000, 4000)  # Hz
DUREES = (200, 500, 1000)  # ms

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

frequence = 0  # 0 : buzzer muet
duree = 0  # durée d'un bip, en ms
debut_bips = 0
son_actif = False


def attendre(ms):
    """Attend ms millisecondes en jouant les bips : duree ms de son, duree ms de silence."""
    global son_actif
    debut = ticks_ms()
    while ticks_diff(ticks_ms(), debut) < ms:
        if frequence > 0:
            son = ticks_diff(ticks_ms(), debut_bips) % (2 * duree) < duree
            if son != son_actif:
                son_actif = son
                if son:
                    tone(frequence)  # ne bloque pas : un timer joue le son
                else:
                    no_tone()
        sleep_ms(1)


def mesurer_moyenne(f, d):
    """Moyenne de N_MESURES lectures du courant, une toutes les 0,5 s.

    Avec une fréquence, les bips commencent avant les 2 s de stabilisation et
    s'arrêtent à la fin.
    """
    global frequence, duree, debut_bips, son_actif
    frequence = f
    duree = d
    if frequence > 0:
        debut_bips = ticks_ms()
        son_actif = False
        attendre(2000)  # stabilisation
    somme = 0
    for _ in range(N_MESURES):
        somme += -batterie.current()  # négatif en décharge : consommation positive
        attendre(500)
    frequence = 0
    no_tone()
    return somme / N_MESURES


try:
    print('==== Mesure consommation buzzer ====')
    temoin = mesurer_moyenne(0, 0)  # buzzer muet
    print(f'Conso témoin (buzzer OFF): {temoin:.2f} mA')

    for f in FREQUENCES:
        for d in DUREES:
            courant = mesurer_moyenne(f, d)
            print(
                f'Freq: {f} Hz | Duree: {d} ms | Conso: {courant:.2f} mA'
                f' | Diff: {courant - temoin:.2f} mA'
            )

            ecran.clear()
            show_lines(
                ecran,
                [
                    f'Freq : {f}Hz',
                    f'Duree: {d}ms',
                    f'Conso: {courant:.1f}mA',
                    f'Diff : {courant - temoin:.1f}mA',
                ],
            )
            ecran.show()
            sleep(2)

            ecran.clear()  # écran vide avant l'essai suivant
            ecran.show()
            sleep(1)

    print('==== Fin des mesures ====')
finally:
    no_tone()
