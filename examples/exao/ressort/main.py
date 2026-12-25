"""ExAO : mesurer la période des oscillations d'une masse accrochée à un ressort.

La masse monte et descend devant le capteur de distance de la carte. L'écran donne à la fin la
période : la durée d'un aller-retour.

Montage : fixer le ressort à un support, la masse en bas. Placer la carte à plat de 10 cm à 1 m
au-dessous, capteur vers le haut (la protéger d'une chute), ou au-dessus, capteur vers le bas. Un
carton clair et léger fixé à la masse, face à la carte, aide le capteur à la voir.

Écarter la masse vers le bas de 3 cm ou plus et la tenir, appuyer sur A, puis la lâcher aussitôt,
sans la pousser de côté (à deux si besoin). La mesure dure 10 secondes (`DUREE_S`) ; A l'arrête plus
tôt. Lâcher raté ou masse rattrapée : la période peut être fausse, appuyer sur A et refaire. Faire
plusieurs séries : les chiffres qui changent ne sont pas sûrs.

Calcul : le programme repère les passages de la masse à sa distance moyenne, toujours dans le même
sens, et divise la durée du premier au dernier par le nombre de périodes. Il garde la plus longue
suite régulière, de 3 périodes au moins, et convient à des périodes de 0,3 à 2 secondes.

À calculer : la raideur, k = 4π²m / T², avec m en kilogrammes (tout ce qui
est accroché), T en secondes et k en newtons par mètre.

Les mesures vont dans le fichier RESSORT.CSV du disque USB de la carte et sur la console série :
`temps_ms;distance_mm`. Le temps repart de 0 à chaque série ; 3 séries complètes tiennent dans le
fichier. La carte ne garde qu'un seul fichier : si celui d'un autre programme est là, B l'efface, A
continue sans fichier. Tenir B au démarrage jusqu'au message « Effacement » pour repartir de zéro.
Pour voir le fichier sur le lecteur STEAMI, débrancher le câble USB et la batterie, puis rebrancher.

Matériel : un ressort, un support, des masses, une balance, un carton clair.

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

DUREE_S = 10
PERIODES_MIN = 3
AMPLITUDE_MIN_MM = 15  # en dessous, le bruit du capteur ressemblerait à une oscillation
HYSTERESIS_MM = 5  # un passage ne compte que si la masse s'écarte d'au moins cela...
HYSTERESIS = 0.15  # ... et de cette part de l'amplitude, des deux côtés de la moyenne
IRREGULIER = 1.5  # rapport entre deux durées : au-delà, un passage a été manqué
ECART_MAX = 0.08  # écart à la médiane : au-delà, la première ou la dernière période est retirée
TROU_MAX_MS = 200  # sans voir la masse plus longtemps que cela, la suite des passages est coupée
PERDUES_MAX = 10  # en % : au-delà, l'écran donne le nombre de mesures perdues
MESURES_MIN = 10
MESURES_MAX = DUREE_S * 40  # place réservée, plus que ne donne le capteur
ECART_MIN_MS = 30  # le capteur ne répond jamais aussi vite deux fois de suite, sauf en erreur
ATTENTE_MAX_MS = 1000  # ni aussi tard, sauf s'il ne mesure plus
PAUSE_MS = 10

DEMARRER = 'A : démarrer'

# Réservés une fois pour toutes : une liste qui grandit finirait par manquer de mémoire.
temps = array('i', bytes(4 * MESURES_MAX))
distances = array('i', bytes(4 * MESURES_MAX))


def lisser(valeurs, i):
    """Médiane de la valeur i et de ses deux voisines : une mesure fausse isolée disparaît."""
    return sorted(valeurs[i - 1 : i + 2])[1]


def moyenne(ts, ds, n, debut, fin):
    """(instant moyen, distance moyenne) des mesures faites entre deux instants, en ms, ou None."""
    nombre = somme_t = somme_d = 0
    for i in range(1, n - 1):
        if debut <= ts[i] <= fin:
            nombre += 1
            somme_t += ts[i]
            somme_d += lisser(ds, i)
    return (somme_t / nombre, somme_d / nombre) if nombre else None


def compter(ts, ds, n, milieu, niveau, pente):
    """Rend les instants des passages, en ms, de la plus longue suite régulière.

    La moyenne est la droite qui vaut `niveau` à l'instant `milieu`.
    """

    def ecart(i):
        return lisser(ds, i) - niveau - pente * (ts[i] - milieu)

    amplitude = (max(map(ecart, range(1, n - 1))) - min(map(ecart, range(1, n - 1)))) / 2
    if amplitude < AMPLITUDE_MIN_MM:
        return []
    seuil = max(HYSTERESIS_MM, HYSTERESIS * amplitude)
    suite = meilleure = []
    courte = None  # la plus courte durée entre deux passages
    instant = None  # passage vu, pas encore confirmé
    arme = True  # la masse est allée assez loin de l'autre côté depuis le passage précédent
    avant = ecart(1)
    for i in range(2, n - 1):
        e = ecart(i)
        if ts[i] - ts[i - 1] > TROU_MAX_MS:
            suite = []
            instant = None
            arme = False
        if e <= -seuil:
            arme = True
            instant = None
        elif arme and instant is None and avant < 0 <= e:
            instant = ts[i - 1] + (ts[i] - ts[i - 1]) * -avant / (e - avant)
        avant = e
        if instant is None or e < seuil:
            continue
        # Passage confirmé.
        if suite:
            duree = instant - suite[-1]
            courte = min(courte or duree, duree)
            if len(suite) > 1:
                reference = suite[1] - suite[0]
                if not reference / IRREGULIER < duree < reference * IRREGULIER:
                    suite = suite[-1:]
        suite.append(instant)
        if len(suite) > len(meilleure):
            meilleure = suite
        instant = None
        arme = False
    nombre = len(meilleure) - 1
    if nombre < 1 or (meilleure[-1] - meilleure[0]) / nombre > courte * IRREGULIER:
        return []  # la meilleure suite elle-même manque des passages
    return ebouter(meilleure)


def ebouter(suite):
    """Retire aux deux bouts les périodes différentes des autres : la masse tirée à la main."""
    durees = sorted(b - a for a, b in zip(suite, suite[1:]))
    mediane = durees[len(durees) // 2]
    while abs(suite[1] - suite[0] - mediane) > ECART_MAX * mediane:
        suite.pop(0)
    while abs(suite[-1] - suite[-2] - mediane) > ECART_MAX * mediane:
        suite.pop()
    return suite


def palier(ts, ds, n, debut, duree):
    """(instant, distance) du milieu des oscillations, sur une période et demie, ou None.

    Deux périodes entières décalées de moitié : l'effet de l'amortissement s'annule presque.
    """
    a = moyenne(ts, ds, n, debut, debut + duree)
    b = moyenne(ts, ds, n, debut + duree / 2, debut + duree * 1.5)
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) if a and b else None


def periode(ts, ds, n):
    """Rend (période en ms, nombre de périodes) pour les n premières mesures ; (None, 0) sans période sûre."""
    if n < MESURES_MIN:
        return None, 0
    niveau = moyenne(ts, ds, n, 0, ts[n - 1])
    pente = 0
    for _ in range(3):  # d'abord sans dérive, puis deux fois avec la dérive trouvée
        suite = compter(ts, ds, n, *niveau, pente)
        nombre = len(suite) - 1
        if nombre < PERIODES_MIN:
            return None, 0  # même après coup : du bruit, plutôt que des oscillations
        duree = (suite[-1] - suite[0]) / nombre
        # La dérive, dans cette suite seulement : ailleurs, la masse est peut-être tenue à la main.
        niveau = palier(ts, ds, n, suite[0], duree)
        apres = palier(ts, ds, n, suite[-1] - duree * 1.5, duree)
        if niveau is None or apres is None:
            break
        pente = (apres[1] - niveau[1]) / (apres[0] - niveau[0])
    return duree, nombre


def afficher(valeur, *details, unite=None):
    """14 caractères au plus par ligne de détail, pour l'écran rond."""
    ecran.clear()
    ecran.title('Ressort')
    ecran.value(valeur, unit=unite)
    ecran.subtitle(*details)
    ecran.show()


def mesurer():
    """Remplit les tableaux ; rend (mesures, perdues, plus long moment sans mesure en ms, muet)."""
    n = perdues = trou = 0
    muet = False
    distance.read()  # à jeter : elle peut dater d'avant l'appui
    # Instants de la dernière mesure, de la dernière perdue comptée, du dernier signe du capteur.
    debut = vue = comptee = signe = precedent = ticks_ms()
    while n < MESURES_MAX:
        mm = distance.read()  # attend la mesure suivante
        instant = ticks_ms()
        attente = ticks_diff(instant, precedent)
        precedent = instant
        muet = mm <= 0 and attente > ATTENTE_MAX_MS
        if muet or ticks_diff(instant, debut) >= DUREE_S * 1000:
            break
        if mm > 0:
            trou = max(trou, ticks_diff(instant, vue))
            vue = comptee = signe = instant
            temps[n] = ticks_diff(instant, debut)
            distances[n] = mm
            n += 1
        else:
            if ticks_diff(instant, comptee) >= ECART_MIN_MS:
                comptee = instant
                perdues += 1
            # Rien en vue : la réponse arrive au rythme des mesures. Capteur muet : tout de suite.
            if attente >= ECART_MIN_MS:
                signe = instant
            muet = ticks_diff(instant, signe) > TROU_MAX_MS
            if muet:
                break
            sleep_ms(PAUSE_MS)
        if boutons.was_pressed('A'):
            break
    trou = max(trou, ticks_diff(ticks_ms(), vue))
    origine = temps[0]
    for i in range(n):  # la première mesure est à 0
        temps[i] -= origine
    return n, perdues, trou, muet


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
        # Le régler de nouveau dit s'il répond, et le remet en marche s'il s'est arrêté.
        muet = not distance.set_fast() or muet
        rapide = not muet
    details = [enregistrer(n)] if n >= MESURES_MIN else []
    duree, nombre = periode(temps, distances, n)
    if duree is not None:
        reponse = [f'{nombre} périodes']
        if muet:
            reponse.insert(0, 'Pas de capteur')
    elif muet:
        reponse = ['Pas de capteur']
    elif trou > TROU_MAX_MS:
        reponse = ['Masse perdue']
    elif n < MESURES_MIN:
        reponse = ['Série courte']
    else:
        reponse = ['Pas assez', "d'oscillations"]
    if not muet and perdues * 100 > PERDUES_MAX * (n + perdues):
        details.append(f'{perdues} perdues')
    details = reponse + [detail for detail in details if detail]
    if len(details) < 3:  # trois lignes au plus
        details.append(DEMARRER)
    if duree is None:
        print(*reponse)
        afficher('--', *details[:3])
    else:
        texte = f'{duree / 1000:.3f}'
        print('Période :', texte, 's,', *reponse)
        afficher(texte, *details[:3], unite='s')


releve = Recorder('RESSORT', 'temps_ms;distance_mm', ecran)
distance = Distance()
rapide = distance.set_fast()  # environ 26 mesures par seconde ; False si le capteur ne répond pas

boutons.was_pressed('A')  # un appui pendant le démarrage ne compte pas
afficher('--', DEMARRER)
while True:
    if boutons.was_pressed('A'):
        serie()
        boutons.was_pressed('A')  # oublie un appui pendant l'écriture
    sleep_ms(PAUSE_MS)
