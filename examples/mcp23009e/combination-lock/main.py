"""D-PAD : la serrure à combinaison.

Il faut saisir la séquence secrète UP, UP, DOWN, LEFT, RIGHT avec le D-PAD pour ouvrir la
serrure. Chaque saisie est comptée au relâchement du bouton, et la console série (`mpremote`)
écrit la saisie en cours :
  Saisie : UP-UP-DOWN
Un bouton faux écrit `FAUX` et la saisie repart de zéro ; la séquence complète écrit `OUVERT`
et la serrure attend une nouvelle saisie. Boucle sans fin (Ctrl-C pour arrêter).

Matériel : le D-PAD de la carte (expandeur MCP23009E sur le bus I2C interne, `0x20`), sur toutes
les révisions. Aucun montage. Si l'expandeur ne répond pas, le programme l'écrit et s'arrête.

`Buttons` lit le D-PAD de la couche steami, avec un anti-rebond de 20 ms.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Buttons

NOMS = ('UP', 'DOWN', 'LEFT', 'RIGHT')
SECRET = ['UP', 'UP', 'DOWN', 'LEFT', 'RIGHT']

boutons = Buttons()
if not boutons.begin():
    print('D-PAD absent :', boutons.error())  # un SystemExit n'afficherait rien
    raise SystemExit


def attendre_relachement():
    while True:
        if not any(boutons.is_pressed(nom) for nom in NOMS):
            return
        sleep_ms(20)


def attendre_bouton():
    # Rend le nom du bouton, une fois relâché.
    attendre_relachement()
    while True:
        for nom in NOMS:
            if boutons.is_pressed(nom):
                while boutons.is_pressed(nom):
                    sleep_ms(20)
                return nom
        sleep_ms(20)


print('=================================')
print('Serrure à combinaison')
print('=================================\n')
print('Saisir la séquence secrète du D-PAD.\n')

saisie = []

while True:
    bouton = attendre_bouton()
    saisie.append(bouton)

    print('Saisie :', '-'.join(saisie))

    if saisie != SECRET[: len(saisie)]:
        print('FAUX')
        saisie = []
        print()
        continue

    if len(saisie) == len(SECRET):
        print('OUVERT')
        saisie = []
        print()
