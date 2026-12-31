"""Communication : envoyer et recevoir un texte par radio.

Le même programme se téléverse sur deux cartes STeaMi ou plus : le bouton A envoie « Bonjour ! »
et le bouton B envoie « Salut ! » aux cartes du groupe 1. Chaque texte reçu s'affiche dans la
console et défile sur l'écran. Une petite icône en haut de l'écran indique chaque émission et
chaque réception.

Pour isoler plusieurs équipes dans une même salle, changer `GROUPE` (0 à 255) sur les cartes
de chaque équipe.

Un envoi bloque la carte d'environ 0,6 s (et jusqu'à 3 s si une autre carte émet juste avant) :
le programme teste `was_pressed` (le bouton a été appuyé depuis le dernier test) plutôt que
`is_pressed`.

Matériel : deux cartes STeaMi ou plus, équipées de la pile radio BLE HCI Layer. Même programme
sur toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Buttons, Radio, Screen

GROUPE = 1

# L'écran d'abord : la radio réserve de la mémoire vive sur le tas.
ecran = Screen()
ecran.begin()
boutons = Buttons()
radio = Radio()
radio.set_group(GROUPE)

ecran.clear()
ecran.title('Radio texte')
ecran.subtitle(radio.name())
ecran.show()
radio.show_activity(ecran)

while True:
    if boutons.was_pressed('A'):
        radio.send('Bonjour !')
    if boutons.was_pressed('B'):
        radio.send('Salut !')
    recu = radio.receive()
    if recu is not None:
        genre, _nom, texte, expediteur = recu
        # Genre 0 : une chaîne seule ; les valeurs nommées (genres 1 à 3) sont ignorées.
        if genre == 0:
            print(expediteur, ':', texte)
            ecran.scroll(texte)
    sleep_ms(50)
