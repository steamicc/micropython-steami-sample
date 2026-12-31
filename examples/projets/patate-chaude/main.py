"""Petit projet : la patate chaude.

Un jeu à partir de deux cartes, avec ce même programme sur chacune. A lance la partie. La carte qui
a la patate bipe de plus en plus vite : appuyer sur A pour la passer à une autre carte, prise au
hasard. La passer coûte une seconde, et à la dernière il est trop tard. Celle qui la tient quand le
temps est écoulé a perdu, et relance la partie avec A. Si la carte qui a la patate s'éteint ou
s'éloigne, toutes peuvent relancer.

Chaque carte annonce sans arrêt ce qu'elle sait : le numéro de la passe, la carte qui a la patate et
les secondes qui restent, par exemple « 7:BC46:12 ». Une carte qui entend un numéro plus grand que
le sien prend cette nouvelle, et la répète. Une annonce perdue n'arrête donc pas le jeu : la
suivante dit la même chose.

Pour aller plus loin : interdire de rendre la patate à celle qui vient de la donner.

Matériel : deux cartes ou plus, toutes les révisions, avec la pile radio BLE HCI Layer : écran, buzzer,
LED et bouton A.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from random import choice, randint
from time import sleep_ms, ticks_diff, ticks_ms

from steami import Buttons, Led, Radio, Screen, tone
from steami_screen import GREEN, RED, YELLOW

# L'écran d'abord : la radio réserve de la mémoire vive sur le tas.
ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()
led = Led()
radio = Radio()
radio.listen()
moi = radio.name()[-4:]

passe = 0  # numéro de la dernière passe connue
porteur = '-'  # la carte qui a la patate
reste = 0  # secondes ; 0 : le porteur a perdu


def annoncer():
    radio.advertise(value='{}:{}:{}'.format(passe, porteur, reste))


def lire(carte):
    """Ce qu'annonce une carte : (passe, porteur, reste), ou None si elle ne joue pas."""
    morceaux = str(radio.value(carte)).split(':')
    if len(morceaux) == 3 and morceaux[0].isdigit() and morceaux[2].isdigit():
        return int(morceaux[0]), morceaux[1], int(morceaux[2])
    return None


def ecouter():
    """La nouvelle la plus récente des autres cartes, ou None."""
    meilleure = (passe, porteur, reste)
    for carte in radio.devices('STeaMi-'):
        nouvelle = lire(carte)
        if nouvelle and nouvelle[0] > meilleure[0]:
            meilleure = nouvelle
    return meilleure if meilleure[0] > passe else None


def autres_joueurs():
    """La fin du nom de chaque carte qui joue."""
    return [carte[-4:] for carte in radio.devices('STeaMi-') if lire(carte)]


def donner(secondes):
    """Passe la patate à une autre carte, prise au hasard. False s'il n'y en a pas."""
    global passe, porteur, reste
    autres = autres_joueurs()
    if not autres:
        return False
    passe += 1
    porteur = choice(autres)
    reste = secondes
    print('Patate pour', porteur, 'encore', reste, 's')
    annoncer()
    return True


def afficher():
    ecran.clear()
    ecran.title(moi)
    if passe == 0:
        ecran.text('A : lancer')
        ecran.subtitle('Autres : ' + str(len(autres_joueurs())))
    elif reste == 0:
        ecran.text('Perdu !' if porteur == moi else porteur + ' a perdu', color=RED)
        ecran.subtitle('A : rejouer' if porteur == moi else '')
    elif porteur == moi:
        ecran.circle(ecran.center[0], ecran.center[1], ecran.radius // 2, YELLOW, fill=True)
        ecran.subtitle('A : passer !')
    else:
        ecran.text('Ouf...', color=GREEN)
        ecran.subtitle('Chez ' + porteur)
    ecran.show()


afficher()
print('Carte', moi)
annoncer()
derniere_seconde = dernier_bip = dernier_dessin = ticks_ms()

while True:
    maintenant = ticks_ms()
    nouvelle = ecouter()
    if nouvelle:
        passe, porteur, reste = nouvelle
        annoncer()
        derniere_seconde = maintenant
        if porteur == moi and reste:
            print('Reçue ! encore', reste, 's')
        afficher()

    je_la_tiens = porteur == moi and reste > 0
    if boutons.was_pressed('A'):
        if je_la_tiens:
            if reste > 1:
                donner(reste - 1)
        elif passe == 0 or porteur == moi or porteur not in autres_joueurs():
            donner(randint(15, 30))
        afficher()
    elif je_la_tiens:
        if ticks_diff(maintenant, derniere_seconde) >= 1000:
            derniere_seconde = maintenant
            reste -= 1
            if reste == 0:
                passe += 1  # une nouvelle à répandre : j'ai perdu
                print('Perdu !')
                annoncer()
                tone(150, 1000)
                led.off()
                afficher()
        elif ticks_diff(maintenant, dernier_bip) >= 100 + 40 * reste:
            dernier_bip = maintenant
            tone(660, 40)
            led.toggle(Led.RED)
    else:
        led.off()
        if passe == 0 and ticks_diff(maintenant, dernier_dessin) >= 1000:
            dernier_dessin = maintenant
            afficher()  # le nombre de cartes entendues change
    sleep_ms(20)
