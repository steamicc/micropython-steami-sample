"""Communication : tir à la corde Jacdac.

Deux joueurs tirent sur une corde de lumière. Le joueur rouge tape sur le bouton carré, le joueur
bleu appuie sur le bouton rotatif. La bande est rouge d'un côté, bleue de l'autre, avec un nœud
blanc entre les deux : chaque appui pousse le nœud d'une LED vers l'adversaire. Le premier qui
remplit toute la bande de sa couleur gagne. Un appui relance une partie.

Matériel : les modules Keycap Button et Rotary Button du kit Jacdac A de KittenBot, et le module
RGB Strip du kit B avec une bande de LED. Le joueur rouge se place au début de la bande, du côté
du module. Régler LONGUEUR sur le nombre de LED de la bande.

Alimentation : brancher aussi le module Power du kit B, avec son chargeur. Le connecteur de la
carte ne fournit pas assez de courant pour une bande de LED.

Pas encore essayé avec les vrais modules.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.85.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme et éteint la bande ; Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Screen, tone
from steami_screen import BLUE, LIGHT, RED

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

from jacdac import KeycapButton, RgbStrip, RotaryButton  # noqa: E402

LONGUEUR = 30  # LED de la bande, 32 au plus

rouge = KeycapButton()
bleu = RotaryButton()
bande = RgbStrip(length=LONGUEUR)


def tracer(noeud):
    """Rouge avant le nœud, bleu après."""
    for i in range(LONGUEUR):
        if i < noeud:
            bande.set_pixel(i, (255, 0, 0))
        elif i > noeud:
            bande.set_pixel(i, (0, 0, 255))
        else:
            bande.set_pixel(i, (255, 255, 255))
    bande.show()


def afficher(message, couleur, conseil):
    ecran.clear()
    ecran.title('LA CORDE')
    ecran.text(message, color=couleur, scale=2)
    ecran.subtitle(conseil, color=LIGHT)
    ecran.show()


def jouer():
    """Une partie : rend la place du nœud à la fin."""
    depart = noeud = LONGUEUR // 2
    tracer(noeud)
    for reste in (3, 2, 1):
        afficher(str(reste), LIGHT, 'Rouge contre bleu')
        tone(440, 100)
        sleep_ms(900)
    rouge.get_presses()  # les appuis d'avant le départ ne comptent pas
    bleu.get_presses()
    afficher('TIREZ !', LIGHT, 'Rouge contre bleu')
    tone(880, 300)
    # La même avance à prendre des deux côtés, que LONGUEUR soit paire ou impaire
    while abs(noeud - depart) < LONGUEUR - depart:
        avance = rouge.get_presses() - bleu.get_presses()
        if avance:
            noeud += avance
            tracer(noeud)
        sleep_ms(20)
    return noeud


try:
    while True:
        if jouer() >= LONGUEUR:
            bande.fill((255, 0, 0))
            afficher('ROUGE', RED, 'Appuyer : rejouer')
        else:
            bande.fill((0, 0, 255))
            afficher('BLEU', BLUE, 'Appuyer : rejouer')
        for note in (784, 988, 1175, 1568):
            tone(note, 120)
            sleep_ms(130)
        sleep_ms(1000)  # le temps d'arrêter de taper
        rouge.get_presses()
        bleu.get_presses()
        while rouge.get_presses() + bleu.get_presses() == 0:
            sleep_ms(50)
finally:
    bande.clear()
