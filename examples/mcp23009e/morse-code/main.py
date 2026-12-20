"""D-PAD : le code Morse.

Saisie de texte en code Morse avec le D-PAD :
  RIGHT appui court -> point
  RIGHT appui long  -> tiret (400 ms ou plus)
  LEFT              -> valider la lettre en cours
  UP                -> ajouter une espace (nouveau mot)
  DOWN              -> effacer le symbole en cours
La console série (`mpremote`) écrit chaque point ou tiret avec le symbole en cours, puis la
lettre décodée et le texte entier :
  Point -> .-
  Lettre : A
  Texte  : A
Un symbole inconnu donne `?`. Boucle sans fin (Ctrl-C pour arrêter).

Matériel : le D-PAD de la carte (expandeur MCP23009E sur le bus I2C interne, `0x20`), sur toutes
les révisions. Aucun montage. Si l'expandeur ne répond pas, le programme l'écrit et s'arrête.

`Buttons` lit le D-PAD de la couche steami, avec un anti-rebond de 20 ms : la durée de l'appui
est mesurée entre la détection de l'appui et celle du relâchement.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis `import main` à l'invite.
Ctrl-] quitte mpremote.
"""

from time import sleep_ms, ticks_diff, ticks_ms

from steami import Buttons

boutons = Buttons()
if not boutons.begin():
    print('D-PAD absent :', boutons.error())  # un SystemExit n'afficherait rien
    raise SystemExit

BOUTON_POINT_TIRET = 'RIGHT'
BOUTON_VALIDER = 'LEFT'
BOUTON_ESPACE = 'UP'
BOUTON_EFFACER = 'DOWN'

APPUI_LONG_MS = 400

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

symbole_en_cours = ''
texte_decode = ''


def attendre_appui_et_relachement(nom):
    # Rend la durée de l'appui, en millisecondes.
    while not boutons.is_pressed(nom):
        sleep_ms(10)

    debut = ticks_ms()

    while boutons.is_pressed(nom):
        sleep_ms(10)

    fin = ticks_ms()
    return ticks_diff(fin, debut)


print('=================================')
print('Saisie en code Morse')
print('=================================\n')
print('RIGHT court = point')
print('RIGHT long  = tiret')
print('LEFT        = valider la lettre')
print('UP          = espace')
print('DOWN        = effacer le symbole en cours')
print()

while True:
    if boutons.is_pressed(BOUTON_POINT_TIRET):
        duree = attendre_appui_et_relachement(BOUTON_POINT_TIRET)
        if duree >= APPUI_LONG_MS:
            symbole_en_cours += '-'
            print('Tiret ->', symbole_en_cours)
        else:
            symbole_en_cours += '.'
            print('Point ->', symbole_en_cours)

    elif boutons.is_pressed(BOUTON_VALIDER):
        attendre_appui_et_relachement(BOUTON_VALIDER)
        lettre = TABLE_MORSE.get(symbole_en_cours, '?')
        texte_decode += lettre
        print('Lettre :', lettre)
        print('Texte  :', texte_decode)
        symbole_en_cours = ''

    elif boutons.is_pressed(BOUTON_ESPACE):
        attendre_appui_et_relachement(BOUTON_ESPACE)
        texte_decode += ' '
        print('Texte  :', texte_decode)

    elif boutons.is_pressed(BOUTON_EFFACER):
        attendre_appui_et_relachement(BOUTON_EFFACER)
        symbole_en_cours = ''
        print('Symbole en cours effacé')

    sleep_ms(10)
