"""Carte : ses propres drivers.

Crée soi-même les drivers du fichier du disque USB, sur le bus interne de la carte
(`Steami.i2c()`), et affiche chaque seconde le nom du fichier sur la console série (`mpremote`),
sans le modifier, sans fin (Ctrl-C pour arrêter) ; « pas encore nommé » tant qu'aucun programme
ne l'a nommé. Au démarrage, si le pont ne répond pas, écrit une seule fois
« DAPLink non détecté » et s'arrête. Ensuite, une lecture qui échoue n'écrit rien.

Matériel : pont I2C du DAPLink (0x3B) et son fichier du disque USB, sur toutes les révisions.
Aucun montage. Le bus interne est unique : le programme ne crée pas un second `I2C` sur les
mêmes broches.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep

from daplink_bridge import DaplinkBridge
from daplink_flash import DaplinkFlash
from steami import Steami

pont = DaplinkBridge(Steami.i2c())  # le bus interne de la carte
fichier = DaplinkFlash(pont)

# Un fichier jamais nommé a une zone de nom effacée : ses octets 0xFF ne sont pas du texte,
# donc get_filename() lève UnicodeError (une ValueError). Le pont a pourtant répondu.
try:
    fichier.get_filename()  # le pont répond-il ?
    detecte = True
except ValueError:
    detecte = True
except OSError:
    detecte = False
    print('DAPLink non détecté')

while detecte:
    try:
        nom, ext = fichier.get_filename()
        print('Fichier du disque USB : {}.{}'.format(nom, ext))
    except ValueError:
        print('Fichier du disque USB : pas encore nommé')
    except OSError:
        pass  # une lecture a échoué : rien n'est écrit, la suivante réessaie
    sleep(1)
