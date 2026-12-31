"""Fiche I-Novmicro : fabriquer un minuteur électronique, version en blocs Vittascience.

D'après la fiche Fabriquer un minuteur électronique du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM, CC BY-SA 4.0.

Même programme que `main.py`, écrit comme les blocs le régénèrent : A pour 3 minutes, B pour
6 minutes, MENU pour 9 minutes, puis le temps restant, une barre qui se vide et l'alarme à zéro. Les
minutes et les secondes se calculent par une division et un reste. Le haut-parleur est coupé et
l'écran effacé à l'arrêt (Ctrl-C).

Matériel : les boutons A, B et MENU, l'écran et le haut-parleur de la carte, sur toutes les
révisions. Aucun montage.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-] quitte mpremote.
"""

from steami import Buttons
from steami import Screen
from steami import no_tone
from steami import tone
import utime

steami_screen = Screen()
steami_screen.begin()
steami_buttons = Buttons()


def afficher_menu():
    steami_screen.clear()
    steami_screen.title('Minuteur')
    steami_screen.text('Choisir :', at='CENTER')
    steami_screen.subtitle('A : 3 min', 'B : 6 min', 'MENU : 9 min')
    steami_screen.show()


def minutes_choisies(bouton):
    if bouton == 'A':
        return 3
    if bouton == 'B':
        return 6
    if bouton == 'MENU':
        return 9
    return 0


def afficher_temps(restant_ms, duree_ms):
    secondes = int((restant_ms + 999) / 1000)
    texte = '0' + str(int(secondes / 60)) + ':'
    if secondes % 60 < 10:
        texte = texte + '0'
    texte = texte + str(secondes % 60)
    steami_screen.clear()
    steami_screen.title('Minuteur')
    steami_screen.value(texte, label='Temps restant')
    steami_screen.bar(restant_ms, duree_ms)
    steami_screen.show()


def decompter(duree_ms):
    debut = utime.ticks_ms()
    restant_ms = duree_ms
    while restant_ms > 0:
        afficher_temps(restant_ms, duree_ms)
        utime.sleep_ms(100)
        restant_ms = duree_ms - utime.ticks_diff(utime.ticks_ms(), debut)


def jouer_note(frequence, duree_ms, silence_ms):
    tone(int(frequence), int(duree_ms))
    utime.sleep_ms(duree_ms + silence_ms)


def sonner_alarme():
    steami_screen.clear()
    steami_screen.title('Minuteur')
    steami_screen.value('00:00')
    steami_screen.subtitle('Temps écoulé !')
    steami_screen.show()
    for i in range(3):
        jouer_note(880, 150, 80)
        jouer_note(660, 150, 80)
        jouer_note(440, 300, 200)


try:
    while True:
        afficher_menu()
        minutes = minutes_choisies(steami_buttons.wait_for_press())
        if minutes > 0:
            decompter(minutes * 60000)
            sonner_alarme()
finally:
    no_tone()
    steami_screen.clear()
    steami_screen.show()
