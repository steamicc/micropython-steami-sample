"""Petit projet : écouter du Morse.

La carte écoute avec son microphone. Un son court est un point, un son long est un trait ; après
une seconde de silence, elle écrit la lettre en grand, et le texte en dessous :
  moins de 200 ms      un point
  200 ms ou plus       un trait
  1 seconde de silence la lettre est finie
  3 secondes           une espace entre deux mots
Une deuxième carte fait un bon émetteur, avec le programme inovmicro/i06-code-morse : A joue un
point, B un trait. Un sifflet, ou la voix, convient aussi.

Au départ, la carte mesure pendant une seconde le bruit de la pièce : rester silencieux. Un son
compte ensuite s'il dépasse de 10 dB (`MARGE_DB`) le plus fort de ces bruits. La LED verte s'allume
quand la carte entend un son : si elle reste éteinte, approcher l'émetteur ; si elle s'allume toute
seule, relancer le programme.

La console écrit chaque signe, puis la lettre et le texte. Un code inconnu donne « ? » :
  Point -> .
  Trait -> .-
  Lettre : A
  Texte  : A

Le microphone donne un niveau toutes les 20 ms : compter ces mesures donne la durée du son. Dessiner
l'écran prend environ 75 ms, presque un point : il n'est redessiné qu'une fois la lettre finie, pour
ne rien manquer.

Dans une pièce, chaque son traîne un peu : c'est l'écho, qui changerait un point en trait. Un son est
donc fini dès qu'il baisse de 10 dB (`ECHO_DB`) sous le plus fort de la lettre.

Pour aller plus loin : ajouter les chiffres à la table, ou répondre en Morse avec le buzzer.

Matériel : le microphone, l'écran et la LED de la carte, sur toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Led, Microphone, Screen
from steami_screen import LIGHT

FENETRE_MS = 20  # la durée d'une mesure
SON_MIN_MS = 40  # plus court, c'est un bruit parasite
TRAIT_MS = 200
LETTRE_MS = 1000
MOT_MS = 3000
MARGE_DB = 10
ECHO_DB = 10
LETTRES_VISIBLES = 11  # la fin du texte, qui tient en bas de l'écran rond

TABLE_MORSE = {
    '.-': 'A',
    '-...': 'B',
    '-.-.': 'C',
    '-..': 'D',
    '.': 'E',
    '..-.': 'F',
    '--.': 'G',
    '....': 'H',
    '..': 'I',
    '.---': 'J',
    '-.-': 'K',
    '.-..': 'L',
    '--': 'M',
    '-.': 'N',
    '---': 'O',
    '.--.': 'P',
    '--.-': 'Q',
    '.-.': 'R',
    '...': 'S',
    '-': 'T',
    '..-': 'U',
    '...-': 'V',
    '.--': 'W',
    '-..-': 'X',
    '-.--': 'Y',
    '--..': 'Z',
}

ecran = Screen()
ecran.begin()
led = Led()
micro = Microphone()
micro.set_window(FENETRE_MS)
if not micro.begin():
    print('Pas de microphone :', micro.error())  # un SystemExit n'afficherait rien
    raise SystemExit


def mesurer():
    """Attend la mesure suivante ; renvoie le niveau sonore, en dB."""
    while not micro.level_ready():
        sleep_ms(1)
    return micro.read()


def afficher(titre, message):
    ecran.clear()
    ecran.title(titre)
    ecran.text(message)
    ecran.show()


afficher('Morse', 'Silence...')
seuil = max(mesurer() for _ in range(1000 // FENETRE_MS)) + MARGE_DB
afficher('Morse', "J'écoute")
print("J'écoute, seuil :", round(seuil), 'dB')

signes = ''  # les points et les traits de la lettre en cours
texte = ''
crete = 0  # le niveau le plus fort de la lettre
son = 0  # la durée du son en cours, en ms
silence = 0

try:
    while True:
        niveau = mesurer()
        if niveau > max(seuil, crete - ECHO_DB):
            crete = max(crete, niveau)
            led.on(Led.GREEN)
            son += FENETRE_MS
            silence = 0
            continue

        led.off()
        if son >= TRAIT_MS:
            signes += '-'
            print('Trait ->', signes)
        elif son >= SON_MIN_MS:
            signes += '.'
            print('Point ->', signes)
        son = 0
        silence += FENETRE_MS

        if silence == LETTRE_MS:
            crete = 0
        if silence == LETTRE_MS and signes:
            lettre = TABLE_MORSE.get(signes, '?')
            texte += lettre
            print('Lettre :', lettre)
            print('Texte  :', texte)
            ecran.clear()
            ecran.title(signes[-8:], color=LIGHT)
            ecran.value(lettre)
            ecran.subtitle(texte[-LETTRES_VISIBLES:], color=LIGHT)
            ecran.show()
            signes = ''
        elif silence == MOT_MS and texte:
            texte += ' '
finally:
    led.off()
