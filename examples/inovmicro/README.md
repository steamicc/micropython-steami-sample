# Fiches I-Novmicro #2

Programmes MicroPython des fiches du projet I-Novmicro #2 (action EXAO) du wiki du LAB, adaptées
des [fiches du projet Let's STEAM](https://wiki.labaixbidouille.com/projets/lets-steam) (CC BY-SA 4.0).
Les fiches d'origine ont été écrites pour une ancienne révision de la carte et pilotaient les broches
directement : les programmes sont ici réécrits avec la couche portable `steami`, pour tourner à
l'identique sur les révisions V1a, V1b et V1c. Le scénario, les durées et les constantes de chaque
fiche sont gardés.

Chaque programme existe sous deux formes, dans un dossier par fiche :

- `main-vittascience.py` : la forme exacte que génèrent les blocs Vittascience de STeaMi. Elle sert de
  référence pour les blocs, et la CI vérifie qu'elle revient en blocs à l'identique
  (`scripts/check-vittascience.py`) ;
- `main.py` : le même programme en MicroPython idiomatique, à lire et à modifier.

Les deux ont le même comportement. Les croquis jumeaux en Arduino sont dans
[arduino-steami-sample](https://github.com/steamicc/arduino-steami-sample).

## Les fiches et leurs dossiers

| Fiche | Titre | Dossier | Montage | État |
| --- | --- | --- | --- | --- |
| i01 | Faire clignoter une LED | `i01-led` | aucun | présent |
| i02 | Construire un premier circuit sur breadboard | `i02-premier-circuit-breadboard` | breadboard | présent |
| i03 | Utiliser des boutons-poussoirs | `i03-boutons` | aucun | présent |
| i04 | Mesurer la lumière ambiante | `i04-capteur-lumiere` | photorésistance | présent |
| i05 | Contrôler avec un potentiomètre | `i05-potentiometre` | potentiomètre | présent |
| i06 | Envoyer des messages en code Morse | `i06-code-morse` | aucun | présent |
| i07 | Composer une mélodie | `i07-musique` | aucun | présent |
| i07 | Composer une mélodie : Super Mario Bros | `i07-musique-mario` | aucun | présent |
| i07 | Composer une mélodie : Pac-Man | `i07-musique-pacman` | aucun | présent |
| i07 | Composer une mélodie : Kirby | `i07-musique-kirby` | aucun | présent |
| i07 | Composer une mélodie : Zelda | `i07-musique-zelda` | aucun | présent |
| i08 | Fabriquer un thérémine | `i08-theremine` | aucun | présent |
| i08 | Fabriquer un thérémine : avec l'écran | `i08-theremine-ecran` | aucun | présent |
| i09 | Mesurer l'inclinaison | `i09-inclinaison` | aucun | présent |
| i10 | Afficher du texte sur l'écran | `i10-texte-ecran` | aucun | présent |
| i11 | Afficher un thermomètre très lisible | `i11-thermometre` | aucun | présent |
| i12 | Fabriquer une alarme de mouvement | `i12-alarme-mouvement` | aucun | présent |
| i13 | Animer avec un servomoteur | `i13-servomoteur` | servomoteur, modules Jacdac Servo et Power | présent |
| i14 | Fabriquer un minuteur électronique | `i14-minuteur` | aucun | présent |
| i15 | Collecter des données avec la STeaMi | `i15-collecte-donnees` | aucun | présent |
| i16 | Créer une station météo à plusieurs cartes : carte émettrice | `i16-station-emettrice` | aucun, 2 à 4 cartes | présent |
| i16 | Créer une station météo à plusieurs cartes : carte collectrice | `i16-station-collectrice` | aucun, 2 à 4 cartes | présent |
| t03, t04, t05 | Premier programme avec Thonny, VS Code et Vittascience | `premier-programme` | aucun | présent |
| t06 | Découvrir les bases de MicroPython | `t06-bases-micropython` | aucun | présent |
