"""Entrées-sorties : jouer un son (programme en blocs Vittascience).

Tant que A est appuyé, relance une note de 440 Hz de 100 ms toutes les 100 ms : le son paraît
continu et s'arrête au plus 100 ms après le relâchement. Sans fin.

Matériel : le buzzer et le bouton A de la carte. Aucun montage.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from steami import Buttons
from steami import tone
import utime

steami_buttons = Buttons()

while True:
    if steami_buttons.is_pressed('A'):
        tone(int(440), int(100))
        utime.sleep_ms(100)
