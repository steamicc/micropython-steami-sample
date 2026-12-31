"""Petit projet : un métronome.

Bat la mesure. A le lance et l'arrête ; haut et bas changent le tempo de 1, droite et gauche de
10 ; B choisit 2, 3 ou 4 temps. Le premier temps de chaque mesure est plus aigu, avec la LED rouge.

Le prochain battement est calculé à partir du précédent, et non de l'heure qu'il est : le temps
passé à dessiner ne s'ajoute pas, et le tempo reste juste.

Pour aller plus loin : taper le tempo avec un bouton, en mesurant le temps entre deux appuis.

Matériel : le buzzer, la LED, l'écran et tous les boutons de la carte, sur toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms, ticks_add, ticks_diff, ticks_ms

from steami import Buttons, Led, Screen, tone
from steami_screen import RED, YELLOW

ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()
led = Led()
cx, cy = ecran.center

tempo = 100  # battements par minute
temps = 4  # temps par mesure
actif = False
numero = 0  # temps en cours, de 0 à temps - 1
prochain = ticks_ms()


def afficher():
    ecran.clear()
    ecran.title('En marche' if actif else 'Arrêt')
    ecran.value(tempo, unit='bpm')
    # Un rond par temps, le temps en cours est plein
    pas = ecran.width // 10
    for i in range(temps):
        x = cx + (2 * i - temps + 1) * pas // 2
        y = cy + ecran.height // 5
        ecran.circle(x, y, pas // 4, RED if i == 0 else YELLOW, fill=(actif and i == numero))
    ecran.subtitle('A : arrêt' if actif else 'A : départ')
    ecran.show()


afficher()
while True:
    avant = (tempo, temps, actif)
    if boutons.was_pressed('UP'):
        tempo += 1
    if boutons.was_pressed('DOWN'):
        tempo -= 1
    if boutons.was_pressed('RIGHT'):
        tempo += 10
    if boutons.was_pressed('LEFT'):
        tempo -= 10
    tempo = min(max(tempo, 40), 200)
    if boutons.was_pressed('B'):
        temps = 2 if temps == 4 else temps + 1
        numero = temps - 1  # le battement suivant sera le premier de la mesure
    if boutons.was_pressed('A'):
        actif = not actif
        numero = temps - 1
        prochain = ticks_ms()
        led.off()
        print('Tempo', tempo, 'à', temps, 'temps' if actif else 'temps : arrêt')

    if actif and ticks_diff(ticks_ms(), prochain) >= 0:
        numero = (numero + 1) % temps
        prochain = ticks_add(prochain, 60000 // tempo)
        if numero == 0:
            tone(1760, 40)
            led.on(Led.RED)
        else:
            tone(880, 40)
            led.off()
        afficher()
    elif avant != (tempo, temps, actif):
        afficher()
    sleep_ms(5)
