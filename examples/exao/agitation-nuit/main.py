"""ExAO : compter, minute par minute, les mouvements du matelas pendant une nuit.

D'après la fiche Étudier la lumière et le sommeil du projet SteamCity (Wiki@LAB), CC BY-SA 4.0.

« À quels moments de la nuit le lit bouge-t-il ? » Ce programme est facultatif : il tourne sur une
seconde carte, pendant que la première suit la chambre avec le programme `chambre-nuit`.
L'accéléromètre mesure les secousses du matelas ; toutes les minutes, le programme écrit le nombre
de mouvements et le plus fort.

Installation : poser la carte à plat au bord du matelas, du côté des pieds, là où personne ne peut se
coucher dessus. L'alimenter par un câble USB assez long pour ne pas tirer dessus, relié à un chargeur
posé hors du lit. **Sans batterie dans le lit** : débrancher celle de la carte. Ne pas couvrir la
carte avec un oreiller ou une couette, car elle chauffe un peu. Demander l'autorisation des parents
avant de mesurer dans une chambre.

Le bouton A démarre le relevé, puis le met en pause et le reprend. Noter sur papier l'heure du départ,
puis, au matin, ce dont on se souvient (heure du coucher, réveils) pour le comparer à la courbe.

La page devient noire 30 secondes après le départ, pour ne pas éclairer la chambre. L'écran de la V1c
garde une faible lueur, et une LED bleue s'allume à chaque écriture : placer un carton debout entre la
carte et l'oreiller, sans enfermer la carte. **La nuit, appuyer sur B** : la page se rallume 30
secondes, et le relevé continue. Sur une page noire, A la rallume aussi, sans mettre en pause : pour la
pause, appuyer encore sur A. Très rarement, ce premier appui sur A met quand même en pause : si la page
affiche « A : reprendre », appuyer encore sur A. Un appui secoue la carte et peut compter pour un
mouvement. Un défaut pendant la nuit ne rallume pas la page : au matin, appuyer sur B pour lire les
messages.

Ce qui est mesuré : immobile, la carte mesure environ 1 g, l'effet de la pesanteur, dans toutes les
positions. Quand le matelas bouge, la valeur s'en écarte, en plus ou en moins. Mais aucun capteur n'est
parfait : une carte immobile peut lire un peu plus ou un peu moins que 1, selon la carte et selon sa
position. Si cette erreur dépassait le seuil, elle ferait croire à un mouvement sans fin. Le programme
retire donc la valeur au repos de cette carte, qu'il calcule en continu : la moyenne des dernières
dizaines de secondes. Si la carte glisse ou se retourne, la valeur au repos se corrige seule.

Un mouvement est un écart plus grand que SEUIL_G. Les secousses séparées de moins de 2 secondes
comptent pour un seul mouvement : se retourner en compte un, et non dix. Chaque minute compte à part :
un mouvement à cheval sur deux minutes est compté dans les deux, et une agitation sans arrêt donne 1 à
chaque minute. Un petit nombre ne veut donc pas toujours dire une minute calme : lire aussi `max_g`.

Régler le seuil : SEUIL_G = 0.05 est **une valeur provisoire**, qui dépend du matelas et de la place
de la carte. Avant le départ, l'écran montre en direct le plus grand écart de la dernière seconde, et
« Mouvement » quand il dépasse le seuil :

1. poser la carte à sa place et attendre une minute ;
2. personne ne bouge dans le lit : noter le plus grand écart affiché ;
3. se retourner plusieurs fois dans le lit, pendant que quelqu'un d'autre lit l'écran : noter les écarts ;
4. choisir un seuil entre les deux, au moins deux fois plus grand que l'écart au repos ;
5. le changer en tête du programme, et garder le même seuil pour toutes les nuits à comparer.

Fichier du disque USB, AGITE.CSV : `temps_s;reprise;mouvements;max_g`, une ligne par minute.
`temps_s` compte les secondes depuis le départ, pauses comprises ; `max_g` est le plus grand écart de
la minute, en g, même sous le seuil. Chaque départ (A, ou reprise après une coupure) écrit aussitôt
une ligne aux deux cases vides, puis commence une minute entière ; la minute interrompue par une
pause n'est pas enregistrée. Écarter les premières minutes : ce sont celles du coucher.

« Capteur muet » : l'accéléromètre ne répond pas. Quand il manque plus de la moitié des mesures d'une
minute, les deux cases restent **vides** : une case vide ne veut pas dire « aucun mouvement ». Si le
message est là dès le démarrage, débrancher la carte puis la rebrancher.

L'écran signale aussi : « 2 en attente » (lignes refusées par le disque, que le programme essaie de
nouveau d'écrire), « 1 perdue » (ligne qui ne sera jamais écrite), « Non enregistré » (pas de disque,
ou choix « sans fichier » : les mesures vont seulement sur la console).

Limites : l'accéléromètre est lu quelques dizaines de fois par seconde ; un choc très bref peut
passer entre deux lectures. Rien n'est mesuré pendant l'écriture d'une ligne (jusqu'à 1 seconde par
minute, un peu plus quand le disque refuse) : un mouvement court peut y être perdu. Un geste lent se
voit mal. Une secousse de côté aussi : la carte à plat mesure la longueur totale de l'accélération, où
la pesanteur domine, et il faut environ 0,3 g de côté pour un écart de 0,05 g, alors que 0,05 g suffit
de haut en bas. À deux dans le lit, la carte ne sait pas qui bouge. Un matelas qui bouge peu ne prouve pas
que l'on dort bien : ce relevé n'est pas un examen du sommeil.

Après une coupure de courant, le relevé continue seul au bout de 30 secondes, et `reprise` augmente
de 1. La page s'éclaire alors une à deux minutes. Un appui sur A pendant ces 30 secondes annule la
reprise : rien n'est enregistré tant que l'on n'appuie pas encore sur A. La durée de la coupure n'est
pas comptée : noter l'heure de la reprise.

Le fichier est limité à 16 000 octets, soit environ 15 heures : une seule nuit par fichier. Quand il
est plein, le relevé s'arrête, et la page rallumée affiche « Fichier plein ». Pour l'effacer après
l'avoir copié, tenir B pendant le démarrage, jusqu'au message « Effacement ». La puce de la carte ne
garde qu'un seul fichier, partagé avec les autres programmes : si un autre fichier est là, l'écran le
dit (B l'efface, A continue sans fichier).

Pour lire le fichier : B (rallumer la page), A (pause), attendre qu'il n'y ait plus de ligne en attente,
débrancher le câble USB, puis rebrancher à l'ordinateur (le bouton Reset ne suffit pas). Le fichier est
sur le lecteur STEAMI. Appuyer sur A pendant le décompte pour que rien ne s'ajoute.

Matériel : la carte seule (accéléromètre, écran, boutons A et B, disque USB), sur toutes les
révisions, un câble USB et un chargeur.

Firmware STeaMi MicroPython v0.86.1 ou plus récent : avec une version plus ancienne, effacer un fichier
presque plein avec B peut bloquer la carte (plus aucun capteur ne répond).

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis `import main` à l'invite.
Ctrl-C arrête le programme, Ctrl-] quitte mpremote. Pour une nuit sans ordinateur, copier les trois
fichiers sur la carte (`mpremote cp main.py releve.py suivi.py :`) : le programme démarre alors avec
elle, et reprend seul après une coupure.
"""

from time import sleep_ms, ticks_diff, ticks_ms

from steami import Accelerometer, Screen

SEUIL_G = 0.05  # provisoire : à régler sur le lit, voir « Régler le seuil » plus haut
PERIODE_S = 60  # une ligne par minute
CALME_MS = 2000  # deux secousses plus proches que cela : un seul mouvement
LECTURES_REPOS = 1000  # la valeur au repos est la moyenne de ces dernières lectures, environ
ECLAIRAGE_MS = 30000  # la page devient noire après ce temps
FENETRE_MS = 1000  # l'écran montre le plus grand écart de chaque seconde
PAUSE_MS = 20
NAN = float('nan')

ecran = Screen()
ecran.begin()

from suivi import LongRecorder  # noqa: E402


class EcranDeNuit:
    """L'écran, sauf quand la page est noire : les dessins et les messages de `suivi` sont alors ignorés."""

    def __init__(self):
        self.noir = False
        self._depuis = 0

    def allumer(self):
        self.noir = False
        self._depuis = ticks_ms()

    def eteindre(self):
        """Page noire, si elle est allumée depuis assez longtemps."""
        if not self.noir and ticks_diff(ticks_ms(), self._depuis) >= ECLAIRAGE_MS:
            ecran.clear()
            ecran.show()
            self.noir = True

    def clear(self):
        if not self.noir:
            ecran.clear()

    def title(self, texte):
        if not self.noir:
            ecran.title(texte)

    def value(self, texte, unit=None):
        if not self.noir:
            ecran.value(texte, unit=unit)

    def subtitle(self, *textes):
        if not self.noir:
            ecran.subtitle(*textes)

    def show(self):
        if not self.noir:
            ecran.show()


accelerometre = Accelerometer()
accelerometre.begin()
nuit = EcranDeNuit()
suivi = LongRecorder('AGITE', 'mouvements;max_g', nuit, PERIODE_S)
boutons = suivi.buttons

repos = NAN  # la valeur au repos, en g
lectures = 0  # réponses du capteur prises dans `repos`

mouvements = 0  # de la période
max_g = 0.0
essais = 0  # lectures demandées dans la période
reponses = 0
secousse = None  # heure de la dernière secousse de la période

pic = NAN  # plus grand écart de la seconde en cours
ecart = None  # celui de la dernière seconde finie : nan si le capteur est muet
fenetre = ticks_ms()

parti = False  # le relevé a déjà démarré
en_marche = False
plein = False
page = None


def mesurer():
    """Lit le capteur une fois et met à jour les mouvements, le maximum et la valeur au repos."""
    global repos, lectures, mouvements, max_g, essais, reponses, secousse, pic, ecart, fenetre
    essais += 1
    norme = accelerometre.strength()
    maintenant = ticks_ms()
    if norme == norme:  # pas nan : le capteur a répondu
        reponses += 1
        if not lectures:
            repos = norme
        distance = abs(norme - repos)
        # Moyenne simple au début, puis moyenne glissante.
        lectures = min(lectures + 1, LECTURES_REPOS)
        repos += (norme - repos) / lectures
        max_g = max(max_g, distance)
        if not pic >= distance:  # vrai aussi quand `pic` est encore nan
            pic = distance
        if distance > SEUIL_G:
            if secousse is None or ticks_diff(maintenant, secousse) >= CALME_MS:
                mouvements += 1
            secousse = maintenant
    if ticks_diff(maintenant, fenetre) >= FENETRE_MS:
        ecart, pic, fenetre = pic, NAN, maintenant


def nouvelle_periode():
    global mouvements, max_g, essais, reponses, secousse
    mouvements = 0
    max_g = 0.0
    essais = 0
    reponses = 0
    secousse = None  # une agitation qui continue compte aussi dans la nouvelle période


def ecrire_depart():
    """Une ligne aux cases vides, puis une période entière, sans les mouvements d'avant."""
    suivi.restart_period()
    suivi.record(NAN, NAN)
    nouvelle_periode()


def ecrire_mouvements():
    if 2 * reponses < essais or not reponses:  # capteur muet : cases vides, et non 0 mouvement
        suivi.record(NAN, NAN)
    else:
        suivi.record(mouvements, '{:.3f}'.format(max_g))
    nouvelle_periode()


def duree():
    minutes = suivi.time_s // 60
    if minutes >= 60:
        return '{} h {:02d} min'.format(minutes // 60, minutes % 60)
    return '{} min'.format(minutes)


def titre():
    """Le titre signale ce qui empêche d'écrire."""
    if not suivi.ready:
        return 'Non enregistré'
    if suivi.waiting:
        return '{} en attente'.format(suivi.waiting)
    if suivi.lost:
        return '{} perdue{}'.format(suivi.lost, 's' if suivi.lost > 1 else '')
    if ecart != ecart:
        return 'Agitation'  # capteur muet : ni « Repos », ni « Mouvement »
    return 'Mouvement' if ecart > SEUIL_G else 'Repos'


def details():
    """Les deux lignes du bas (14 caractères au plus)."""
    if suivi.resume_in:
        mesure, etat = 'A : attendre', 'Reprise : {} s'.format(suivi.resume_in)
    elif suivi.running:
        mesure = '{} mouvement{}'.format(mouvements, 's' if mouvements > 1 else '')
        etat = duree()
    else:
        mesure = 'Seuil {} g'.format(SEUIL_G)
        etat = 'A : reprendre' if parti or suivi.time_s else 'A : démarrer'
    return 'Capteur muet' if ecart != ecart else mesure, etat


def afficher():
    """Redessine la page, seulement si quelque chose a changé."""
    global page
    if nuit.noir or ecart is None:
        return
    valeur = '--' if ecart != ecart else '{:.3f}'.format(ecart)
    nouvelle = (titre(), valeur, details())
    if nouvelle == page:
        return
    page = nouvelle
    nuit.clear()
    nuit.title(nouvelle[0])
    nuit.value(valeur, unit=None if valeur == '--' else 'g')
    nuit.subtitle(*nouvelle[2])
    nuit.show()


while True:
    # Page noire : A est lu avant `suivi.update()`, qui prendrait l'appui pour une pause. B d'abord :
    # sa lecture prend du temps, et un appui sur A entre les deux lectures de A met en pause.
    appui = boutons.was_pressed('B')
    if nuit.noir or suivi.full:  # fichier plein : `suivi.update()` ne lit plus A
        appui = boutons.was_pressed('A') or appui
    if appui:
        nuit.allumer()
        page = None
    a_ecrire = suivi.update()
    mesurer()
    depart = suivi.running and not en_marche
    en_marche = suivi.running
    if depart:
        parti = True
        nuit.allumer()
        ecrire_depart()
        page = None
    elif a_ecrire:
        ecrire_mouvements()
        page = None  # `record()` a pu afficher un message
    if suivi.full and not plein:
        plein = True
        if not nuit.noir:
            nuit.allumer()  # laisse le temps de lire « Fichier plein »
    if parti and (en_marche or suivi.full):
        nuit.eteindre()
    elif nuit.noir:  # mis en pause juste après la lecture de A
        nuit.allumer()
        page = None
    if not suivi.full:  # sinon, l'écran garde « Fichier plein »
        afficher()
    sleep_ms(PAUSE_MS)
