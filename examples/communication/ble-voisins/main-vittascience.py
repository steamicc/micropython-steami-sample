"""Communication : voisins Bluetooth, version en blocs Vittascience.

Écoute les annonces Bluetooth pendant 5 secondes, puis affiche chaque appareil trouvé, du plus
proche au plus lointain d'après la force du signal (RSSI, en dBm), avec son nom (son adresse
quand il n'en annonce pas), puis le nombre d'appareils trouvés. Le programme se termine
ensuite.

C'est le programme en blocs de la page Communication du wiki, écrit comme les blocs le
régénèrent avec les blocs Bluetooth (`steami.Radio`) ; `main.py` est la version complète
(aioble et asyncio). Il diffère de `main.py` :
  - un appareil nommé s'affiche sans son adresse, un appareil sans nom par son adresse au lieu
    de `?` ;
  - la radio garde 16 appareils au plus (les appareils sans nom sortent les premiers) : dans
    une salle pleine d'appareils, la liste est plus courte.

Matériel : aucun montage ; la pile radio BLE HCI Layer doit être installée sur la carte, sinon
la radio ne démarre pas et la liste reste vide. Même programme sur toutes les révisions.

Un RSSI proche de -40 dBm signale un appareil tout près ; vers -90 dBm, il est loin ou derrière un
obstacle.

Firmware STeaMi MicroPython v0.64.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Radio

radio = Radio()

radio.scan(5000)
appareils = radio.devices('')
for nom in appareils:
    print(str(radio.rssi(nom)) + ' dBm ' + nom)
print(str(len(appareils)) + ' appareils trouvés')
