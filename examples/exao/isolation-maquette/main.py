"""ExAO : comparer des isolants : lequel garde le mieux la chaleur d'une maison miniature ?

D'après la fiche Réduire sa consommation d'énergie du projet The Dexter Lab (Wiki@LAB), CC BY-SA 4.0.

La maison est une boîte à chaussures, avec une bouteille d'eau tiède dedans. Un module Env Sensor est
dans la maison, sans toucher la bouteille ; un second, facultatif, mesure la température de la pièce.
Faire une série de 30 minutes sans isolant, puis une par isolant (ou une avec la fenêtre ouverte à la
main), toujours avec la même quantité d'eau à la même température de départ. Entre deux séries, sortir
la bouteille et laisser la boîte ouverte jusqu'à ce qu'elle revienne à la température de la pièce.

Le module mesure l'air de la maison, pas l'eau : la température monte d'abord, pendant 10 à 20 minutes
environ, puis ne baisse que très lentement. Comparer donc l'écart entre dedans et dehors au même
moment de chaque série, par exemple à 30 minutes : la maison la mieux isolée garde le plus grand écart.

L'écran montre en grand la température dedans, puis celle de dehors. A démarre une série : une mesure
tout de suite, puis une toutes les 10 secondes (PERIODE_S). L'écran indique alors l'écart entre dedans
et dehors, et la durée. Un nouvel appui sur A arrête la série ; le suivant démarre une autre série, dont
le temps repart de 0.

Quel module est dedans ? À l'arrêt, tenir un module dans la main : la température de sa place monte.
Si c'est la mauvaise, un appui bref sur B échange les deux modules (pendant une série, B ne fait rien).
Ensuite, chaque module garde sa place, même débranché puis rebranché. À chaque démarrage de la carte,
vérifier de nouveau et refaire l'échange s'il le faut. Pour remplacer un module par un autre,
redémarrer la carte.

Avec un seul module, il est dedans, et la case de dehors reste vide dans le fichier : noter la
température de la pièce avec un thermomètre, au début et à la fin de chaque série.

Chaque mesure est écrite dans le fichier du disque USB de la carte, ISOLE.CSV, et sur la console
série : `serie;temps_s;dedans_c;dehors_c` (secondes depuis le début de la série, températures en °C).
Noter à part l'isolant de chaque série. La puce de la carte ne garde qu'un seul fichier, partagé avec
les autres programmes : si un autre fichier est là, l'écran le dit (B l'efface, A continue sans
fichier). Après un redémarrage, les séries s'ajoutent à la suite, avec le numéro suivant, après une
ligne vide. Pour repartir d'un fichier vide, tenir le bouton B pendant le démarrage jusqu'au message
« Effacement ». Pour voir le fichier sur le lecteur STEAMI, débrancher le câble USB, et aussi la
batterie si elle est branchée, puis rebrancher (le bouton Reset ne suffit pas).

Le fichier est limité à 16 000 octets : cinq séries de 30 minutes avec deux modules, sept avec un seul.
Pour des séries plus longues, augmenter PERIODE_S. Quand le fichier est plein, le titre indique
« Fichier plein » : les mesures continuent sur la console seulement. Copier le fichier, puis l'effacer
avec B au démarrage. « Sans fichier » (pas de disque, écriture refusée, ou choix « sans fichier ») : les
mesures sont aussi sur la console ; après une écriture refusée, le programme essaie de nouveau à la
mesure suivante.

Module débranché : l'écran affiche « -- », et les mesures reprennent seules au rebranchement. Sans
réponse du module de dedans, le programme essaie de nouveau toutes les 2 secondes, pendant 6 secondes
environ : la ligne porte alors le temps réel de la mesure (12 au lieu de 10, par exemple). Ensuite, cette
mesure manque dans le fichier. Sans réponse de celui de dehors, seule sa case reste vide.

Matériel : la carte (toutes les révisions), un ou deux modules Env Sensor du kit Jacdac B de KittenBot,
branchés sur le connecteur Jacdac de la carte, une boîte à chaussures, une bouteille bien fermée, de
l'eau tiède et des isolants. Garder la carte hors de la boîte, et l'eau loin de la carte et des modules.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.89.2 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote. Sans ordinateur, copier le programme
sur la carte (`mpremote cp main.py releve.py :`) : il démarre alors avec elle.
"""

from time import sleep_ms, ticks_diff, ticks_ms

from steami import Buttons, Screen, Steami

ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()

from jacdac import EnvSensor  # noqa: E402
from releve import Recorder  # noqa: E402

PERIODE_S = 10  # une mesure écrite toutes les 10 secondes
AFFICHAGE_MS = 2000  # une lecture toutes les 2 secondes, et à chaque mesure prévue
ESSAIS_MS = 5000  # sans réponse à l'instant prévu : dernier essai à la lecture qui suit
PAUSE_MS = 20
SECTEURS = 63  # secteurs de 256 octets d'un fichier plein

capteurs = (EnvSensor(0), EnvSensor(1))
places = [None, None]  # les identifiants des modules de dedans et de dehors
precedentes = {}  # la dernière température rendue par chaque module, même ignorée
releve = Recorder('ISOLE', 'serie;temps_s;dedans_c;dehors_c', ecran)
page = None


def derniere_serie():
    """Le numéro de la dernière série du fichier ; 0 s'il n'y en a pas."""
    if not releve.ready:
        return 0
    try:
        flash = Steami.daplink_flash()
        dernier, vide = 0, SECTEURS  # dichotomie : le dernier secteur qui n'est pas vide
        while vide - dernier > 1:
            milieu = (dernier + vide) // 2
            if flash.read_sector(milieu)[0] == 0xFF:
                vide = milieu
            else:
                dernier = milieu
        fin = bytes(flash.read_sector(dernier)).split(b'\xff')[0]
        if dernier:
            fin = bytes(flash.read_sector(dernier - 1)) + fin
    except OSError:
        return 0
    lignes = fin.split(b'\n')[1:]  # sans la première : l'en-tête, ou une ligne coupée
    for ligne in reversed(lignes):
        cases = ligne.split(b';')
        # Autrement : ligne vide, ou coupée par une panne de courant.
        if len(cases) == 4 and cases[0].isdigit():
            return int(cases[0])
    return 0


def lire():
    """Les températures de dedans et de dehors, en °C ; None pour un module qui ne répond pas.

    Les places suivent l'identifiant des modules : après un débranchement, la bibliothèque peut
    donner à un objet `EnvSensor` le module de l'autre.
    """
    lues = {}
    for capteur in capteurs:
        temperature = capteur.temperature()
        module = capteur.device_id()
        if module is None:
            continue
        if module not in places and None in places:
            places[places.index(None)] = module
        if temperature != temperature:  # nan : pas de réponse
            continue
        # Un module qui vient de redémarrer dort encore et rend 0 : ignorer un 0 soudain. S'il est
        # vrai, la lecture suivante le confirme.
        if temperature != 0 or abs(precedentes.get(module, 99)) < 1:
            lues[module] = temperature
        precedentes[module] = temperature
    return [lues.get(module) for module in places]


def texte(temperature):
    if temperature is None:
        return '--'
    return f'{round(temperature, 1) + 0.0:.1f}'  # + 0.0 : jamais « -0.0 »


def duree(secondes):
    minutes = secondes // 60
    if not minutes:
        return f'{secondes} s'
    if minutes < 60:
        return f'{minutes} min {secondes % 60:02d} s'
    return f'{minutes // 60} h {minutes % 60:02d} min'


def afficher():
    """Redessine l'écran, seulement si quelque chose a changé (14 caractères au plus par ligne)."""
    global page
    dedans, dehors = mesures
    if releve.full:
        titre = 'Fichier plein'
    elif not releve.ready:
        titre = 'Sans fichier'
    else:
        titre = f'Série {serie}' if en_cours else 'Isolation'
    if en_cours and dedans is not None and dehors is not None:
        detail = f'Écart {texte(dedans - dehors)} °C'
    else:
        detail = f'Dehors {texte(dehors)}'
    details = [detail, duree(temps_ms // 1000) if en_cours else 'A : démarrer']
    if not en_cours and None not in places:
        details.insert(1, 'B : échanger')
    nouvelle = (titre, texte(dedans), details)
    if nouvelle == page:
        return
    page = nouvelle
    ecran.clear()
    ecran.title(titre)
    ecran.value(nouvelle[1], unit=None if dedans is None else '°C', label='Dedans')
    ecran.subtitle(*details)
    ecran.show()


serie = derniere_serie() + 1
en_cours = False
faites = 0  # mesures de la série
temps_ms = 0  # depuis le début de la série
echeance = 0
attendue = False  # la mesure prévue n'a pas encore eu de réponse, on essaie de nouveau
mesures = lire()  # la recherche des modules (0,6 s) se fait ici, avant l'appui sur A
boutons.was_pressed('A')  # un appui pendant le démarrage ne compte pas
boutons.was_pressed('B')
afficher()
avant = lecture = ticks_ms()

while True:
    maintenant = ticks_ms()
    # Additionner de petits écarts : le temps reste juste même quand ticks_ms() repart de 0.
    temps_ms += ticks_diff(maintenant, avant)
    avant = maintenant

    echange = boutons.was_pressed('B')
    if boutons.was_pressed('A'):
        en_cours = not en_cours
        if en_cours:
            if faites:
                serie += 1
            faites = temps_ms = echeance = 0
            attendue = False
        afficher()
    elif echange and not en_cours and None not in places:
        places.reverse()
        mesures.reverse()
        afficher()

    prevue = en_cours and temps_ms >= echeance
    if (prevue and not attendue) or ticks_diff(maintenant, lecture) >= AFFICHAGE_MS:
        lecture = maintenant
        mesures = lire()
        if prevue:
            attendue = mesures[0] is None and temps_ms - echeance < ESSAIS_MS
            if not attendue:
                periode_ms = PERIODE_S * 1000  # un retard ne décale pas les mesures suivantes
                echeance = (temps_ms // periode_ms + 1) * periode_ms
            if mesures[0] is not None:
                faites += 1
                if not releve.full:
                    releve.retry()  # après une écriture refusée : un nouvel essai par mesure
                dehors = '' if mesures[1] is None else texte(mesures[1])
                releve.record(serie, temps_ms // 1000, texte(mesures[0]), dehors)
        afficher()
    sleep_ms(PAUSE_MS)
