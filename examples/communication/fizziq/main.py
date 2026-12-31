"""Communication : la carte et ses modules Jacdac dans FizziQ.

Affiche et enregistre dans FizziQ les mesures de la carte et des modules Jacdac branchés, sans rien
changer au programme. Relier la carte :

- par USB à FizziQ Web (https://fizziqweb.web.app, avec Chrome ou Edge) ;
- par Bluetooth à l'application FizziQ, où elle s'appelle `FizziQ Arduino -STEAMI`.

La carte envoie la distance et l'accélération cinq fois par seconde, la température, l'humidité et
la pression chaque seconde. Un module Jacdac peut être branché à tout moment. Il remplace le
capteur de la carte qui mesure la même grandeur. Avec deux modules de même grandeur, FizziQ montre
« Distance » et « Distance (1) ».

L'écran donne la liste des noms de FizziQ. Haut et bas choisissent une ligne : en dessous
s'affichent le module, son identifiant (XA37 par exemple) et sa mesure. Le bouton A fait clignoter
la LED de ce module, pour le retrouver sur la table. Un module débranché garde son nom ;
redémarrer la carte pour l'oublier. Le titre « PILOTES ? » signale un
capteur que le programme ne peut pas lire : installer les bibliothèques ci-dessous.

FizziQ choisit les noms et les unités : la lumière d'un module, en pourcentage, y est un
« Éclairement » en lux ; l'humidité du sol y est appelée « Humidité » ; un aimant, une molette, un
curseur ou un pH y sont « Analogique ».

Matériel : la carte seule, avec sa pile radio pour le Bluetooth ; en option, des modules Jacdac
des kits A et B de KittenBot ou du Climate Action Kit de Forward Education.

Bibliothèque : `jacdac`, dont les pilotes ne sont pas dans le firmware. Avec des modules Jacdac,
l'installer une fois sur la carte, et de nouveau après chaque flash du firmware (il efface
`/flash`) : `mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Sur une V1a ou une V1b, la température, l'humidité et la pression demandent deux autres pilotes :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/wsen-hids` et
`mpremote mip install github:steamicc/micropython-steami-lib/lib/wsen-pads`.

Copier les trois fichiers sur la carte (`mpremote cp main.py fizziq.py capteurs.py :`), quitter
mpremote (un seul programme à la fois peut ouvrir le port série), puis redémarrer la carte.
"""

import asyncio
from time import ticks_add, ticks_diff, ticks_ms

from steami import Buttons, Screen, Steami
from steami_screen import GRAY, GREEN, RED, WHITE

# FizziQ Web prend toute ligne qui contient « : » pour une mesure : l'enlever des messages de la
# carte, avant le premier, écrit au démarrage de l'écran.
Steami.set_logger(lambda message: print(message.replace(':', ' ')))

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

from capteurs import Capteurs  # noqa: E402
from fizziq import HUMIDITE, PRESSION, TEMPERATURE, FizziQ, nom_affiche  # noqa: E402

LENTES = (TEMPERATURE, HUMIDITE, PRESSION)  # chaque seconde ; les autres cinq fois par seconde
LIGNES = 4  # lignes de la liste visibles à la fois

fizziq = FizziQ('STEAMI')
capteurs = Capteurs()
boutons = Buttons()
choix = 0


def centrer(texte, y, couleur):
    ecran.text(texte, ((ecran.width - ecran.text_width(texte)) // 2, ecran.u(y)), couleur)


def afficher():
    ecran.clear()
    if capteurs.pilotes_absents:
        ecran.title('PILOTES ?', RED)  # un module est branché, sans la bibliothèque pour le lire
    else:
        ecran.title('FIZZIQ', GREEN if fizziq.est_connecte() else WHITE)  # vert : Bluetooth relié
    liste = capteurs.liste
    debut = max(0, min(choix - LIGNES // 2, len(liste) - LIGNES))
    for i, capteur in enumerate(liste[debut : debut + LIGNES]):
        nom = nom_affiche(capteur.grandeur, capteur.canal)
        centrer(nom, 36 + 12 * i, WHITE if debut + i == choix else GRAY)
    capteur = liste[choix]
    centrer(capteur.nom, 90, GREEN)
    if not capteurs.est_branche(capteur):
        centrer('débranché', 102, RED)
    elif capteur.valeur is None:
        centrer('---', 102, GRAY)
    else:
        centrer(f'{capteur.valeur:.0f} {capteur.unite}', 102, GREEN)
    ecran.show()


async def mesurer():
    tour = 0
    prochain = ticks_ms()
    while True:
        if tour == 0:
            capteurs.chercher()
        for capteur in capteurs.liste:
            # Une grandeur lente par tour, pour des envois Bluetooth courts.
            if capteur.grandeur not in LENTES or LENTES.index(capteur.grandeur) == tour:
                valeur = capteurs.mesurer(capteur)
                if valeur is not None:
                    fizziq.envoyer(capteur.grandeur, valeur, capteur.canal)
        fizziq.expedier()
        tour = (tour + 1) % 5
        # Viser l'heure du tour suivant : la durée des mesures ne s'ajoute pas à l'attente.
        prochain = ticks_add(prochain, 200)
        reste = ticks_diff(prochain, ticks_ms())
        if reste < -1000:
            prochain = ticks_ms()  # trop de retard : ne pas chercher à le rattraper
        await asyncio.sleep_ms(max(0, reste))


async def montrer():
    global choix
    attente = 0
    while True:
        pas = boutons.get_presses('DOWN') - boutons.get_presses('UP')
        choisi = capteurs.liste[choix]
        choix = max(0, min(choix + pas, len(capteurs.liste) - 1))
        if boutons.was_pressed('A') and choisi.module and capteurs.est_branche(choisi):
            choisi.module.identify()
        if pas or attente == 0:
            afficher()
        attente = (attente + 1) % 10
        await asyncio.sleep_ms(100)


async def main():
    await asyncio.gather(mesurer(), montrer(), fizziq.annoncer())


asyncio.run(main())
