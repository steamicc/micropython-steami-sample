"""Fiche I-Novmicro : fabriquer un minuteur électronique.

D'après la fiche Fabriquer un minuteur électronique du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM, CC BY-SA 4.0.

Minuteur à œufs. Le menu propose trois durées : A pour 3 minutes (œuf à la coque), B pour 6 minutes
(œuf mollet), MENU pour 9 minutes (œuf dur) ; les autres boutons sont ignorés. Le temps restant
s'affiche ensuite au format MM:SS, avec une barre qui se vide. À zéro, l'alarme sonne, puis le menu
revient. Le temps se calcule toujours depuis le départ : il ne dérive pas. Le haut-parleur est coupé
et l'écran effacé à l'arrêt (Ctrl-C dans la console).

Matériel : les boutons A, B et MENU, l'écran et le haut-parleur de la carte, sur toutes les
révisions. Aucun montage.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms, ticks_diff, ticks_ms

from steami import Buttons, Screen, no_tone, tone

MINUTES_COQUE = 3
MINUTES_MOLLET = 6
MINUTES_DUR = 9
PAUSE_MS = 100

ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()


def afficher_menu():
    ecran.clear()
    ecran.title('Minuteur')
    ecran.text('Choisir :', at='CENTER')
    ecran.subtitle(
        f'A : {MINUTES_COQUE} min',
        f'B : {MINUTES_MOLLET} min',
        f'MENU : {MINUTES_DUR} min',
    )
    ecran.show()


def minutes_choisies(bouton):
    if bouton == 'A':
        return MINUTES_COQUE
    if bouton == 'B':
        return MINUTES_MOLLET
    if bouton == 'MENU':
        return MINUTES_DUR
    return 0


def afficher_temps(restant_ms, duree_ms):
    # Arrondi à la seconde supérieure : 00:00 ne s'affiche qu'à la fin.
    secondes = (restant_ms + 999) // 1000
    ecran.clear()
    ecran.title('Minuteur')
    ecran.value(f'{secondes // 60:02d}:{secondes % 60:02d}', label='Temps restant')
    ecran.bar(restant_ms, duree_ms)
    ecran.show()


def decompter(duree_ms):
    debut = ticks_ms()
    restant_ms = duree_ms
    while restant_ms > 0:
        afficher_temps(restant_ms, duree_ms)
        sleep_ms(PAUSE_MS)
        restant_ms = duree_ms - ticks_diff(ticks_ms(), debut)


def jouer_note(frequence, duree_ms, silence_ms):
    tone(frequence, duree_ms)
    sleep_ms(duree_ms + silence_ms)


def sonner_alarme():
    ecran.clear()
    ecran.title('Minuteur')
    ecran.value('00:00')
    ecran.subtitle('Temps écoulé !')
    ecran.show()
    for _ in range(3):
        jouer_note(880, 150, 80)
        jouer_note(660, 150, 80)
        jouer_note(440, 300, 200)


try:
    while True:
        afficher_menu()
        minutes = minutes_choisies(boutons.wait_for_press())
        if minutes > 0:
            decompter(minutes * 60000)
            sonner_alarme()
finally:
    no_tone()
    ecran.clear()
    ecran.show()
