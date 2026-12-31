# Kit cybersécurité

Programmes MicroPython du kit cybersécurité sur carte STeaMi. C'est le portage du
[kit cybersécurité de Vittascience](https://fr.vittascience.com/), prévu pour 3 micro:bit, vers 3 cartes
STeaMi. Les scénarios, les rôles et les noms de requêtes du livret sont gardés : seuls
changent ce que la carte impose (radio BLE, écran rond, servomoteur sur un module Jacdac).

Chaque programme existe sous deux formes, dans un dossier par chapitre et par rôle :

- `main-vittascience.py` : la forme exacte que génèrent les blocs Vittascience de STeaMi. Elle sert de
  référence pour les blocs, et la CI vérifie qu'elle revient en blocs à l'identique
  (`scripts/check-vittascience.py`) ;
- `main.py` : le même programme en MicroPython idiomatique, à lire et à modifier.

Les deux ont le même comportement et parlent aux mêmes cartes. Les croquis jumeaux en Arduino
sont dans
[arduino-steami-sample](https://github.com/steamicc/arduino-steami-sample).

## Les parties, les chapitres et les rôles

Un dossier `chNN-role` porte la correction du livret. Quand le livret donne un programme de
départ non vide, le dossier `chNN-role-depart` le porte aussi. Tous les chapitres à programme
sont là.

| Partie | Chapitre | Rôles (dossiers) | État |
| --- | --- | --- | --- |
| I. Découverte du matériel | 3. Premier programme | `ch03-premier-programme` | présent |
| II. Écoute des communications | 4. Messages en clair | `ch04-client`, `ch04-serveur` | présent |
| | 5. Données en clair (client et serveur : ceux du chapitre 4) | `ch05-malveillante` | présent |
| | 6. Chiffrement de César | `ch06-client`, `ch06-client-depart`, `ch06-serveur`, `ch06-serveur-depart` | présent |
| III. Cassage de mots de passe | 7. Mots de passe par radio | `ch07-coffre-fort`, `ch07-emettrice` | présent |
| | 8. Attaque par dictionnaire | `ch08-attaquante` | présent |
| | 9. Hachage | `ch09-emettrice`, `ch09-emettrice-depart`, `ch09-coffre-fort`, `ch09-coffre-fort-depart` | présent |
| IV. Injection de code | 10. Calculatrice à distance | `ch10-client`, `ch10-serveur` | présent |
| | 11. Injection de code | `ch11-malveillante`, `ch11-malveillante-depart` | présent |
| | 12. Filtrage des entrées | `ch12-serveur`, `ch12-serveur-depart` | présent |
| V. Certificats et tiers de confiance | 13. Messages chiffrés | `ch13-client-cles`, `ch13-serveur-cles` (étape 1, échange de clés), `ch13-client`, `ch13-client-depart`, `ch13-serveur`, `ch13-serveur-depart` (étape 2, messages chiffrés) | présent |
| | 14. Faux certificat | `ch14-client`, `ch14-client-depart`, `ch14-serveur`, `ch14-serveur-depart`, `ch14-malveillante`, `ch14-malveillante-depart` | présent |
| | 15. Autorité de certification (la carte malveillante est celle du chapitre 14) | `ch15-ca`, `ch15-serveur`, `ch15-serveur-depart`, `ch15-client`, `ch15-client-depart` | présent |
| VI. Culture et métiers | sans programme | | |
| Outil transversal | Écouteur radio (carte sonde USB, tous groupes) | `ecouteur` | présent (sans version en blocs) |

Les chapitres 1 et 2 (présentation de la carte et de l'interface) n'ont pas de programme.

## Lancer un chapitre sur 3 cartes

1. Flasher les 3 cartes avec le firmware STeaMi MicroPython v0.70.0 ou plus récent (bloc
   « faire défiler le texte » et `Screen.scroll`).
2. Copier le programme du rôle sur chaque carte, par exemple avec
   [mpremote](https://docs.micropython.org/en/latest/reference/mpremote.html) :
   `mpremote cp main.py :main.py`, puis redémarrer la carte. Pour un essai sans copier :
   `mpremote soft-reset mount . repl`, puis `import main` à l'invite (Ctrl-C arrête le
   programme, Ctrl-] quitte mpremote).
3. Au démarrage, chaque carte affiche son rôle en titre et son nom radio (`STeaMi-XXXX`) en
   sous-titre, avec les icônes d'activité radio en haut de l'écran. Cela permet de reconnaître
   les cartes sur la table.
4. Jouer les étapes « Manipulation » de la fiche du chapitre.

Toutes les corrections sont dans le **groupe radio 0**. Les cartes d'un même groupe
s'entendent, celles de deux groupes différents s'ignorent : pour faire travailler plusieurs
équipes dans la même salle, changer le groupe (0 à 255) sur les 3 cartes de chaque équipe, par
exemple `GROUPE = 1` dans `main.py`, ou `set_group(1)` en première ligne du programme.

Les messages du kit font 128 octets au plus. Un envoi bloque la carte environ 0,8 s
pour un message de 22 octets au plus, puis 0,6 s par tranche de 22 octets en plus (3,8 s pour 128
octets), et jusqu'à 3 s de plus si d'autres cartes émettent, d'où le test « bouton A a été appuyé »
(depuis le dernier test) plutôt que « est appuyé ».
Le test `scripts/tests/test_kit_cyber_tailles.py` exécute chaque programme avec une radio simulée
et vérifie la taille de chaque message envoyé.

Les cartes coffre-fort (chapitres 7 à 9) pilotent un servomoteur par le module Servo du kit Jacdac B
de KittenBot (sortie 1), alimenté par le module Power du même kit et son chargeur. Les angles sont
ceux du livret : 0° pour le verrou fermé et 90° pour le verrou ouvert.
Une attaque par dictionnaire (chapitre 8) dure environ 41 s, car chaque envoi prend environ 0,8 s. Le
coffre s'ouvre dès que le bon mot arrive, environ 6 s après le début de l'attaque.

Les chapitres 13 à 15 échangent des clés RSA à 8 bits. Une clé reçue se relit avec le bloc
« convertir le texte en clé », jamais avec `exec`. Au chapitre 13, l'étape 1 (`-cles`) échange les
clés et l'étape 2 envoie des messages chiffrés. Les certificats des chapitres 14 et 15 sont des
textes plats : `SRV;n e` au chapitre 14, `SRV;n e;signature` au chapitre 15 (la demande à la CA
est `SRV;n e;mot de passe`). Le chapitre 15 se joue à 3 cartes : la CA signe le serveur, puis elle
est reprogrammée avec `ch14-malveillante` pour essayer de se faire passer pour lui.
Au chapitre 14, l'attaque réussit à chaque fois dans cet ordre : la carte malveillante seule, jusqu'à
la fin de l'envoi de ses 10 certificats (environ 14 s, l'icône d'envoi reste visible), puis le
client, puis le vrai serveur. Un client démarré pendant cette rafale peut ne pas être entendu : la
carte malveillante n'écoute pas quand elle envoie. Si le vrai serveur est déjà allumé, les réponses
arrivent dans un ordre qui dépend du hasard.
Au chapitre 15, le client reçoit le certificat du vrai serveur même pendant la rafale, environ 5 s
après son démarrage, et refuse avant lui 3 ou 4 certificats de la carte malveillante.

Ces durées ont été mesurées avec MicroPython v0.96.4, sur deux cartes V1c, et une V1b pour le client du
chapitre 15, posées côte à côte. Avec d'autres équipes qui émettent dans la salle, elles sont plus
longues.

Deux limites du chapitre 15, à discuter avec la classe :

- la signature de la CA ne couvre que l'identité `SRV`, comme dans le livret, et pas la clé. Une
  carte malveillante qui recopie la signature du vrai serveur derrière sa propre clé
  (`SRV;<sa clé>;<signature du serveur>`) est donc acceptée par le client. Pour l'empêcher, la CA
  devrait signer aussi la clé ;
- le serveur prend pour certificat tout `SVALIDER` reçu, même s'il porte la clé d'une autre carte.
  Avec 3 cartes, cela n'arrive pas ; avec plusieurs équipes dans la salle, donner à chacune son
  groupe radio.

## Crédits et licence

- Contenu des activités (scénarios, rôles, noms de requêtes, données) : adapté du livret
  *Kit cybersécurité* de Vittascience (A. Escriva, P. Flores), licence [CC BY-NC-SA](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.fr).
  Modifications : portage de la micro:bit vers la STeaMi (radio BLE, écran, servomoteur),
  messages limités à 128 octets, RSA à 8 bits, certificats en texte plat aux chapitres 14 et 15.
- Code des programmes : licence du dépôt, GPL-3.0-or-later (voir [`LICENSE`](https://github.com/steamicc/micropython-steami-sample/blob/main/LICENSE)).
