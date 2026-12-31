"""Bases de Python : rattraper une erreur.

Additionne des nombres écrits en texte, dont deux ne sont pas des nombres. `int('douze')` lève une
erreur `ValueError`, qui arrêterait le programme : `try` essaie, `except` dit quoi faire si cette
erreur arrive, et la boucle continue.

Nommer l'erreur attendue est important : `except:` seul cacherait aussi les fautes du programme et
empêcherait de l'arrêter avec Ctrl-C.

Pour aller plus loin : accepter les nombres à virgule, avec `float()`.

Matériel : aucun, le résultat s'affiche dans la console. Toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

textes = ['12', 'douze', '30', '4.5', '8']

total = 0
for texte in textes:
    try:
        nombre = int(texte)
    except ValueError:
        print(texte, "n'est pas un nombre entier : ignoré")
    else:
        total += nombre
        print(texte, 'ajouté')

print('Total :', total)
