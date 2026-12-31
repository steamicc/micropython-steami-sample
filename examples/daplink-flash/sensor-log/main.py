"""DAPLink Flash : le journal de mesures simulées, avec ses statistiques.

Écrit 200 lignes de mesures simulées (température, humidité, pression) dans le fichier
SENSORS.CSV du disque USB, puis relit le fichier et calcule le minimum, la moyenne et le maximum
de chaque colonne. Les valeurs ne viennent d'aucun capteur : un générateur pseudo-aléatoire
(congruentiel linéaire) les tire toujours dans le même ordre, donc chaque lancement écrit les
mêmes lignes, séparées par des points-virgules. L'écriture demande de l'ordre d'une minute, la
relecture quelques secondes. La console série (`mpremote`) écrit les étapes, puis le tableau :
  === Statistiques (200 lignes) ===
                 Min      Moy      Max
  Temp (°C) :     ...
  Hum (%) :       ...
  Pres (hPa) :    ...

AVERTISSEMENT : le programme renomme le fichier du disque USB en SENSORS.CSV et efface tout son
contenu avant d'écrire. Copier d'abord le fichier sur l'ordinateur s'il compte. Pour voir
SENSORS.CSV sur le lecteur STEAMI, débrancher le câble USB, et aussi la batterie si elle est
branchée, puis rebrancher.

Matériel : pont I2C du DAPLink (0x3b) sur le bus interne (`Steami.i2c()`) et sa flash externe
W25Q64, aucun montage. Toutes les révisions. Le firmware du DAPLink doit dater de mars 2026 ou
plus : avant, la relecture du fichier ne renvoie rien.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from daplink_bridge import DaplinkBridge
from daplink_flash import DaplinkFlash
from steami import Steami

# --- Configuration ---
NB_LIGNES = 200
NOM_FICHIER = 'SENSORS'
EXTENSION = 'CSV'

# --- Initialisation ---
pont = DaplinkBridge(Steami.i2c())
fichier = DaplinkFlash(pont)
print('WHO_AM_I du DAPLink Flash : 0x{:02X}'.format(pont.device_id()))

# --- Génération et écriture des mesures ---
print('Écriture de {} lignes dans {}.{} ...'.format(NB_LIGNES, NOM_FICHIER, EXTENSION))
fichier.set_filename(NOM_FICHIER, EXTENSION)
fichier.clear_flash()
sleep_ms(500)

fichier.write_line('id;temperature;humidite;pression')

# Générateur pseudo-aléatoire simple (congruentiel linéaire)
graine = 12345
for numero in range(NB_LIGNES):
    graine = (graine * 1103515245 + 12345) & 0x7FFFFFFF
    temperature = 20.0 + (graine % 1000) / 100.0
    graine = (graine * 1103515245 + 12345) & 0x7FFFFFFF
    humidite = 30.0 + (graine % 4000) / 100.0
    graine = (graine * 1103515245 + 12345) & 0x7FFFFFFF
    pression = 990.0 + (graine % 5000) / 100.0

    ligne = '{};{:.1f};{:.1f};{:.1f}'.format(numero, temperature, humidite, pression)
    fichier.write(ligne + '\n')

print('Écriture terminée.')
sleep_ms(100)

# --- Relecture et statistiques ---
print('Relecture...')
contenu = fichier.read()
lignes = contenu.decode().split('\n')

# On saute l'en-tête et les lignes vides
lignes_donnees = [ligne for ligne in lignes[1:] if ligne]
print('{} lignes de données lues.'.format(len(lignes_donnees)))

somme_temp = 0.0
somme_hum = 0.0
somme_pres = 0.0
temp_min = 999.0
temp_max = -999.0
hum_min = 999.0
hum_max = -999.0
pres_min = 9999.0
pres_max = -9999.0
nombre = 0

for ligne in lignes_donnees:
    champs = ligne.split(';')
    if len(champs) != 4:
        continue
    temperature = float(champs[1])
    humidite = float(champs[2])
    pression = float(champs[3])

    somme_temp += temperature
    somme_hum += humidite
    somme_pres += pression

    temp_min = min(temp_min, temperature)
    temp_max = max(temp_max, temperature)
    hum_min = min(hum_min, humidite)
    hum_max = max(hum_max, humidite)
    pres_min = min(pres_min, pression)
    pres_max = max(pres_max, pression)

    nombre += 1

print()
print('=== Statistiques ({} lignes) ==='.format(nombre))
print('               Min      Moy      Max')
print('Temp (°C) : {:7.1f}  {:7.1f}  {:7.1f}'.format(temp_min, somme_temp / nombre, temp_max))
print('Hum (%) :   {:7.1f}  {:7.1f}  {:7.1f}'.format(hum_min, somme_hum / nombre, hum_max))
print('Pres (hPa) :{:7.1f}  {:7.1f}  {:7.1f}'.format(pres_min, somme_pres / nombre, pres_max))
print()
print('Taille du fichier : {} octets'.format(len(contenu)))
