"""Communication : envoyer et recevoir des mesures nommées par radio.

Le même programme se téléverse sur deux cartes STeaMi ou plus : dans le groupe 3, le bouton A
envoie la température sous le nom `temp` et le bouton B envoie l'humidité sous le nom `hum`.
À la réception, chaque carte distingue la mesure grâce à son nom et l'affiche avec son unité
sur l'écran et dans la console.

Matériel : deux cartes STeaMi ou plus, équipées de la pile radio BLE HCI Layer. Même programme
sur toutes les révisions (la couche `steami` choisit automatiquement les capteurs).

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Buttons, Humidity, Radio, Screen, Temperature

GROUPE = 3


def effacer_sous_icones():
    """Efface l'écran sauf la bande du haut (un dixième de la hauteur), où la radio dessine.

    ecran.clear() effacerait aussi l'icône de réception.
    """
    bande = ecran.height // 10
    ecran.rect(0, bande, ecran.width, ecran.height - bande, color=(0, 0, 0), fill=True)


# L'écran d'abord : la radio réserve de la mémoire vive sur le tas.
ecran = Screen()
ecran.begin()
boutons = Buttons()
capteur_temperature = Temperature()
capteur_humidite = Humidity()
radio = Radio()
radio.set_group(GROUPE)

ecran.clear()
ecran.title('Mesures radio')
ecran.subtitle(radio.name())
ecran.show()
radio.show_activity(ecran)

while True:
    if boutons.was_pressed('A'):
        t = round(capteur_temperature.read(), 1)
        print('Envoi temp =', t)
        radio.send_value('temp', t)
    if boutons.was_pressed('B'):
        h = round(capteur_humidite.read(), 1)
        print('Envoi hum =', h)
        radio.send_value('hum', h)
    recu = radio.receive()
    if recu is not None:
        _genre, nom, valeur, expediteur = recu
        if nom == 'temp':
            print(expediteur, 'temp :', valeur, '°C')
            effacer_sous_icones()
            ecran.title('Température')
            ecran.value(valeur, unit='C')
            ecran.subtitle('De ' + expediteur)
            ecran.show()
        elif nom == 'hum':
            print(expediteur, 'hum :', valeur, '%')
            effacer_sous_icones()
            ecran.title('Humidité')
            ecran.value(valeur, unit='%')
            ecran.subtitle('De ' + expediteur)
            ecran.show()
    sleep_ms(50)
