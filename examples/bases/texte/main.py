"""Bases de Python : découper un texte.

Joue avec un prénom : sa longueur, ses majuscules, ses premières lettres, ses lettres à l'envers.
Un texte se lit comme une liste de lettres : `prenom[0]` est la première, `prenom[0:3]` les trois
premières (de 0 inclus à 3 exclu).

Pour aller plus loin : écrire un autre prénom, ou dire s'il se lit pareil dans les deux sens, comme
« Anna ».

Matériel : l'écran de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from steami import Screen

prenom = 'Camille'

envers = ''
for lettre in prenom:
    envers = lettre + envers

print('Longueur :', len(prenom))
print('Majuscules :', prenom.upper())
print('Première lettre :', prenom[0])
print('Trois premières :', prenom[0:3])
print("À l'envers :", envers)
print('Contient un i :', 'i' in prenom)

ecran = Screen()
ecran.begin()
ecran.clear()
ecran.title(prenom)
ecran.text(prenom[0], scale=4)
ecran.subtitle(envers)
ecran.show()
