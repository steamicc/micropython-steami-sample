"""Activité « Démo » : un menu qui fait le tour de la carte.

A et B parcourent le menu, MENU entre dans un sous-menu ; dans un sous-menu, MENU choisit
l'élément, QUITTER (ou MENU dans les démos) revient au menu. Les textes de l'écran et de la
console série (`mpremote`) sont en français.

  LED       allume ou éteint la LED rouge, bleue ou verte (led.py)
  BOUTONS   affiche le bouton appuyé en direct (button.py)
  BUZZER    joue une mélodie (JOYEUX, TRISTE, ÉPIQUE, PIRATES, OCÉAN) avec un anneau de
            progression autour de l'écran (buzzer.py)
  CAPTEURS  température, humidité, distance et lumière en direct (sensors.py)
  GESTES    geste de la main vu par l'APDS-9960 (gesture.py)
  ÉCRAN     démos graphiques TEXTE, GRIS, ANIM (cube 3D) et STEAMI (visage) (screen.py)
  BLE       RECEVOIR : cherche les appareils BLE proches et les montre un par un ; ÉMETTRE :
            chaque carte annonce sa distance et affiche celles des autres cartes STeaMi
            (ble.py et advertizing.py)

Les fichiers du dossier vont tous sur la carte : pins.py (écran, boutons, capteurs et aides
communes, comme pins.cpp en Arduino), led.py, button.py, buzzer.py, sensors.py, gesture.py,
screen.py, ble.py et advertizing.py.

Matériel : carte STeaMi seule (écran, boutons, LED, haut-parleur, capteurs, radio BLE) ; la
partie BLE ÉMETTRE demande 2 cartes. Écran : SSD1327 128x128 sur V1a et V1b, GC9A01 rond
240x240 sur V1c. Sur une V1c, le capteur de lumière et de gestes (APDS-9960) manque :
CAPTEURS affiche « Lum: 0 » et GESTES affiche « Pas de capteur ».

Lancer depuis le dossier : `mpremote soft-reset mount . repl`, puis `import main` à l'invite.
Ctrl-C arrête le programme, Ctrl-] quitte mpremote.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.
"""

import asyncio

# pins en premier : il crée l'écran avant les gros imports (BLE, aioble).
from pins import afficher_menu, attendre_bouton, boucler
from ble import menu_ble
from button import menu_boutons
from buzzer import menu_buzzer
from gesture import menu_gestes
from led import menu_led
from screen import menu_ecran
from sensors import menu_capteurs

MENU = ['LED', 'BOUTONS', 'BUZZER', 'CAPTEURS', 'GESTES', 'ÉCRAN', 'BLE']
SOUS_MENUS = (
    menu_led,
    menu_boutons,
    menu_buzzer,
    menu_capteurs,
    menu_gestes,
    menu_ecran,
    menu_ble,
)


async def menu_principal():
    index = 0

    while True:
        afficher_menu('MENU', MENU, index)
        print(f'> {MENU[index]}')

        bouton = await attendre_bouton()

        if bouton == 'A':
            index -= 1
        elif bouton == 'B':
            index += 1
        elif bouton == 'MENU':
            await SOUS_MENUS[index]()
            print('--- MENU PRINCIPAL ---')

        index = boucler(index, len(MENU))


asyncio.run(menu_principal())
