"""D-PAD : le scan des deux bus I2C.

Cherche l'expandeur MCP23009E et les autres composants qui répondent. Le programme remet
d'abord l'expandeur à zéro (`RST_EXPANDER` à 0 pendant une seconde), puis scanne toutes les
adresses sur 7 bits de `0x08` à `0x77` sur :
  - le bus interne, `Steami.i2c()` (SDA PB9, SCL PB8), où sont l'expandeur et les autres
    composants de la carte ;
  - le bus externe, `I2C("I2CEXT")` (SDA PC1, SCL PC0), les broches I2C du connecteur.
Chaque adresse qui répond est écrite sur la console série (`mpremote`) en hexadécimal et en
décimal. `0x20`, `MCP23009_I2C_ADDR`, est signalée comme l'adresse par défaut du MCP23009E,
et le reste de `0x20` à `0x27` comme un MCP23xxx possible. Le programme se termine après le scan.

Matériel : la carte seule, sur toutes les révisions. Un module branché sur le connecteur I2C
apparaît sur le bus externe. Le scan des deux bus et la remise à zéro de l'expandeur n'ont pas
d'équivalent dans la couche steami : le programme garde `machine.Pin` et `machine.I2C` pour cela.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep

from machine import I2C, Pin
from mcp23009e.const import MCP23009_I2C_ADDR
from steami import Steami

# Maintient l'expandeur à zéro pendant une seconde, puis le relâche.
reset = Pin('RST_EXPANDER')
reset.init(Pin.OUT)
reset.value(0)
sleep(1)
reset.value(1)


print('=' * 60)
print('Scanner I2C - recherche de composants')
print('=' * 60)
print()

# (nom, nom du bus, broches) des deux bus de la carte
bus = [
    ('interne', 'I2CINT', 'SDA=PB9 SCL=PB8'),
    ('externe', 'I2CEXT', 'SDA=PC1 SCL=PC0'),
]

for nom, id_bus, broches in bus:
    try:
        print(f'Scan du bus I2C {nom}...')
        i2c = Steami.i2c() if id_bus == 'I2CINT' else I2C(id_bus)

        print(f'  Configuration : {broches}')

        # Scanne toutes les adresses de 0x08 à 0x77
        composants = i2c.scan()

        if composants:
            print(f'  ✓ {len(composants)} composant(s) trouvé(s) :')
            for adresse in composants:
                print(f'    - 0x{adresse:02X} (décimal : {adresse})')

                if adresse == MCP23009_I2C_ADDR:
                    print('      → Peut être le MCP23009E (adresse par défaut)')
                elif adresse in range(0x20, 0x28):
                    print('      → Peut être un MCP23xxx')
        else:
            print(f'  ✗ Aucun composant trouvé sur le bus {nom}')

        print()

    except Exception as e:
        print(f'  ✗ Erreur pendant le scan du bus {nom} : {e}')
        print()

print('=' * 60)
print('Scan terminé !')
print()
print('Remarques :')
print("  - L'adresse par défaut du MCP23009E est 0x20 (décimal 32)")
print('  - Les MCP23xxx standard utilisent 0x20 à 0x27')
print("  - Vérifier l'adresse sur le schéma de la carte")
print('=' * 60)
