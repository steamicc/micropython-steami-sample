"""ExAO : relever la position d'un mobile au cours du temps, et sa vitesse moyenne.

Un mobile (chariot, balle qui roule, personne qui marche) se déplace en ligne droite devant la
carte. Le capteur mesure la distance qui les sépare ; le fichier donne le graphique position-temps.

Poser la carte debout, le capteur de distance vers le mobile, sans objet entre les deux. Le bouton
A lance une série de 5 secondes (`DUREE_S`) : lancer le mobile après l'appui, la main derrière la
carte. Un nouvel appui sur A arrête plus tôt et garde les mesures déjà faites.

Le résultat est la vitesse moyenne **au milieu du trajet**, en cm/s, avec le sens : « s'éloigne » ou
« s'approche ». Les premiers et les derniers 20 % du trajet ne comptent pas : le départ et l'arrêt,
souvent lents, s'y confondent avec le repos. Un arrêt au milieu, lui, compte dans la durée.
L'écran donne les deux points de la courbe qui servent au calcul, à 20 % et à 80 % du trajet : par
exemple « 420 à 780 mm » et « 1900 à 3700 ms », soit 360 mm en 1,8 s, donc 20 cm/s. Refaire le calcul
sur le graphique. La console les donne toujours.

Pour un bon résultat, faire un trajet d'au moins 30 cm, en une seconde ou plus.

Autres réponses de l'écran, sans vitesse :
- « Immobile » : du début à la fin, la distance a changé de moins de `SEUIL_MM` (5 cm) ;
- « Trop agité » : les mesures varient trop pour y voir un trajet ;
- « Aller-retour » : le mobile a fait 5 cm ou plus dans chaque sens (rebond) ;
- « Trop rapide » : le geste est trop vif, ou la distance a sauté (une main retirée de devant le
  capteur, un mur vu quand le mobile est sorti du champ) ;
- « Trop loin » : le capteur n'a pas vu le mobile pendant un moment (`TROU_MAX_MS`). Il voit ici
  jusqu'à environ 1,3 m, moins si le mobile est de côté, trop petit ou trop sombre ;
- « Série courte » : trop peu de mesures en tout, rien n'est écrit ;
- « Pas de capteur » : le capteur de distance ne répond pas, ou plus ; les points déjà relevés sont
  gardés. Si le message revient à la série suivante, redémarrer la carte.

« 12 perdues » compte les mesures manquantes, absentes du fichier, quand il y en a beaucoup.

Les mesures (environ 26 par seconde) sont gardées en mémoire, puis écrites d'un coup dans le fichier
du disque USB de la carte, POSITION.CSV, et sur la console série : `temps_ms;distance_mm`. Le temps
est lu après chaque mesure ; ne pas le supposer régulier. L'écriture prend plusieurs secondes,
pendant lesquelles A ne répond pas. `temps_ms` repart de 0 à chaque série : tracer chaque série à
part, en nuage de points.

Un fichier contient au plus 16 000 octets, soit environ 13 séries complètes. Au-delà, l'écran dit
« fichier plein » : la dernière série peut être coupée, les suivantes vont seulement sur la console.
Pour repartir d'un fichier vide, tenir le bouton B pendant le démarrage jusqu'au message
« Effacement ». La carte ne garde qu'un seul fichier, partagé avec les autres programmes : si un autre
est là, l'écran le dit (B l'efface, A continue sans fichier). Pour voir le fichier sur le lecteur
STEAMI, débrancher le câble USB, et la batterie si elle est branchée, puis rebrancher (le bouton
Reset ne suffit pas). « sans fichier » ou « incomplet » : l'écriture a échoué.

Matériel : la carte seule et un mobile. Un carton clair fixé sur le mobile, face à la carte, aide le
capteur à le voir.

Firmware STeaMi MicroPython v0.86.1 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis `import main` à l'invite.
Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from array import array
from gc import collect
from time import sleep_ms, ticks_diff, ticks_ms

from steami import Buttons, Distance, Screen

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()

from releve import Recorder  # noqa: E402

DUREE_S = 5
SEUIL_MM = 50  # en dessous, le mobile est dit immobile
BRUITS = 8  # un trajet vaut au moins 8 fois le bruit des mesures
SAUT = 2.5  # en mm par ms : plus vite que cela, la distance a sauté
POINTS_MIN = 4  # au milieu du trajet, pour donner une vitesse
TROU_MAX_MS = 300  # sans voir le mobile plus longtemps que cela : « Trop loin »
PERDUES_MAX = 10  # en % : au-delà, l'écran donne le nombre de mesures perdues
MESURES_MIN = 10
MESURES_MAX = DUREE_S * 40  # place réservée, plus que ne donne le capteur
PAUSE_MS = 10
MUET_MS = 10  # une lecture ratée plus vite que cela : le capteur ne répond pas
BLOQUE_MS = 200  # ratée après une aussi longue attente : il ne répond plus non plus

DEMARRER = 'A : démarrer'

# Réservés une fois pour toutes : une liste qui grandit finirait par manquer de mémoire.
temps = array('i', bytes(4 * MESURES_MAX))
distances = array('i', bytes(4 * MESURES_MAX))


def lisser(ds):
    """La courbe sans ses mesures fausses isolées : médiane de chaque mesure et de ses voisines."""
    n = len(ds)
    # Aux deux bouts : les cinq premières ou les cinq dernières.
    debuts = (max(0, min(i - 2, n - 5)) for i in range(n))
    return [sorted(ds[k : k + 5])[2] for k in debuts]


def analyser(ts, ds, n):
    """Rend (réponse, variation, t20, x20, t80, x80), en ms et mm ; des zéros sans vitesse."""
    ys = lisser(ds[:n])
    bruit = sum(abs(ds[i] - ys[i]) for i in range(n)) / n
    # Une mesure fausse décale encore un peu la médiane de ses voisines : l'ôter, puis recommencer.
    bons = [i for i in range(n) if abs(ds[i] - ys[i]) < SEUIL_MM]
    if len(bons) >= MESURES_MIN // 2:
        ts = [ts[i] for i in bons]
        ys = lisser([ds[i] for i in bons])

    # Le niveau de départ, celui d'arrivée, et le plus grand trajet dans chaque sens.
    depart, arrivee = ys[0], ys[-1]
    variation = arrivee - depart
    bas = haut = depart
    eloignement = approche = 0
    for y in ys:
        bas = min(bas, y)
        haut = max(haut, y)
        eloignement = max(eloignement, y - bas)
        approche = max(approche, haut - y)
    reponse = None
    if SEUIL_MM <= max(eloignement, approche) < BRUITS * bruit:
        reponse = 'Trop agité'
    elif min(eloignement, approche) >= SEUIL_MM:
        reponse = 'Aller-retour'
    elif abs(variation) < SEUIL_MM:
        reponse = 'Immobile'
    if reponse:
        return reponse, variation, 0, 0, 0, 0

    # Une main retirée, un mur derrière le mobile : un saut fausserait les niveaux et la vitesse.
    if any(abs(ys[i] - ys[i - 1]) > SAUT * (ts[i] - ts[i - 1]) for i in range(1, len(ys))):
        return 'Trop rapide', variation, 0, 0, 0, 0

    # Une hésitation ou un petit recul fait repasser la courbe au même niveau. Garder le premier
    # passage à 80 % et le dernier passage à 20 % avant lui : entre les deux, le mobile va vraiment
    # d'un niveau à l'autre, et t80 vient après t20.
    sens = 1 if variation > 0 else -1
    x20 = depart + round(0.2 * variation)
    x80 = depart + round(0.8 * variation)
    fin = 0
    while sens * (ys[fin] - x80) < 0:
        fin += 1
    debut = fin
    while sens * (ys[debut - 1] - x20) >= 0:
        debut -= 1

    def passage(i, x):
        """L'instant du passage en x, entre les mesures i - 1 et i."""
        return round(ts[i - 1] + (ts[i] - ts[i - 1]) * (x - ys[i - 1]) / (ys[i] - ys[i - 1]))

    t20, t80 = passage(debut, x20), passage(fin, x80)
    if fin - debut < POINTS_MIN or t80 <= t20:
        return 'Trop rapide', variation, 0, 0, 0, 0
    return "s'éloigne" if sens > 0 else "s'approche", variation, t20, x20, t80, x80


def afficher(valeur, *details, unite=None):
    """14 caractères au plus par ligne de détail, pour l'écran rond."""
    ecran.clear()
    petit = ecran.width < 200  # V1a, V1b
    ecran.title('Position' if petit else 'Position-temps')
    ecran.value(valeur, unit=unite, y_offset=-10 if petit else 0)
    ecran.subtitle(*details)
    ecran.show()


def mesurer():
    """Remplit les tableaux ; rend (mesures, perdues, plus long moment sans mesure en ms, muet)."""
    n = perdues = trou = muettes = 0
    distance.read()  # à jeter : elle peut dater d'avant l'appui
    debut = vue = ticks_ms()
    while n < MESURES_MAX:
        avant = ticks_ms()
        mm = distance.read()  # attend la mesure suivante
        instant = ticks_ms()
        if ticks_diff(instant, debut) >= DUREE_S * 1000:
            break
        if mm > 0:
            trou = max(trou, ticks_diff(instant, vue))
            vue = instant
            temps[n] = ticks_diff(instant, debut)
            distances[n] = mm
            n += 1
            muettes = 0
        else:
            # Sans cible, la réponse vient après l'attente d'une mesure ; sans capteur, tout de
            # suite. Une seule réponse immédiate peut être une mesure qui attendait.
            attente = ticks_diff(instant, avant)
            if attente > BLOQUE_MS:
                muettes = 3
            elif attente < MUET_MS:
                muettes += 1
            else:
                muettes = 0
                perdues += 1
            if muettes == 3:
                break
            sleep_ms(PAUSE_MS)
        if boutons.was_pressed('A'):
            break
    trou = max(trou, ticks_diff(ticks_ms(), vue))
    origine = temps[0]
    for i in range(n):  # la première mesure est à 0
        temps[i] -= origine
    return n, perdues, trou, muettes == 3


def lignes(n):
    """Les lignes du fichier, une par une, pour ne pas les garder toutes en mémoire."""
    for i in range(n):
        yield temps[i], distances[i]


def enregistrer(n):
    """Écrit la série ; rend ce qu'il faut en dire à l'écran, ou None si tout est écrit."""
    releve.retry()  # après une écriture refusée : un seul nouvel essai par série
    ecrites = releve.record_all(lignes(n), n)
    if ecrites == n:
        return None
    if releve.full:
        return 'fichier plein'
    return 'incomplet' if ecrites else 'sans fichier'


def serie():
    global rapide
    afficher('...', 'Mesure', 'A : arrêter')
    rapide = rapide or distance.set_fast()
    if not rapide:
        print('Pas de capteur')
        return afficher('--', 'Pas de capteur', DEMARRER)
    collect()  # le ménage de la mémoire avant, pour ne pas retarder une mesure
    n, perdues, trou, muet = mesurer()
    if muet or trou > TROU_MAX_MS:
        # Cible hors de portée, ou capteur en panne ? Un capteur qui répond accepte le réglage.
        rapide = distance.set_fast() and not muet
    details = []
    if n >= MESURES_MIN:
        details.append(enregistrer(n))
    if perdues * 100 > PERDUES_MAX * (n + perdues):
        details.append(f'{perdues} perdues')
    details = [detail for detail in details if detail]
    if not rapide:
        reponse = 'Pas de capteur'
    elif trou > TROU_MAX_MS:
        reponse = 'Trop loin'
    elif n < MESURES_MIN:
        reponse = 'Série courte'
    else:
        reponse, variation, t20, x20, t80, x80 = analyser(temps, distances, n)
        if t80:
            # Des millimètres par milliseconde sont des mètres par seconde.
            vitesse = f'{100 * abs(x80 - x20) / (t80 - t20):.1f}'
            print(f'Trajet : {variation} mm, {reponse}')
            print(f'À 20 % : {x20} mm à {t20} ms ; à 80 % : {x80} mm à {t80} ms')
            print('Vitesse moyenne entre ces deux points :', vitesse, 'cm/s')
            # Trois lignes au plus : les deux points laissent leur place, la console les donne.
            if len(details) < 2:
                details = [f'{x20} à {x80} mm', f'{t20} à {t80} ms'] + (details or [DEMARRER])
            return afficher(vitesse, *details, unite='cm/s ' + reponse)
    print(reponse)
    if len(details) < 2:
        details.append(DEMARRER)
    afficher('--', reponse, *details)


releve = Recorder('POSITION', 'temps_ms;distance_mm', ecran)
distance = Distance()
rapide = distance.set_fast()  # environ 26 mesures par seconde ; False si le capteur ne répond pas

boutons.was_pressed('A')  # un appui pendant le démarrage ne compte pas
afficher('--', DEMARRER)
while True:
    if boutons.was_pressed('A'):
        serie()
        boutons.was_pressed('A')  # oublie un appui pendant l'écriture
    sleep_ms(PAUSE_MS)
