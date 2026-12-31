"""Stockage : écrire dans le fichier du disque USB.

Renomme le fichier du disque USB en TEMP.CSV et y ajoute 31 lignes : l'en-tête
`secondes;temperature`, puis une mesure de température par seconde pendant 30 secondes. Les lignes
s'ajoutent à la suite du contenu existant ; le programme se termine ensuite. Le fichier est écrit
dans la flash externe W25Q64 par le DAPLink et garde son contenu après un redémarrage.

Un seul fichier : un autre programme écrit dans ce même fichier. Pour voir les nouvelles lignes sur
le lecteur STEAMI, débrancher le câble USB, et aussi la batterie si elle est branchée, puis
rebrancher (le bouton Reset ne suffit pas). Supprimer le fichier sur le lecteur en efface le
contenu.

Matériel : pont I2C du DAPLink (0x3b) sur le bus interne (`Steami.i2c()`), aucun montage. Toutes
les révisions ; la température vient du capteur de la révision.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep

from daplink_bridge import DaplinkBridge
from daplink_flash import DaplinkFlash
from steami import Steami, Temperature

fichier = DaplinkFlash(DaplinkBridge(Steami.i2c()))
fichier.set_filename('TEMP', 'CSV')  # TEMP.CSV sur le lecteur STEAMI

temperature = Temperature()
fichier.write_line('secondes;temperature')
for seconde in range(30):
    fichier.write_line('{};{:.2f}'.format(seconde, temperature.read()))
    sleep(1)

print('30 lignes ajoutées à TEMP.CSV')
