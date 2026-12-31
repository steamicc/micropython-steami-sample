"""IO : le D-PAD et les callbacks de l'expandeur.

Compte pendant 15 secondes les appuis sur la flèche UP du D-PAD de deux façons : par un
callback de l'expandeur MCP23009E (à chaque passage de UP à 0, rebonds compris) et par
`was_pressed()` de `Buttons` (avec anti-rebond). À chaque appui détecté par `Buttons`, la console
série (`mpremote`) écrit les deux compteurs :
  UP : callback 3, Buttons 1
Le nombre du callback est souvent plus grand, à cause des rebonds. Le callback est ensuite
retiré, puis le programme se termine. Si le D-PAD ne répond pas, il écrit la cause et s'arrête.

Matériel : le D-PAD (expandeur MCP23009E, `0x20`) de la carte, sur toutes les révisions. Aucun
montage.

Le callback est appelé pendant un appel des méthodes de `Buttons`, pas en dehors : le programme
appelle donc `was_pressed()` toutes les 5 ms.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms, ticks_diff, ticks_ms

from mcp23009e.const import MCP23009_BTN_UP
from steami import Buttons, Steami

boutons = Buttons()
if not boutons.begin():
    print('D-PAD absent :', boutons.error())  # un SystemExit n'afficherait rien
    raise SystemExit

appuis_callback = 0


def haut_appuye():
    # Appelé pendant un appel de boutons, à chaque passage à 0 de UP
    # (rebonds compris, sans anti-rebond).
    global appuis_callback
    appuis_callback += 1


Steami.mcp23009e().interrupt_on_falling(MCP23009_BTN_UP, haut_appuye)

print('Appuyer sur UP pendant 15 secondes')
appuis_buttons = 0
debut = ticks_ms()
while ticks_diff(ticks_ms(), debut) < 15000:
    if boutons.was_pressed('UP'):
        appuis_buttons += 1
        print('UP : callback {}, Buttons {}'.format(appuis_callback, appuis_buttons))
    sleep_ms(5)
Steami.mcp23009e().disable_interrupt(MCP23009_BTN_UP)
