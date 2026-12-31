"""Communication : lecteur de code à barres Jacdac.

La bille du capteur de ligne roule sur une feuille où un nombre de 0 à 15 est dessiné en barres
noires. La carte lit les barres, affiche le nombre, le montre en binaire sur 4 LED de l'anneau et
fait deux bips aigus. Si la parité est fausse ou s'il manque des barres, elle affiche « Relire »,
l'anneau devient rouge et elle fait un bip grave.

Le code : des barres noires parallèles, larges comme la feuille, séparées par des blancs de 1 cm.
Une barre étroite (1 cm) vaut 0, une barre large (3 cm) vaut 1. Sept barres en tout : une barre
étroite de départ, 4 barres de données (le bit de poids fort d'abord), une barre de parité (parmi
ces 5 barres, le nombre de barres larges est pair) et une barre large de fin. Le nombre 5 (0101 en
binaire), à traverser de gauche à droite, chaque signe valant un demi-centimètre :

    ->  ##  ##  ######  ##  ######  ##  ######
        D   0   1       0   1       P   F
        départ, puis les bits 0 1 0 1, puis la parité 0, puis la fin

À l'envers, le code commence par une barre large : la carte affiche « Relire ».

Poser la bille sur le blanc avant la première barre et attendre le petit bip : la carte est prête.
Elle le fait de nouveau après chaque lecture, quand la bille est restée 1 seconde sur le blanc.
Rouler alors perpendiculairement aux barres, lentement : environ 1 seconde pour 3 cm. La carte lit le capteur une vingtaine de fois par seconde
au plus, et le rythme du vrai module n'est pas connu. La vitesse peut changer un peu en route :
chaque barre est comparée aux blancs voisins. Après la dernière barre, rester sur le blanc. Une
lecture est abandonnée si la bille reste plus de 2 secondes sur un blanc avant la septième barre.

Matériel : les modules Line Sensor et LED Lights du Climate Action Kit de Forward Education,
branchés sur le connecteur Jacdac de la carte, l'écran et le buzzer. Alimentation : le connecteur
de la carte ; la bibliothèque limite le courant des LED. Sans le capteur, l'écran le dit.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.88.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme et éteint l'anneau ; Ctrl-] quitte mpremote.

Pas encore essayé avec les vrais modules.
"""

from time import sleep_ms, ticks_diff, ticks_ms

from steami import Screen, tone
from steami_screen import GREEN, LIGHT, RED

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

from jacdac import LineSensor, RgbRing  # noqa: E402

SOMBRE = 40  # % de lumière : en dessous, la bille est sur une barre
CLAIR = 60  # au-dessus, elle est sur un blanc ; entre les deux, rien ne change
LARGE = 2  # une barre est large si elle dure plus de 2 fois les blancs voisins
BARRES = 7  # départ, 4 bits, parité, fin
ABANDON = 2000  # ms sur un blanc avant d'abandonner une lecture
CALME = 1000  # ms sur le blanc avant une lecture : la bille est posée, pas en route
PAUSE = 50  # ms entre deux mesures
RAPPEL = 2000  # ms : l'image de l'anneau est renvoyée, au cas où il a redémarré

# Ce que montrent l'écran et l'anneau, en dehors d'un nombre de 0 à 15
PRET = -1
RELIRE = -2
ABSENT = -3

capteur = LineSensor()
anneau = RgbRing()


def est_sombre(sombre, clarte):
    """True si la bille est sur du noir ; sombre dit si elle y était déjà."""
    if sombre:
        return not clarte > CLAIR
    return clarte < SOMBRE


def decoder(barres, blancs):
    """Le nombre lu, ou None. Les durées des 7 barres et des 6 blancs qui les séparent."""
    if len(barres) != BARRES or len(blancs) != BARRES - 1:
        return None
    larges = []
    for i, duree in enumerate(barres):
        voisins = blancs[max(0, i - 1) : i + 1]  # un seul aux deux extrémités
        larges.append(duree > LARGE * sum(voisins) / len(voisins))
    if larges[0] or not larges[6]:  # lu à l'envers, ou pas en entier
        return None
    if sum(larges[1:6]) % 2:  # parité fausse
        return None
    nombre = 0
    for large in larges[1:5]:
        nombre = nombre * 2 + large
    return nombre


def afficher(etat):
    ecran.clear()
    ecran.title('CODE BARRES')
    if etat == ABSENT:
        ecran.subtitle('Module absent', color=LIGHT)
    elif etat == PRET:
        ecran.subtitle('Rouler', 'lentement', color=LIGHT)
    elif etat == RELIRE:
        ecran.value('Relire', color=RED)
    else:
        ecran.value(etat, label='Nombre', color=GREEN)
        ecran.subtitle('{:04b}'.format(etat), color=LIGHT)
    ecran.show()


def eclairer():
    """Tout rouge pour Relire ; un nombre en binaire sur les 4 premières LED."""
    global eclaire, envoi
    n = anneau.num_pixels()  # 0 sans l'anneau
    image = PRET if affiche == ABSENT else affiche  # éteint dans les deux cas
    if not n:
        eclaire = None  # à rallumer au retour de l'anneau
    elif image != eclaire or (not barres and ticks_diff(ticks_ms(), envoi) > RAPPEL):
        eclaire = image
        envoi = ticks_ms()
        for i in range(n):
            couleur = (0, 0, 0)
            if image == RELIRE:
                couleur = (255, 0, 0)
            elif image >= 0 and i < 4:  # vert : 1, bleu faible : 0
                couleur = (0, 255, 0) if image >> (3 - i) & 1 else (0, 0, 60)
            anneau.set_pixel(i, couleur)
        anneau.show()


def montrer(etat):
    """Met à jour l'écran et l'anneau, seulement si leur contenu change."""
    global affiche
    if etat != affiche:
        affiche = etat
        afficher(etat)
        eclairer()


def annoncer(nombre):
    """Le résultat d'une lecture : None s'il faut relire."""
    if nombre is None:
        montrer(RELIRE)
        tone(200, 500)
    else:
        montrer(nombre)
        tone(1760, 100)
        sleep_ms(180)
        tone(1760, 100)


affiche = None  # ce que montre l'écran
eclaire = None  # ce que montre l'anneau
envoi = ticks_ms()  # dernière image envoyée à l'anneau
barres, blancs = [], []
pret = False  # la bille est posée sur le blanc : la prochaine barre sera la première
calme = None  # depuis quand la bille est sur le blanc, avant une lecture
sombre = False
depuis = ticks_ms()  # dernier passage entre noir et blanc
try:
    while True:
        clarte = capteur.read()[1]  # le point du milieu
        maintenant = ticks_ms()
        if clarte != clarte:  # nan : le module est débranché
            montrer(ABSENT)
            barres, blancs = [], []
            pret, calme = False, None
        else:
            if affiche is None or affiche == ABSENT:
                montrer(PRET)
            if not pret:
                if not clarte > CLAIR:
                    calme = None
                elif calme is None:
                    calme = maintenant
                elif ticks_diff(maintenant, calme) >= CALME:
                    pret, sombre, calme = True, False, None
                    tone(880, 40)
            elif est_sombre(sombre, clarte) != sombre:
                duree = ticks_diff(maintenant, depuis)
                depuis = maintenant
                if sombre:  # fin d'une barre
                    barres.append(duree)
                elif barres:  # fin d'un blanc entre deux barres
                    blancs.append(duree)
                sombre = not sombre
                if len(barres) == BARRES:
                    annoncer(decoder(barres, blancs))
                    barres, blancs = [], []
                    pret = False
            elif barres and not sombre and ticks_diff(maintenant, depuis) > ABANDON:
                annoncer(None)  # il manque des barres
                barres, blancs = [], []
                pret = False
            elif sombre and ticks_diff(maintenant, depuis) > 2 * ABANDON:
                barres, blancs = [], []  # le capteur est soulevé, ou posé sur du noir
                pret = False
        eclairer()  # anneau branché ou rebranché
        sleep_ms(PAUSE)
finally:
    anneau.clear()
