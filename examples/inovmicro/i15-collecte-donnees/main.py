"""Fiche I-Novmicro : collecter des données avec la STeaMi.

D'après la fiche Collecter des données avec la STeaMi du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM, CC BY-SA 4.0.

Enregistre la température, la pression et l'humidité toutes les 10 secondes dans le fichier
MESURES.CSV du disque USB de la carte, une ligne par mesure. Le bouton A démarre l'enregistrement,
le met en pause et le reprend. Les nouvelles mesures s'ajoutent à la suite du fichier, même après un
redémarrage ; pour commencer une nouvelle expérience, tenir le bouton B pendant le démarrage : le
contenu du fichier est effacé. La ligne d'en-tête s'écrit quand le fichier est vide.

`temps_s` compte les secondes depuis le premier appui sur A, pauses comprises, pour une expérience
de moins de 6 jours. Sur la révision V1c, la carte chauffe : elle indique environ 4,7 °C de plus que
l'air ambiant, et donc une humidité plus basse.

Pour voir le fichier sur le lecteur STEAMI, débrancher le câble USB, et aussi la batterie si elle
est branchée, puis rebrancher (le bouton Reset ne suffit pas).

Matériel : le capteur d'environnement, l'écran, les boutons A et B et la mémoire du disque USB de la
carte, sur toutes les révisions. Aucun montage.

Firmware STeaMi MicroPython v0.71.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms, ticks_diff, ticks_ms

from steami import Buttons, Humidity, Pressure, Screen, Temperature, UsbFile

INTERVALLE_MS = 10000
PAUSE_MS = 20

ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()
thermometre = Temperature()
thermometre.begin()
barometre = Pressure()
barometre.begin()
hygrometre = Humidity()
hygrometre.begin()
fichier = UsbFile()


def afficher_message(texte, detail):
    ecran.clear()
    ecran.title('Mesures')
    ecran.value(texte)
    ecran.subtitle(detail)
    ecran.show()


def afficher_mesure(titre, temperature, pression, humidite):
    ecran.clear()
    ecran.title(titre)
    ecran.value(round(temperature, 1), unit='°C')
    ecran.subtitle(f'{pression:.1f} hPa', f'{humidite:.1f} %')
    ecran.show()


disque_pret = fichier.set_name('MESURES', 'CSV')
if disque_pret:
    if boutons.is_pressed('B'):
        afficher_message('...', 'Effacement')
        fichier.clear()
    if fichier.is_empty():
        fichier.write_line('temps_s;temperature_C;pression_hPa;humidite_pct')
    print('Prêt. Appuyer sur A pour démarrer.')
    afficher_message('A', 'pour démarrer')
else:
    print('Disque USB indisponible.')
    afficher_message('--', 'Pas de disque')

enregistrement = False
mesure_immediate = False
numero = 0
debut = ticks_ms()
derniere_mesure = debut

while disque_pret:
    if boutons.was_pressed('A'):
        enregistrement = not enregistrement
        if enregistrement:
            mesure_immediate = True
            if numero == 0:
                debut = ticks_ms()
        else:
            print('Pause.')
            afficher_message('A', 'pour reprendre')

    if enregistrement and (
        mesure_immediate or ticks_diff(ticks_ms(), derniere_mesure) >= INTERVALLE_MS
    ):
        mesure_immediate = False
        derniere_mesure = ticks_ms()
        numero += 1
        temps_s = ticks_diff(derniere_mesure, debut) // 1000
        temperature = thermometre.read()
        pression = barometre.read()
        humidite = hygrometre.read()
        ligne = f'{temps_s};{temperature:.1f};{pression:.1f};{humidite:.1f}'
        fichier.write_line(ligne)
        print(ligne)
        afficher_mesure(f'Mesure {numero}', temperature, pression, humidite)

    sleep_ms(PAUSE_MS)
