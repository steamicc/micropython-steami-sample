"""Activité « Auto-test du buzzer » : la carte écoute son propre buzzer.

Le programme joue 2000, 3000 et 4000 Hz sur le buzzer avec `steami.tone()`, et pour chaque
son mesure la fréquence la plus forte entendue par le microphone, à côté du buzzer sur la
carte. Un son réussit quand la fréquence mesurée est à 1 % près de celle jouée (l'horloge du
microphone vient du quartz de la carte, donc 1 % laisse une grande marge). Cela vérifie que
le buzzer et le microphone marchent, sans autre équipement, et montre comment on mesure une
fréquence.

Le test dure quelques secondes et tourne une fois : appuyer sur RESET pour le relancer.
Garder la pièce silencieuse pendant qu'il tourne (un bruit fort fausserait la mesure).

Matériel : buzzer, microphone PDM IMP34DT05 et écran de la carte (SSD1327 128x128 sur V1a et
V1b, GC9A01 rond 240x240 sur V1c). Pas de source sonore : c'est le buzzer de la carte qui
sert. Le haut-parleur d'un PC pourrait servir de source pour le microphone, mais ce test n'en
a pas besoin.

Principe :
  Son      `tone(f)` joue un signal carré sur le buzzer jusqu'à `no_tone()`.
  Mesure   après 100 ms pour que le son s'installe, `micro.frequency()` est appelé trois
           fois (32 ms de son chacun) et la médiane est gardée : une mesure perturbée ne
           fait pas échouer le son.
  Plage    le buzzer est un petit piézo qui résonne vers 3 kHz. Sous 2 kHz, une de ses
           harmoniques sort plus fort que le son joué (1000 Hz s'entend à 3000 Hz), donc le
           test reste entre 2000 et 4000 Hz. Quand la fréquence mesurée est un multiple de
           celle jouée, le programme dit quelle harmonique il a entendue.

Sortie sur la console série (`mpremote`) : le niveau de fond, une ligne par son et un bilan
(niveaux en dB SPL, estimations sans étalonnage) :
  Background level: <niveau> dB SPL
  Played 2000 Hz, heard <fréquence> Hz (<niveau> dB SPL): PASS
  Result: 3/3 tones recognised - SELF-TEST PASSED
L'écran montre le son joué, puis PASS ou FAIL avec le nombre de sons reconnus. Un son raté
dit pourquoi :
  FAIL (too quiet)     toutes les mesures sous 50 dB SPL : le buzzer n'a pas sonné, ou le
                       microphone n'entend rien
  FAIL (harmonic xN)   le microphone a entendu un multiple de la fréquence jouée
  FAIL                 une autre fréquence : un bruit fort dans la pièce, ou une panne

Mémoire : la liste des trois mesures est la seule allocation d'une boucle de mesure (à
part les textes affichés) ; le test ne tourne qu'une fois.

Le microphone PDM IMP34DT05 de la carte se lit avec `steami.Microphone`, sur toutes les
révisions (V1a, V1b, V1c). Il faut le firmware STeaMi MicroPython v0.44.0 ou plus récent
(micropython-steami-lib) : le pilote a une partie en C, gelée dans le firmware, donc copier
des fichiers .py sur un firmware plus ancien ne suffit pas. Avant la v0.43.0, `from steami
import Microphone` s'arrête sur `AttributeError: Microphone` ; la v0.43.0 a le microphone
mais n'applique pas l'étalonnage enregistré sur la carte.

Créer l'écran avant le microphone : le microphone prend environ 6600 octets de RAM (tampons
DMA, anneau d'échantillons, filtre), et l'image de l'écran demande un gros bloc (28 800 octets
sur V1c, 8 192 sur V1a/V1b). Avec `Screen()` puis `begin()` en premier, l'image trouve son
bloc ; dans l'autre sens, les tampons du microphone peuvent morceler la RAM libre et l'écran
(ou le microphone) répond `not enough RAM` (E31).

Niveaux sonores : `read()` donne une estimation en dB SPL, sans étalonnage de l'instrument :
elle vient de la sensibilité de la fiche technique du microphone, d'environ 30 (une pièce
calme, le bruit du microphone) à 100 (la saturation numérique) au volume par défaut. Quand
la carte porte un étalonnage (clé `mi`, écrite par
`steami_config/examples/calibrate_microphone.py` de micropython-steami-lib contre un
sonomètre), `read()` l'inclut. Le niveau n'est pas pondéré A : un grondement grave paraît
plus fort que sur un sonomètre en dB(A). Chaque lecture couvre une fenêtre (`set_window(ms)`,
100 ms par défaut) : 200 ms convient à un sonomètre qui redessine l'écran, 10 à 20 ms attrape
les claquements de mains. `frequency()` enregistre 512 échantillons (32 ms) et rend la
fréquence la plus forte, ou `nan` quand le son est plus faible que son `min_db` (50 dB SPL par
défaut).

Lancer depuis le dossier du programme : `mpremote mount . run main.py`.
"""

from time import sleep_ms

from steami import Microphone, Screen, no_tone, tone
from steami_screen import GREEN, RED, WHITE

SONS_HZ = (2000, 3000, 4000)
TOLERANCE = 0.01  # 1 %
MESURES = 3  # par son, la médiane est gardée
STABILISATION_MS = 100  # laisse le son s'installer avant de mesurer
SILENCE_MS = 150  # entre deux sons
FENETRE_MS = 50  # fenêtre du niveau, pour les dB SPL écrits avec chaque son
NAN = float("nan")

# L'écran en premier : son image demande un gros bloc de RAM, que les tampons du microphone
# (environ 6600 octets) morcelleraient.
ecran = Screen()
ecran.begin()

micro = Microphone()


def afficher(lignes, texte=None, couleur=WHITE, unite=None):
    ecran.clear()
    ecran.title("BUZZER TEST")
    if texte is not None:
        ecran.value(texte, unit=unite, color=couleur)
    ecran.subtitle(*lignes)
    ecran.show()


def mediane(valeurs):
    """Médiane des mesures qui ne sont pas nan ; nan quand il n'y en a aucune."""
    triees = sorted(v for v in valeurs if v == v)
    if not triees:
        return NAN
    return triees[len(triees) // 2]


def harmonique_entendue(jouee, entendue):
    """Le rang (2, 3...) quand entendue est un multiple de jouee, sinon 0."""
    if not entendue > 0:  # nan
        return 0
    n = round(entendue / jouee)
    if n >= 2 and abs(entendue - n * jouee) <= TOLERANCE * n * jouee:
        return n
    return 0


def tester_son(jouee):
    """Joue un son, le mesure, écrit le résultat et rend True quand il réussit."""
    afficher(("Playing",), str(jouee), unite="Hz")
    tone(jouee)
    sleep_ms(STABILISATION_MS)
    mesures = [micro.frequency() for _ in range(MESURES)]
    db = micro.read()
    no_tone()

    entendue = mediane(mesures)  # nan quand toutes les mesures étaient trop faibles
    ok = abs(entendue - jouee) <= TOLERANCE * jouee  # faux pour nan
    if ok:
        verdict = "PASS"
    elif entendue != entendue:
        verdict = "FAIL (too quiet)"
    else:
        n = harmonique_entendue(jouee, entendue)
        verdict = "FAIL (harmonic x{})".format(n) if n else "FAIL"
    print("Played {} Hz, heard {:.1f} Hz ({:.0f} dB SPL): {}".format(jouee, entendue, db, verdict))
    sleep_ms(SILENCE_MS)
    return ok


if not micro.begin():
    print("No microphone:", micro.error())
    afficher(("No microphone", micro.error()))
else:
    micro.set_window(FENETRE_MS)
    sleep_ms(200)
    print("Background level: {:.1f} dB SPL".format(micro.read()))

    reussis = 0
    for jouee in SONS_HZ:
        if tester_son(jouee):
            reussis += 1

    resultat = "PASSED" if reussis == len(SONS_HZ) else "FAILED"
    print("Result: {}/{} tones recognised - SELF-TEST {}".format(reussis, len(SONS_HZ), resultat))
    lignes = ("{}/{} tones".format(reussis, len(SONS_HZ)), "RESET: again")
    if reussis == len(SONS_HZ):
        afficher(lignes, "PASS", GREEN)
    else:
        afficher(lignes, "FAIL", RED)
