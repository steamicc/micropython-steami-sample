# Essais sur carte

## ok : bases/binaire

```text
[STeaMi] Board V1c (read from the board config, revision 131)
[mémoire libre, variables] 89264 {'bit': 4, 'cx': 120, 'x': 108, 'pas': 24, 'nombre': 22, 'cy': 120}
```

## ok : bases/booleens

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Allumée : True
Allumée : False
Allumée : True
[mémoire libre, variables] 132016 {'allumee': True}
```

## ok : bases/boucle-for (blocs) (s’arrête seul)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
5
4
3
2
1
Partez !
>
[mémoire libre, variables] 89728 {'nombre': 1}
```

## ok : bases/boucle-for (s’arrête seul)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
5
4
3
2
1
Partez !
>
[mémoire libre, variables] 89728 {'nombre': 1}
```

## ok : bases/boucle-while (blocs) (s’arrête seul)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Une main à 110 mm
>
[mémoire libre, variables] 88400 {'distance': 110}
```

## ok : bases/boucle-while (s’arrête seul)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Une main à 111 mm
>
[mémoire libre, variables] 88384 {'distance': 111}
```

## ok : bases/boucles-imbriquees (blocs) (s’arrête seul)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
64 cases
>
[mémoire libre, variables] 90768 {'ligne': 7, 'colonne': 7}
```

## ok : bases/boucles-imbriquees (s’arrête seul)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
64 cases
>
[mémoire libre, variables] 90768 {'ligne': 7, 'cote': 30, 'CASES': 8, 'colonne': 7}
```

## ok : bases/code-secret (s’arrête seul)

```text
Message : BONJOUR STEAMI
Chiffré : ERQMRXU VWHDPL
Déchiffré : BONJOUR STEAMI
>
[mémoire libre, variables] 136480 {'CLE': 3, 'message': 'BONJOUR STEAMI', 'secret': 'ERQMRXU VWHDPL'}
```

## ok : bases/conditions

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Trop chaud : 27.1
Trop chaud : 27.1
Trop chaud : 27.1
...
Trop chaud : 27.1
Trop chaud : 27.09
Trop chaud : 27.08
Trop chaud : 27.08
[mémoire libre, variables] 129728 {'temperature': 27.08}
```

## ok : bases/erreurs (s’arrête seul)

```text
12 ajouté
douze n'est pas un nombre entier : ignoré
30 ajouté
4.5 n'est pas un nombre entier : ignoré
8 ajouté
Total : 50
>
[mémoire libre, variables] 136688 {'nombre': 8, 'texte': '8', 'total': 50}
```

## ok : bases/et-ou-non

```text
[STeaMi] Board V1c (read from the board config, revision 131)
[mémoire libre, variables] 132016 {'a': False, 'b': False}
```

## ok : bases/fonctions (blocs) (s’arrête seul)

```text
Fini
>
[mémoire libre, variables] 136064 {}
```

## ok : bases/fonctions (s’arrête seul)

```text
Fini
>
[mémoire libre, variables] 136048 {}
```

## ok : bases/fonctions-resultat

```text
[STeaMi] Board V1c (read from the board config, revision 131)
27.1 °C = 80.7 °F
27.1 °C = 80.7 °F
27.1 °C = 80.7 °F
...
27.1 °C = 80.7 °F
27.1 °C = 80.7 °F
27.1 °C = 80.7 °F
27.1 °C = 80.7 °F
[mémoire libre, variables] 86448 {'fahrenheit': 80.70799, 'celsius': 27.06}
```

## ok : bases/hasard (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Dessiner
Dessiner
Ranger
[mémoire libre, variables] 89664 {'activite': 'Ranger'}
```

## ok : bases/hasard

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Lire
Ranger
Dormir
[mémoire libre, variables] 88832 {'activite': 'Dormir'}
```

## ok : bases/listes (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
[mémoire libre, variables] 89552 {'planete': 'Vénus', 'rang': 1}
```

## ok : bases/listes

```text
[STeaMi] Board V1c (read from the board config, revision 131)
[mémoire libre, variables] 88880 {'rang': 1}
```

## ok : bases/listes-calculs (blocs) (s’arrête seul)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Mesures : [27.1, 27.1, 27.1, 27.1, 27.1, 27.1, 27.1, 27.1, 27.1, 27.1]
Minimum : 27.1
Maximum : 27.1
Moyenne : 27.1
>
[mémoire libre, variables] 130000 {'count': 9}
```

## ok : bases/listes-calculs (s’arrête seul)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Mesures : [27.1, 27.1, 27.1, 27.1, 27.1, 27.1, 27.1, 27.1, 27.1, 27.1]
Minimum : 27.1
Maximum : 27.1
Moyenne : 27.1
Triées : [27.1, 27.1, 27.1, 27.1, 27.1, 27.1, 27.1, 27.1, 27.1, 27.1]
>
[mémoire libre, variables] 130000 {'i': 9}
```

## ok : bases/texte (s’arrête seul)

```text
Longueur : 7
Majuscules : CAMILLE
Première lettre : C
Trois premières : Cam
À l'envers : ellimaC
Contient un i : True
[STeaMi] Board V1c (read from the board config, revision 131)
>
[mémoire libre, variables] 90480 {'envers': 'ellimaC', 'prenom': 'Camille', 'lettre': 'e'}
```

## ok : bases/texte-formate (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Il fait 27.1 °C, avec 24 % d'humidité.
Il fait 27.1 °C, avec 24 % d'humidité.
Il fait 27.1 °C, avec 24 % d'humidité.
Il fait 27.1 °C, avec 24 % d'humidité.
Il fait 27.1 °C, avec 24 % d'humidité.
Il fait 27.1 °C, avec 24 % d'humidité.
[mémoire libre, variables] 129808 {'humidite': 24, 'temperature': 27.1}
```

## ok : bases/texte-formate

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Il fait 27.1 °C, avec 24 % d'humidité.
Il fait 27.1 °C, avec 24 % d'humidité.
Il fait 27.1 °C, avec 24 % d'humidité.
Il fait 27.1 °C, avec 24 % d'humidité.
Il fait 27.1 °C, avec 24 % d'humidité.
Il fait 27.1 °C, avec 24 % d'humidité.
[mémoire libre, variables] 129792 {'humidite': 23.792968, 'temperature': 27.1}
```

## ok : bases/trigonometrie

```text
[STeaMi] Board V1c (read from the board config, revision 131)
[mémoire libre, variables] 90512 {'cy': 120, 'heure': 11, 'secondes': 9, 'y': 59, 'x': 186, 'rayon': 120, 'cx': 120}
```

## ok : bases/variables (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
[mémoire libre, variables] 89936 {'compte': 1}
```

## ok : bases/variables

```text
[STeaMi] Board V1c (read from the board config, revision 131)
[mémoire libre, variables] 89136 {'compte': 1}
```

## ok : bq27441/low-battery-alert (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Charge : 100 %
Charge : 100 %
Charge : 100 %
...
Charge : 100 %
Charge : 100 %
Charge : 100 %
Charge : 100 %
[mémoire libre, variables] 127424 {'charge': 100}
```

## ok : bq27441/tamagotchi (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Points : 0
[mémoire libre, variables] 82848 {'points': 0, 'besoin': 1}
```

## ok : imp34dt05/voice-activity-detector (blocs)

```text
Garder le silence...
[STeaMi] Board V1c (read from the board config, revision 131)
[mémoire libre, variables] 122736 {'parle': False, 'debut': 0, 'maintenant': 391915, 'derniere': 0, 'serie': 0, 'fond': 58.924236, 'niveau': 60.053236}
```

## ok : ism330dl/falling-blocks (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
[mémoire libre, variables] 82624 {'cote': 3, 'colonne': 3, 'penche': -0.005612, 'count': 19, 'tombe': True, 'numero': 3, 'score': 0, 'ligne': 15, 'chute': 404431, 'perdu': False}
```

## ok : ism330dl/maze-game (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
[mémoire libre, variables] 83856 {'pas': 0, 'joueur': 28, 'mouvement': 0}
```

## ok : ism330dl/spirit-level (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
[mémoire libre, variables] 86144 {'ax': -0.0122, 'ay': -0.006344}
```

## ok : lis2mdl/metal-detector (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Garder la carte loin de tout métal
Champ au repos : 190.3 uT
[mémoire libre, variables] 85952 {'somme': 3805.96232, 'ecart': 0.9496765, 'count': 19, 'repos': 190.298116}
```

## ok : mcp23009e/combination-lock (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
[mémoire libre, variables] 88320 {'bouton': 'UP', 'attendu': 'UP', 'rang': 1}
```

## ok : mcp23009e/dpad-piano (blocs)

```text

[mémoire libre, variables] 135776 {}
```

## ok : mcp23009e/menu-navigation (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
[mémoire libre, variables] 82512 {'choix': 2, 'bouton': 'UP'}
```

## ok : mcp23009e/morse-code (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Texte :  ?
[mémoire libre, variables] 88112 {'debut': 489220, 'texte': ' ? ', 'signe': '.'}
```

## ok : mcp23009e/music-player (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Frère Jacques
Frère Jacques
[mémoire libre, variables] 88560 {'bouton': 'RIGHT'}
```

## ok : mcp23009e/reaction-timer (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Temps de réaction : 1888 ms
[mémoire libre, variables] 89104 {'reaction': 1888, 'manche': 2, 'oublier': False, 'debut': 514895}
```

## ok : mcp23009e/simon (blocs) (s’arrête seul)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Score : 0
>
[mémoire libre, variables] 88752 {'direction': 'DOWN', 'bouton': 'UP', 'reussi': False}
```

## ok : projets/alarme-porte

```text
[STeaMi] Board V1c (read from the board config, revision 131)
A : carte de la porte (fermée). B : carte à garder avec soi
Porte fermée : 189 uT
Fermée
[mémoire libre, variables] 80448 {'ECART_UT': 30, 'NOM': 'Porte'}
```

## ok : projets/badge (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
[mémoire libre, variables] 84720 {'visage': True, 'numero': 3, 'nom': 'Camille', 'radians': 5.759587, 'image': 31, 'i': 11}
```

## ok : projets/badge

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Badge de Camille
[mémoire libre, variables] 84640 {'cx': 120, 'NOM': 'Camille', 'image': 31, 'r': 120, 'i': 11, 'visage': True, 'numero': 3, 'angle': 5.7595864, 'allume': False, 'POINTS': 12, 'cy': 120}
```

## ok : projets/bougie (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Souffler pour éteindre
Éteinte
Allumée
[mémoire libre, variables] 78864 {'allumee': True, 'souffle': 0}
```

## ok : projets/bougie

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Souffler pour éteindre
[mémoire libre, variables] 78480 {'DUREE': 4, 'cy': 120, 'u': 10, 'cx': 120, 'SEUIL_DB': 75, 'haut_cire': 140, 'etape': 0, 'images_fortes': 0, 'allumee': True, 'souffle': False}
```

## ok : projets/boule-magique (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Poser la carte écran vers le bas, puis la retourner
[mémoire libre, variables] 85888 {'position': 'SCREEN_UP', 'retournee': False}
```

## ok : projets/boule-magique

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Poser la carte écran vers le bas, puis la retourner
[mémoire libre, variables] 84960 {'cy': 120, 'retournee': False, 'position': 'SCREEN_UP', 'cx': 120, 'r': 120}
```

## ok : projets/de (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Secouer la carte
[mémoire libre, variables] 85888 {}
```

## ok : projets/de

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Secouer la carte
[mémoire libre, variables] 82704 {'cy': 120, 'cx': 120, 'nombre_de_des': 2}
```

## ok : projets/epidemie

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Je suis saine
Je suis malade
saines: 0 malades: 0 gueries: 0
...
Je suis malade
saines: 0 malades: 0 gueries: 0
saines: 0 malades: 0 gueries: 0
saines: 0 malades: 0 gueries: 0
[mémoire libre, variables] 82544 {'cy': 120, 'SAINE': 0, 'DUREE_S': 20, 'r': 120, 'derniere': 641922, 'MALADE': 1, 'SIGNAL_MIN': -80, 'GUERIE': 2, 'RISQUE': 0.1, 'etat': 1, 'cx': 120, 'secondes': 3}
```

## ok : projets/etages (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Hauteur : 0.1 m
Hauteur : 0.2 m
Hauteur : 0.3 m
...
Hauteur : 0.1 m
Hauteur : 0.1 m
Hauteur : -0.0 m
Hauteur : -0.1 m
[mémoire libre, variables] 85808 {'hauteur': -0.1, 'depart': 1005.6364}
```

## ok : projets/etages

```text
[STeaMi] Board V1c (read from the board config, revision 131)
[mémoire libre, variables] 84960 {'metres': 0.117919912, 'OBJECTIF': 10, 'pression': 1005.6127, 'etages': 0, 'ETAGE_M': 2.8, 'point_bas': 1005.6267, 'METRES_PAR_HPA': 8.4}
```

## ok : projets/etats-matiere (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
[mémoire libre, variables] 85584 {'i': 14, 'temperature': 27.29, 'count': 14, 'etat': 'Liquide'}
```

## ok : projets/etats-matiere

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Liquide à 27.3 °C
[mémoire libre, variables] 83152 {'taille': 8, 'temperature': 27.31, 'gauche': 64, 'y': 147, 'x': 114, 'etat': 'Liquide', 'haut': 64, 'demi': 64, 'cx': 120, 'NOMBRE': 20, 'cy': 120, 'EBULLITION': 30, 'i': 18, 'FUSION': 26, 'avant': 'Liquide', 'droite': 176, 'bas': 176, 'r': 120}
```

## ok : projets/isolant-phonique (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Référence : 60.4 dB
Référence : 60.7 dB
[mémoire libre, variables] 78224 {'reference': 60.65941}
```

## ok : projets/isolant-phonique

```text
[STeaMi] Board V1c (read from the board config, revision 131)
A : mesurer sans rien, puis B : avec un matériau
Référence : 60.9 dB
Référence : 60.3 dB
[mémoire libre, variables] 76944 {'DUREE_MS': 3000, 'cy': 120, 'reference': 60.332572, 'BARRES': 6, 'cx': 120}
```

## ERREUR : projets/jeu-de-la-vie (blocs) (s’arrête seul)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Traceback (most recent call last):
  File "<stdin", line 80, in <module
  File "<stdin", line 63, in generation
  File "steami_screen/device.py", line 1, in subtitle
  File "steami_screen/device.py", line 1, in <listcomp
  File "steami_screen/device.py", line 1, in _tw
TypeError: object of type 'int' has no len()
[mémoire libre, variables] 88992 {'pause': False, 'numero': 1}
```

## ok : projets/jeu-de-la-vie

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Génération 0 : 175 cellules
Génération 8 : 152 cellules
Génération 0 : 167 cellules
[mémoire libre, variables] 87008 {'taille': 10, 'COTE': 24, 'pause': True, 'numero': 0}
```

## ok : projets/lucioles

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Luciole STeaMi-39FA
Éclat 1
Éclat 2
Éclat 3
[mémoire libre, variables] 83456 {'ECLAT_MS': 400, 'allumee': False, 'cy': 120, 'ELAN': 0.3, 'r': 120, 'eclats': 3, 'cx': 120, 'PERIODE_MS': 3000, 'RETARD_MS': 325, 'passe': 2151, 'SIGNAL_MIN': -85, 'debut': 743503}
```

## ok : projets/metronome (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
[mémoire libre, variables] 88784 {'dernier': 758035, 'actif': True, 'tempo': 105, 'temps': 1}
```

## ok : projets/metronome

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Tempo 100 à 4 temps
Tempo 100 à 2 : arrêt
Tempo 100 à 2 temps
[mémoire libre, variables] 87184 {'cy': 120, 'temps': 2, 'numero': 0, 'actif': True, 'prochain': 770842, 'tempo': 111, 'cx': 120}
```

## ok : projets/mot-sur-le-front (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
[mémoire libre, variables] 84720 {'mot': 'Piano', 'trouves': 0, 'debut': 773361}
```

## ok : projets/mot-sur-le-front

```text
[STeaMi] Board V1c (read from the board config, revision 131)
A pour partir, puis carte contre le front
[mémoire libre, variables] 83024 {'DUREE_MS': 60000}
```

## ok : projets/oeuf-cuillere (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
[mémoire libre, variables] 84336 {'record': 0, 'vy': 0.49726568, 'vx': -0.25963542, 'y': 9.814543, 'x': -5.048551, 'temps': 9, 'debut': 798485}
```

## ok : projets/oeuf-cuillere

```text
[STeaMi] Board V1c (read from the board config, revision 131)
[mémoire libre, variables] 83792 {'record': 0, 'bord': 102.0, 'cy': 120, 'ELAN': 0.03, 'FREIN': 0.97, 'cx': 120, 'r': 120}
```

## ok : projets/patate-chaude

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Carte 39FA
[mémoire libre, variables] 81440 {'porteur': '', 'derniere_seconde': 821854, 'moi': '39FA', 'je_la_tiens': False, 'dernier_dessin': 831099, 'reste': 0, 'maintenant': 831517, 'dernier_bip': 821854, 'passe': 0}
```

## ok : projets/pi-au-hasard (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
pi = 3.14
pi = 3.148
pi = 3.1427
[mémoire libre, variables] 89088 {'count': 39, 'points': 3040, 'y': 0.66398024, 'x': 0.397068032, 'dedans': 2389, 'valeur': 3.143421}
```

## ok : projets/pi-au-hasard

```text
[STeaMi] Board V1c (read from the board config, revision 131)
pi: 3.172
pi: 3.166
pi: 3.1773
[mémoire libre, variables] 88672 {'PAR_IMAGE': 40, 'y': 0.52226068, 'cy': 120, 'demi': 66, 'valeur': 3.1802468, 'points': 3275, 'cx': 120, 'dedans': 2602, 'x': 0.5158427}
```

## ok : projets/pierre-feuille-ciseaux (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Ciseaux contre Ciseaux
Pierre contre Ciseaux
Ciseaux contre Ciseaux
[mémoire libre, variables] 87952 {'ses_points': 0, 'autre': 2, 'ecart': 0, 'moi': 2, 'mes_points': 1, 'bouton': 'RIGHT'}
```

## ok : projets/pierre-feuille-ciseaux

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Croix : gauche pierre, haut feuille, droite ciseaux
Ciseaux contre Feuille : Gagné !
Pierre contre Feuille : Perdu
Ciseaux contre Pierre : Perdu
[mémoire libre, variables] 82624 {'touche': 'RIGHT', 'texte': 'Perdu', 'manche': 3, 'mon_choix': 2, 'a_deux': False, 'son_choix': 0, 'ses_points': 2, 'numero': 2, 'mes_points': 1, 'resultat': 2, 'cx': 120, 'cy': 120}
```

## ok : projets/podometre (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
[mémoire libre, variables] 84912 {'pied_leve': False, 'force': 0.9865988, 'pas': 0}
```

## ok : projets/podometre

```text
[STeaMi] Board V1c (read from the board config, revision 131)
[mémoire libre, variables] 83392 {'dernier': 893990, 'SEUIL_HAUT': 1.25, 'OBJECTIF': 100, 'force': 0.987814, 'pas': 0, 'maintenant': 903675, 'leve': False, 'SEUIL_BAS': 1.1, 'ECART_MS': 300}
```

## ok : projets/quiz-tables (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
[mémoire libre, variables] 88688 {'produit': 21, 'b': 3, 'score': 0, 'erreur': 14, 'a': 7, 'bonne': 'B', 'count': 5, 'reponse': 'RIGHT'}
```

## ok : projets/quiz-tables

```text
[STeaMi] Board V1c (read from the board config, revision 131)
4x2 ? A 8  B 10
Non : 8
4x6 ? A 24  B 28
Juste : 24
9x9 ? A 81  B 90
Juste : 81
6x5 ? A 30  B 36
[mémoire libre, variables] 84768 {'QUESTIONS': 10, 'cy': 120, 'cx': 120, 'TEMPS_MS': 8000}
```

## ok : projets/respiration (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
[mémoire libre, variables] 89376 {'rayon': 57}
```

## ok : projets/respiration

```text
[STeaMi] Board V1c (read from the board config, revision 131)
[mémoire libre, variables] 87488 {'duree': 4000, 'texte': 'Inspire', 'passe': 1753, 'cy': 120, 'petit': 40, 'compte': 0, 'grand': 108, 'depart': 0, 'arrivee': 1, 'cx': 120, 'debut': 948332}
```

## ok : projets/sept-secondes (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Temps : 5.397 s, écart : 1.6030002 s
[mémoire libre, variables] 88880 {'ecart': 1.6030002, 'duree': 5.397, 'debut': 962595}
```

## ok : projets/sept-secondes

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Temps : 5.37 s, écart : 1.63 s
[mémoire libre, variables] 87568 {'duree': 5374, 'ecart': 1626, 'CIBLE_MS': 7000, 'record': 1626, 'debut': 975025}
```

## ok : projets/thermometre-mini-maxi (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Mini 27.4, maxi 27.5
Mini 27.5, maxi 27.5
Mini 27.5, maxi 27.5
...
Mini 27.5, maxi 27.5
Mini 27.4, maxi 27.5
Mini 27.4, maxi 27.5
Mini 27.4, maxi 27.5
[mémoire libre, variables] 85456 {'maxi': 27.46, 'temperature': 27.45, 'mini': 27.44}
```

## ok : projets/thermometre-mini-maxi

```text
[STeaMi] Board V1c (read from the board config, revision 131)
temp: 27.4 mini: 27.4 maxi: 27.4
temp: 27.4 mini: 27.4 maxi: 27.4
temp: 27.4 mini: 27.4 maxi: 27.4
...
temp: 27.5 mini: 27.5 maxi: 27.5
temp: 27.5 mini: 27.5 maxi: 27.5
temp: 27.5 mini: 27.5 maxi: 27.5
temp: 27.5 mini: 27.5 maxi: 27.5
[mémoire libre, variables] 83664 {'maxi': 27.48, 'temperature': 27.47, 'cy': 120, 'mini': 27.47, 'cx': 120, 'HAUT': 50, 'BAS': -10, 'r': 120}
```

## ok : projets/tir-a-la-corde (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
[mémoire libre, variables] 88672 {'noeud': -2}
```

## ok : projets/tir-a-la-corde

```text
[STeaMi] Board V1c (read from the board config, revision 131)
[mémoire libre, variables] 87184 {'CRANS': 15, 'cy': 120, 'r': 120, 'noeud': 0, 'cx': 120}
```

## ok : projets/tortue (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
[mémoire libre, variables] 88816 {'y': 21.438012, 'x': 65.670392, 'angle': 4368, 'numero': 2}
```

## ok : projets/tortue

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Carré
Étoile
Spirale
[mémoire libre, variables] 86944 {'nom': 'Spirale', 'numero': 2}
```

## ok : projets/tour-de-magie (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Prêt
[mémoire libre, variables] 85424 {'somme': 3796.231, 'count': 19, 'aimant': False, 'sorti': False, 'repos': 189.81156}
```

## ok : projets/tour-de-magie

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Prêt. Champ au repos : 190 uT
[mémoire libre, variables] 84912 {'repos': 189.845484, 'cy': 120, 'cx': 120, 'aimant': False, 'somme': 3796.9096, 'SEUIL_UT': 40, 'sorti': False, 'r': 120}
```

## ok : projets/vitesse (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
30.77 m/s, en 13 ms
36.36 m/s, en 11 ms
36.36 m/s, en 11 ms
33.33 m/s, en 12 ms
33.33 m/s, en 12 ms
[mémoire libre, variables] 87104 {'debut': 1085835, 'vitesse': 33.33, 'duree': 12}
```

## ERREUR : projets/vitesse

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Approcher la main de 60 cm à 20 cm
la carte ne répond plus après l’interruption
[mémoire libre, variables] SANS RÉPONSE could not enter raw repl
```

## ok : steami-board/weather-station (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
[mémoire libre, variables] 79104 {'page': 3}
```

## ok : steami-screen/station-env (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
27.4 C, 23 %, 1006 hPa : FROID
27.4 C, 23 %, 1006 hPa : FROID
27.4 C, 23 %, 1005 hPa : FROID
27.4 C, 23 %, 1006 hPa : FROID
27.4 C, 24 %, 1006 hPa : FROID
27.4 C, 23 %, 1005 hPa : FROID
27.4 C, 23 %, 1006 hPa : FROID
[mémoire libre, variables] 84992 {'pression': 1006, 'temperature': 27.4, 'ideal': False, 'humidite': 23, 'verdict': 'FROID'}
```

## ok : vl53l1x/parking-sensor (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Distance : 111 mm
Distance : 109 mm
Distance : 109 mm
...
Distance : 110 mm
Distance : 112 mm
Distance : 109 mm
Distance : 108 mm
[mémoire libre, variables] 130880 {'distance': 108}
```

## ERREUR : vl53l1x/proximity-alert (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Distance : 110 mm
Distance : 111 mm
Distance : 109 mm
...
Distance : 14 mm
Distance : 15 mm
Distance : 13 mm
Distance : 22 mm
la carte ne répond plus après l’interruption
[mémoire libre, variables] SANS RÉPONSE could not enter raw repl
```

## ok : vl53l1x/radar-screen (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
[mémoire libre, variables] 87856 {}
```

## ok : wsen-hids/humidity-alert (blocs)

```text
[STeaMi] Board V1c (read from the board config, revision 131)
Humidité : 23.2 %
Humidité : 23.4 %
Humidité : 23.2 %
...
Humidité : 23.1 %
Humidité : 23.1 %
Humidité : 23.1 %
Humidité : 23.1 %
[mémoire libre, variables] 129968 {'humidite': 23.1, 'seuil': 70}
```
