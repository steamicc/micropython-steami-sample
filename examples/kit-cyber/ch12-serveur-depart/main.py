"""Kit cybersécurité, chapitre 12 : carte serveur, programme de départ.

D'après le livret Kit cybersécurité de Vittascience, chapitre 12, CC BY-NC-SA.

Programme de départ du serveur filtré : le serveur du chapitre 10, sans filtre. Il reste à écrire la
fonction `est_valide` (vrai seulement si chaque caractère du texte est dans `0123456789+-/*()`)
et à ne lancer `exec` que si elle rend vrai. Correction : `../ch12-serveur`.

À chaque requête `CALCUL`, le serveur exécute avec
`exec` l'expression reçue (`resultat = ` suivi du texte) et renvoie `RESULTAT` avec la valeur de
la variable `resultat` ; si l'exécution échoue, il renvoie `erreur` (le `try` évite que l'erreur
arrête le programme). L'écran affiche le titre « Serveur » et le nom radio de la carte, avec les
icônes d'activité radio en haut.

Le serveur exécute le texte reçu avec `exec`, sans le vérifier : c'est la faille du chapitre.
Dans le texte exécuté, l'écran de la carte s'appelle `steami_screen` : le chapitre 11 s'en sert
pour l'injection.

Matériel : deux cartes STeaMi (client du chapitre 10 ou malveillante, et serveur).

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Radio, Screen

GROUPE = 0

# L'écran d'abord : la radio prend de la mémoire. Le nom `steami_screen` est celui des blocs : le
# texte exécuté par `exec` peut s'en servir (chapitre 11).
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
            try:
                exec('resultat = ' + str(valeur))
                radio.send_value('RESULTAT', resultat)
            except Exception:
                radio.send_value('RESULTAT', 'erreur')
    sleep_ms(50)
