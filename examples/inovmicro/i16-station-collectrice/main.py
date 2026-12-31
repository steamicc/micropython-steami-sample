"""I-Novmicro i16 : station météo à plusieurs cartes, carte collectrice.

La carte écoute le groupe 1. Elle reconnaît chaque mesure à son nom (`temp`, `hum` ou `pres`), garde
la dernière valeur de chacune et redessine l'écran : la température en grand, puis la pression et
l'humidité. Deux tirets remplacent une mesure qui n'est pas encore arrivée.

Les cartes émettrices ont le programme `i16-station-emettrice`.

Matériel : deux à quatre cartes STeaMi équipées de la pile radio BLE HCI Layer : une collectrice et
une à trois émettrices. Toutes les révisions de la carte.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Radio, Screen

GROUPE = 1

temperature = '--'
humidite = '--'
pression = '--'


def afficher():
    """Redessine l'écran avec la dernière valeur de chaque mesure."""
    ecran.clear()
    ecran.title('Station')
    ecran.value(temperature, unit='°C')
    ecran.subtitle(f'{pression} hPa', f'{humidite} %')
    ecran.show()


# L'écran d'abord : la radio réserve de la mémoire vive sur le tas.
ecran = Screen()
ecran.begin()
radio = Radio()
radio.set_group(GROUPE)
afficher()

while True:
    recu = radio.receive()
    if recu is not None:
        _genre, nom, valeur, expediteur = recu
        if nom == 'temp':
            temperature = valeur
        elif nom == 'hum':
            humidite = valeur
        elif nom == 'pres':
            pression = valeur
        print(expediteur, ':', nom, '=', valeur)
        afficher()
    sleep_ms(50)
