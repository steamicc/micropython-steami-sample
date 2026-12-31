"""Kit cybersécurité, chapitre 12 : carte serveur.

D'après le livret Kit cybersécurité de Vittascience, chapitre 12, CC BY-NC-SA.

Carte serveur filtré : le serveur du chapitre 10, qui ne fait plus confiance au texte reçu. La
fonction `est_valide` rend vrai seulement si chaque caractère du texte est dans `0123456789+-/*()`.
Le serveur exécute le calcul de la requête `CALCUL` seulement si `est_valide` est vraie ; sinon il
renvoie `erreur`, sans rien exécuter. Un calcul simple (`3*(2+7)`) est exécuté comme au chapitre
10 ; le texte injecté du chapitre 11 (lettres, point, guillemets, sauts de ligne) est refusé et
aucune tête de mort ne s'affiche. L'écran affiche le titre « Serveur » et le nom radio de la
carte, avec les icônes d'activité radio en haut.

Il se joue avec le client du chapitre 10 (`../ch10-client`) ou la carte malveillante du
chapitre 11 (`../ch11-malveillante`).

Matériel : deux cartes STeaMi (client du chapitre 10 ou malveillante, et serveur).

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Radio, Screen

GROUPE = 0
CARACTERES_AUTORISES = '0123456789+-/*()'


def est_valide(chaine):
    """Vrai si tous les caractères du texte sont des chiffres, des opérateurs ou des parenthèses."""
    for c in chaine:
        if CARACTERES_AUTORISES.find(c) == -1:
            return False
    return True


# L'écran d'abord : la radio prend de la mémoire. Le nom `steami_screen` est celui des blocs : sans
# le filtre, le texte exécuté par `exec` pourrait s'en servir (chapitre 11).
steami_screen = Screen()
steami_screen.begin()
radio = Radio()
radio.set_group(GROUPE)

resultat = 0
steami_screen.clear()
steami_screen.title('Serveur')
steami_screen.subtitle(*radio.name().split('\n'))
steami_screen.show()
radio.show_activity(steami_screen)

while True:
    recu = radio.receive()
    if recu is not None:
        _genre, nom, valeur, _expediteur = recu
        if nom == 'CALCUL':
            if est_valide(str(valeur)):
                try:
                    exec('resultat = ' + str(valeur))
                    radio.send_value('RESULTAT', resultat)
                except Exception:
                    radio.send_value('RESULTAT', 'erreur')
            else:
                radio.send_value('RESULTAT', 'erreur')
    sleep_ms(50)
